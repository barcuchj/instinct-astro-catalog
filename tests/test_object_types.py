from __future__ import annotations

import unittest

from tools.object_types import classify_openngc_type


class OpenNGCTypeTests(unittest.TestCase):
    def test_every_display_type_has_a_czech_label(self) -> None:
        expected = {
            "*": ("Hvězda", None),
            "**": ("Hvězda", "Dvojhvězda"),
            "*Ass": ("Hvězdná asociace", None),
            "OCl": ("Hvězdokupa", "Otevřená"),
            "GCl": ("Hvězdokupa", "Kulová"),
            "Cl+N": ("Hvězdokupa", "S mlhovinou"),
            "GPair": ("Skupina galaxií", "Dvojice"),
            "GTrpl": ("Skupina galaxií", "Trojice"),
            "GGroup": ("Skupina galaxií", "Skupina"),
            "PN": ("Mlhovina", "Planetární"),
            "HII": ("Mlhovina", "Oblast H II"),
            "EmN": ("Mlhovina", "Emisní"),
            "RfN": ("Mlhovina", "Reflexní"),
            "DrkN": ("Mlhovina", "Temná"),
            "Neb": ("Mlhovina", "Neurčená"),
            "SNR": ("Pozůstatek supernovy", None),
            "Nova": ("Nova", None),
            "Other": ("Jiný objekt", None),
        }
        for source_type, result in expected.items():
            with self.subTest(source_type=source_type):
                self.assertEqual(classify_openngc_type(source_type, None), result)

    def test_hubble_codes_are_grouped_without_claiming_uncertain_subtypes(self) -> None:
        expected = {
            "E": "Eliptická",
            "E-S0": "Eliptická / lentikulární",
            "E?": None,
            "S0": "Lentikulární",
            "S0-a": "Lentikulární / spirální",
            "Sa": "Spirální",
            "Sab": "Spirální",
            "SBab": "Spirální s příčkou",
            "SABc": "Spirální s přechodnou příčkou",
            "Im": "Nepravidelná",
            "S?": None,
            None: None,
        }
        for hubble_code, subtype in expected.items():
            with self.subTest(hubble_code=hubble_code):
                self.assertEqual(
                    classify_openngc_type("G", hubble_code),
                    ("Galaxie", subtype),
                )

    def test_duplicate_and_nonexistent_records_are_not_displayable(self) -> None:
        self.assertIsNone(classify_openngc_type("Dup", None))
        self.assertIsNone(classify_openngc_type("NonEx", None))

    def test_messier_73_is_reported_as_an_asterism(self) -> None:
        self.assertEqual(
            classify_openngc_type("Other", None, ["M073", "NGC6994"]),
            ("Asterismus", None),
        )


if __name__ == "__main__":
    unittest.main()
