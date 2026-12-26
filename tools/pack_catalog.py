#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Pack curated objects into deterministic, size-limited watch JSON chunks."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path
from typing import Any

if __package__:
    from .caldwell import caldwell_number
    from .constellations import constellation_name_cs
    from .object_types import classify_openngc_type
else:
    from caldwell import caldwell_number
    from constellations import constellation_name_cs
    from object_types import classify_openngc_type


PACK_SCHEMA_VERSION = 1
WATCH_SCHEMA_VERSION = 2
MAX_CHUNK_BYTES = 8192
WATCH_MAX_CHUNK_BYTES = 1600
DATA_VERSION_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,47}\Z")
MESSIER_LABELS = tuple(f"M{number:03d}" for number in range(1, 111))
MESSIER_RE = re.compile(r"M0*(\d{1,3})\Z")


class PackValidationError(ValueError):
    """Raised when source or curation data cannot make a safe deterministic pack."""


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise PackValidationError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_non_finite_constant(value: str) -> None:
    raise PackValidationError(f"non-standard JSON number is not allowed: {value}")


def read_json(path: Path) -> Any:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise PackValidationError(f"cannot read {path}: {exc}") from exc
    except UnicodeDecodeError as exc:
        raise PackValidationError(f"{path}: input is not UTF-8") from exc
    try:
        return json.loads(
            text,
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_non_finite_constant,
        )
    except json.JSONDecodeError as exc:
        raise PackValidationError(f"{path}: invalid JSON: {exc}") from exc


