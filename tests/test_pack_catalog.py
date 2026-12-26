from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from tests.fixtures_openngc import complete_synthetic_rows
from tools import import_openngc, pack_catalog


def synthetic_catalog() -> dict[str, Any]:
    ngc_rows, addendum_rows = complete_synthetic_rows()
    return import_openngc.normalize_catalog(ngc_rows, addendum_rows)


def conditions() -> dict[str, Any]:
    return {
        "description": "Potvrzené referenční podmínky pro kurátorské posouzení.",
        "metrics": [
            {"name": "sky darkness", "method": "Bortle scale", "value": 5},
            {
                "name": "moon",
                "method": "horizon state",
                "value": "below the horizon",
            },
            {
                "name": "transparency",
                "method": "qualitative assessment",
                "value": "good",
            },
            {"name": "filters", "method": "use", "value": "none"},
        ],
    }


def curation_entry(
    catalog: dict[str, Any],
    label: str,
    *,
    easy_125: bool = True,
    easy_305: bool = False,
    ocular_size_arcmin: dict[str, float | None] | None = None,
) -> dict[str, Any]:
    designation = next(
        entry for entry in catalog["messier_designations"] if entry["label"] == label
    )
    entry: dict[str, Any] = {
        "object_id": designation["object_id"],
        "display_label": label,
        "easy_125": easy_125,
        "easy_305": easy_305,
    }
    if ocular_size_arcmin is not None:
        entry["ocular_size_arcmin"] = ocular_size_arcmin
    return entry


def curation_document(entries: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "data_version": "synthetic-1.0",
        "conditions": conditions(),
        "objects": entries,
    }


