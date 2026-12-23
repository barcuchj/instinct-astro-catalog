#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Stable Czech labels for the pinned OpenNGC type taxonomy."""

from __future__ import annotations


BASE_TYPES: dict[str, tuple[str, str | None]] = {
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

NON_DISPLAY_TYPES = frozenset({"Dup", "NonEx"})


def _galaxy_subtype(hubble_code: str | None) -> str | None:
    if not hubble_code:
        return None
    code = hubble_code.strip()
    if code in {"E?", "S?"}:
        return None
    if code == "E-S0":
        return "Eliptická / lentikulární"
    if code == "S0":
        return "Lentikulární"
    if code == "S0-a":
        return "Lentikulární / spirální"
    if code.startswith("SAB"):
        return "Spirální s přechodnou příčkou"
    if code.startswith("SB"):
        return "Spirální s příčkou"
    if code.startswith("S"):
        return "Spirální"
    if code.startswith("E"):
        return "Eliptická"
    if code.startswith("I"):
        return "Nepravidelná"
    return None


def classify_openngc_type(
    type_code: str,
    subtype_code: str | None,
    catalog_ids: set[str] | list[str] | None = None,
) -> tuple[str, str | None] | None:
    """Return a broad Czech type and optional subtype for one OpenNGC row.

    Duplicate and non-existing rows are deliberately not displayable. Their
    aliases are resolved during import, before the watch packer sees objects.
    """

    if type_code in NON_DISPLAY_TYPES:
        return None
    if type_code == "Other" and catalog_ids and "M073" in catalog_ids:
        return "Asterismus", None
    if type_code == "G":
        return "Galaxie", _galaxy_subtype(subtype_code)
    try:
        return BASE_TYPES[type_code]
    except KeyError as exc:
        raise ValueError(f"unknown OpenNGC object type: {type_code!r}") from exc
