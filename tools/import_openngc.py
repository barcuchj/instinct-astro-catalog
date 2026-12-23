#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Normalize the pinned OpenNGC release for the Instinct Astro catalog.

This module uses only the Python standard library. The command-line importer
accepts local upstream files and verifies their exact pinned SHA-256 values
before it creates output.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import re
import sys
from pathlib import Path
from typing import Any, TextIO


SOURCE_VERSION = "v20260501"
SOURCE_AUTHOR = "Mattia Verga and OpenNGC contributors"
SOURCE_RELEASE_URL = (
    "https://github.com/mattiaverga/OpenNGC/releases/tag/v20260501"
)
SOURCE_LICENSE = "CC BY-SA 4.0"
SOURCE_URLS = {
    "NGC.csv": (
        "https://raw.githubusercontent.com/mattiaverga/OpenNGC/"
        "v20260501/database_files/NGC.csv"
    ),
    "addendum.csv": (
        "https://raw.githubusercontent.com/mattiaverga/OpenNGC/"
        "v20260501/database_files/addendum.csv"
    ),
}
EXPECTED_SHA256 = {
    "NGC.csv": "840fe0c9ee1332e551b2e722a0e92726cd7b157914a3d2177602832aadd3aa9e",
    "addendum.csv": "1d8f0914e643ada325a5a94d88d8fefad6a4937a2f77cc34f21483af22b11983",
}

EXPECTED_COLUMNS = (
    "Name",
    "Type",
    "RA",
    "Dec",
    "Const",
    "MajAx",
    "MinAx",
    "PosAng",
    "B-Mag",
    "V-Mag",
    "J-Mag",
    "H-Mag",
    "K-Mag",
    "SurfBr",
    "Hubble",
    "Pax",
    "Pm-RA",
    "Pm-Dec",
    "RadVel",
    "Redshift",
    "Cstar U-Mag",
    "Cstar B-Mag",
    "Cstar V-Mag",
    "M",
    "NGC",
    "IC",
    "Cstar Names",
    "Identifiers",
    "Common names",
    "NED notes",
    "OpenNGC notes",
    "Sources",
)

SOURCE_TYPES = {
    "*",
    "**",
    "*Ass",
    "OCl",
    "GCl",
    "Cl+N",
    "G",
    "GPair",
    "GTrpl",
    "GGroup",
    "PN",
    "HII",
    "DrkN",
    "EmN",
    "Neb",
    "RfN",
    "SNR",
    "Nova",
    "NonEx",
    "Dup",
    "Other",
}

NGC_IC_NAME_RE = re.compile(r"(?:NGC|IC)\d{4}(?:[A-Z0-9]+| NED\d+)?\Z")
REFERENCE_TOKEN_RE = re.compile(r"\d{4}(?:[A-Z0-9]+| NED\d+)?\Z")
MESSIER_NAME_RE = re.compile(r"M0*(\d{1,3})\Z")
SEXAGESIMAL_RE = re.compile(r"(\d{2}):(\d{2}):(\d{2}(?:\.\d+)?)\Z")
DECLINATION_RE = re.compile(r"([+-])(\d{2}):(\d{2}):(\d{2}(?:\.\d+)?)\Z")
NUMBER_RE = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)\Z")
_PINNED_HASH = object()


class ImportValidationError(ValueError):
    """Raised when an upstream input or its normalized data is invalid."""


def _context(filename: str, line_number: int, field: str | None = None) -> str:
    place = f"{filename}:{line_number}"
    return f"{place} field {field!r}" if field else place