def _require_object(value: Any, context: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise PackValidationError(f"{context}: expected a JSON object")
    return value


def _require_exact_keys(
    value: dict[str, Any], required: set[str], optional: set[str], context: str
) -> None:
    keys = set(value)
    missing = required - keys
    extra = keys - required - optional
    if missing:
        raise PackValidationError(
            f"{context}: missing required fields: {', '.join(sorted(missing))}"
        )
    if extra:
        raise PackValidationError(
            f"{context}: unsupported fields: {', '.join(sorted(extra))}"
        )


def _nonempty_string(value: Any, context: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise PackValidationError(f"{context}: expected a non-empty string")
    return value.strip()


def _finite_number(value: Any, context: str, *, positive: bool = False) -> int | float:
    if type(value) not in (int, float) or not math.isfinite(value):
        raise PackValidationError(f"{context}: expected a finite number")
    if positive and value <= 0:
        raise PackValidationError(f"{context}: expected a value greater than zero")
    return value


def _encode_json(value: Any) -> bytes:
    try:
        text = json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise PackValidationError(f"cannot encode deterministic JSON: {exc}") from exc
    return (text + "\n").encode("utf-8")


def _display_catalog_label(label: str) -> str:
    match = MESSIER_RE.fullmatch(label)
    if match:
        return f"M {int(match[1])}"
    return label


def _validate_catalog(
    catalog: Any,
) -> tuple[
    dict[str, dict[str, Any]],
    dict[str, set[str]],
    dict[str, list[dict[str, str]]],
    dict[str, Any],
]:
    root = _require_object(catalog, "normalized catalog")
    _require_exact_keys(
        root,
        {"schema_version", "source", "objects", "messier_designations"},
        set(),
        "normalized catalog",
    )
    if type(root["schema_version"]) is not int or root["schema_version"] != 1:
        raise PackValidationError("normalized catalog: unsupported schema_version")

    source = _require_object(root["source"], "normalized catalog.source")
    source_version = _nonempty_string(
        source.get("version"), "normalized catalog.source.version"
    )
    source_summary = {
        "dataset": _nonempty_string(
            source.get("dataset"), "normalized catalog.source.dataset"
        ),
        "author": _nonempty_string(
            source.get("author"), "normalized catalog.source.author"
        ),
        "version": source_version,
        "release_url": _nonempty_string(
            source.get("release_url"), "normalized catalog.source.release_url"
        ),
        "license": _nonempty_string(
            source.get("license"), "normalized catalog.source.license"
        ),
    }

    raw_objects = root["objects"]
    if not isinstance(raw_objects, list) or not raw_objects:
        raise PackValidationError("normalized catalog.objects: expected a non-empty array")
    objects_by_id: dict[str, dict[str, Any]] = {}
    for index, raw_object in enumerate(raw_objects):
        context = f"normalized catalog.objects[{index}]"
        record = _require_object(raw_object, context)
        object_id = _nonempty_string(record.get("id"), f"{context}.id")
        if object_id in objects_by_id:
            raise PackValidationError(f"{context}: duplicate object id {object_id}")
        source_type = _nonempty_string(
            record.get("source_type_code"), f"{context}.source_type_code"
        )
        source_subtype = record.get("source_subtype_code")
        if source_subtype is not None and (
            not isinstance(source_subtype, str) or not source_subtype.strip()
        ):
            raise PackValidationError(
                f"{context}.source_subtype_code: expected a non-empty string or null"
            )
        try:
            display_type = classify_openngc_type(
                source_type, source_subtype, record.get("catalog_ids")
            )
        except ValueError as exc:
            raise PackValidationError(f"{context}: {exc}") from exc
        if display_type is None and source_type != "NonEx":
            raise PackValidationError(
                f"{context}: duplicate rows should have been merged before packing"
            )
        if "easy_125" not in record or record["easy_125"] is not None:
            raise PackValidationError(
                f"{context}.easy_125: normalized source flags must be null"
            )
        if "easy_305" not in record or record["easy_305"] is not None:
            raise PackValidationError(
                f"{context}.easy_305: normalized source flags must be null"
            )

        catalog_ids = record.get("catalog_ids")
        if (
            not isinstance(catalog_ids, list)
            or not catalog_ids
            or any(not isinstance(item, str) or not item.strip() for item in catalog_ids)
            or len(catalog_ids) != len(set(catalog_ids))
        ):
            raise PackValidationError(f"{context}.catalog_ids: expected unique non-empty strings")

        coordinates = _require_object(
            record.get("coordinates_j2000_deg"), f"{context}.coordinates_j2000_deg"
        )
        if set(coordinates) != {"ra", "dec"}:
            raise PackValidationError(
                f"{context}.coordinates_j2000_deg: expected only ra and dec"
            )
        for coordinate_name in ("ra", "dec"):
            coordinate = coordinates[coordinate_name]
            if coordinate is not None:
                _finite_number(coordinate, f"{context}.coordinates_j2000_deg.{coordinate_name}")
        if coordinates["ra"] is not None and not 0 <= coordinates["ra"] < 360:
            raise PackValidationError(
                f"{context}.coordinates_j2000_deg.ra: expected [0, 360)"
            )
        if coordinates["dec"] is not None and not -90 <= coordinates["dec"] <= 90:
            raise PackValidationError(
                f"{context}.coordinates_j2000_deg.dec: expected [-90, 90]"
            )
        if (coordinates["ra"] is None) != (coordinates["dec"] is None):
            raise PackValidationError(
                f"{context}.coordinates_j2000_deg: RA and Dec must both be present or null"
            )

        angular_size = _require_object(
            record.get("angular_size_arcmin"), f"{context}.angular_size_arcmin"
        )
        if set(angular_size) != {"major", "minor"}:
            raise PackValidationError(
                f"{context}.angular_size_arcmin: expected major and minor"
            )
        for axis in ("major", "minor"):
            value = angular_size[axis]
            if value is not None:
                _finite_number(value, f"{context}.angular_size_arcmin.{axis}", positive=True)
        objects_by_id[object_id] = record

    raw_designations = root["messier_designations"]
    if not isinstance(raw_designations, list):
        raise PackValidationError("normalized catalog.messier_designations: expected an array")
    designation_by_label: dict[str, str] = {}
    aliases_by_object: dict[str, set[str]] = {
        object_id: set() for object_id in objects_by_id
    }
    uncertain_aliases_by_object: dict[str, list[dict[str, str]]] = {
        object_id: [] for object_id in objects_by_id
    }
    for index, designation_value in enumerate(raw_designations):
        context = f"normalized catalog.messier_designations[{index}]"
        designation = _require_object(designation_value, context)
        label = _nonempty_string(designation.get("label"), f"{context}.label")
        object_id = _nonempty_string(designation.get("object_id"), f"{context}.object_id")
        number = designation.get("number")
        if label in designation_by_label:
            raise PackValidationError(f"{context}: duplicate Messier label {label}")
        if label not in MESSIER_LABELS:
            raise PackValidationError(f"{context}.label: invalid Messier label {label}")
        if type(number) is not int or label != f"M{number:03d}":
            raise PackValidationError(f"{context}.number: does not match the Messier label")
        if object_id not in objects_by_id:
            raise PackValidationError(f"{context}.object_id: unknown object {object_id}")
        designation_by_label[label] = object_id
        aliases_by_object[object_id].add(label)
        if designation.get("identity_uncertain") is True:
            note = _nonempty_string(
                designation.get("identity_note_cs"), f"{context}.identity_note_cs"
            )
            uncertain_aliases_by_object[object_id].append(
                {"label": _display_catalog_label(label), "note_cs": note}
            )

    if set(designation_by_label) != set(MESSIER_LABELS):
        raise PackValidationError(
            "normalized catalog must contain exactly the M001–M110 designations"
        )
    m101_id = designation_by_label["M101"]
    m102_id = designation_by_label["M102"]
    m102_designation = next(
        item for item in raw_designations if item.get("label") == "M102"
    )
    n5866_ids = {
        object_id
        for object_id, record in objects_by_id.items()
        if "NGC5866" in record["catalog_ids"]
    }
    if len(n5866_ids) != 1 or m102_id != next(iter(n5866_ids)):
        raise PackValidationError("M102 must map to the disputed NGC 5866 identification")
    if m102_id == m101_id or "M102" not in objects_by_id[m102_id]["catalog_ids"]:
        raise PackValidationError("M102 and M101 must remain separate catalog targets")
    if m102_designation.get("identity_uncertain") is not True:
        raise PackValidationError("M102 must be marked as an uncertain historical identity")
    if m102_designation.get("upstream_duplicate_of") != "M101":
        raise PackValidationError("M102 must preserve the OpenNGC duplicate assertion")

    for aliases in uncertain_aliases_by_object.values():
        aliases.sort(key=lambda item: item["label"])
    return (
        objects_by_id,
        aliases_by_object,
        uncertain_aliases_by_object,
        source_summary,
    )


def _normalize_conditions(value: Any) -> dict[str, Any]:
    conditions = _require_object(value, "curation.conditions")
    _require_exact_keys(
        conditions,
        {"description", "metrics"},
        set(),
        "curation.conditions",
    )
    description = _nonempty_string(
        conditions["description"], "curation.conditions.description"
    )
    raw_metrics = conditions["metrics"]
    if not isinstance(raw_metrics, list) or not raw_metrics:
        raise PackValidationError(
            "curation.conditions.metrics: expected a non-empty array"
        )

    metrics: list[dict[str, Any]] = []
    for index, raw_metric in enumerate(raw_metrics):
        context = f"curation.conditions.metrics[{index}]"
        metric = _require_object(raw_metric, context)
        _require_exact_keys(
            metric,
            {"name", "method", "value"},
            {"unit", "notes"},
            context,
        )
        normalized_metric: dict[str, Any] = {
            "name": _nonempty_string(metric["name"], f"{context}.name"),
            "method": _nonempty_string(metric["method"], f"{context}.method"),
        }
        metric_value = metric["value"]
        if isinstance(metric_value, str):
            normalized_metric["value"] = _nonempty_string(
                metric_value, f"{context}.value"
            )
        else:
            normalized_metric["value"] = _finite_number(
                metric_value, f"{context}.value"
            )
        for optional_field in ("unit", "notes"):
            if optional_field in metric:
                normalized_metric[optional_field] = _nonempty_string(
                    metric[optional_field], f"{context}.{optional_field}"
                )
        metrics.append(normalized_metric)

    metrics.sort(
        key=lambda item: (
            item["name"].casefold(),
            item["method"].casefold(),
            json.dumps(item["value"], ensure_ascii=False, sort_keys=True),
            item.get("unit", ""),
            item.get("notes", ""),
        )
    )
    return {"description": description, "metrics": metrics}


def _curated_objects(
    curation: Any,
    objects_by_id: dict[str, dict[str, Any]],
    aliases_by_object: dict[str, set[str]],
    uncertain_aliases_by_object: dict[str, list[dict[str, str]]],
) -> tuple[str, dict[str, Any], list[dict[str, Any]]]:
    root = _require_object(curation, "curation")
    _require_exact_keys(
        root,
        {"schema_version", "data_version", "conditions", "objects"},
        set(),
        "curation",
    )
    if type(root["schema_version"]) is not int or root["schema_version"] != 1:
        raise PackValidationError("curation.schema_version: unsupported version")
    data_version = _nonempty_string(root["data_version"], "curation.data_version")
    if not DATA_VERSION_RE.fullmatch(data_version):
        raise PackValidationError(
            "curation.data_version: use 1–48 letters, digits, dots, underscores or hyphens; "
            "the first character must be alphanumeric"
        )
    conditions = _normalize_conditions(root["conditions"])
    entries = root["objects"]
    if not isinstance(entries, list):
        raise PackValidationError("curation.objects: expected an array")

    seen_object_ids: set[str] = set()
    curated: list[dict[str, Any]] = []
    for index, entry_value in enumerate(entries):
        context = f"curation.objects[{index}]"
        entry = _require_object(entry_value, context)
        _require_exact_keys(
            entry,
            {
                "object_id",
                "display_label",
                "easy_125",
                "easy_305",
            },
            {"ocular_size_arcmin", "observable"},
            context,
        )
        object_id = _nonempty_string(entry["object_id"], f"{context}.object_id")
        if object_id in seen_object_ids:
            raise PackValidationError(f"{context}: duplicate curation entry for {object_id}")
        seen_object_ids.add(object_id)
        if object_id not in objects_by_id:
            raise PackValidationError(f"{context}.object_id: unknown normalized object {object_id}")

        display_label = _nonempty_string(
            entry["display_label"], f"{context}.display_label"
        )
        source_record = objects_by_id[object_id]
        supported_labels = set(source_record["catalog_ids"]) | aliases_by_object[object_id]
        if display_label not in supported_labels:
            raise PackValidationError(
                f"{context}.display_label: {display_label} is not an alias of {object_id}"
            )

        try:
            display_type = classify_openngc_type(
                source_record["source_type_code"],
                source_record["source_subtype_code"],
                source_record["catalog_ids"],
            )
        except ValueError as exc:
            raise PackValidationError(f"{context}: {exc}") from exc
        if display_type is None:
            raise PackValidationError(f"{context}: this source row cannot be displayed")
        type_cs, subtype_cs = display_type

        easy_125 = entry["easy_125"]
        easy_305 = entry["easy_305"]
        if type(easy_125) is not bool:
            raise PackValidationError(
                f"{context}.easy_125: expected true or false; unknown/missing is not allowed"
            )
        if type(easy_305) is not bool:
            raise PackValidationError(
                f"{context}.easy_305: expected true or false; unknown/missing is not allowed"
            )

        raw_size = entry.get("ocular_size_arcmin")
        if raw_size is None:
            source_size = source_record["angular_size_arcmin"]
            ocular_size = {
                "major": source_size["major"],
                "minor": source_size["minor"],
            }
        else:
            size = _require_object(raw_size, f"{context}.ocular_size_arcmin")
            if set(size) != {"major", "minor"}:
                raise PackValidationError(
                    f"{context}.ocular_size_arcmin: expected major and minor"
                )
            ocular_size = {}
            for axis in ("major", "minor"):
                axis_value = size[axis]
                ocular_size[axis] = (
                    None
                    if axis_value is None
                    else _finite_number(
                        axis_value,
                        f"{context}.ocular_size_arcmin.{axis}",
                        positive=True,
                    )
                )
            if all(value is None for value in ocular_size.values()):
                raise PackValidationError(
                    f"{context}.ocular_size_arcmin: provide at least one known axis"
                )

        observable = entry.get("observable", False)
        if type(observable) is not bool:
            raise PackValidationError(
                f"{context}.observable: expected true or false"
            )
        if not (easy_125 or easy_305 or observable):
            continue
        coordinates = source_record["coordinates_j2000_deg"]
        if coordinates["ra"] is None or coordinates["dec"] is None:
            raise PackValidationError(
                f"{context}: an easy object must have both J2000 coordinates"
            )

        catalog_ids = sorted(_display_catalog_label(label) for label in supported_labels)
        raw_const_code = (source_record.get("constellation_code") or "").strip()
        map_const_code = "Ser" if raw_const_code in ("Se1", "Se2") else raw_const_code
        try:
            constellation_cs = constellation_name_cs(raw_const_code)
        except ValueError as exc:
            raise PackValidationError(f"{context}: {exc}") from exc
        curated.append(
            {
                "id": object_id,
                "display_label": _display_catalog_label(display_label),
                "catalog_ids": catalog_ids,
                "type_cs": type_cs,
                "subtype_cs": subtype_cs,
                "constellation_code": map_const_code or None,
                "constellation_cs": constellation_cs or None,
                "coordinates_j2000_deg": {
                    "ra": coordinates["ra"],
                    "dec": coordinates["dec"],
                },
                "angular_size_arcmin": ocular_size,
                "magnitude": source_record.get("magnitude"),
                "easy_125": easy_125,
                "easy_305": easy_305,
                **(
                    {"uncertain_aliases": uncertain_aliases_by_object[object_id]}
                    if uncertain_aliases_by_object[object_id]
                    else {}
                ),
            }
        )

    if not curated:
        raise PackValidationError("curation has no objects marked easy for either telescope")
    curated.sort(key=lambda item: (item["display_label"].casefold(), item["id"]))
    return data_version, conditions, curated


def _chunk_bytes(data_version: str, chunk_index: int, objects: list[dict[str, Any]]) -> bytes:
    return _encode_json(
        {
            "schema_version": PACK_SCHEMA_VERSION,
            "data_version": data_version,
            "chunk_index": chunk_index,
            "objects": objects,
        }
    )


def _chunk_name(data_version: str, chunk_index: int) -> str:
    return f"catalog-{data_version}-{chunk_index:03d}.json"


def _watch_chunk_name(data_version: str, chunk_index: int) -> str:
    return f"watch-{data_version}-{chunk_index:03d}.json"


def _format_arcmin(value: int | float) -> str:
    rounded = round(float(value), 1)
    if rounded == int(rounded):
        return f"{int(rounded)}′"
    return f"{rounded:.1f}′"


def _format_angular_size(size: dict[str, Any]) -> str:
    major = size.get("major")
    minor = size.get("minor")
    if major is None and minor is None:
        return ""
    if major is not None and minor is not None:
        return f"{_format_arcmin(major)} × {_format_arcmin(minor)}"
    if major is not None:
        return _format_arcmin(major)
    return _format_arcmin(minor)


def _eyepiece_focal_mm(record: dict[str, Any], instrument_index: int) -> int:
    type_cs = record.get("type_cs")
    subtype_cs = record.get("subtype_cs")
    if (type_cs == "Mlhovina" and subtype_cs == "Planetární") or (
        type_cs == "Hvězdokupa" and subtype_cs == "Kulová"
    ):
        return 8 if instrument_index == 0 else 10
    size = record.get("angular_size_arcmin") or {}
    major = size.get("major")
    if major is not None and major >= 20.0:
        return 25 if instrument_index == 0 else 30
    return 12 if instrument_index == 0 else 15


def _filter_recommendation(record: dict[str, Any]) -> str:
    """Return conservative visual filter priority string (best > fallback)."""
    type_cs = record.get("type_cs")
    subtype_cs = record.get("subtype_cs")
    if type_cs == "Mlhovina":
        if subtype_cs == "Planetární":
            return "OIII > UHC"
        if subtype_cs == "Reflexní":
            return "Bez > CLS"
        return "UHC > OIII > CLS"
    if type_cs == "Pozůstatek supernovy":
        # M 1 has continuum synchrotron emission; narrowband OIII dims it.
        return "Bez > UHC"
    if type_cs == "Galaxie":
        return "Bez > CLS"
    return "Bez"


def _watch_tuple(record: dict[str, Any]) -> list[Any]:
    type_cs = record["type_cs"]
    subtype_cs = record.get("subtype_cs")
    is_messier = any(re.fullmatch(r"M\s*\d{1,3}", cid) for cid in record["catalog_ids"])
    c_num = caldwell_number(record["id"])
    is_caldwell = c_num is not None
    is_faint_diffuse = (
        type_cs in {"Galaxie", "Skupina galaxií", "Pozůstatek supernovy"}
        or (type_cs == "Mlhovina" and subtype_cs != "Planetární")
    )
    flags = (
        (1 if record["easy_125"] else 0)
        | (2 if record["easy_305"] else 0)
        | (4 if is_messier else 0)
        | (8 if is_caldwell else 0)
        | (16 if is_faint_diffuse else 0)
    )
    type_label = f"{type_cs} · {subtype_cs}" if subtype_cs else type_cs
    alias_list = list(record["catalog_ids"][:4])
    if is_caldwell:
        c_tag = f"C {c_num}"
        if c_tag not in alias_list:
            alias_list = (alias_list[:3] + [c_tag])
    aliases = " · ".join(alias_list)
    if len(aliases) > 64:
        aliases = aliases[:63] + "…"
    size_str = _format_angular_size(record["angular_size_arcmin"])
    uncertain = record.get("uncertain_aliases") or []
    note_str = uncertain[0]["note_cs"] if uncertain else ""
    if len(note_str) > 120:
        note_str = note_str[:119] + "…"
    coords = record["coordinates_j2000_deg"]
    mag_obj = record.get("magnitude") or {}
    mag_val = mag_obj.get("v")
    if mag_val is None:
        mag_val = mag_obj.get("b")
    mag10 = int(round(float(mag_val) * 10.0)) if mag_val is not None else 999
    return [
        record["display_label"],
        round(float(coords["ra"]), 2),
        round(float(coords["dec"]), 2),
        flags,
        type_label,
        _eyepiece_focal_mm(record, 0),
        _eyepiece_focal_mm(record, 1),
        aliases,
        size_str,
        note_str,
        record.get("constellation_cs") or "",
        _filter_recommendation(record),
        record.get("constellation_code") or "",
        mag10,
    ]


def _watch_chunk_bytes(
    data_version: str, chunk_index: int, tuples: list[list[Any]]
) -> bytes:
    return _encode_json(
        {
            "s": WATCH_SCHEMA_VERSION,
            "v": data_version,
            "i": chunk_index,
            "o": tuples,
        }
    )


def _build_watch_pack(
    data_version: str,
    curated: list[dict[str, Any]],
    *,
    max_chunk_bytes: int = WATCH_MAX_CHUNK_BYTES,
) -> dict[str, Any]:
    if type(max_chunk_bytes) is not int or max_chunk_bytes <= 0:
        raise PackValidationError("watch_max_chunk_bytes must be a positive integer")

    watch_records = [_watch_tuple(record) for record in curated]
    chunk_tuples: list[list[list[Any]]] = []
    current: list[list[Any]] = []
    for entry in watch_records:
        candidate = current + [entry]
        candidate_index = len(chunk_tuples) + 1
        candidate_bytes = _watch_chunk_bytes(data_version, candidate_index, candidate)
        if len(candidate_bytes) <= max_chunk_bytes:
            current = candidate
            continue

        if not current:
            raise PackValidationError(
                f"{entry[0]}: one watch tuple needs {len(candidate_bytes)} bytes, "
                f"over the {max_chunk_bytes}-byte watch chunk limit"
            )
        chunk_tuples.append(current)
        current = [entry]
        single_index = len(chunk_tuples) + 1
        single_bytes = _watch_chunk_bytes(data_version, single_index, current)
        if len(single_bytes) > max_chunk_bytes:
            raise PackValidationError(
                f"{entry[0]}: one watch tuple needs {len(single_bytes)} bytes, "
                f"over the {max_chunk_bytes}-byte watch chunk limit"
            )

    if current:
        chunk_tuples.append(current)

    watch_chunks: list[dict[str, Any]] = []
    for index, tuples in enumerate(chunk_tuples, start=1):
        content = _watch_chunk_bytes(data_version, index, tuples)
        watch_chunks.append(
            {
                "name": _watch_chunk_name(data_version, index),
                "content": content,
                "byte_length": len(content),
                "object_count": len(tuples),
            }
        )

    watch_manifest = {
        "s": WATCH_SCHEMA_VERSION,
        "v": data_version,
        "n": len(watch_records),
        "c": [chunk["name"] for chunk in watch_chunks],
    }
    return {
        "manifest_name": f"watch-manifest-{data_version}.json",
        "manifest": watch_manifest,
        "manifest_bytes": _encode_json(watch_manifest),
        "chunks": watch_chunks,
    }


def build_pack(
    normalized_catalog: Any,
    curation: Any,
    *,
    max_chunk_bytes: int = MAX_CHUNK_BYTES,
    watch_max_chunk_bytes: int = WATCH_MAX_CHUNK_BYTES,
) -> dict[str, Any]:
    """Build chunks and manifest entirely in memory, enforcing full chunk size."""

    if type(max_chunk_bytes) is not int or max_chunk_bytes <= 0:
        raise PackValidationError("max_chunk_bytes must be a positive integer")
    (
        objects_by_id,
        aliases_by_object,
        uncertain_aliases_by_object,
        upstream,
    ) = _validate_catalog(normalized_catalog)
    data_version, conditions, curated = _curated_objects(
        curation, objects_by_id, aliases_by_object, uncertain_aliases_by_object
    )

    chunk_records: list[list[dict[str, Any]]] = []
    current: list[dict[str, Any]] = []
    for record in curated:
        candidate = current + [record]
        candidate_index = len(chunk_records) + 1
        candidate_bytes = _chunk_bytes(data_version, candidate_index, candidate)
        if len(candidate_bytes) <= max_chunk_bytes:
            current = candidate
            continue

        if not current:
            raise PackValidationError(
                f"{record['id']}: one serialized record needs {len(candidate_bytes)} bytes, "
                f"over the {max_chunk_bytes}-byte chunk limit"
            )

        chunk_records.append(current)
        current = [record]
        single_index = len(chunk_records) + 1
        single_bytes = _chunk_bytes(data_version, single_index, current)
        if len(single_bytes) > max_chunk_bytes:
            raise PackValidationError(
                f"{record['id']}: one serialized record needs {len(single_bytes)} bytes, "
                f"over the {max_chunk_bytes}-byte chunk limit"
            )

    if current:
        chunk_records.append(current)

    chunk_artifacts: list[dict[str, Any]] = []
    for index, records in enumerate(chunk_records, start=1):
        content = _chunk_bytes(data_version, index, records)
        if len(content) > max_chunk_bytes:
            raise PackValidationError(
                f"internal size check failed for chunk {index}: {len(content)} bytes"
            )
        chunk_artifacts.append(
            {
                "name": _chunk_name(data_version, index),
                "content": content,
                "byte_length": len(content),
                "sha256": hashlib.sha256(content).hexdigest(),
                "object_count": len(records),
            }
        )

    manifest = {
        "schema_version": PACK_SCHEMA_VERSION,
        "data_version": data_version,
        "upstream": upstream,
        "conditions": conditions,
        "chunk_limit_bytes": max_chunk_bytes,
        "object_count": len(curated),
        "chunks": [
            {
                "name": chunk["name"],
                "byte_length": chunk["byte_length"],
                "sha256": chunk["sha256"],
                "object_count": chunk["object_count"],
            }
            for chunk in chunk_artifacts
        ],
    }
    manifest_bytes = _encode_json(manifest)
    watch_pack = _build_watch_pack(
        data_version, curated, max_chunk_bytes=watch_max_chunk_bytes
    )
    return {
        "manifest_name": f"manifest-{data_version}.json",
        "manifest": manifest,
        "manifest_bytes": manifest_bytes,
        "chunks": chunk_artifacts,
        "watch": watch_pack,
    }


def write_pack(pack: dict[str, Any], output_dir: Path) -> None:
    """Write all built artifacts, placing manifests last."""

    output_dir.mkdir(parents=True, exist_ok=True)
    for chunk in pack["chunks"]:
        (output_dir / chunk["name"]).write_bytes(chunk["content"])
    (output_dir / pack["manifest_name"]).write_bytes(pack["manifest_bytes"])

    watch = pack.get("watch")
    if watch is not None:
        for chunk in watch["chunks"]:
            (output_dir / chunk["name"]).write_bytes(chunk["content"])
        (output_dir / watch["manifest_name"]).write_bytes(watch["manifest_bytes"])


def write_latest_index(
    pack: dict[str, Any], output_dir: Path, index_path: Path
) -> None:
    """Write stable pointers to the versioned v1 and watch v2 manifests."""

    try:
        manifest_path = (output_dir / pack["manifest_name"]).resolve()
        relative_manifest = manifest_path.relative_to(index_path.parent.resolve()).as_posix()
    except ValueError as exc:
        raise PackValidationError(
            "latest index must be in the same directory tree as the versioned release"
        ) from exc

    index = {
        "schema_version": 1,
        "data_version": pack["manifest"]["data_version"],
        "manifest": relative_manifest,
    }
    index_path.parent.mkdir(parents=True, exist_ok=True)
    index_path.write_bytes(_encode_json(index))

    watch = pack.get("watch")
    if watch is not None:
        watch_manifest_path = (output_dir / watch["manifest_name"]).resolve()
        watch_relative = watch_manifest_path.relative_to(
            index_path.parent.resolve()
        ).as_posix()
        watch_index = {
            "schema_version": WATCH_SCHEMA_VERSION,
            "data_version": watch["manifest"]["v"],
            "manifest": watch_relative,
        }
        watch_index_path = index_path.parent / "watch-latest.json"
        watch_index_path.write_bytes(_encode_json(watch_index))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, required=True, help="normalized importer JSON")
    parser.add_argument("--curation", type=Path, required=True, help="curation JSON")
    parser.add_argument("--output-dir", type=Path, required=True, help="directory for chunks and manifest")
    parser.add_argument(
        "--latest-index",
        type=Path,
        help="optional stable index path, for example data/latest.json",
    )
    args = parser.parse_args(argv)

    try:
        pack = build_pack(read_json(args.catalog), read_json(args.curation))
        write_pack(pack, args.output_dir)
        if args.latest_index is not None:
            write_latest_index(pack, args.output_dir, args.latest_index)
    except (PackValidationError, OSError) as exc:
        print(f"pack_catalog: {exc}", file=sys.stderr)
        return 2
    print(
        f"Wrote {len(pack['chunks'])} chunks and {pack['manifest_name']} "
        f"for {pack['manifest']['object_count']} curated objects."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
