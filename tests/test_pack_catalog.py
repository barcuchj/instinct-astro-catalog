from __future__ import annotations

import hashlib
import json
import unittest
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
    subtype_cs: str | None = "syntetický podtyp",
    ocular_size_arcmin: dict[str, float | None] | None = None,
) -> dict[str, Any]:
    designation = next(
        entry for entry in catalog["messier_designations"] if entry["label"] == label
    )
    entry: dict[str, Any] = {
        "object_id": designation["object_id"],
        "display_label": label,
        "type_cs": "syntetický typ",
        "subtype_cs": subtype_cs,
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
        self.assertEqual(objects["M101"]["angular_size_arcmin"], {"major": 18.0, "minor": 17.0})
        self.assertIn("M102", objects["M101"]["catalog_ids"])
        self.assertEqual(objects["M101"]["easy_125"], True)
        self.assertEqual(objects["M040"]["easy_305"], True)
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

    def test_chunks_are_deterministic_and_manifest_checksums_match(self) -> None:
        catalog = synthetic_catalog()
        entries = [
            curation_entry(catalog, f"M{number:03d}", subtype_cs="x" * 4300)
            for number in (3, 1, 2)
        ]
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
        oversized = curation_document(
            [curation_entry(catalog, "M001", subtype_cs="x" * 9000)]
        )
        with self.assertRaisesRegex(
            pack_catalog.PackValidationError,
            "one serialized record needs .* over the 8192-byte chunk limit",
        ):
            pack_catalog.build_pack(catalog, oversized)

    def test_chunk_limit_counts_utf8_bytes_not_character_count(self) -> None:
        catalog = synthetic_catalog()
        multibyte = curation_document(
            [curation_entry(catalog, "M001", subtype_cs="ž" * 4100)]
        )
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


if __name__ == "__main__":
    unittest.main()