def read_source_rows(
    path: Path,
    filename: str,
    *,
    expected_sha256: str | None | object = _PINNED_HASH,
) -> list[dict[str, str]]:
    """Read and validate one OpenNGC CSV file.

    `expected_sha256=None` is intended for synthetic tests only. The CLI always
    supplies the pinned checksum for each input.
    """

    if filename not in SOURCE_URLS:
        raise ImportValidationError(f"Unsupported OpenNGC input file: {filename}")
    if expected_sha256 is _PINNED_HASH:
        expected_sha256 = EXPECTED_SHA256[filename]

    try:
        raw_data = path.read_bytes()
    except OSError as exc:
        raise ImportValidationError(f"Cannot read {path}: {exc}") from exc

    actual_sha256 = hashlib.sha256(raw_data).hexdigest()
    if isinstance(expected_sha256, str) and actual_sha256 != expected_sha256:
        raise ImportValidationError(
            f"{filename}: SHA-256 mismatch; expected {expected_sha256}, "
            f"received {actual_sha256}"
        )

    try:
        text = raw_data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ImportValidationError(f"{filename}: input is not UTF-8") from exc

    try:
        reader = csv.DictReader(io.StringIO(text, newline=""), delimiter=";", strict=True)
        if tuple(reader.fieldnames or ()) != EXPECTED_COLUMNS:
            raise ImportValidationError(
                f"{filename}: unexpected CSV header; expected the pinned OpenNGC schema"
            )

        rows: list[dict[str, str]] = []
        for line_number, row in enumerate(reader, start=2):
            if None in row or any(value is None for value in row.values()):
                raise ImportValidationError(
                    f"{_context(filename, line_number)}: row has missing or extra columns"
                )
            normalized = {key: value for key, value in row.items()}
            _validate_source_row(normalized, filename, line_number)
            rows.append(normalized)
    except csv.Error as exc:
        raise ImportValidationError(f"{filename}: invalid CSV: {exc}") from exc

    if not rows:
        raise ImportValidationError(f"{filename}: no data rows found")
    return rows


def _validate_source_row(row: dict[str, str], filename: str, line_number: int) -> None:
    for required in ("Name", "Type"):
        if not row[required].strip():
            raise ImportValidationError(
                f"{_context(filename, line_number, required)}: must not be empty"
            )

    if row["Type"] not in SOURCE_TYPES:
        raise ImportValidationError(
            f"{_context(filename, line_number, 'Type')}: unknown OpenNGC type {row['Type']!r}"
        )

    if filename == "NGC.csv" and not NGC_IC_NAME_RE.fullmatch(row["Name"].strip()):
        raise ImportValidationError(
            f"{_context(filename, line_number, 'Name')}: invalid NGC/IC identifier"
        )

    m_value = row["M"].strip()
    if m_value:
        if not re.fullmatch(r"\d{3}", m_value) or not 1 <= int(m_value) <= 110:
            raise ImportValidationError(
                f"{_context(filename, line_number, 'M')}: expected a Messier number 001–110"
            )

    for field in ("NGC", "IC"):
        _parse_references(row[field], field, filename, line_number)

    ra_text = row["RA"].strip()
    dec_text = row["Dec"].strip()
    if bool(ra_text) != bool(dec_text):
        raise ImportValidationError(
            f"{_context(filename, line_number)}: RA and Dec must both be present or both be empty"
        )
    if ra_text:
        _parse_coordinates(ra_text, dec_text, filename, line_number)

    for field in (
        "MajAx",
        "MinAx",
        "PosAng",
        "B-Mag",
        "V-Mag",
        "J-Mag",
        "H-Mag",
        "K-Mag",
        "SurfBr",
        "Pax",
        "Pm-RA",
        "Pm-Dec",
        "RadVel",
        "Redshift",
        "Cstar U-Mag",
        "Cstar B-Mag",
        "Cstar V-Mag",
    ):
        _parse_optional_number(row[field], field, filename, line_number)


def _parse_optional_number(
    value: str, field: str, filename: str, line_number: int
) -> float | None:
    value = value.strip()
    if not value:
        return None
    if not NUMBER_RE.fullmatch(value):
        raise ImportValidationError(
            f"{_context(filename, line_number, field)}: expected a finite decimal value"
        )
    number = float(value)
    if not math.isfinite(number):
        raise ImportValidationError(
            f"{_context(filename, line_number, field)}: value must be finite"
        )
    return round(number, 12)


def _parse_references(
    value: str, field: str, filename: str, line_number: int
) -> list[str]:
    value = value.strip()
    if not value:
        return []
    references = [part.strip() for part in value.split(",")]
    if any(not REFERENCE_TOKEN_RE.fullmatch(part) for part in references):
        raise ImportValidationError(
            f"{_context(filename, line_number, field)}: invalid catalog cross-reference"
        )
    return references


