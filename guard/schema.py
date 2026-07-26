"""Load a JSON schema document and validate response objects against it."""

from __future__ import annotations

import json
from pathlib import Path

SUPPORTED_TYPES = {"string", "number", "integer", "boolean", "object", "array", "null"}


class SchemaError(ValueError):
    """Raised when the schema document itself cannot be used."""


def load_schema(path):
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except OSError as exc:
        raise SchemaError(f"cannot read schema: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise SchemaError(f"schema is not valid JSON: {exc.msg}") from exc
    if not isinstance(raw, dict):
        raise SchemaError("schema root must be an object")
    declared = raw.get("type")
    if declared is not None and declared not in SUPPORTED_TYPES:
        raise SchemaError(f"unsupported root type: {declared!r}")
    return raw


def type_matches(value, expected):
    if expected == "string":
        return isinstance(value, str)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    if expected == "null":
        return value is None
    return True


def validate(value, schema, path="$"):
    """Return a list of human readable problems; an empty list means valid."""
    problems = []
    expected = schema.get("type")
    if expected is not None and not type_matches(value, expected):
        problems.append(f"{path}: expected {expected}")
        return problems
    enum = schema.get("enum")
    if isinstance(enum, list) and value not in enum:
        problems.append(f"{path}: value not in enum")
    if isinstance(value, str):
        min_length = schema.get("minLength")
        if isinstance(min_length, int) and len(value) < min_length:
            problems.append(f"{path}: shorter than minLength {min_length}")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        minimum = schema.get("minimum")
        maximum = schema.get("maximum")
        if isinstance(minimum, (int, float)) and value < minimum:
            problems.append(f"{path}: below minimum {minimum}")
        if isinstance(maximum, (int, float)) and value > maximum:
            problems.append(f"{path}: above maximum {maximum}")
    if isinstance(value, dict):
        properties = schema.get("properties", {})
        for name in schema.get("required", []):
            if name not in value:
                problems.append(f"{path}: missing required field {name!r}")
        allow_extra = schema.get("additionalProperties", True)
        for key, item in value.items():
            if key in properties:
                problems.extend(validate(item, properties[key], f"{path}.{key}"))
            elif allow_extra is False:
                problems.append(f"{path}: unexpected field {key!r}")
    if isinstance(value, list):
        items = schema.get("items")
        if isinstance(items, dict):
            for index, item in enumerate(value):
                problems.extend(validate(item, items, f"{path}[{index}]"))
    return problems
