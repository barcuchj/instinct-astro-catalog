from __future__ import annotations

import io
import tempfile
import unittest
from pathlib import Path

from tests.fixtures_openngc import (
    complete_synthetic_rows,
    sample_rows,
    source_row,
    write_synthetic_csv,
)
from tools import import_openngc


class OpenNGCImportTests(unittest.TestCase):
    def test_pinned_schema_and_synthetic_rows_normalize(self) -> None:
        expected_header = (
            "Name", "Type", "RA", "Dec", "Const", "MajAx", "MinAx", "PosAng",
            "B-Mag", "V-Mag", "J-Mag", "H-Mag", "K-Mag", "SurfBr", "Hubble",
            "Pax", "Pm-RA", "Pm-Dec", "RadVel", "Redshift", "Cstar U-Mag",
            "Cstar B-Mag", "Cstar V-Mag", "M", "NGC", "IC", "Cstar Names",
            "Identifiers", "Common names", "NED notes", "OpenNGC notes", "Sources",
        )
        self.assertEqual(import_openngc.EXPECTED_COLUMNS, expected_header)

        ngc_rows, addendum_rows = sample_rows()
        with tempfile.TemporaryDirectory() as temp_dir:
            source_dir = Path(temp_dir)
            write_synthetic_csv(source_dir / "NGC.csv", ngc_rows)
            write_synthetic_csv(source_dir / "addendum.csv", addendum_rows)
            read_rows = import_openngc.read_source_rows(
                source_dir / "NGC.csv", "NGC.csv", expected_sha256=None
            )

        galaxy = import_openngc._source_record(read_rows[0], "NGC.csv")
        self.assertEqual(galaxy["id"], "openngc:NGC7001")
        self.assertAlmostEqual(galaxy["coordinates_j2000_deg"]["ra"], 15.5141666667)
        self.assertAlmostEqual(galaxy["coordinates_j2000_deg"]["dec"], 4.0851944444)
        self.assertEqual(galaxy["source_subtype_code"], "Sb")
        self.assertEqual(galaxy["magnitude"]["v"], 10.2)
        self.assertEqual(galaxy["surface_brightness_b_mag_arcsec2"], 23.5)
        self.assertEqual(
            galaxy["catalog_ids"],
            ["IC5200", "M001", "NGC7001", "NGC7002A", "NGC7003 NED01"],
        )
        self.assertIsNone(galaxy["easy_125"])
        self.assertIsNone(galaxy["easy_305"])

        non_existing = import_openngc._source_record(read_rows[2], "NGC.csv")
        self.assertEqual(non_existing["coordinates_j2000_deg"], {"ra": None, "dec": None})

    def test_ngc_and_ic_labels_remove_upstream_zero_padding(self) -> None:
        row = import_openngc._source_record(
            source_row(
                "NGC0457",
                "OCl",
                RA="01:02:03.4",
                Dec="+04:05:06.7",
                NGC="0457A",
                IC="0001",
            ),
            "NGC.csv",
        )
        self.assertEqual(row["source_name"], "NGC0457")
        self.assertEqual(row["catalog_ids"], ["IC1", "NGC457", "NGC457A"])

    def test_duplicate_rows_merge_into_the_canonical_object(self) -> None:
        ngc_rows, addendum_rows = complete_synthetic_rows()
        ngc_rows.append(
            source_row("NGC8001", "Dup", NGC="7001")
        )
        catalog = import_openngc.normalize_catalog(ngc_rows, addendum_rows)

        objects = {item["id"]: item for item in catalog["objects"]}
        target = objects["openngc:NGC7001"]
        self.assertIn("NGC8001", target["catalog_ids"])
        self.assertNotIn("openngc:NGC8001", objects)
        self.assertEqual(catalog["source"]["duplicate_resolution"]["merged_duplicate_rows"], 1)

    def test_disputed_m102_designation_points_to_ngc5866_and_preserves_upstream_note(self) -> None:
        ngc_rows, addendum_rows = complete_synthetic_rows()
        catalog = import_openngc.normalize_catalog(ngc_rows, addendum_rows)

        designations = {item["label"]: item for item in catalog["messier_designations"]}
        m101 = designations["M101"]
        m102 = designations["M102"]
        self.assertNotEqual(m102["object_id"], m101["object_id"])
        self.assertEqual(m102["object_id"], "openngc:NGC5866")
        self.assertTrue(m102["identity_uncertain"])
        self.assertEqual(m102["upstream_duplicate_of"], "M101")
        self.assertIn("M102", next(
            item["catalog_ids"] for item in catalog["objects"]
            if item["id"] == "openngc:NGC5866"
        ))

    def test_every_messier_label_and_aliases_are_preserved(self) -> None:
        ngc_rows, addendum_rows = complete_synthetic_rows()
        catalog = import_openngc.normalize_catalog(ngc_rows, addendum_rows)

        labels = [item["label"] for item in catalog["messier_designations"]]
        self.assertEqual(len(labels), 110)
        self.assertEqual(labels, [f"M{number:03d}" for number in range(1, 111)])
        designations = {item["label"]: item for item in catalog["messier_designations"]}
        objects = {item["id"]: item for item in catalog["objects"]}

        self.assertEqual(
            objects[designations["M040"]["object_id"]]["source_name"], "M040"
        )
        self.assertEqual(
            objects[designations["M045"]["object_id"]]["source_name"], "Mel022"
        )
        self.assertNotEqual(
            designations["M102"]["object_id"], designations["M101"]["object_id"]
        )
        self.assertEqual(designations["M102"]["object_id"], "openngc:NGC5866")
        self.assertIn("M102", objects[designations["M102"]["object_id"]]["catalog_ids"])
        self.assertTrue(all(item["easy_125"] is None for item in objects.values()))
        self.assertTrue(all(item["easy_305"] is None for item in objects.values()))

        first_output = io.StringIO()
        second_output = io.StringIO()
        import_openngc.write_catalog(catalog, first_output)
        import_openngc.write_catalog(catalog, second_output)
        self.assertEqual(first_output.getvalue(), second_output.getvalue())

    def test_checksum_is_checked_before_parsing(self) -> None:
        ngc_rows, _ = sample_rows()
        with tempfile.TemporaryDirectory() as temp_dir:
            source_path = Path(temp_dir) / "NGC.csv"
            write_synthetic_csv(source_path, ngc_rows)
            with self.assertRaisesRegex(import_openngc.ImportValidationError, "SHA-256 mismatch"):
                import_openngc.read_source_rows(source_path, "NGC.csv")

    def test_rejects_bad_coordinates_and_numeric_values(self) -> None:
        ngc_rows, _ = sample_rows()
        with tempfile.TemporaryDirectory() as temp_dir:
            source_path = Path(temp_dir) / "NGC.csv"
            ngc_rows[0]["RA"] = "25:00:00.0"
            write_synthetic_csv(source_path, ngc_rows)
            with self.assertRaisesRegex(import_openngc.ImportValidationError, "RA"):
                import_openngc.read_source_rows(
                    source_path, "NGC.csv", expected_sha256=None
                )

    def test_rejects_changed_source_header(self) -> None:
        ngc_rows, _ = sample_rows()
        with tempfile.TemporaryDirectory() as temp_dir:
            source_path = Path(temp_dir) / "NGC.csv"
            write_synthetic_csv(source_path, ngc_rows)
            source_path.write_text(
                source_path.read_text(encoding="utf-8").replace("Name;Type;", "Object;Type;", 1),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(import_openngc.ImportValidationError, "unexpected CSV header"):
                import_openngc.read_source_rows(
                    source_path, "NGC.csv", expected_sha256=None
                )

            ngc_rows, _ = sample_rows()
            ngc_rows[0]["V-Mag"] = "not-a-magnitude"
            write_synthetic_csv(source_path, ngc_rows)
            with self.assertRaisesRegex(import_openngc.ImportValidationError, "V-Mag"):
                import_openngc.read_source_rows(
                    source_path, "NGC.csv", expected_sha256=None
                )

    def test_rejects_incomplete_messier_coverage(self) -> None:
        ngc_rows, addendum_rows = complete_synthetic_rows()
        ngc_rows = [row for row in ngc_rows if row["M"] != "003"]
        with self.assertRaisesRegex(import_openngc.ImportValidationError, "M003"):
            import_openngc.normalize_catalog(ngc_rows, addendum_rows)


if __name__ == "__main__":
    unittest.main()