def _parse_coordinates(
    ra_text: str, dec_text: str, filename: str, line_number: int
) -> tuple[float, float]:
    ra_match = SEXAGESIMAL_RE.fullmatch(ra_text)
    dec_match = DECLINATION_RE.fullmatch(dec_text)
    if not ra_match:
        raise ImportValidationError(
            f"{_context(filename, line_number, 'RA')}: expected HH:MM:SS.ss"
        )
    if not dec_match:
        raise ImportValidationError(
            f"{_context(filename, line_number, 'Dec')}: expected ±DD:MM:SS.ss"
        )

    hours, ra_minutes, ra_seconds = int(ra_match[1]), int(ra_match[2]), float(ra_match[3])
    if hours > 23 or ra_minutes > 59 or ra_seconds >= 60:
        raise ImportValidationError(
            f"{_context(filename, line_number, 'RA')}: value is outside the valid range"
        )
    ra_deg = (hours + ra_minutes / 60 + ra_seconds / 3600) * 15

    sign = -1 if dec_match[1] == "-" else 1
    degrees, dec_minutes, dec_seconds = int(dec_match[2]), int(dec_match[3]), float(dec_match[4])
    if (
        degrees > 90
        or dec_minutes > 59
        or dec_seconds >= 60
        or (degrees == 90 and (dec_minutes or dec_seconds))
    ):
        raise ImportValidationError(
            f"{_context(filename, line_number, 'Dec')}: value is outside the valid range"
        )
    dec_deg = sign * (degrees + dec_minutes / 60 + dec_seconds / 3600)
    return round(ra_deg, 10), round(dec_deg, 10)


def _split_list(value: str) -> list[str]:
    return [part.strip() for part in value.split(",") if part.strip()]


def _canonical_catalog_identifier(value: str) -> str:
    """Remove OpenNGC's four-digit padding from a public NGC/IC label."""

    match = re.fullmatch(r"(NGC|IC)(\d{4})(.*)", value)
    if not match:
        return value
    prefix, number, suffix = match.groups()
    return f"{prefix}{int(number)}{suffix}"


def _source_record(row: dict[str, str], filename: str) -> dict[str, Any]:
    name = row["Name"].strip()
    ra_text = row["RA"].strip()
    dec_text = row["Dec"].strip()
    if ra_text:
        ra_deg, dec_deg = _parse_coordinates(ra_text, dec_text, filename, 0)
    else:
        ra_deg = None
        dec_deg = None

    catalog_ids = {_canonical_catalog_identifier(name)}
    for field in ("NGC", "IC"):
        catalog_ids.update(
            _canonical_catalog_identifier(f"{field}{reference}")
            for reference in _parse_references(row[field], field, filename, 0)
        )
    m_value = row["M"].strip()
    if m_value:
        catalog_ids.add(f"M{int(m_value):03d}")

    duplicate_refs: list[str] = []
    if row["Type"] == "Dup":
        for field in ("NGC", "IC"):
            duplicate_refs.extend(
                _canonical_catalog_identifier(f"{field}{reference}")
                for reference in _parse_references(row[field], field, filename, 0)
            )

    return {
        "id": f"openngc:{name}",
        "source_name": name,
        "catalog_ids": sorted(catalog_ids),
        "source_type_code": row["Type"],
        "source_subtype_code": row["Hubble"].strip() or None,
        "constellation_code": row["Const"].strip() or None,
        "coordinates_j2000_deg": {"ra": ra_deg, "dec": dec_deg},
        "angular_size_arcmin": {
            "major": _parse_optional_number(row["MajAx"], "MajAx", filename, 0),
            "minor": _parse_optional_number(row["MinAx"], "MinAx", filename, 0),
        },
        "position_angle_deg": _parse_optional_number(row["PosAng"], "PosAng", filename, 0),
        "magnitude": {
            "b": _parse_optional_number(row["B-Mag"], "B-Mag", filename, 0),
            "v": _parse_optional_number(row["V-Mag"], "V-Mag", filename, 0),
            "j": _parse_optional_number(row["J-Mag"], "J-Mag", filename, 0),
            "h": _parse_optional_number(row["H-Mag"], "H-Mag", filename, 0),
            "k": _parse_optional_number(row["K-Mag"], "K-Mag", filename, 0),
        },
        "surface_brightness_b_mag_arcsec2": _parse_optional_number(
            row["SurfBr"], "SurfBr", filename, 0
        ),
        "common_names": _split_list(row["Common names"]),
        "other_identifiers": _split_list(row["Identifiers"]),
        "duplicate_of": sorted(set(duplicate_refs)) or None,
        "source": {
            "file": filename,
            "field_sources": row["Sources"].strip() or None,
            "ned_notes": row["NED notes"].strip() or None,
            "openngc_notes": row["OpenNGC notes"].strip() or None,
        },
        "easy_125": None,
        "easy_305": None,
    }