class CatalogPackerTests(unittest.TestCase):
    def test_latest_index_points_to_the_versioned_manifest(self) -> None:
        catalog = synthetic_catalog()
        pack = pack_catalog.build_pack(
            catalog,
            curation_document([curation_entry(catalog, "M001")]),
        )

        with tempfile.TemporaryDirectory() as temporary_directory:
            data_dir = Path(temporary_directory) / "data"
            release_dir = data_dir / "release" / "synthetic-1.0"
            index_path = data_dir / "latest.json"
            pack_catalog.write_pack(pack, release_dir)
            pack_catalog.write_latest_index(pack, release_dir, index_path)

            index = json.loads(index_path.read_text(encoding="utf-8"))
            self.assertEqual(index["schema_version"], 1)
            self.assertEqual(index["data_version"], "synthetic-1.0")
            self.assertEqual(
                index["manifest"],
                "release/synthetic-1.0/manifest-synthetic-1.0.json",
            )
            self.assertTrue((data_dir / index["manifest"]).is_file())

    def test_selects_easy_objects_and_preserves_messier_aliases(self) -> None:
        catalog = synthetic_catalog()
        selected = [
            curation_entry(
                catalog,
                "M101",
                easy_125=True,
                easy_305=False,
                ocular_size_arcmin={"major": 18.0, "minor": 17.0},
            ),
            curation_entry(catalog, "M040", easy_125=False, easy_305=True),
            curation_entry(catalog, "M045", easy_125=False, easy_305=False),
        ]
        pack = pack_catalog.build_pack(catalog, curation_document(selected))

        payload = json.loads(pack["chunks"][0]["content"].decode("utf-8"))
        self.assertEqual(len(payload["objects"]), 2)
        objects = {item["display_label"]: item for item in payload["objects"]}
        self.assertEqual(objects["M 101"]["angular_size_arcmin"], {"major": 18.0, "minor": 17.0})
        self.assertNotIn("M 102", objects["M 101"]["catalog_ids"])
        self.assertEqual(objects["M 101"]["easy_125"], True)
        self.assertEqual(objects["M 101"]["type_cs"], "Galaxie")
        self.assertEqual(objects["M 101"]["subtype_cs"], "Spirální")
        self.assertEqual(objects["M 40"]["easy_305"], True)
        self.assertEqual(pack["manifest"]["object_count"], 2)
        self.assertEqual(pack["manifest"]["upstream"]["version"], "v20260501")
        self.assertEqual(
            pack["manifest"]["upstream"]["author"], import_openngc.SOURCE_AUTHOR
        )
        self.assertEqual(
            pack["manifest"]["upstream"]["release_url"],
            import_openngc.SOURCE_RELEASE_URL,
        )
        self.assertEqual(
            {metric["name"]: metric["value"] for metric in pack["manifest"]["conditions"]["metrics"]},
            {
                "sky darkness": 5,
                "moon": "below the horizon",
                "transparency": "good",
                "filters": "none",
            },
        )

    def test_packs_disputed_m102_as_an_uncertain_alias_of_ngc5866(self) -> None:
        catalog = synthetic_catalog()
        entry = curation_entry(catalog, "M102", easy_125=True, easy_305=True)
        pack = pack_catalog.build_pack(catalog, curation_document([entry]))
        payload = json.loads(pack["chunks"][0]["content"].decode("utf-8"))
        obj = payload["objects"][0]

        self.assertEqual(obj["id"], "openngc:NGC5866")
        self.assertIn("NGC5866", obj["catalog_ids"])
        self.assertIn("M 102", obj["catalog_ids"])
        self.assertEqual(obj["type_cs"], "Galaxie")
        self.assertEqual(obj["subtype_cs"], "Lentikulární / spirální")
        self.assertEqual(obj["uncertain_aliases"][0]["label"], "M 102")
        self.assertIn("identifikace je sporná", obj["uncertain_aliases"][0]["note_cs"])

    def test_packs_messier_73_as_an_asterism(self) -> None:
        catalog = synthetic_catalog()
        pack = pack_catalog.build_pack(
            catalog,
            curation_document([curation_entry(catalog, "M073")]),
        )
        payload = json.loads(pack["chunks"][0]["content"].decode("utf-8"))

        self.assertEqual(payload["objects"][0]["display_label"], "M 73")
        self.assertEqual(payload["objects"][0]["type_cs"], "Asterismus")
        self.assertIsNone(payload["objects"][0]["subtype_cs"])

    def test_chunks_are_deterministic_and_manifest_checksums_match(self) -> None:
        catalog = synthetic_catalog()
        for number in (1, 2, 3):
            record_id = next(
                item["object_id"]
                for item in catalog["messier_designations"]
                if item["label"] == f"M{number:03d}"
            )
            record = next(item for item in catalog["objects"] if item["id"] == record_id)
            record["catalog_ids"].append("synthetic-" + str(number) + "x" * 4100)
        entries = [curation_entry(catalog, f"M{number:03d}") for number in (3, 1, 2)]
        first = pack_catalog.build_pack(catalog, curation_document(entries))
        reordered_curation = curation_document(list(reversed(entries)))
        reordered_curation["conditions"]["metrics"].reverse()
        second = pack_catalog.build_pack(catalog, reordered_curation)

        self.assertEqual(first["manifest_bytes"], second["manifest_bytes"])
        self.assertEqual(
            [chunk["content"] for chunk in first["chunks"]],
            [chunk["content"] for chunk in second["chunks"]],
        )
        self.assertEqual(len(first["chunks"]), 3)
        self.assertTrue(
            all(chunk["byte_length"] <= pack_catalog.MAX_CHUNK_BYTES for chunk in first["chunks"])
        )
        self.assertEqual(
            [item["name"] for item in first["manifest"]["chunks"]],
            [chunk["name"] for chunk in first["chunks"]],
        )
        for chunk, manifest_entry in zip(first["chunks"], first["manifest"]["chunks"]):
            self.assertEqual(chunk["byte_length"], len(chunk["content"]))
            self.assertEqual(
                hashlib.sha256(chunk["content"]).hexdigest(),
                manifest_entry["sha256"],
            )
            self.assertEqual(chunk["byte_length"], manifest_entry["byte_length"])

    def test_rejects_a_single_record_over_the_chunk_limit(self) -> None:
        catalog = synthetic_catalog()
        object_id = next(
            item["object_id"]
            for item in catalog["messier_designations"]
            if item["label"] == "M001"
        )
        next(item for item in catalog["objects"] if item["id"] == object_id)["catalog_ids"].append(
            "x" * 9000
        )
        oversized = curation_document([curation_entry(catalog, "M001")])
        with self.assertRaisesRegex(
            pack_catalog.PackValidationError,
            "one serialized record needs .* over the 8192-byte chunk limit",
        ):
            pack_catalog.build_pack(catalog, oversized)

    def test_chunk_limit_counts_utf8_bytes_not_character_count(self) -> None:
        catalog = synthetic_catalog()
        object_id = next(
            item["object_id"]
            for item in catalog["messier_designations"]
            if item["label"] == "M001"
        )
        next(item for item in catalog["objects"] if item["id"] == object_id)["catalog_ids"].append(
            "ž" * 4100
        )
        multibyte = curation_document([curation_entry(catalog, "M001")])
        with self.assertRaisesRegex(
            pack_catalog.PackValidationError,
            "one serialized record needs .* over the 8192-byte chunk limit",
        ):
            pack_catalog.build_pack(catalog, multibyte)

    def test_missing_unknown_or_non_boolean_easy_flags_stop_packing(self) -> None:
        catalog = synthetic_catalog()
        for invalid_value in (None, "unknown", 1):
            with self.subTest(invalid_value=invalid_value):
                entry = curation_entry(catalog, "M001")
                entry["easy_305"] = invalid_value
                with self.assertRaisesRegex(pack_catalog.PackValidationError, "easy_305"):
                    pack_catalog.build_pack(catalog, curation_document([entry]))

        entry = curation_entry(catalog, "M001")
        del entry["easy_125"]
        with self.assertRaisesRegex(pack_catalog.PackValidationError, "easy_125"):
            pack_catalog.build_pack(catalog, curation_document([entry]))

    def test_conditions_and_object_schema_are_required(self) -> None:
        catalog = synthetic_catalog()
        document = curation_document([curation_entry(catalog, "M001")])
        document.pop("conditions")
        with self.assertRaisesRegex(pack_catalog.PackValidationError, "conditions"):
            pack_catalog.build_pack(catalog, document)

        document = curation_document([curation_entry(catalog, "M001")])
        document["conditions"]["metrics"] = []
        with self.assertRaisesRegex(pack_catalog.PackValidationError, "non-empty array"):
            pack_catalog.build_pack(catalog, document)

    def test_rejects_unsupported_display_label_and_unselected_pack(self) -> None:
        catalog = synthetic_catalog()
        entry = curation_entry(catalog, "M001")
        entry["display_label"] = "CUSTOM"
        with self.assertRaisesRegex(pack_catalog.PackValidationError, "not an alias"):
            pack_catalog.build_pack(catalog, curation_document([entry]))

        entry = curation_entry(catalog, "M001", easy_125=False, easy_305=False)
        with self.assertRaisesRegex(pack_catalog.PackValidationError, "no objects marked easy"):
            pack_catalog.build_pack(catalog, curation_document([entry]))

    def test_watch_compact_pack_generates_small_flat_chunks_and_index(self) -> None:
        catalog = synthetic_catalog()
        m101_id = next(
            d["object_id"] for d in catalog["messier_designations"] if d["label"] == "M101"
        )
        next(obj for obj in catalog["objects"] if obj["id"] == m101_id)["constellation_code"] = "UMa"
        selected = [
            curation_entry(
                catalog,
                "M101",
                easy_125=True,
                easy_305=False,
                ocular_size_arcmin={"major": 22.0, "minor": 20.0},
            ),
            curation_entry(catalog, "M040", easy_125=False, easy_305=True),
        ]
        pack = pack_catalog.build_pack(catalog, curation_document(selected))
        watch = pack["watch"]
        self.assertEqual(watch["manifest"]["s"], 2)
        self.assertEqual(watch["manifest"]["v"], "synthetic-1.0")
        self.assertEqual(watch["manifest"]["n"], 2)
        self.assertEqual(watch["manifest"]["c"], len(watch["chunks"]))
        self.assertGreaterEqual(len(watch["chunks"]), 1)
        for chunk in watch["chunks"]:
            self.assertLessEqual(chunk["byte_length"], pack_catalog.WATCH_MAX_CHUNK_BYTES)

        payload = json.loads(watch["chunks"][0]["content"].decode("utf-8"))
        self.assertEqual(payload["s"], 2)
        self.assertEqual(payload["i"], 1)
        tuples = {row[0]: row for row in payload["o"]}
        m101 = tuples["M 101"]
        self.assertEqual(m101[3] & 3, 1)  # easy_125 only
        self.assertEqual(m101[3] & 4, 4)  # Messier bit
        self.assertEqual(m101[3] & 16, 16)  # faint/diffuse galaxy bit
        self.assertEqual(m101[4], "Galaxie · Spirální")
        self.assertEqual(m101[5], 25)  # major >= 20' -> 25mm for 125mm
        self.assertEqual(m101[6], 30)  # major >= 20' -> 30mm for 305mm
        self.assertEqual(m101[8], "22' × 20'")
        self.assertEqual(m101[10], "Velká medvědice")
        self.assertEqual(m101[11], "Bez > CLS")
        self.assertEqual(m101[12], "UMa")
        self.assertIsInstance(m101[13], int)

        m40 = tuples["M 40"]
        self.assertEqual(m40[3] & 3, 2)  # easy_305 only
        self.assertEqual(m40[3] & 4, 4)  # Messier bit
        self.assertEqual(m40[11], "Bez")

        with tempfile.TemporaryDirectory() as temporary_directory:
            data_dir = Path(temporary_directory) / "data"
            release_dir = data_dir / "release" / "synthetic-1.0"
            index_path = data_dir / "latest.json"
            pack_catalog.write_pack(pack, release_dir)
            pack_catalog.write_latest_index(pack, release_dir, index_path)
            watch_index = json.loads((data_dir / "watch-latest.json").read_text(encoding="utf-8"))
            self.assertEqual(watch_index["schema_version"], 2)
            self.assertEqual(watch_index["data_version"], "synthetic-1.0")
            self.assertTrue((data_dir / watch_index["manifest"]).is_file())


if __name__ == "__main__":
    unittest.main()
