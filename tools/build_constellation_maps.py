#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Build compact 0..100 vector constellation maps from pinned d3-celestial lines.

Upstream data: ofrohn/d3-celestial data/constellations.lines.json
Commit: 7e720a3de062059d4c5400a379146a601d9010e0 (BSD 3-Clause License).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any

PINNED_SHA256 = "294f66bef5d5cf50b1e17f16d2efa1d97a15131612c68dd935adef6e7373e13c"
MAX_MAP_BYTES = 1600


def _lon_to_ra_deg(lon: float) -> float:
    return lon % 360.0


def _unit_vec(ra_deg: float, dec_deg: float) -> tuple[float, float, float]:
    ra = math.radians(ra_deg)
    dec = math.radians(dec_deg)
    return (
        math.cos(dec) * math.cos(ra),
        math.cos(dec) * math.sin(ra),
        math.sin(dec),
    )


def _tangent_project(
    ra_deg: float, dec_deg: float, ra0_deg: float, dec0_deg: float
) -> tuple[float, float]:
    """Gnomonic/orthographic tangent projection in degrees: +x = West (right), +y = South (down)."""
    ra = math.radians(ra_deg)
    dec = math.radians(dec_deg)
    ra0 = math.radians(ra0_deg)
    dec0 = math.radians(dec0_deg)
    dra = ra - ra0
    sin_dec = math.sin(dec)
    cos_dec = math.cos(dec)
    sin_dec0 = math.sin(dec0)
    cos_dec0 = math.cos(dec0)
    cos_dra = math.cos(dra)
    # Sky convention: North is UP (-y), East is LEFT (-x)
    x_rad = -cos_dec * math.sin(dra)
    y_rad = -(cos_dec0 * sin_dec - sin_dec0 * cos_dec * cos_dra)
    return math.degrees(x_rad), math.degrees(y_rad)


def build_maps(geojson: dict[str, Any]) -> dict[str, dict[str, Any]]:
    grouped: dict[str, list[list[tuple[float, float]]]] = {}
    for feature in geojson.get("features", []):
        code = feature.get("id")
        if not isinstance(code, str) or not code.strip():
            continue
        code = code.strip()
        geom = feature.get("geometry") or {}
        coords = geom.get("coordinates") or []
        polylines = grouped.setdefault(code, [])
        for line in coords:
            pts = [(_lon_to_ra_deg(float(p[0])), float(p[1])) for p in line]
            if len(pts) >= 2:
                polylines.append(pts)

    maps: dict[str, dict[str, Any]] = {}
    for code, polylines in sorted(grouped.items()):
        all_pts = [pt for line in polylines for pt in line]
        # Spherical centroid
        vx = sum(_unit_vec(ra, dec)[0] for ra, dec in all_pts)
        vy = sum(_unit_vec(ra, dec)[1] for ra, dec in all_pts)
        vz = sum(_unit_vec(ra, dec)[2] for ra, dec in all_pts)
        norm = math.sqrt(vx * vx + vy * vy + vz * vz) or 1.0
        ra0 = math.degrees(math.atan2(vy, vx)) % 360.0
        dec0 = math.degrees(math.asin(max(-1.0, min(1.0, vz / norm))))

        projected_lines = [
            [_tangent_project(ra, dec, ra0, dec0) for ra, dec in line]
            for line in polylines
        ]
        xs = [p[0] for line in projected_lines for p in line]
        ys = [p[1] for line in projected_lines for p in line]
        # Re-center on bounding box center in tangent plane
        cx_deg = (min(xs) + max(xs)) * 0.5
        cy_deg = (min(ys) + max(ys)) * 0.5
        half_span = max((max(xs) - min(xs)) * 0.5, (max(ys) - min(ys)) * 0.5, 4.0)
        # Map [-half_span, +half_span] into [10, 90] (radius 40 units)
        scale = half_span / 40.0

        def to_grid(px: float, py: float) -> tuple[int, int]:
            gx = int(round(50.0 + (px - cx_deg) / scale))
            gy = int(round(50.0 + (py - cy_deg) / scale))
            return max(4, min(96, gx)), max(4, min(96, gy))

        segments: list[list[int]] = []
        stars_set: set[tuple[int, int]] = set()
        for line in projected_lines:
            grid_pts = [to_grid(px, py) for px, py in line]
            for pt in grid_pts:
                stars_set.add(pt)
            for idx in range(len(grid_pts) - 1):
                x1, y1 = grid_pts[idx]
                x2, y2 = grid_pts[idx + 1]
                if (x1, y1) != (x2, y2):
                    segments.append([x1, y1, x2, y2])

        stars = [[x, y] for x, y in sorted(stars_set)]
        maps[code] = {
            "c": [
                round(ra0, 2),
                round(dec0, 2),
                round(cx_deg, 2),
                round(cy_deg, 2),
                round(scale, 4),
            ],
            "l": segments,
            "s": stars,
        }
    return maps


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--skip-sha256", action="store_true")
    args = parser.parse_args(argv)

    raw = args.input.read_bytes()
    if not args.skip_sha256:
        actual = hashlib.sha256(raw).hexdigest()
        if actual != PINNED_SHA256:
            print(f"SHA-256 mismatch: {actual} != {PINNED_SHA256}", file=sys.stderr)
            return 2

    maps = build_maps(json.loads(raw.decode("utf-8")))
    args.output_dir.mkdir(parents=True, exist_ok=True)
    max_bytes = 0
    for code, payload in maps.items():
        encoded = (json.dumps(payload, separators=(",", ":"), sort_keys=True) + "\n").encode("utf-8")
        if len(encoded) > MAX_MAP_BYTES:
            print(f"{code}: map exceeds {MAX_MAP_BYTES} bytes ({len(encoded)})", file=sys.stderr)
            return 2
        max_bytes = max(max_bytes, len(encoded))
        (args.output_dir / f"{code}.json").write_bytes(encoded)
    print(f"Wrote {len(maps)} constellation maps to {args.output_dir} (max {max_bytes} B).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
