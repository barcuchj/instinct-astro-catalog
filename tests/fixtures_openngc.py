"""Synthetic OpenNGC-shaped rows for tests; these are not upstream records."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterable

from tools.import_openngc import EXPECTED_COLUMNS


def source_row(name: str, object_type: str, **values: str) -> dict[str, str]:
    row = {field: "" for field in EXPECTED_COLUMNS}
    row["Name"] = name
    row["Type"] = object_type
    row["Sources"] = "Type:99|RA:99|Dec:99"
    row.update(values)
    return row


def write_synthetic_csv(path: Path, rows: Iterable[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=EXPECTED_COLUMNS,
            delimiter=";",
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(rows)


def sample_rows() -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    ngc = [
        source_row(
            "NGC7001",
            "G",
            **{
                "RA": "01:02:03.4",
                "Dec": "+04:05:06.7",
                "Const": "Peg",
                "MajAx": "1.25",
                "MinAx": "0.50",
                "PosAng": "120",
                "B-Mag": "11.1",
                "V-Mag": "10.2",
                "SurfBr": "23.5",
                "Hubble": "Sb",
                "M": "001",
                "NGC": "7002A,7003 NED01",
                "IC": "5200",
                "Common names": "Synthetic Galaxy,Example Object",
            },
        ),
        source_row(
            "IC5200",
            "OCl",
            **{
                "RA": "05:06:07.8",
                "Dec": "-09:10:11.2",
                "Const": "Ori",
                "MajAx": "2.5",
                "M": "002",
                "NGC": "7001",
            },
        ),
        source_row("IC5201", "NonEx"),
        source_row("NGC7004", "Dup", NGC="7001"),
        source_row(
            "NGC5866",
            "G",
            RA="15:06:29.50",
            Dec="+55:45:47.6",
            Hubble="S0-a",
        ),
    ]
    addendum = [
        source_row(
            "M040",
            "**",
            **{
                "RA": "10:11:12.0",
                "Dec": "+13:14:15.0",
                "M": "040",
                "Common names": "Synthetic Double",
            },
        ),
        source_row(
            "Mel022",
            "OCl",
            **{
                "RA": "16:17:18.0",
                "Dec": "-19:20:21.0",
                "M": "045",
                "Common names": "Synthetic Cluster",
            },
        ),
        source_row("M102", "Dup", M="101"),
    ]
    return ngc, addendum


def complete_synthetic_rows() -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """Generate synthetic rows covering every Messier label for resolver tests."""
    ngc: list[dict[str, str]] = []
    for number in range(1, 111):
        if number in {40, 45, 102}:
            continue
        object_type = "Other" if number == 73 else "G"
        fields = {
            "RA": "12:34:56.7",
            "Dec": "+12:34:56.7",
            "M": f"{number:03d}",
            "V-Mag": "9.9",
        }
        if object_type == "G":
            fields["Hubble"] = "Sb"
        ngc.append(
            source_row(
                f"NGC{7000 + number:04d}",
                object_type,
                **fields,
            )
        )
    ngc.append(
        source_row(
            "NGC5866",
            "G",
            RA="15:06:29.50",
            Dec="+55:45:47.6",
            Hubble="S0-a",
        )
    )
    addendum = [
        source_row("M040", "**", RA="10:11:12.0", Dec="+13:14:15.0", M="040"),
        source_row("Mel022", "OCl", RA="16:17:18.0", Dec="-19:20:21.0", M="045"),
        source_row("M102", "Dup", M="101"),
    ]
    return ngc, addendum