def _merge_duplicate_aliases(
    objects_by_id: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Merge source rows marked Dup into their canonical NGC/IC target."""

    canonical_by_name: dict[str, dict[str, Any]] = {}
    canonical_by_alias: dict[str, set[str]] = {}
    for record in objects_by_id.values():
        if record["source_type_code"] in {"Dup", "NonEx"}:
            continue
        source_name = _canonical_catalog_identifier(record["source_name"])
        if source_name in canonical_by_name:
            raise ImportValidationError(
                f"ambiguous canonical source name while resolving duplicate: {source_name}"
            )
        canonical_by_name[source_name] = record
        for alias in record["catalog_ids"]:
            canonical_by_alias.setdefault(alias, set()).add(record["id"])

    merged_ids: set[str] = set()
    unresolved_references: list[str] = []
    for record in objects_by_id.values():
        if record["source_type_code"] != "Dup":
            continue
        target_ids: set[str] = set()
        for reference in record["duplicate_of"] or []:
            direct = canonical_by_name.get(reference)
            if direct is not None:
                target_ids.add(direct["id"])
                continue
            aliases = canonical_by_alias.get(reference, set())
            if len(aliases) == 1:
                target_ids.update(aliases)
            elif not aliases:
                unresolved_references.append(f"{record['source_name']} -> {reference}")
            else:
                raise ImportValidationError(
                    f"ambiguous duplicate target for {record['source_name']}: {reference}"
                )

        if len(target_ids) != 1:
            targets = ", ".join(sorted(target_ids)) or "none"
            raise ImportValidationError(
                f"cannot resolve duplicate {record['source_name']} to one canonical object; "
                f"resolved targets: {targets}"
            )

        target_id = next(iter(target_ids))
        if target_id == record["id"]:
            raise ImportValidationError(
                f"duplicate {record['source_name']} resolves to itself"
            )
        target = objects_by_id[target_id]
        target["catalog_ids"] = sorted(
            set(target["catalog_ids"]) | set(record["catalog_ids"])
        )
        merged_ids.add(record["id"])

    for object_id in merged_ids:
        del objects_by_id[object_id]

    return {
        "merged_duplicate_rows": len(merged_ids),
        "unresolved_duplicate_references": sorted(unresolved_references),
    }


def normalize_catalog(
    ngc_rows: list[dict[str, str]],
    addendum_rows: list[dict[str, str]],
) -> dict[str, Any]:
    """Build the stable normalized catalog from validated CSV row mappings."""

    if not ngc_rows:
        raise ImportValidationError("NGC.csv has no rows")
    if not addendum_rows:
        raise ImportValidationError("addendum.csv has no rows")

    object_rows: list[tuple[dict[str, str], str]] = [
        (row, "NGC.csv") for row in ngc_rows
    ]
    messier_alias_row: dict[str, str] | None = None
    for row in addendum_rows:
        m_number = int(row["M"]) if row["M"].strip() else None
        name_m_match = MESSIER_NAME_RE.fullmatch(row["Name"].strip())
        name_m_number = int(name_m_match[1]) if name_m_match else None
        if row["Type"] == "Dup" and name_m_number == 102 and m_number == 101:
            if messier_alias_row is not None:
                raise ImportValidationError("addendum.csv has more than one M102 alias row")
            messier_alias_row = row
            continue
        if m_number is not None:
            object_rows.append((row, "addendum.csv"))

    objects_by_id: dict[str, dict[str, Any]] = {}
    direct_messier: dict[int, list[dict[str, Any]]] = {}
    for row, filename in object_rows:
        record = _source_record(row, filename)
        if record["id"] in objects_by_id:
            raise ImportValidationError(f"duplicate OpenNGC record name: {row['Name']}")
        objects_by_id[record["id"]] = record
        m_value = row["M"].strip()
        if m_value and row["Type"] != "Dup":
            direct_messier.setdefault(int(m_value), []).append(record)

    duplicate_resolution = _merge_duplicate_aliases(objects_by_id)

    if messier_alias_row is None:
        raise ImportValidationError("addendum.csv is missing the M102 duplicate alias")
    m101_records = direct_messier.get(101, [])
    if len(m101_records) != 1:
        raise ImportValidationError("expected exactly one canonical Messier 101 record")
    m102_records = [
        record
        for record in objects_by_id.values()
        if "NGC5866" in record["catalog_ids"]
        and record["source_type_code"] not in {"Dup", "NonEx"}
    ]
    if len(m102_records) != 1:
        raise ImportValidationError(
            "expected exactly one canonical NGC 5866 record for the disputed M102 identity"
        )
    m102_record = m102_records[0]
    m102_source_id = f"openngc:{messier_alias_row['Name'].strip()}"
    if m102_source_id in objects_by_id:
        raise ImportValidationError("M102 alias record unexpectedly appears as an object")

    designations: list[dict[str, Any]] = []
    for number in range(1, 111):
        label = f"M{number:03d}"
        if number == 102:
            target = m102_record
            target["catalog_ids"] = sorted(set(target["catalog_ids"]) | {label})
            designation = {
                "label": label,
                "number": number,
                "object_id": target["id"],
                "identity_uncertain": True,
                "identity_note_cs": (
                    "Toto vydání přiřazuje M102 galaxii NGC 5866; OpenNGC uvádí "
                    "duplicitní označení M101 a poznamenává, že identifikace je sporná."
                ),
                "upstream_duplicate_of": "M101",
                "source_record_id": m102_source_id,
                "source_name": messier_alias_row["Name"].strip(),
                "source_type_code": messier_alias_row["Type"],
                "source_file": "addendum.csv",
            }
            designations.append(designation)
            continue

        matches = direct_messier.get(number, [])
        if len(matches) != 1:
            raise ImportValidationError(
                f"expected one source record for {label}; found {len(matches)}"
            )
        target = matches[0]
        designations.append(
            {
                "label": label,
                "number": number,
                "object_id": target["id"],
                "source_name": target["source_name"],
                "source_file": target["source"]["file"],
            }
        )

    if len(designations) != 110:
        raise ImportValidationError("normalized catalog does not cover all 110 Messier designations")

    objects = sorted(objects_by_id.values(), key=lambda record: record["id"])
    source_row_counts = {
        "NGC.csv": len(ngc_rows),
        "addendum.csv": len(addendum_rows),
    }
    return {
        "schema_version": 1,
        "source": {
            "dataset": "OpenNGC",
            "author": SOURCE_AUTHOR,
            "version": SOURCE_VERSION,
            "release_url": SOURCE_RELEASE_URL,
            "license": SOURCE_LICENSE,
            "duplicate_resolution": duplicate_resolution,
            "files": [
                {
                    "name": name,
                    "url": SOURCE_URLS[name],
                    "sha256": EXPECTED_SHA256[name],
                    "row_count": source_row_counts[name],
                }
                for name in ("NGC.csv", "addendum.csv")
            ],
        },
        "objects": objects,
        "messier_designations": designations,
    }


def import_catalog(source_dir: Path) -> dict[str, Any]:
    """Read only the exact pinned files from `source_dir` and normalize them."""

    ngc_rows = read_source_rows(
        source_dir / "NGC.csv",
        "NGC.csv",
        expected_sha256=EXPECTED_SHA256["NGC.csv"],
    )
    addendum_rows = read_source_rows(
        source_dir / "addendum.csv",
        "addendum.csv",
        expected_sha256=EXPECTED_SHA256["addendum.csv"],
    )
    return normalize_catalog(ngc_rows, addendum_rows)


def write_catalog(catalog: dict[str, Any], output: TextIO) -> None:
    json.dump(catalog, output, ensure_ascii=False, indent=2, sort_keys=True)
    output.write("\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source-dir",
        type=Path,
        default=Path("data/source"),
        help="directory containing pinned NGC.csv and addendum.csv (default: data/source)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="path to the normalized JSON output",
    )
    args = parser.parse_args(argv)

    try:
        catalog = import_catalog(args.source_dir)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("w", encoding="utf-8", newline="\n") as output:
            write_catalog(catalog, output)
    except (ImportValidationError, OSError) as exc:
        print(f"import_openngc: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
