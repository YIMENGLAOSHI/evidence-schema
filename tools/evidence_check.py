#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""evidence-schema validator.

Zero third-party dependencies. Python 3.9+ standard library only.

Commands
--------
  check FILE...              validate evidence files (schema auto-detected)
  check-repo PATH            scan a repository and validate every evidence file
  check-github OWNER/REPO    validate evidence files in a public GitHub repo
  snapshot FILE              verify a snapshot and its payload hash
  upstream FILE              validate a UPSTREAM.md registration table
  policy-block FILE          validate 千界花园策略块 in a source file
  levels                     print the five-level scale
  map FORMAT [NATIVE]        inspect the ecosystem format mapping table (7 formats)
  selftest                   run the built-in conformance suite

Exit codes: 0 = all pass, 1 = validation failure, 2 = usage error.
"""

from __future__ import annotations

import argparse
import base64
import glob
import hashlib
import json
import os
import re
import sys
import tempfile
import urllib.error
import urllib.request
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

VERSION = "2.0.0"
SCHEMA_VERSION = "1.0.0"

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_SCHEMA_DIR = os.environ.get(
    "EVIDENCE_SCHEMA_DIR", os.path.normpath(os.path.join(HERE, "..", "schemas"))
)
REPO_ROOT = os.path.normpath(os.path.join(HERE, ".."))

LEVELS = [
    "generated",
    "executed",
    "machine_checked",
    "numerically_reproduced",
    "externally_validated",
]
DIMENSIONS = [
    "mathematics",
    "physicalModeling",
    "numericsAndExperiment",
    "interdisciplinarity",
    "aiUse",
    "communicationAndRevision",
]
POLICY_ELEMENTS = [
    "problem",
    "strategy",
    "lemmas",
    "tactics",
    "confidence",
    "numericalVerification",
    "knownResults",
    "pipelineTarget",
]
FORMAT_IDS = [
    "garden-ecosystem-five-level",
    "frontier-breakthrough-evidence-tier",
    "observer-method-gardener-six-dimension",
    "garden-widgets-sha256-snapshot",
    "pfe-eight-element-policy-block",
    "bloombloomgarden-law-package",
    "toe-sylva-proof-status",
]
# Mapping rows whose native term contains one of these substrings must never
# target the listed evidence levels. These are the "no automatic upgrade"
# boundaries shared by the low-fidelity source formats (see docs/06).
FORBIDDEN_LEVEL_UPGRADES = [
    ("domain_validated", "externally_validated"),
    ("demonstrated", "externally_validated"),
    ("limited_support", "machine_checked"),
    ("status: verified", "externally_validated"),
    ("theorem", "externally_validated"),
    ("health: clean", "machine_checked"),
    ("health: clean", "numerically_reproduced"),
    ("health: clean", "externally_validated"),
    ("evidencetier", "externally_validated"),
]
# Native terms that can never target an evidence level at all, whatever the value.
NEVER_LEVEL_SOURCES = [
    "validations[].level",
    "protocol evidence.level",
    "protocol evidence level",
    "confidence",
]

SPDX = {
    "MIT", "MIT-0", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "GPL-2.0",
    "GPL-3.0", "LGPL-2.1", "LGPL-3.0", "AGPL-3.0", "MPL-2.0", "CDDL-1.0",
    "EPL-2.0", "ISC", "Unlicense", "CC0-1.0", "CC-BY-4.0", "CC-BY-SA-4.0",
    "Zlib", "Artistic-2.0", "BSL-1.0", "NOASSERTION", "未声明", "其他",
}

SKIP_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "__pycache__", ".venv", "venv",
    ".tools", ".garden_tmp", "dist", "build", ".mypy_cache", ".pytest_cache",
    ".ruff_cache", ".tox", ".idea", ".vscode",
}


# ---------------------------------------------------------------------------
# Small utilities
# ---------------------------------------------------------------------------

class EvidenceError(Exception):
    """Raised for unrecoverable input problems (bad JSON, missing schema)."""


def load_json(path: str) -> Any:
    def hook(pairs):
        out = {}
        for key, value in pairs:
            if key in out:
                raise EvidenceError("duplicate JSON key: %r" % key)
            out[key] = value
        return out

    with open(path, "rb") as handle:
        raw = handle.read()
    try:
        return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=hook)
    except EvidenceError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise EvidenceError("%s: invalid JSON (%s)" % (path, exc))


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _fmt_float(value: float) -> str:
    if value != value or value in (float("inf"), float("-inf")):
        raise EvidenceError("non-finite numbers cannot be canonicalized as JSON")
    if value == 0.0:
        return "0"
    if value.is_integer() and abs(value) < 1e21:
        return str(int(value))
    text = repr(value)
    if "e" in text or "E" in text:
        mantissa, _, exponent = text.lower().partition("e")
        exp = int(exponent)
        if "." in mantissa:
            mantissa = mantissa.rstrip("0").rstrip(".")
        if exp >= 0:
            return mantissa + "e+" + str(exp)
        return mantissa + "e-" + str(-exp).lstrip("0")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


def _canonical(value: Any) -> str:
    if isinstance(value, dict):
        items = sorted(value.items(), key=lambda kv: kv[0].encode("utf-16-be"))
        return "{" + ",".join(
            json.dumps(str(key), ensure_ascii=False) + ":" + _canonical(val)
            for key, val in items
        ) + "}"
    if isinstance(value, list):
        return "[" + ",".join(_canonical(item) for item in value) + "]"
    if isinstance(value, bool):
        return "true" if value else "false"
    if value is None:
        return "null"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return _fmt_float(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    raise EvidenceError("cannot canonicalize %s" % type(value).__name__)


def canonical_json(value: Any) -> str:
    """JCS-compatible canonical JSON (UTF-8, sorted keys, no whitespace)."""
    return _canonical(value)


def _deep_equal(left: Any, right: Any) -> bool:
    if isinstance(left, bool) or isinstance(right, bool):
        return isinstance(left, bool) and isinstance(right, bool) and left == right
    if isinstance(left, (int, float)) and isinstance(right, (int, float)):
        return left == right
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(
            _deep_equal(a, b) for a, b in zip(left, right)
        )
    if isinstance(left, dict) and isinstance(right, dict):
        return set(left) == set(right) and all(
            _deep_equal(left[k], right[k]) for k in left
        )
    return left == right


def _type_ok(value: Any, name: str) -> bool:
    if name == "object":
        return isinstance(value, dict)
    if name == "array":
        return isinstance(value, list)
    if name == "string":
        return isinstance(value, str)
    if name == "integer":
        if isinstance(value, bool):
            return False
        if isinstance(value, int):
            return True
        return isinstance(value, float) and value.is_integer()
    if name == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if name == "boolean":
        return isinstance(value, bool)
    if name == "null":
        return value is None
    return False


FORMAT_PATTERNS = {
    "date-time": re.compile(
        r"^\d{4}-\d{2}-\d{2}[Tt]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:[Zz]|[+-]\d{2}:\d{2})$"
    ),
    "date": re.compile(r"^\d{4}-\d{2}-\d{2}$"),
    "time": re.compile(r"^\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:[Zz]|[+-]\d{2}:\d{2})?$"),
    "uri": re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:\S+$"),
    "uri-reference": re.compile(r"^(?:[A-Za-z][A-Za-z0-9+.-]*:\S+|[^:\s]*)$"),
    "email": re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$"),
    "uuid": re.compile(
        r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
    ),
    "sha256": re.compile(r"^[a-f0-9]{64}$"),
    "semver": re.compile(r"^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$"),
    "hex40": re.compile(r"^[0-9a-f]{40}$"),
}


# ---------------------------------------------------------------------------
# Minimal JSON Schema (draft 2020-12 subset) validator
# ---------------------------------------------------------------------------

class SchemaValidator:
    """Validates a useful subset of JSON Schema draft 2020-12.

    Supported: type, enum, const, required, properties, patternProperties,
    additionalProperties, min/maxProperties, propertyNames, items, prefixItems,
    additionalItems, min/maxItems, uniqueItems, contains/min/maxContains,
    minLength/maxLength/pattern/format, minimum/maximum/exclusive*/multipleOf,
    allOf/anyOf/oneOf/not, if/then/else, dependentRequired/dependentSchemas,
    $ref (local pointers and relative file refs), $defs/definitions.
    """

    def __init__(self, schema_dir: str = DEFAULT_SCHEMA_DIR) -> None:
        self.schema_dir = schema_dir
        self._cache: Dict[str, Tuple[Any, str]] = {}

    # -- schema loading ----------------------------------------------------
    def load_schema(self, name: str) -> Tuple[Any, str]:
        path = name if os.path.isabs(name) else os.path.join(self.schema_dir, name)
        path = os.path.normpath(path)
        if path not in self._cache:
            if not os.path.isfile(path):
                raise EvidenceError("schema not found: %s" % path)
            self._cache[path] = (load_json(path), os.path.dirname(path))
        return self._cache[path]

    # -- pointer resolution ------------------------------------------------
    @staticmethod
    def _pointer(doc: Any, pointer: str) -> Any:
        if pointer in ("", "/"):
            return doc
        if not pointer.startswith("/"):
            raise EvidenceError("unsupported JSON pointer: %s" % pointer)
        current = doc
        for raw in pointer[1:].split("/"):
            token = raw.replace("~1", "/").replace("~0", "~")
            if isinstance(current, list):
                current = current[int(token)]
            elif isinstance(current, dict):
                if token not in current:
                    raise EvidenceError("unresolvable pointer: %s" % pointer)
                current = current[token]
            else:
                raise EvidenceError("unresolvable pointer: %s" % pointer)
        return current

    def _resolve_ref(
        self, ref: str, base_dir: str, doc_root: Any
    ) -> Tuple[Any, str, Any]:
        file_part, _, fragment = ref.partition("#")
        if file_part:
            doc, new_base = self.load_schema(
                os.path.normpath(os.path.join(base_dir, file_part))
            )
        else:
            doc, new_base = doc_root, base_dir
        return self._pointer(doc, "/" + fragment.lstrip("/") if fragment else ""), new_base, doc

    # -- validation --------------------------------------------------------
    def validate(
        self,
        data: Any,
        schema: Any,
        base_dir: str,
        doc_root: Any,
        path: str = "$",
        errors: Optional[List[Dict[str, str]]] = None,
    ) -> List[Dict[str, str]]:
        if errors is None:
            errors = []
        if schema is True:
            return errors
        if schema is False:
            errors.append({"path": path, "keyword": "false", "message": "schema forbids every value"})
            return errors
        if not isinstance(schema, dict):
            raise EvidenceError("schema must be an object or boolean at %s" % path)

        if "$ref" in schema:
            target, target_base, target_root = self._resolve_ref(
                str(schema["$ref"]), base_dir, doc_root
            )
            self.validate(data, target, target_base, target_root, path, errors)
            siblings = {key: val for key, val in schema.items() if key != "$ref"}
            if siblings:
                self.validate(data, siblings, base_dir, doc_root, path, errors)
            return errors

        if "type" in schema:
            declared = schema["type"]
            names = declared if isinstance(declared, list) else [declared]
            if not any(_type_ok(data, name) for name in names):
                errors.append({
                    "path": path,
                    "keyword": "type",
                    "message": "expected %s, got %s" % ("|".join(names), _json_type(data)),
                })
                return errors

        if "const" in schema and not _deep_equal(data, schema["const"]):
            errors.append({
                "path": path, "keyword": "const",
                "message": "must equal %s" % json.dumps(schema["const"], ensure_ascii=False),
            })

        if "enum" in schema:
            if not any(_deep_equal(data, option) for option in schema["enum"]):
                errors.append({
                    "path": path, "keyword": "enum",
                    "message": "must be one of %s" % json.dumps(schema["enum"], ensure_ascii=False),
                })

        if isinstance(data, dict):
            self._validate_object(data, schema, base_dir, doc_root, path, errors)
        elif isinstance(data, list):
            self._validate_array(data, schema, base_dir, doc_root, path, errors)
        elif isinstance(data, str):
            self._validate_string(data, schema, path, errors)
        elif isinstance(data, (int, float)) and not isinstance(data, bool):
            self._validate_number(data, schema, path, errors)

        if "allOf" in schema:
            for index, sub in enumerate(schema["allOf"]):
                self.validate(data, sub, base_dir, doc_root, path, errors)
        if "anyOf" in schema:
            if not self._any_valid(data, schema["anyOf"], base_dir, doc_root, path):
                errors.append({
                    "path": path, "keyword": "anyOf",
                    "message": "does not match any allowed alternative",
                })
        if "oneOf" in schema:
            matches = sum(
                1 for sub in schema["oneOf"]
                if not self._collect(data, sub, base_dir, doc_root, path)
            )
            if matches != 1:
                errors.append({
                    "path": path, "keyword": "oneOf",
                    "message": "must match exactly one alternative, matched %d" % matches,
                })
        if "not" in schema:
            if not self._collect(data, schema["not"], base_dir, doc_root, path):
                errors.append({
                    "path": path, "keyword": "not",
                    "message": "must not match the excluded schema",
                })

        if "if" in schema:
            condition = self._collect(data, schema["if"], base_dir, doc_root, path)
            if not condition:
                if "then" in schema:
                    self.validate(data, schema["then"], base_dir, doc_root, path, errors)
            elif "else" in schema:
                self.validate(data, schema["else"], base_dir, doc_root, path, errors)

        return errors

    def _collect(
        self, data: Any, schema: Any, base_dir: str, doc_root: Any, path: str
    ) -> List[Dict[str, str]]:
        out: List[Dict[str, str]] = []
        self.validate(data, schema, base_dir, doc_root, path, out)
        return out

    def _any_valid(
        self, data: Any, alternatives: Sequence[Any], base_dir: str, doc_root: Any, path: str
    ) -> bool:
        return any(not self._collect(data, alt, base_dir, doc_root, path) for alt in alternatives)

    def _validate_object(
        self, data: Dict[str, Any], schema: Dict[str, Any], base_dir: str,
        doc_root: Any, path: str, errors: List[Dict[str, str]],
    ) -> None:
        for name in schema.get("required", []):
            if name not in data:
                errors.append({"path": path, "keyword": "required", "message": "missing %r" % name})

        if "minProperties" in schema and len(data) < schema["minProperties"]:
            errors.append({
                "path": path, "keyword": "minProperties",
                "message": "expected at least %d properties" % schema["minProperties"],
            })
        if "maxProperties" in schema and len(data) > schema["maxProperties"]:
            errors.append({
                "path": path, "keyword": "maxProperties",
                "message": "expected at most %d properties" % schema["maxProperties"],
            })

        properties = schema.get("properties", {})
        pattern_properties = schema.get("patternProperties", {})
        matched_by_pattern: Dict[str, List[str]] = {}

        for key, value in data.items():
            child = "%s.%s" % (path, key) if path != "$" else "$.%s" % key
            if key in properties:
                self.validate(value, properties[key], base_dir, doc_root, child, errors)
            for pattern, sub in pattern_properties.items():
                try:
                    if re.search(pattern, key):
                        self.validate(value, sub, base_dir, doc_root, child, errors)
                        matched_by_pattern.setdefault(key, []).append(pattern)
                except re.error as exc:
                    raise EvidenceError("bad patternProperties regex %r: %s" % (pattern, exc))

            if "propertyNames" in schema:
                name_errors: List[Dict[str, str]] = []
                self.validate(key, schema["propertyNames"], base_dir, doc_root, child, name_errors)
                for item in name_errors:
                    item["message"] = "property name %r: %s" % (key, item["message"])
                errors.extend(name_errors)

        if "additionalProperties" in schema:
            extra = [
                key for key in data
                if key not in properties and key not in matched_by_pattern
            ]
            rule = schema["additionalProperties"]
            if rule is False:
                for key in extra:
                    errors.append({
                        "path": path, "keyword": "additionalProperties",
                        "message": "unexpected property %r" % key,
                    })
            elif isinstance(rule, dict):
                for key in extra:
                    child = "%s.%s" % (path, key) if path != "$" else "$.%s" % key
                    self.validate(data[key], rule, base_dir, doc_root, child, errors)

        for key, requirements in schema.get("dependentRequired", {}).items():
            if key in data:
                for needed in requirements:
                    if needed not in data:
                        errors.append({
                            "path": path, "keyword": "dependentRequired",
                            "message": "%r requires %r" % (key, needed),
                        })
        for key, sub in schema.get("dependentSchemas", {}).items():
            if key in data:
                self.validate(data, sub, base_dir, doc_root, path, errors)

    def _validate_array(
        self, data: List[Any], schema: Dict[str, Any], base_dir: str,
        doc_root: Any, path: str, errors: List[Dict[str, str]],
    ) -> None:
        if "minItems" in schema and len(data) < schema["minItems"]:
            errors.append({
                "path": path, "keyword": "minItems",
                "message": "expected at least %d items" % schema["minItems"],
            })
        if "maxItems" in schema and len(data) > schema["maxItems"]:
            errors.append({
                "path": path, "keyword": "maxItems",
                "message": "expected at most %d items" % schema["maxItems"],
            })
        if schema.get("uniqueItems"):
            seen = set()
            for index, item in enumerate(data):
                key = canonical_json(item)
                if key in seen:
                    errors.append({
                        "path": "%s[%d]" % (path, index), "keyword": "uniqueItems",
                        "message": "duplicate item",
                    })
                seen.add(key)

        prefix = schema.get("prefixItems")
        start = 0
        if isinstance(prefix, list):
            for index, sub in enumerate(prefix):
                if index < len(data):
                    self.validate(data[index], sub, base_dir, doc_root, "%s[%d]" % (path, index), errors)
            start = len(prefix)

        if "items" in schema:
            rule = schema["items"]
            if isinstance(rule, list):  # legacy tuple form
                for index, sub in enumerate(rule):
                    if index < len(data):
                        self.validate(data[index], sub, base_dir, doc_root, "%s[%d]" % (path, index), errors)
                if "additionalItems" in schema and len(data) > len(rule):
                    extra_rule = schema["additionalItems"]
                    if extra_rule is False:
                        errors.append({"path": path, "keyword": "additionalItems", "message": "too many items"})
                    elif isinstance(extra_rule, dict):
                        for index in range(len(rule), len(data)):
                            self.validate(data[index], extra_rule, base_dir, doc_root, "%s[%d]" % (path, index), errors)
            else:
                for index in range(start, len(data)):
                    self.validate(data[index], rule, base_dir, doc_root, "%s[%d]" % (path, index), errors)
        elif prefix is not None and len(data) > start:
            errors.append({
                "path": path, "keyword": "prefixItems",
                "message": "expected exactly %d items" % start,
            })

        if "contains" in schema:
            count = sum(
                1 for item in data
                if not self._collect(item, schema["contains"], base_dir, doc_root, path)
            )
            minimum = schema.get("minContains", 1)
            maximum = schema.get("maxContains")
            if count < minimum or (maximum is not None and count > maximum):
                errors.append({
                    "path": path, "keyword": "contains",
                    "message": "expected between %s and %s matching items, got %d"
                    % (minimum, maximum if maximum is not None else "inf", count),
                })

    def _validate_string(
        self, value: str, schema: Dict[str, Any], path: str, errors: List[Dict[str, str]]
    ) -> None:
        if "minLength" in schema and len(value) < schema["minLength"]:
            errors.append({
                "path": path, "keyword": "minLength",
                "message": "expected at least %d characters" % schema["minLength"],
            })
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            errors.append({
                "path": path, "keyword": "maxLength",
                "message": "expected at most %d characters" % schema["maxLength"],
            })
        if "pattern" in schema:
            try:
                if not re.search(schema["pattern"], value):
                    errors.append({
                        "path": path, "keyword": "pattern",
                        "message": "does not match %s" % schema["pattern"],
                    })
            except re.error as exc:
                raise EvidenceError("bad pattern %r: %s" % (schema["pattern"], exc))
        if "format" in schema:
            pattern = FORMAT_PATTERNS.get(schema["format"])
            if pattern and not pattern.match(value):
                errors.append({
                    "path": path, "keyword": "format",
                    "message": "not a valid %s" % schema["format"],
                })

    def _validate_number(
        self, value: Any, schema: Dict[str, Any], path: str, errors: List[Dict[str, str]]
    ) -> None:
        if "minimum" in schema and value < schema["minimum"]:
            errors.append({"path": path, "keyword": "minimum", "message": "must be >= %s" % schema["minimum"]})
        if "maximum" in schema and value > schema["maximum"]:
            errors.append({"path": path, "keyword": "maximum", "message": "must be <= %s" % schema["maximum"]})
        if "exclusiveMinimum" in schema and value <= schema["exclusiveMinimum"]:
            errors.append({"path": path, "keyword": "exclusiveMinimum", "message": "must be > %s" % schema["exclusiveMinimum"]})
        if "exclusiveMaximum" in schema and value >= schema["exclusiveMaximum"]:
            errors.append({"path": path, "keyword": "exclusiveMaximum", "message": "must be < %s" % schema["exclusiveMaximum"]})
        if "multipleOf" in schema:
            factor = schema["multipleOf"]
            try:
                quotient = value / factor
                if abs(quotient - round(quotient)) > 1e-9:
                    errors.append({"path": path, "keyword": "multipleOf", "message": "must be a multiple of %s" % factor})
            except ZeroDivisionError:
                raise EvidenceError("multipleOf must not be zero")


def _json_type(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return type(value).__name__


# ---------------------------------------------------------------------------
# Schema-document sanity check
# ---------------------------------------------------------------------------

def validate_schema_document(doc: Any, name: str, validator: SchemaValidator) -> List[Dict[str, str]]:
    errors: List[Dict[str, str]] = []
    if not isinstance(doc, dict):
        return [{"path": "$", "keyword": "schema", "message": "%s is not a JSON object" % name}]
    if not str(doc.get("$schema", "")).startswith("https://json-schema.org/draft/2020-12/schema"):
        errors.append({"path": "$", "keyword": "$schema", "message": "%s must declare draft 2020-12" % name})
    _, base_dir = validator.load_schema(name) if not os.path.isabs(name) else (doc, os.path.dirname(name))

    def walk(node: Any, path: str) -> None:
        if isinstance(node, dict):
            if "$ref" in node:
                try:
                    validator._resolve_ref(str(node["$ref"]), base_dir, doc)
                except EvidenceError as exc:
                    errors.append({"path": path, "keyword": "$ref", "message": str(exc)})
            if "type" in node:
                declared = node["type"]
                names = declared if isinstance(declared, list) else [declared]
                for item in names:
                    if not isinstance(item, str) or item not in {
                            "object", "array", "string", "integer",
                            "number", "boolean", "null"}:
                        errors.append({
                            "path": path, "keyword": "type",
                            "message": "unknown type %r" % (item,)})
            for key, value in node.items():
                if key in {"examples", "default", "const", "enum"}:
                    continue
                sub = "%s.%s" % (path, key) if path != "$" else "$.%s" % key
                # 子 schema 映射关键字：其键是属性名而非 schema 关键字，须逐个下钻值
                if key in {"properties", "patternProperties", "$defs",
                           "definitions"} and isinstance(value, dict):
                    for pname, pschema in value.items():
                        walk(pschema, "%s.%s" % (sub, pname))
                    continue
                if isinstance(value, (dict, list)):
                    walk(value, sub)
        elif isinstance(node, list):
            for index, item in enumerate(node):
                walk(item, "%s[%d]" % (path, index))

    walk(doc, "$")
    return errors


# ---------------------------------------------------------------------------
# Evidence record
# ---------------------------------------------------------------------------

def _err(path: str, keyword: str, message: str) -> Dict[str, str]:
    return {"path": path, "keyword": keyword, "message": message}


def validate_evidence_record(
    data: Any, validator: SchemaValidator, base_dir: str
) -> List[Dict[str, str]]:
    schema, schema_base = validator.load_schema("evidence-record.schema.json")
    errors = validator.validate(data, schema, schema_base, schema)
    if errors:
        return errors
    assert isinstance(data, dict)

    # derivedFrom: axiom-dependent kernel citations must be declared explicitly
    # (PKI-2 discipline: a theorem resting on axioms cannot silently ground a
    # ceiling rule). Citations NEVER substitute for external validation.
    limitations = data.get("limitations", [])
    for idx, cite in enumerate(data.get("derivedFrom", []) or []):
        if not isinstance(cite, dict):
            continue
        if cite.get("axioms"):
            declared = any("axiom" in str(x).lower() for x in limitations)
            if not declared:
                errors.append(_err(
                    "$.derivedFrom[%d].axioms" % idx, "derivation",
                    "AXIOM-DEPENDENT citation requires a limitations entry "
                    "mentioning the axiom dependency",
                ))

    # evidenceRefs must point at an existing evidence object
    ids = set()
    for key in ("machineCheck", "reproduction", "externalValidation"):
        obj = data.get(key)
        if isinstance(obj, dict) and obj.get("id"):
            ids.add(str(obj["id"]))
    for source in data.get("sources", []):
        if isinstance(source, dict) and source.get("id"):
            ids.add(str(source["id"]))
    for claim in data.get("claims", []):
        for ref in claim.get("evidenceRefs", []):
            if ref not in ids:
                errors.append(_err("$.claims", "evidenceRefs", "unknown evidence reference %r" % ref))

    machine = data.get("machineCheck")
    attestation = data.get("attestation", {})
    if isinstance(machine, dict):
        if attestation.get("kind") == "external_attestation" and machine.get("attested") is not True:
            errors.append(_err(
                "$.machineCheck.attested", "attestation",
                "external_attestation requires machineCheck.attested = true",
            ))
        payload = machine.get("receiptPayload")
        digest = machine.get("receiptSha256")
        if isinstance(payload, dict) and isinstance(digest, str):
            actual = sha256_hex(canonical_json(payload).encode("utf-8"))
            if actual != digest:
                errors.append(_err(
                    "$.machineCheck.receiptSha256", "sha256",
                    "receipt hash mismatch: expected %s, computed %s" % (digest, actual),
                ))

    external = data.get("externalValidation")
    if isinstance(external, dict):
        party = str(external.get("party", "")).strip().lower()
        attester = str(attestation.get("attester", "")).strip().lower()
        if party and party == attester:
            errors.append(_err(
                "$.externalValidation.party", "independent",
                "independent party must differ from the attester",
            ))

    retraction = data.get("retraction")
    if isinstance(retraction, dict) and retraction.get("retracted") is True:
        if not any(claim.get("status") == "refuted" for claim in data.get("claims", [])):
            errors.append(_err(
                "$.claims", "retraction",
                "a retracted record must contain at least one claim with status refuted",
            ))

    history = data.get("history", [])
    stamps = [item.get("at") for item in history if isinstance(item, dict)]
    if stamps != sorted(stamps):
        errors.append(_err("$.history", "order", "history entries must be sorted by at ascending"))

    return errors


# ---------------------------------------------------------------------------
# Snapshot
# ---------------------------------------------------------------------------

def validate_snapshot(
    data: Any, validator: SchemaValidator, base_dir: str, verify_files: bool = True
) -> List[Dict[str, str]]:
    schema, schema_base = validator.load_schema("evidence-snapshot.schema.json")
    errors = validator.validate(data, schema, schema_base, schema)
    if errors or not isinstance(data, dict):
        return errors

    payload = data.get("payload")
    expected = data.get("payloadSha256")
    try:
        actual = sha256_hex(canonical_json(payload).encode("utf-8"))
    except EvidenceError as exc:
        return [_err("$.payload", "canonicalization", str(exc))]
    if actual != expected:
        errors.append(_err(
            "$.payloadSha256", "sha256",
            "payload hash mismatch: expected %s, computed %s" % (expected, actual),
        ))

    seen = set()
    for index, record in enumerate(data.get("records", [])):
        path = "$.records[%d]" % index
        rid = record.get("id")
        if rid in seen:
            errors.append(_err(path + ".id", "unique", "duplicate record id %r" % rid))
        seen.add(rid)
        rel = str(record.get("path", ""))
        if os.path.isabs(rel) or ".." in rel.replace("\\", "/").split("/"):
            errors.append(_err(path + ".path", "path", "record path must be relative and must not traverse upward"))
            continue
        if verify_files:
            full = os.path.normpath(os.path.join(base_dir, rel))
            if not os.path.isfile(full):
                errors.append(_err(path + ".path", "missing", "referenced file not found: %s" % rel))
            else:
                with open(full, "rb") as handle:
                    raw = handle.read()
                digest = sha256_hex(raw)
                if digest != record.get("sha256"):
                    errors.append(_err(
                        path + ".sha256", "sha256",
                        "file hash mismatch for %s: expected %s, computed %s"
                        % (rel, record.get("sha256"), digest),
                    ))
                if record.get("bytes") != len(raw):
                    errors.append(_err(
                        path + ".bytes", "bytes",
                        "byte count mismatch for %s: expected %s, actual %d"
                        % (rel, record.get("bytes"), len(raw)),
                    ))
    return errors


# ---------------------------------------------------------------------------
# UPSTREAM.md table
# ---------------------------------------------------------------------------

REQUIRED_UPSTREAM_COLUMNS = ["项目", "许可证", "固定提交", "实际读取", "采用方式与边界"]


def parse_markdown_tables(text: str) -> List[Tuple[List[str], List[List[str]]]]:
    lines = text.splitlines()
    tables: List[Tuple[List[str], List[List[str]]]] = []
    index = 0
    while index < len(lines) - 1:
        line = lines[index]
        separator = lines[index + 1]
        if "|" in line and re.match(r"^\s*\|?[\s:|-]+\|[\s:|-]*$", separator) and "-" in separator:
            header = [cell.strip() for cell in line.strip().strip("|").split("|")]
            index += 2
            rows: List[List[str]] = []
            while index < len(lines) and "|" in lines[index] and lines[index].strip():
                rows.append([cell.strip() for cell in lines[index].strip().strip("|").split("|")])
                index += 1
            tables.append((header, rows))
        else:
            index += 1
    return tables


def validate_upstream_markdown(text: str) -> List[Dict[str, str]]:
    errors: List[Dict[str, str]] = []
    tables = parse_markdown_tables(text)
    target = None
    for header, rows in tables:
        if all(column in header for column in REQUIRED_UPSTREAM_COLUMNS):
            target = (header, rows)
            break
    if target is None:
        return [_err("$", "table", "no table with columns %s" % ", ".join(REQUIRED_UPSTREAM_COLUMNS))]

    header, rows = target
    index_of = {name: position for position, name in enumerate(header)}
    if not rows:
        return [_err("$", "rows", "UPSTREAM table has no entries")]

    seen_projects = set()
    for row_number, row in enumerate(rows, start=1):
        if len(row) < len(REQUIRED_UPSTREAM_COLUMNS):
            errors.append(_err("$.rows[%d]" % row_number, "columns", "expected %d cells, got %d" % (len(REQUIRED_UPSTREAM_COLUMNS), len(row))))
            continue
        path = "$.rows[%d]" % row_number
        project = row[index_of["项目"]]
        license_text = row[index_of["许可证"]]
        commit = row[index_of["固定提交"]]
        read_scope = row[index_of["实际读取"]]
        boundary = row[index_of["采用方式与边界"]]

        if not project:
            errors.append(_err(path + ".项目", "required", "project is empty"))
        elif project in seen_projects:
            errors.append(_err(path + ".项目", "unique", "duplicate project %r" % project))
        else:
            seen_projects.add(project)

        url_match = re.search(r"\((https?://[^)\s]+)\)", project)
        if url_match and not re.match(r"^https?://", url_match.group(1)):
            errors.append(_err(path + ".项目", "url", "project link must be http(s)"))

        first_license = re.split(r"[；;]", license_text)[0].strip()
        if first_license and first_license not in SPDX:
            errors.append(_err(
                path + ".许可证", "spdx",
                "%r is not a recognized SPDX identifier or 未声明" % first_license,
            ))

        if not re.match(r"^[0-9a-fA-F]{7,40}$", commit):
            if commit not in {"未固定", "未声明"}:
                errors.append(_err(path + ".固定提交", "commit", "expected 7-40 hex characters, got %r" % commit))

        if not read_scope:
            errors.append(_err(path + ".实际读取", "required", "read scope is empty"))
        if len(boundary) < 10:
            errors.append(_err(path + ".采用方式与边界", "minLength", "adoption boundary must be at least 10 characters"))
    return errors


# ---------------------------------------------------------------------------
# Policy block
# ---------------------------------------------------------------------------

POLICY_FIELD_MAP = [
    ("策略需求", "tactics"),
    ("引理需求", "lemmas"),
    ("PFE PIPELINE", "pipelineTarget"),
    ("数值验证", "numericalVerification"),
    ("已知结果", "knownResults"),
    ("置信度", "confidence"),
    ("问题", "problem"),
    ("策略", "strategy"),
]

POLICY_LINE_RE = re.compile(
    r"^\s*(?:--|#|//|/\*)?\s*║?\s*(策略需求|引理需求|PFE\s*PIPELINE|数值验证|已知结果|置信度|问题|策略)\s*[:：]\s*(.*?)\s*$",
    re.IGNORECASE,
)


def parse_confidence(text: str) -> float:
    text = text.strip()
    match = re.search(r"\(([0-9]*\.?[0-9]+)\)", text)
    if match:
        return float(match.group(1))
    match = re.match(r"^([0-9]+)\s*/\s*([0-9]+)$", text)
    if match:
        return float(match.group(1)) / float(match.group(2))
    match = re.match(r"^([0-9]*\.?[0-9]+)$", text)
    if match:
        value = float(text)
        return value / 10.0 if value > 1.0 else value
    stars = text.count("★")
    if stars:
        return stars / 5.0
    raise ValueError("cannot parse confidence from %r" % text)


def _split_list(text: str) -> List[str]:
    text = text.strip()
    if text in {"", "无", "未执行", "N/A", "n/a", "-"}:
        return []
    parts = re.split(r"[、,，;；|]", text)
    return [part.strip() for part in parts if part.strip()]


def parse_policy_blocks(text: str) -> List[Dict[str, Any]]:
    lines = text.splitlines()
    blocks: List[Dict[str, Any]] = []
    current: Optional[Dict[str, Any]] = None
    for line in lines:
        if "千界花园策略块" in line:
            if current is not None:
                blocks.append(current)
            name = ""
            match = re.search(r"千界花园策略块\s*[—\-–:：]\s*(.+)$", line)
            if match:
                name = match.group(1).strip().rstrip("║").strip()
            current = {"theorem": name or "未命名"}
            continue
        if current is None:
            continue
        if "╚" in line:
            blocks.append(current)
            current = None
            continue
        match = POLICY_LINE_RE.match(line)
        if match:
            label = re.sub(r"\s+", " ", match.group(1)).upper()
            key = next((value for token, value in POLICY_FIELD_MAP if token.upper() == label), None)
            if key:
                current[key] = match.group(2).strip()
    if current is not None:
        blocks.append(current)
    return blocks


def policy_block_from_mapping(
    raw: Dict[str, Any], index: int, source: str
) -> Tuple[Dict[str, Any], List[Dict[str, str]]]:
    errors: List[Dict[str, str]] = []
    try:
        confidence = parse_confidence(str(raw.get("confidence", "")))
    except ValueError as exc:
        confidence = 0.0
        errors.append(_err("$.confidence", "confidence", str(exc)))
    slug = re.sub(r"[^A-Za-z0-9._-]+", "-", str(raw.get("theorem", "block")))[:48].strip("-")
    block = {
        "$schema": "https://github.com/yimeng2026/evidence-schema/blob/main/schemas/policy-block.schema.json",
        "schemaVersion": SCHEMA_VERSION,
        "blockId": "PB-%s-%d" % (slug or "block", index),
        "theorem": raw.get("theorem", "未命名"),
        "problem": raw.get("problem", ""),
        "strategy": raw.get("strategy", ""),
        "lemmas": _split_list(str(raw.get("lemmas", ""))),
        "tactics": _split_list(str(raw.get("tactics", ""))),
        "confidence": confidence,
        "confidenceScale": "0..1",
        "numericalVerification": raw.get("numericalVerification", ""),
        "knownResults": _split_list(str(raw.get("knownResults", ""))),
        "pipelineTarget": raw.get("pipelineTarget", ""),
    }
    if source:
        block["file"] = source
    return block, errors


def validate_policy_text(text: str, validator: SchemaValidator, source: str = "") -> List[Dict[str, str]]:
    blocks = parse_policy_blocks(text)
    if not blocks:
        return [_err("$", "policyBlock", "no 千界花园策略块 found in %s" % (source or "input"))]
    errors: List[Dict[str, str]] = []
    for index, raw in enumerate(blocks, start=1):
        block, parse_errors = policy_block_from_mapping(raw, index, source)
        errors.extend(parse_errors)
        for missing in POLICY_ELEMENTS:
            if missing not in raw:
                errors.append(_err("$.blocks[%d].%s" % (index, missing), "required", "policy block is missing element %r" % missing))
        schema, base = validator.load_schema("policy-block.schema.json")
        errors.extend(validator.validate(block, schema, base, schema))
    return errors


def validate_policy_json(data: Any, validator: SchemaValidator) -> List[Dict[str, str]]:
    schema, base = validator.load_schema("policy-block.schema.json")
    return validator.validate(data, schema, base, schema)


# ---------------------------------------------------------------------------
# Six-dimension review
# ---------------------------------------------------------------------------

def validate_review(data: Any, validator: SchemaValidator) -> List[Dict[str, str]]:
    schema, base = validator.load_schema("six-dimension-review.schema.json")
    errors = validator.validate(data, schema, base, schema)
    if errors or not isinstance(data, dict):
        return errors
    scores = {name: data["dimensions"][name]["score"] for name in DIMENSIONS}
    verdict = data["overall"]["verdict"]
    if verdict == "accept" and (min(scores.values()) < 3 or scores["mathematics"] < 4):
        errors.append(_err("$.overall.verdict", "verdict", "accept requires all scores >= 3 and mathematics >= 4"))
    if verdict == "reject" and min(scores.values()) > 1:
        errors.append(_err("$.overall.verdict", "verdict", "reject requires at least one score <= 1"))
    missing_evidence = [name for name in DIMENSIONS if not data["dimensions"][name].get("evidenceRefs")]
    if missing_evidence and verdict != "insufficient_evidence":
        errors.append(_err(
            "$.overall.verdict", "evidenceRefs",
            "dimensions without evidenceRefs (%s) require insufficient_evidence" % ", ".join(missing_evidence),
        ))
    return errors


# ---------------------------------------------------------------------------
# Format mapping
# ---------------------------------------------------------------------------

def validate_mapping(data: Any, validator: SchemaValidator) -> List[Dict[str, str]]:
    schema, base = validator.load_schema("format-mapping.schema.json")
    errors = validator.validate(data, schema, base, schema)
    if errors or not isinstance(data, dict):
        return errors
    ids = [item["id"] for item in data["formats"]]
    if sorted(ids) != sorted(FORMAT_IDS):
        errors.append(_err("$.formats", "coverage", "expected exactly %s" % ", ".join(FORMAT_IDS)))
    for field in ("id", "repo"):
        seen = [item[field] for item in data["formats"]]
        duplicates = sorted({value for value in seen if seen.count(value) > 1})
        if duplicates:
            errors.append(_err("$.formats", "unique", "duplicate %s: %s" % (field, ", ".join(duplicates))))
    for item in data["formats"]:
        path = "$.formats[%s]" % item["id"]
        has_unmapped = False
        for mapping in item["mappings"]:
            target = mapping["target"]
            native = str(mapping["native"]).lower()
            kind, value, fidelity = target["kind"], target["value"], mapping["fidelity"]
            if kind == "evidence_level":
                if value not in LEVELS:
                    errors.append(_err(path, "evidence_level", "unknown level %r" % value))
                elif fidelity == "exact" and native != value:
                    errors.append(_err(path, "fidelity", "exact level mapping requires identical names: %r -> %r" % (
                        mapping["native"], value)))
                for needle in NEVER_LEVEL_SOURCES:
                    if needle in native:
                        errors.append(_err(path, "evidence_level", "%r must never target an evidence level" % mapping["native"]))
                        break
                for needle, forbidden in FORBIDDEN_LEVEL_UPGRADES:
                    if needle in native and value == forbidden:
                        errors.append(_err(path, "evidence_level", "forbidden upgrade: %r must not map to %r" % (
                            mapping["native"], forbidden)))
            if kind == "dimension" and value not in DIMENSIONS + ["strengths", "gaps", "score", "nextAction"]:
                errors.append(_err(path, "dimension", "unknown dimension %r" % value))
            if kind == "policy_element" and value not in POLICY_ELEMENTS:
                errors.append(_err(path, "policy_element", "unknown policy element %r" % value))
            if kind == "unmapped":
                has_unmapped = True
                if fidelity != "orthogonal":
                    errors.append(_err(path, "fidelity", "unmapped rows must use fidelity orthogonal, got %r" % fidelity))
        if has_unmapped:
            for field in ("hardBoundaries", "metadataGaps"):
                if not item.get(field):
                    errors.append(_err(path, field, "a format with unmapped native terms must declare %s" % field))
    return errors


# ---------------------------------------------------------------------------
# Kind detection and dispatch
# ---------------------------------------------------------------------------

KIND_LABELS = {
    "record": "evidence-record",
    "snapshot": "evidence-snapshot",
    "upstream": "upstream-registry",
    "policy": "policy-block",
    "review": "six-dimension-review",
    "mapping": "format-mapping",
    "levels": "evidence-level",
    "synthesis": "synthesis-incompleteness",
    "reference-positive": "reference-positive",
    "model-claim": "model-claim",
    "heng-evidence": "heng-evidence",
}


def detect_kind(data: Any, override: Optional[str] = None) -> str:
    if override:
        if override not in KIND_LABELS:
            raise EvidenceError("unknown --schema %r" % override)
        return override
    if not isinstance(data, dict):
        raise EvidenceError("cannot detect schema for a non-object JSON value")
    declared = str(data.get("$schema", ""))
    if "evidence-record.schema.json" in declared:
        return "record"
    if "evidence-snapshot.schema.json" in declared:
        return "snapshot"
    if "upstream-registry.schema.json" in declared:
        return "upstream"
    if "policy-block.schema.json" in declared:
        return "policy"
    if "six-dimension-review.schema.json" in declared:
        return "review"
    if "format-mapping.schema.json" in declared:
        return "mapping"
    if "evidence-level.schema.json" in declared:
        return "levels"
    if "synthesis-incompleteness.schema.json" in declared:
        return "synthesis"
    if "reference-positive.schema.json" in declared:
        return "reference-positive"
    if "model-claim.schema.json" in declared:
        return "model-claim"
    if str(data.get("schema", "")) == "heng-evidence/v0":
        return "heng-evidence"
    if "unit" in data and "statement_fp" in data:
        return "heng-evidence"
    if "level" in data and "subject" in data:
        return "record"
    if "payloadSha256" in data and "payload" in data:
        return "snapshot"
    if "formats" in data:
        return "mapping"
    if "dimensions" in data:
        return "review"
    if "entries" in data and "registryType" in data:
        return "upstream"
    if "claims" in data and isinstance(data.get("claims"), list) and "claim" not in data and "registry" not in data:
        # model-claim / evidence-record 都有 claims；evidence-record 还有 level/subject；
        # 这里命中 model-claim 自动检测（无 level 也无 subject 的 claims 列表）
        return "model-claim"
    if "registry" in data and "cases" in data:
        return "reference-positive"
    if "judgmentState" in data or "ontClass" in data:
        return "synthesis"
    raise EvidenceError("cannot detect evidence kind; pass --schema explicitly")


def validate_payload(
    data: Any, kind: str, validator: SchemaValidator, base_dir: str
) -> List[Dict[str, str]]:
    if kind == "record":
        return validate_evidence_record(data, validator, base_dir)
    if kind == "snapshot":
        return validate_snapshot(data, validator, base_dir)
    if kind == "policy":
        return validate_policy_json(data, validator)
    if kind == "review":
        return validate_review(data, validator)
    if kind == "mapping":
        return validate_mapping(data, validator)
    if kind == "upstream":
        schema, base = validator.load_schema("upstream-registry.schema.json")
        return validator.validate(data, schema, base, schema)
    if kind == "levels":
        schema, base = validator.load_schema("evidence-level.schema.json")
        return validator.validate(data, schema, base, schema)
    if kind == "synthesis":
        schema, base = validator.load_schema("synthesis-incompleteness.schema.json")
        errors = validator.validate(data, schema, base, schema)
        if errors or not isinstance(data, dict):
            return errors
        errors.extend(_validate_synthesis_semantics(data))
        return errors
    if kind == "reference-positive":
        schema, base = validator.load_schema("reference-positive.schema.json")
        errors = validator.validate(data, schema, base, schema)
        if errors or not isinstance(data, dict):
            return errors
        errors.extend(_validate_reference_positive_semantics(data))
        return errors
    if kind == "model-claim":
        schema, base = validator.load_schema("model-claim.schema.json")
        errors = validator.validate(data, schema, base, schema)
        if errors or not isinstance(data, dict):
            return errors
        errors.extend(_validate_model_claim_semantics(data))
        return errors
    if kind == "heng-evidence":
        schema, base = validator.load_schema("heng-evidence.schema.json")
        errors = validator.validate(data, schema, base, schema)
        if errors or not isinstance(data, dict):
            return errors
        errors.extend(_validate_heng_evidence_semantics(data))
        return errors
    raise EvidenceError("unhandled kind %r" % kind)


# ---------------------------------------------------------------------------
# Semantic helpers for newly-integrated schemas
# ---------------------------------------------------------------------------

def _validate_synthesis_semantics(data: Dict[str, Any]) -> List[Dict[str, str]]:
    errors: List[Dict[str, str]] = []
    # 证据级不得高于 judgmentState 允许的上限
    js = str(data.get("judgmentState", "suspended"))
    level_max = {
        "reject": "generated", "stop_loss": "generated",
        "suspended": "executed",
        "pass_with_addendum": "machine_checked",
        "pass": "numerically_reproduced",
    }.get(js, "executed")
    level_idx = {lvl: i for i, lvl in enumerate(LEVELS)}
    claim_level = data.get("evidenceLevel")
    if claim_level in level_idx and level_idx[claim_level] > level_idx[level_max]:
        errors.append(_err(
            "$.evidenceLevel", "invariant",
            "evidenceLevel=%s 高于 judgmentState=%s 允许的 %s" % (claim_level, js, level_max),
        ))
    # certificate.receiptConfirmed=false 时不得宣称 externally_validated（schema allOf 已拦截，这里是保险）
    if claim_level == "externally_validated":
        cert = data.get("certificate") or {}
        if not cert.get("receiptConfirmed"):
            errors.append(_err(
                "$.certificate.receiptConfirmed", "upgrade",
                "externally_validated 必须 receiptConfirmed=true",
            ))
    return errors


def _validate_reference_positive_semantics(data: Dict[str, Any]) -> List[Dict[str, str]]:
    """语义层仅保留 JSON Schema 无法表达的规则。

    current_level 枚举由 schema 的 $ref evidence-level.schema.json#/$defs/level 原生校验，
    此处仅做 case id 跨数组项唯一性检查（JSON Schema 不支持按字段值去重）。
    """
    errors: List[Dict[str, str]] = []
    cases = data.get("cases") or []
    seen = set()
    for index, case in enumerate(cases):
        if not isinstance(case, dict):
            continue
        path = "$.cases[%d]" % index
        rid = str(case.get("id", ""))
        if rid in seen:
            errors.append(_err(path + ".id", "unique", "duplicate case id %r" % rid))
        seen.add(rid)
    return errors


def _validate_model_claim_semantics(data: Dict[str, Any]) -> List[Dict[str, str]]:
    errors: List[Dict[str, str]] = []
    anchors = data.get("anchors") or []
    for index, anchor in enumerate(anchors):
        if not isinstance(anchor, dict):
            continue
        path = "$.anchors[%d]" % index
        # verified=null 必须补 "NOT_VERIFIED 缺口说明"
        v = anchor.get("verified")
        if v is None:
            if not anchor.get("gapExplanation") and not anchor.get("note"):
                errors.append(_err(
                    path + ".verified", "gapExplanation",
                    "verified=null（NOT_VERIFIED）的锚点必须说明为什么未核验：填 gapExplanation 或 note",
                ))
    return errors


# ---------------------------------------------------------------------------
# heng-evidence/v0 semantics (docs/45 §6/§9; heng repo units/evidence/*.evidence.json)
# ---------------------------------------------------------------------------

def _validate_heng_evidence_semantics(data: Dict[str, Any]) -> List[Dict[str, str]]:
    errors: List[Dict[str, str]] = []
    st = str(data.get("status"))
    lean_rc = (data.get("lean") or {}).get("rc")
    agda = data.get("agda") or {}
    agda_rc, agda_status = agda.get("rc"), agda.get("status")
    att = data.get("attack") or {}
    conflicts = data.get("conflicts") or []

    # R1: 双内核声称 = 两端真实通过，不允许任何一端拿 NOT_VERIFIED/CHECKED_FAIL 顶数
    if st in ("VERIFIED_DUAL_KERNEL", "ACCEPTED_BOTH_KERNELS"):
        if lean_rc != 0:
            errors.append(_err("$.lean.rc", "heng/R1",
                               "status=%s 要求 lean.rc==0，实际 %r" % (st, lean_rc)))
        if not (agda_status == "CHECKED_PASS" and agda_rc == 0):
            errors.append(_err("$.agda", "heng/R1",
                               "status=%s 要求 agda CHECKED_PASS+rc==0，实际 %s/rc=%r"
                               % (st, agda_status, agda_rc)))
    # R2: 单内核状态不得掩盖"其实双端都过了"的证据（低估也是审计缺陷）
    if st in ("VERIFIED_FORMAL_LOCAL", "PROVEN_SINGLE_STYLE"):
        if lean_rc != 0:
            errors.append(_err("$.lean.rc", "heng/R2",
                               "status=%s 要求 lean.rc==0" % st))
        if agda_status == "CHECKED_PASS" and agda_rc == 0:
            errors.append(_err("$.agda", "heng/R2",
                               "agda 实际 CHECKED_PASS：单内核声称在掩盖证据，应升格或落冲突单"))
    # R3: 内核分歧必须有 HARD cross-kernel 冲突单实体（不许只改 status 留痕）
    if st == "KERNEL_DISAGREEMENT":
        if not any(isinstance(c, dict) and c.get("kind") == "HARD"
                   and c.get("side") == "cross-kernel" for c in conflicts):
            errors.append(_err("$.conflicts", "heng/R3",
                               "KERNEL_DISAGREEMENT 缺 kind=HARD, side=cross-kernel 的冲突单"))
    # R4: REFUTED 的完整证据义务：反例 + 收窄 + 边界候选(未证)——禁止原地转正
    if st == "REFUTED":
        if att.get("found") is not True:
            errors.append(_err("$.attack.found", "heng/R4", "REFUTED 要求 attack.found==true"))
        if not isinstance(data.get("shrink"), dict):
            errors.append(_err("$.shrink", "heng/R4", "REFUTED 要求 shrink 记录（覆盖内最小反例）"))
        b = data.get("boundary")
        if not isinstance(b, dict):
            errors.append(_err("$.boundary", "heng/R4", "REFUTED 要求 boundary 收窄候选"))
        elif b.get("proven") is not False:
            errors.append(_err("$.boundary.proven", "heng/R4",
                               "收窄候选必须 proven=false：转正需独立新单元过双端，禁止原地修饰"))
    # R5: agda 三态与退出码一致性（NOT_VERIFIED⇔rc=null；PASS⇔0；FAIL⇔非0非null）
    if agda_status == "CHECKED_PASS" and agda_rc != 0:
        errors.append(_err("$.agda", "heng/R5", "CHECKED_PASS 但 rc=%r" % agda_rc))
    if agda_status == "CHECKED_FAIL" and agda_rc in (0, None):
        errors.append(_err("$.agda", "heng/R5", "CHECKED_FAIL 但 rc=%r" % agda_rc))
    if agda_status == "NOT_VERIFIED" and agda_rc is not None:
        errors.append(_err("$.agda", "heng/R5", "NOT_VERIFIED 必须 rc=null，实际 %r" % agda_rc))

    # R6: 全域核口径（heng/src/smt.py，阶段二B）。旧 attack 保留，两口径必须自洽。
    ag = data.get("attack_global")
    if isinstance(ag, dict):
        v = ag.get("verdict")
        agree = ag.get("agree")
        ch = ag.get("channels") or {}
        z3v = (ch.get("z3") or {}).get("verdict")
        if v == "NO_COUNTEREXAMPLE_GLOBAL":
            # 声称"全域无反例"是比 [0,12] 未找到强得多的结论，不容不一致
            if agree is not True:
                errors.append(_err("$.attack_global.agree", "heng/R6",
                                   "全域无反例声称要求三通道 agree==true，实际 %r" % agree))
            if att.get("found") is True:
                errors.append(_err("$.attack_global.verdict", "heng/R6",
                                   "旧 attack 已找到反例 n=%r，全域核却称无反例：口径矛盾"
                                   % att.get("n")))
        elif v == "COUNTEREXAMPLE_GLOBAL":
            mp = ag.get("minimal_point")
            if not isinstance(mp, dict) or not mp:
                errors.append(_err("$.attack_global.minimal_point", "heng/R6",
                                   "全域反例声称必须带非空 minimal_point（可独立复核的见证）"))
        elif v == "NOT_APPLICABLE":
            if agree is True:
                errors.append(_err("$.attack_global.agree", "heng/R6",
                                   "不适用（片段外）却记 agree=true：把未判定冒充成一致通过"))
            if ag.get("minimal_point"):
                errors.append(_err("$.attack_global.minimal_point", "heng/R6",
                                   "NOT_APPLICABLE 不得携带反例见证"))
        elif v == "NOT_VERIFIED":
            errors.append(_err("$.attack_global.verdict", "heng/R6",
                               "全域核缺席只能记 NOT_VERIFIED 且不得同时有 channels"))
        else:
            errors.append(_err("$.attack_global.verdict", "heng/R6",
                               "verdict 非法: %r" % v))
        # 求解器缺席必须留痕，不得静默算作已核
        if z3v in ("NOT_VERIFIED", "SKIPPED") and not (ch.get("z3") or {}).get("detail"):
            errors.append(_err("$.attack_global.channels.z3.detail", "heng/R6",
                               "z3 通道为 %s 必须写明原因（缺席即声明，不静默）" % z3v))
    return errors


# ---------------------------------------------------------------------------
# Repository scanning
# ---------------------------------------------------------------------------

def _is_candidate_json(path: str, rel: str, all_json: bool) -> bool:
    name = os.path.basename(path)
    if name.endswith(".evidence.json"):
        return True
    normalized = rel.replace("\\", "/")
    if normalized.startswith("evidence/") or "/evidence/" in normalized:
        return True
    try:
        data = load_json(path)
    except EvidenceError:
        return False
    if not isinstance(data, dict):
        return False
    if "evidence-schema" in str(data.get("$schema", "")):
        return True
    if all_json and "level" in data and "schemaVersion" in data:
        return True
    return False


def iter_evidence_files(root: str, all_json: bool = False, policy_scan: bool = False) -> List[str]:
    found: List[str] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [name for name in dirnames if name not in SKIP_DIRS]
        for filename in sorted(filenames):
            full = os.path.join(dirpath, filename)
            rel = os.path.relpath(full, root)
            if filename == "UPSTREAM.md":
                found.append(full)
            elif filename.endswith(".json") and _is_candidate_json(full, rel, all_json):
                found.append(full)
            elif policy_scan and filename.endswith((".lean", ".py", ".ts", ".js", ".mjs")):
                found.append(full)
    return sorted(set(found))


# ---------------------------------------------------------------------------
# Output helpers
# ---------------------------------------------------------------------------

class Reporter:
    def __init__(self, use_json: bool = False, color: bool = False, quiet: bool = False) -> None:
        self.use_json = use_json
        self.color = color
        self.quiet = quiet
        self.results: List[Dict[str, Any]] = []

    def _paint(self, text: str, code: str) -> str:
        if not self.color:
            return text
        return "\033[%sm%s\033[0m" % (code, text)

    def add(self, path: str, kind: str, errors: List[Dict[str, str]], note: str = "") -> bool:
        ok = not errors
        self.results.append({
            "path": path, "kind": kind, "ok": ok, "errors": errors, "note": note,
        })
        if not self.use_json and not self.quiet:
            status = self._paint("PASS", "32") if ok else self._paint("FAIL", "31")
            line = "[%s] %-52s %-22s %s" % (status, path, KIND_LABELS.get(kind, kind), note)
            print(line)
            for error in errors:
                print("       - %s: %s" % (error.get("path", "$"), error.get("message", "")))
        return ok

    def summary(self) -> Tuple[int, int]:
        passed = sum(1 for item in self.results if item["ok"])
        failed = len(self.results) - passed
        if self.use_json:
            print(json.dumps({
                "ok": failed == 0,
                "version": VERSION,
                "passed": passed,
                "failed": failed,
                "results": self.results,
            }, ensure_ascii=False, indent=2))
        elif not self.quiet:
            print(self._paint("SUMMARY", "36") + " %d passed, %d failed, %d total" % (passed, failed, len(self.results)))
        return passed, failed


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------

def _expand_paths(patterns: Sequence[str]) -> List[str]:
    files: List[str] = []
    for pattern in patterns:
        if os.path.isdir(pattern):
            files.extend(iter_evidence_files(pattern))
        elif any(char in pattern for char in "*?["):
            files.extend(sorted(glob.glob(pattern, recursive=True)))
        else:
            files.append(pattern)
    return sorted(set(os.path.abspath(path) for path in files))


def cmd_check(args: argparse.Namespace, validator: SchemaValidator) -> int:
    reporter = Reporter(args.json, args.color, args.quiet)
    files = _expand_paths(args.files)
    if not files:
        print("no input files", file=sys.stderr)
        return 2
    for path in files:
        if not os.path.isfile(path):
            reporter.add(path, "record", [_err("$", "file", "file not found")])
            continue
        try:
            data = load_json(path)
            kind = detect_kind(data, args.schema)
            errors = validate_payload(data, kind, validator, os.path.dirname(path))
            note = ""
            if kind == "record" and isinstance(data, dict):
                note = "level=%s" % data.get("level")
            reporter.add(path, kind, errors, note)
        except EvidenceError as exc:
            reporter.add(path, "record", [_err("$", "input", str(exc))])
    _, failed = reporter.summary()
    return 0 if failed == 0 else 1


def cmd_check_repo(args: argparse.Namespace, validator: SchemaValidator) -> int:
    reporter = Reporter(args.json, args.color, args.quiet)
    if not os.path.isdir(args.path):
        print("not a directory: %s" % args.path, file=sys.stderr)
        return 2
    files = iter_evidence_files(args.path, args.all_json, args.policy)
    if not files:
        print("no evidence files found under %s" % args.path, file=sys.stderr)
        return 2
    for path in files:
        rel = os.path.relpath(path, args.path)
        try:
            if path.endswith("UPSTREAM.md"):
                with open(path, "r", encoding="utf-8") as handle:
                    text = handle.read()
                reporter.add(rel, "upstream", validate_upstream_markdown(text))
            elif path.endswith(".md"):
                continue
            elif path.endswith((".lean", ".py", ".ts", ".js", ".mjs")):
                with open(path, "r", encoding="utf-8") as handle:
                    text = handle.read()
                reporter.add(rel, "policy", validate_policy_text(text, validator, rel))
            else:
                data = load_json(path)
                kind = detect_kind(data, args.schema)
                errors = validate_payload(data, kind, validator, os.path.dirname(path))
                note = "level=%s" % data.get("level") if kind == "record" and isinstance(data, dict) else ""
                reporter.add(rel, kind, errors, note)
        except EvidenceError as exc:
            reporter.add(rel, "record", [_err("$", "input", str(exc))])
    _, failed = reporter.summary()
    return 0 if failed == 0 else 1


def cmd_check_github(args: argparse.Namespace, validator: SchemaValidator) -> int:
    reporter = Reporter(args.json, args.color, args.quiet)
    repo, _, ref = args.repo.partition("@")
    ref = ref or "main"
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "evidence-schema/" + VERSION}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = "token " + token
    url = "https://api.github.com/repos/%s/contents/%s?ref=%s" % (repo, args.path or "", ref)
    try:
        request = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(request, timeout=60) as response:
            listing = json.load(response)
    except urllib.error.HTTPError as exc:
        print("GitHub API error %s for %s" % (exc.code, url), file=sys.stderr)
        return 2
    except Exception as exc:  # noqa: BLE001
        print("GitHub API request failed: %s" % exc, file=sys.stderr)
        return 2
    items = listing if isinstance(listing, list) else [listing]
    for item in items:
        if item.get("type") != "file":
            continue
        name = item.get("name", "")
        if not (name.endswith(".json") or name == "UPSTREAM.md"):
            continue
        encoded = item.get("content", "")
        if not encoded:
            # Directory listings omit content for large trees; fetch the file entry.
            item_url = "https://api.github.com/repos/%s/contents/%s?ref=%s" % (
                repo, item.get("path", name), ref
            )
            try:
                request = urllib.request.Request(item_url, headers=headers)
                with urllib.request.urlopen(request, timeout=60) as response:
                    entry = json.load(response)
                encoded = entry.get("content", "")
            except Exception:  # noqa: BLE001
                reporter.add(item.get("path", name), "record", [_err("$", "github", "cannot fetch file content")])
                continue
        try:
            raw = base64.b64decode(encoded)
        except Exception:  # noqa: BLE001
            reporter.add(item.get("path", name), "record", [_err("$", "github", "cannot decode file content")])
            continue
        try:
            if name.endswith(".json"):
                data = json.loads(raw.decode("utf-8"))
                kind = detect_kind(data, args.schema)
                if kind == "snapshot":
                    errors = validate_snapshot(data, validator, ".", verify_files=False)
                else:
                    errors = validate_payload(data, kind, validator, ".")
                reporter.add(item.get("path", name), kind, errors)
            else:
                reporter.add(item.get("path", name), "upstream", validate_upstream_markdown(raw.decode("utf-8")))
        except (EvidenceError, ValueError) as exc:
            reporter.add(item.get("path", name), "record", [_err("$", "input", str(exc))])
    if not reporter.results:
        print("no evidence files found under %s in %s" % (args.path or "/", repo), file=sys.stderr)
        return 2
    _, failed = reporter.summary()
    return 0 if failed == 0 else 1


def cmd_snapshot(args: argparse.Namespace, validator: SchemaValidator) -> int:
    reporter = Reporter(args.json, args.color, args.quiet)
    for path in args.files:
        try:
            data = load_json(path)
            kind = detect_kind(data, "snapshot")
            if kind != "snapshot":
                reporter.add(path, kind, [_err("$", "kind", "expected an evidence snapshot")])
                continue
            errors = validate_snapshot(data, validator, os.path.dirname(os.path.abspath(path)), not args.no_files)
            reporter.add(path, "snapshot", errors)
        except EvidenceError as exc:
            reporter.add(path, "snapshot", [_err("$", "input", str(exc))])
    _, failed = reporter.summary()
    return 0 if failed == 0 else 1


def cmd_upstream(args: argparse.Namespace, validator: SchemaValidator) -> int:
    reporter = Reporter(args.json, args.color, args.quiet)
    for path in args.files:
        try:
            with open(path, "r", encoding="utf-8") as handle:
                text = handle.read()
            errors = validate_upstream_markdown(text)
            if args.json_file:
                data = load_json(args.json_file)
                errors.extend(validate_mapping(data, validator))
            reporter.add(path, "upstream", errors)
        except (OSError, EvidenceError) as exc:
            reporter.add(path, "upstream", [_err("$", "input", str(exc))])
    _, failed = reporter.summary()
    return 0 if failed == 0 else 1


def cmd_policy(args: argparse.Namespace, validator: SchemaValidator) -> int:
    reporter = Reporter(args.json, args.color, args.quiet)
    for path in args.files:
        try:
            with open(path, "r", encoding="utf-8") as handle:
                text = handle.read()
            reporter.add(path, "policy", validate_policy_text(text, validator, os.path.basename(path)))
        except (OSError, EvidenceError) as exc:
            reporter.add(path, "policy", [_err("$", "input", str(exc))])
    _, failed = reporter.summary()
    return 0 if failed == 0 else 1


def cmd_levels(args: argparse.Namespace, validator: SchemaValidator) -> int:
    path = os.path.join(REPO_ROOT, "mappings", "levels.json")
    data = load_json(path)
    errors = validate_payload(data, "levels", validator, os.path.dirname(path))
    if errors:
        for error in errors:
            print("FAIL %s: %s" % (error["path"], error["message"]), file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0
    print("rank  level                    definition")
    for level in data["levels"]:
        print("%-5d %-24s %s" % (level["rank"], level["name"], level["definition"]))
    return 0


def cmd_map(args: argparse.Namespace, validator: SchemaValidator) -> int:
    path = os.path.join(REPO_ROOT, "mappings", "formats.json")
    data = load_json(path)
    errors = validate_mapping(data, validator)
    if errors:
        for error in errors:
            print("FAIL %s: %s" % (error["path"], error["message"]), file=sys.stderr)
        return 1
    selected = [item for item in data["formats"] if args.format in item["id"]]
    if not selected:
        print("no format matching %r" % args.format, file=sys.stderr)
        return 2
    for item in selected:
        print("%s  (%s@%s)" % (item["id"], item["repo"], item["commit"][:12]))
        for mapping in item["mappings"]:
            if args.native and args.native.lower() not in mapping["native"].lower():
                continue
            print("  %-44s -> %-13s %-28s [%s]" % (
                mapping["native"], mapping["target"]["kind"], mapping["target"]["value"],
                mapping["fidelity"],
            ))
        if args.native:
            continue
        for boundary in item.get("hardBoundaries", []):
            print("  ! hard boundary: %s" % boundary)
        for gap in item.get("metadataGaps", []):
            print("  ? metadata gap: %s" % gap)
    return 0


# ---------------------------------------------------------------------------
# Selftest
# ---------------------------------------------------------------------------

def _base_record(level: str) -> Dict[str, Any]:
    record: Dict[str, Any] = {
        "$schema": "https://github.com/yimeng2026/evidence-schema/blob/main/schemas/evidence-record.schema.json",
        "schemaVersion": SCHEMA_VERSION,
        "id": "ST-%s" % level.upper().replace("_", "-"),
        "title": "selftest %s" % level,
        "subject": "selftest subject",
        "level": level,
        "levelClaim": {"permits": ["claim within level"], "forbids": ["any stronger claim"]},
        "basis": "constructed by evidence-schema selftest",
        "scope": {"domain": "test", "validWithin": "fixture only", "excluded": ["everything else"]},
        "attestation": {"kind": "none", "attester": "selftest", "at": "2026-01-01T00:00:00Z"},
        "sources": [{"id": "SRC-1", "label": "fixture", "locator": "fixture://selftest", "tier": "unknown"}],
        "limitations": ["fixture only"],
        "nextAction": "replace with real evidence",
        "history": [{"at": "2026-01-01T00:00:00Z", "action": "create", "detail": "fixture"}],
    }
    return record


def _with_executed(record: Dict[str, Any]) -> Dict[str, Any]:
    record["attestation"]["kind"] = "machine_receipt"
    payload = {"note": "receipt"}
    record["machineCheck"] = {
        "id": "MC-1",
        "tool": "python",
        "version": "3.12",
        "command": "python -V",
        "receiptSha256": sha256_hex(canonical_json(payload).encode()),
        "receiptPayload": payload,
        "attested": False,
    }
    return record


def _with_machine_checked(record: Dict[str, Any]) -> Dict[str, Any]:
    _with_executed(record)
    record["attestation"]["kind"] = "machine_receipt"
    record["machineCheck"]["attested"] = True
    record["machineCheck"]["sourceSha256"] = sha256_hex(b"source")
    record["machineCheck"]["receiptSha256"] = sha256_hex(canonical_json(record["machineCheck"]["receiptPayload"]).encode())
    return record


def _with_reproduced(record: Dict[str, Any]) -> Dict[str, Any]:
    record["attestation"]["kind"] = "machine_receipt"
    record["reproduction"] = {
        "id": "RP-1",
        "command": "python reproduce.py",
        "environment": "python 3.12 / numpy 2.1",
        "deterministic": True,
        "inputSha256": sha256_hex(b"input"),
        "outputSha256": sha256_hex(b"output"),
        "tolerance": "abs diff < 1e-12",
    }
    return record


def _with_external(record: Dict[str, Any]) -> Dict[str, Any]:
    record["attestation"]["kind"] = "external_attestation"
    record["externalValidation"] = {
        "id": "EV-1",
        "independent": True,
        "kind": "independent_replication",
        "party": "Independent Lab",
        "reference": "https://doi.org/10.0000/selftest",
        "at": "2026-01-02T00:00:00Z",
        "scopeNote": "covers the fixture only",
        "independenceNote": "no shared authors",
    }
    return record


def selftest(validator: SchemaValidator) -> int:
    lines: List[str] = []
    failures = 0
    checks = 0

    def run(name: str, action) -> None:
        nonlocal failures, checks
        checks += 1
        try:
            detail = action()
            lines.append("[PASS] %s%s" % (name, (" — " + detail) if detail else ""))
        except AssertionError as exc:
            failures += 1
            lines.append("[FAIL] %s — %s" % (name, exc))
        except Exception as exc:  # noqa: BLE001
            failures += 1
            lines.append("[ERROR] %s — %s: %s" % (name, type(exc).__name__, exc))

    def expect(errors: List[Dict[str, str]], message: str) -> None:
        if errors:
            raise AssertionError("%s: %s" % (message, errors[0]))

    def expect_fail(errors: List[Dict[str, str]], message: str) -> None:
        if not errors:
            raise AssertionError("expected a validation failure: %s" % message)

    # 1. schema documents
    schema_names = sorted(
        name for name in os.listdir(validator.schema_dir) if name.endswith(".schema.json")
    )
    def check_schemas() -> str:
        assert len(schema_names) >= 7, "expected >=7 core schemas, found %d" % len(schema_names)
        for name in schema_names:
            doc, _ = validator.load_schema(name)
            errors = validate_schema_document(doc, name, validator)
            expect(errors, "schema %s" % name)
        return "%d schemas parse and every $ref resolves" % len(schema_names)
    run("schema documents", check_schemas)

    # 2. levels instance
    def check_levels() -> str:
        data = load_json(os.path.join(REPO_ROOT, "mappings", "levels.json"))
        errors = validate_payload(data, "levels", validator, REPO_ROOT)
        expect(errors, "levels instance")
        names = [item["name"] for item in data["levels"]]
        assert names == LEVELS, "level order mismatch"
        assert [item["rank"] for item in data["levels"]] == [1, 2, 3, 4, 5], "rank mismatch"
        return "5 ordered levels, every gate stated"
    run("five-level scale", check_levels)

    # 3. examples
    def check_examples() -> str:
        example_dir = os.path.join(REPO_ROOT, "examples")
        files = sorted(name for name in os.listdir(example_dir) if name.endswith(".evidence.json"))
        assert len(files) == 2, "expected 2 example evidence files, found %d" % len(files)
        for name in files:
            data = load_json(os.path.join(example_dir, name))
            errors = validate_evidence_record(data, validator, example_dir)
            expect(errors, "example %s" % name)
        return "%d examples valid" % len(files)
    run("example evidence files", check_examples)

    # 4. level gates (positive)
    builders = [
        ("generated", _base_record("generated")),
        ("executed", _with_executed(_base_record("executed"))),
        ("machine_checked", _with_machine_checked(_base_record("machine_checked"))),
        ("numerically_reproduced", _with_reproduced(_base_record("numerically_reproduced"))),
        ("externally_validated", _with_external(_base_record("externally_validated"))),
    ]
    def check_positive() -> str:
        for level, record in builders:
            errors = validate_evidence_record(record, validator, ".")
            expect(errors, "positive %s" % level)
        return "5 levels pass their gates"
    run("level gates (positive)", check_positive)

    # 4b. derivedFrom kernel citations (补丁①: TOE→kernel→schema 派生边)
    def check_derived() -> str:
        cite_ok = {"theoremId": "Rec.tD_no_extraction",
                   "sourceRepo": "YIMENGLAOSHI/proof-kernel-m0",
                   "commitSha": "d" * 40, "axioms": [],
                   "supports": "machine_checked ceiling"}
        rec = _with_machine_checked(_base_record("machine_checked"))
        rec["derivedFrom"] = [cite_ok]
        expect(validate_evidence_record(rec, validator, "."),
               "axiom-free citation passes")
        bad = dict(cite_ok, axioms=["propext"])
        rec2 = _with_machine_checked(_base_record("machine_checked"))
        rec2["derivedFrom"] = [bad]
        if not validate_evidence_record(rec2, validator, "."):
            raise AssertionError("undeclared axiom-dependency must fail")
        rec3 = _with_machine_checked(_base_record("machine_checked"))
        rec3["derivedFrom"] = [dict(cite_ok, commitSha="nope")]
        if not validate_evidence_record(rec3, validator, "."):
            raise AssertionError("malformed commitSha must fail")
        rec4 = _with_machine_checked(_base_record("machine_checked"))
        rec4["derivedFrom"] = [bad]
        rec4["limitations"] = rec4.get("limitations", []) + [
            "grounding theorem is axiom-dependent (propext)"]
        expect(validate_evidence_record(rec4, validator, "."),
               "declared axiom-dependency passes")
        return "derivedFrom: 2 positive + 2 negative"
    run("derivedFrom kernel citations", check_derived)

    # 5. level gates (negative)
    def check_negative() -> str:
        bad = _base_record("machine_checked")
        bad["attestation"]["kind"] = "none"
        expect_fail(validate_evidence_record(bad, validator, "."), "machine_checked without receipt")

        bad = _base_record("externally_validated")
        bad["attestation"]["kind"] = "external_attestation"
        bad["externalValidation"] = {
            "id": "EV-1", "independent": False, "kind": "peer_review", "party": "Self",
            "reference": "https://example.org", "at": "2026-01-02T00:00:00Z",
            "scopeNote": "covers", "independenceNote": "none",
        }
        expect_fail(validate_evidence_record(bad, validator, "."), "external with independent=false")

        bad = _base_record("numerically_reproduced")
        bad["attestation"]["kind"] = "machine_receipt"
        bad["reproduction"] = {
            "id": "RP-1", "command": "x", "environment": "y", "deterministic": False,
            "inputSha256": sha256_hex(b"in"), "outputSha256": sha256_hex(b"out"), "tolerance": "z",
        }
        expect_fail(validate_evidence_record(bad, validator, "."), "reproduced with deterministic=false")

        bad = _base_record("machine_checked")
        bad["synthetic"] = True
        bad["attestation"]["kind"] = "external_attestation"
        expect_fail(validate_evidence_record(bad, validator, "."), "synthetic with external attestation")
        return "4 illegal upgrades rejected"
    run("level gates (negative)", check_negative)

    # 6. snapshot
    def check_snapshot() -> str:
        payload = {"answer": 42, "nested": {"b": 1, "a": [1, 2, 3]}}
        snapshot = {
            "$schema": "https://github.com/yimeng2026/evidence-schema/blob/main/schemas/evidence-snapshot.schema.json",
            "schemaVersion": SCHEMA_VERSION,
            "snapshotType": "evidence_snapshot",
            "id": "ST-SNAP-1",
            "source": "fixture",
            "generatedAt": "2026-01-01T00:00:00Z",
            "payloadSha256": sha256_hex(canonical_json(payload).encode()),
            "canonicalization": "JCS",
            "note": "fixture snapshot for hash verification",
            "records": [{
                "id": "R-1", "path": "fixture.txt", "sha256": sha256_hex(b"fixture bytes"),
                "bytes": len(b"fixture bytes"), "mediaType": "text/plain",
            }],
            "payload": payload,
        }
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "fixture.txt"), "wb") as handle:
                handle.write(b"fixture bytes")
            errors = validate_snapshot(snapshot, validator, tmp)
            expect(errors, "valid snapshot")
            snapshot["payload"]["answer"] = 43
            expect_fail(validate_snapshot(snapshot, validator, tmp), "tampered payload")
        return "JCS hash verified, tamper detected"
    run("snapshot hash", check_snapshot)

    # 7. upstream table
    def check_upstream() -> str:
        good = "\n".join([
            "| 项目 | 许可证 | 固定提交 | 实际读取 | 采用方式与边界 |",
            "|---|---|---|---|---|",
            "| [demo](https://github.com/example/demo) | MIT | 0123456789abcdef | README | 只采用格式定义，不复制实现。 |",
        ])
        expect(validate_upstream_markdown(good), "valid upstream table")
        bad = good.replace("MIT", "Proprietary-Do-Whatever")
        expect_fail(validate_upstream_markdown(bad), "bad SPDX")
        bad = good.replace("0123456789abcdef", "latest")
        expect_fail(validate_upstream_markdown(bad), "unpinned commit")
        return "required columns, SPDX, commit pinning enforced"
    run("UPSTREAM.md table", check_upstream)

    # 8. policy block
    def check_policy() -> str:
        text = "\n".join([
            "-- ╔══════════════════════════════════════════════════════════════╗",
            "-- ║ 千界花园策略块 — example_theorem",
            "-- ║ 问题：prove one plus one equals two",
            "-- ║ 策略：use norm_num after unfolding",
            "-- ║ 引理需求：Nat.add_comm, Nat.add_assoc",
            "-- ║ 策略需求：norm_num, simp",
            "-- ║ 置信度：★★★★☆ (0.8)",
            "-- ║ 数值验证：decide true",
            "-- ║ 已知结果：Peano arithmetic",
            "-- ║ PFE PIPELINE：unit-check",
            "-- ╚══════════════════════════════════════════════════════════════╝",
        ])
        expect(validate_policy_text(text, validator, "Example.lean"), "valid policy block")
        broken = text.replace("-- ║ 数值验证：decide true\n", "")
        expect_fail(validate_policy_text(broken, validator, "Broken.lean"), "missing numerical verification")
        return "8 elements required, comment syntax parsed"
    run("policy block", check_policy)

    # 9. six-dimension review
    def check_review() -> str:
        review = {
            "$schema": "https://github.com/yimeng2026/evidence-schema/blob/main/schemas/six-dimension-review.schema.json",
            "schemaVersion": SCHEMA_VERSION,
            "reviewId": "RV-1",
            "subject": "fixture",
            "reviewer": "selftest",
            "at": "2026-01-01T00:00:00Z",
            "dimensions": {
                name: {"score": 3, "strengths": ["has a traceable fragment"], "gaps": ["not independently reproduced"], "evidenceRefs": ["SRC-1"]}
                for name in DIMENSIONS
            },
            "overall": {"verdict": "minor_revision", "summary": "fixture review with all dimensions evidenced"},
        }
        expect(validate_review(review, validator), "valid review")
        bad = json.loads(json.dumps(review))
        bad["overall"]["verdict"] = "accept"
        bad["dimensions"]["mathematics"]["score"] = 2
        expect_fail(validate_review(bad, validator), "accept with low mathematics")
        return "six dimensions, anchors and verdict rules enforced"
    run("six-dimension review", check_review)

    # 10. mapping coverage and hard boundaries
    def check_mapping() -> str:
        data = load_json(os.path.join(REPO_ROOT, "mappings", "formats.json"))
        expect(validate_mapping(data, validator), "mapping table")
        ids = [item["id"] for item in data["formats"]]
        assert sorted(ids) == sorted(FORMAT_IDS) and len(ids) == len(FORMAT_IDS), "mapping must cover every known format exactly once"
        low_fidelity = [item for item in data["formats"] if any(m["target"]["kind"] == "unmapped" for m in item["mappings"])]
        assert low_fidelity, "expected at least one low-fidelity format with unmapped terms"
        assert all(item.get("hardBoundaries") and item.get("metadataGaps") for item in low_fidelity), \
            "low-fidelity formats must declare hard boundaries and metadata gaps"
        # negative: a native status label must never be upgraded to externally_validated
        bad = json.loads(json.dumps(data))
        hits = 0
        for item in bad["formats"]:
            for mapping in item["mappings"]:
                if "domain_validated" in mapping["native"].lower():
                    mapping["target"]["value"] = "externally_validated"
                    hits += 1
        assert hits > 0, "expected a DOMAIN_VALIDATED row to mutate"
        expect_fail(validate_mapping(bad, validator), "DOMAIN_VALIDATED must not upgrade to externally_validated")
        # negative: dropping a format breaks coverage
        bad = json.loads(json.dumps(data))
        bad["formats"] = bad["formats"][1:]
        expect_fail(validate_mapping(bad, validator), "mapping with a missing format")
        # negative: exact level mapping under a different name
        bad = json.loads(json.dumps(data))
        for item in bad["formats"]:
            for mapping in item["mappings"]:
                if mapping["native"] == "CONJECTURE":
                    mapping["fidelity"] = "exact"
        expect_fail(validate_mapping(bad, validator), "exact level mapping requires identical names")
        return "%d formats covered (%d/%d business repos); no illegal cross-dimension or forbidden level mapping; hard boundaries declared" % (
            len(ids), len(ids), len(FORMAT_IDS))
    run("format mapping", check_mapping)

    # 11. evidence-record 新规则：untested 缺口说明 + locator 必须是 URI
    def check_record_hardening() -> str:
        # positive: untested 配 gapExplanation
        base = _base_record("generated")
        base["claims"] = [{
            "id": "C1", "text": "fixture claim",
            "status": "untested", "evidenceRefs": ["SRC-1"],
            "gapExplanation": "unit-test fixture，未真实执行",
        }]
        expect(validate_evidence_record(base, validator, "."), "untested with gapExplanation")
        # negative: untested 缺 gapExplanation
        bad = json.loads(json.dumps(base))
        bad["claims"] = [{"id": "C1", "text": "fixture", "status": "untested", "evidenceRefs": ["SRC-1"]}]
        expect_fail(validate_evidence_record(bad, validator, "."), "untested without gapExplanation")
        # negative: locator 无 scheme（纯自由文本）
        bad = json.loads(json.dumps(base))
        bad["sources"] = [{"label": "笔记", "locator": "garden-ecosystem README", "tier": "unknown"}]
        expect_fail(validate_evidence_record(bad, validator, "."), "locator without URI scheme")
        return "untested 缺口说明 + locator URI 硬约束"
    run("evidence-record hardening", check_record_hardening)

    # 12. synthesis-incompleteness schema 集成 + 门禁
    def check_synthesis() -> str:
        # positive: pass + machine_checked（上限 pass=4 / machine_checked=2）
        ok = {
            "id": "ST-SYN-OK", "claim": "fixture bridge", "ontClass": "metric",
            "judgmentState": "pass_with_addendum", "evidenceLevel": "machine_checked",
            "synthetic": True,
            "certificate": {"residues": ["x"], "authorHandoff": "A", "recipientHandoff": "R", "receiptConfirmed": True},
        }
        expect(validate_payload(ok, "synthesis", validator, "."), "valid synthesis")
        # negative: judgmentState=pass 却 externally_validated（上限 numerically_reproduced）
        bad = json.loads(json.dumps(ok))
        bad["evidenceLevel"] = "externally_validated"
        bad["judgmentState"] = "pass"
        expect_fail(validate_payload(bad, "synthesis", validator, "."), "evidenceLevel exceeds judgmentState cap")
        return "SID schema + 证据级/判定态门禁"
    run("synthesis-incompleteness", check_synthesis)

    # 13. reference-positive schema 集成 + current_level enum（schema 原生，2.0.0 breaking）
    def check_reference_positive() -> str:
        ok = {
            "schemaVersion": "2.0.0",
            "registry": "ref-pos", "audit_date": "2026-11-27", "doctrine": "SID",
            "cases": [{
                "id": "RP-OK", "kind": "reference_positive", "title": "A Good Paper",
                "doi": "10.1038/s41586-026-11205-z", "current_level": "machine_checked",
                "evidence_structure": [{
                    "criterion": "c", "what_they_did": "x",
                    "why_it_matters": "y", "verified_from": "primary_api",
                }],
                "conflict_flags": [], "open_verification_items": [],
                "non_goals": [], "provenance": {"type": "api"},
            }],
        }
        expect(validate_payload(ok, "reference-positive", validator, "."), "valid ref-positive")
        # negative: current_level 非法 — 现在由 schema 原生拦截（$ref evidence-level#/$defs/level）
        bad = json.loads(json.dumps(ok))
        bad["cases"][0]["current_level"] = "verified"
        expect_fail(validate_payload(bad, "reference-positive", validator, "."), "current_level not in five-level scale")
        # negative: 重复 id
        bad = json.loads(json.dumps(ok))
        bad["cases"].append(json.loads(json.dumps(bad["cases"][0])))
        expect_fail(validate_payload(bad, "reference-positive", validator, "."), "duplicate case id")
        return "reference-positive schema 2.0.0 + current_level enum + case id 唯一"
    run("reference-positive", check_reference_positive)

    # 14. model-claim schema 集成 + NOT_VERIFIED 缺口说明
    def check_model_claim() -> str:
        ok = {
            "id": "m1", "product": "fixture-model",
            "claims": [{"text": "fixture claim"}],
            "anchors": [{
                "kind": "url", "value": "https://example.com/fixture",
                "verified": None,
                "gapExplanation": "本轮未核验：网络不可达 + 锚点图谱尚未登记",
            }],
        }
        expect(validate_payload(ok, "model-claim", validator, "."), "valid model-claim")
        # negative: verified=null 没 gapExplanation
        bad = json.loads(json.dumps(ok))
        del bad["anchors"][0]["gapExplanation"]
        expect_fail(validate_payload(bad, "model-claim", validator, "."), "NOT_VERIFIED without gap explanation")
        return "model-claim schema + NOT_VERIFIED 缺口说明"
    run("model-claim", check_model_claim)

    # 16. heng-evidence/v0：双端一致性 R1/R2 + 分歧冲突单 R3 + REFUTED 证据义务 R4 + 三态一致 R5
    def check_heng_evidence() -> str:
        H64 = "a" * 64
        ok = {
            "schema": "heng-evidence/v0", "unit": "add_zero",
            "statement_fp": H64, "status": "VERIFIED_DUAL_KERNEL",
            "conflicts": [],
            "lean": {"file": "add_zero.lean", "rc": 0},
            "agda": {"file": "add_zero.agda", "rc": 0, "status": "CHECKED_PASS"},
            "attack": {"found": False},
            "evidence": {"method": "formal_proof", "source": "local_self",
                         "ceiling": "machine_checked"},
            "r4_disclaimer": "flag is a triage request, not a verdict of misconduct",
        }
        expect(validate_payload(ok, "heng-evidence", validator, "."), "valid dual-kernel")
        # R1 负例：声称双内核但 agda 实际失败
        b1 = json.loads(json.dumps(ok))
        b1["agda"] = {"file": "x.agda", "rc": 42, "status": "CHECKED_FAIL"}
        expect_fail(validate_payload(b1, "heng-evidence", validator, "."),
                    "R1 dual claim without agda pass")
        # R4 负例：REFUTED 缺 shrink/boundary
        b2 = json.loads(json.dumps(ok))
        b2["status"] = "REFUTED"
        b2["attack"] = {"found": True, "n": 0}
        expect_fail(validate_payload(b2, "heng-evidence", validator, "."),
                    "R4 REFUTED without shrink/boundary")
        # R4 负例：收窄候选被原地转正 proven=true
        b3 = json.loads(json.dumps(b2))
        b3["shrink"] = {"minimal_within_coverage": 0}
        b3["boundary"] = {"kind": "NARROW_CANDIDATE", "proven": True}
        expect_fail(validate_payload(b3, "heng-evidence", validator, "."),
                    "R4 narrowed candidate proven=true forbidden")
        # R4 正例：REFUTED 完整证据义务（真实 bad_claim 形态）
        b4 = json.loads(json.dumps(b3))
        b4["boundary"] = {"kind": "NARROW_CANDIDATE", "proven": False}
        b4["lean"] = {"file": "bad_claim.lean", "rc": 1}
        b4["agda"] = {"file": "bad_claim.agda", "rc": 42, "status": "CHECKED_FAIL"}
        expect(validate_payload(b4, "heng-evidence", validator, "."), "valid refuted record")
        # R5 负例：CHECKED_PASS 配 rc≠0（三态与退出码脱钩=伪造面）
        b5 = json.loads(json.dumps(ok))
        b5["agda"] = {"file": "x.agda", "rc": 1, "status": "CHECKED_PASS"}
        expect_fail(validate_payload(b5, "heng-evidence", validator, "."),
                    "R5 CHECKED_PASS with rc!=0")
        # R3 负例：KERNEL_DISAGREEMENT 无 HARD cross-kernel 冲突单
        b6 = json.loads(json.dumps(ok))
        b6["status"] = "KERNEL_DISAGREEMENT"
        b6["lean"] = {"file": "x.lean", "rc": 0}
        b6["agda"] = {"file": "x.agda", "rc": 42, "status": "CHECKED_FAIL"}
        expect_fail(validate_payload(b6, "heng-evidence", validator, "."),
                    "R3 disagreement without conflict ticket")
        # 结构负例：r4_disclaimer 缺失（制度句必须逐字在场）
        b7 = json.loads(json.dumps(ok))
        del b7["r4_disclaimer"]
        expect_fail(validate_payload(b7, "heng-evidence", validator, "."),
                    "structural: missing r4_disclaimer")
        # R2 负例：agda 明明过了却报单内核状态（掩盖证据）
        b8 = json.loads(json.dumps(ok))
        b8["status"] = "VERIFIED_FORMAL_LOCAL"
        expect_fail(validate_payload(b8, "heng-evidence", validator, "."),
                    "R2 hiding agda pass behind single-kernel status")
        # ---- R6：全域核口径（heng/src/smt.py，阶段二B）----
        G_CH = {"closed_form": {"verdict": "UNIVERSAL"},
                "z3": {"verdict": "UNIVERSAL", "detail": "UNSAT(无反例)"},
                "brute": {"verdict": "UNIVERSAL", "bound": 1}}
        # 正例：全域无反例，三通道一致
        g1 = json.loads(json.dumps(ok))
        g1["attack_global"] = {"verdict": "NO_COUNTEREXAMPLE_GLOBAL",
                               "scope": "linear_nat_over_N", "agree": True,
                               "channels": G_CH, "provable_scan_bound": 1,
                               "note": "旧 attack 的 coverage=[0,12] 记录保留不改"}
        expect(validate_payload(g1, "heng-evidence", validator, "."),
               "R6 valid global-universal record")
        # 正例：全域反例带可复核见证（真实 bad_claim 形态）
        g2 = json.loads(json.dumps(b4))
        g2["attack_global"] = {"verdict": "COUNTEREXAMPLE_GLOBAL",
                               "scope": "linear_nat_over_N", "agree": True,
                               "channels": {"closed_form": {"verdict": "CE"},
                                            "z3": {"verdict": "CE",
                                                   "detail": "SAT + 按和收紧至最小（s=0）"},
                                            "brute": {"verdict": "CE", "bound": 1}},
                               "minimal_point": {"n": 0}, "minimal_sum": 0,
                               "provable_scan_bound": 1}
        expect(validate_payload(g2, "heng-evidence", validator, "."),
               "R6 valid global counterexample with witness")
        # 负例：声称全域无反例但通道不一致
        g3 = json.loads(json.dumps(g1))
        g3["attack_global"]["agree"] = False
        expect_fail(validate_payload(g3, "heng-evidence", validator, "."),
                    "R6 global-universal claim with disagreeing channels")
        # 负例：旧核已找到反例，全域核却说没有（跨口径矛盾）
        g4 = json.loads(json.dumps(g1))
        g4["attack"] = {"found": True, "n": 3, "coverage": [0, 12]}
        expect_fail(validate_payload(g4, "heng-evidence", validator, "."),
                    "R6 attack.found contradicts global-universal verdict")
        # 负例：全域反例声称无见证点（结构层 required 也必须拦住）
        g5 = json.loads(json.dumps(g2))
        del g5["attack_global"]["minimal_point"]
        expect_fail(validate_payload(g5, "heng-evidence", validator, "."),
                    "R6/global-CE without minimal_point")
        # 负例：片段外单元被记成 agree=true（把未判定冒充一致通过）
        g6 = json.loads(json.dumps(ok))
        g6["attack_global"] = {"verdict": "NOT_APPLICABLE",
                               "scope": "out_of_fragment", "agree": True,
                               "why": "含 converges 语义谓词"}
        expect_fail(validate_payload(g6, "heng-evidence", validator, "."),
                    "R6 NOT_APPLICABLE must not claim agreement")
        # 负例：z3 缺席却不写原因（静默降级）
        g7 = json.loads(json.dumps(g1))
        g7["attack_global"]["channels"]["z3"] = {"verdict": "NOT_VERIFIED"}
        expect_fail(validate_payload(g7, "heng-evidence", validator, "."),
                    "R6 z3 absent without declared reason")
        # 正例：语义谓词单元如实 NOT_APPLICABLE（无 agree、无见证）
        g8 = json.loads(json.dumps(ok))
        g8["attack_global"] = {"verdict": "NOT_APPLICABLE",
                               "scope": "out_of_fragment",
                               "why": "陈述含 converges/holds，不在线性 Nat 片段内"}
        expect(validate_payload(g8, "heng-evidence", validator, "."),
               "R6 honest NOT_APPLICABLE for out-of-fragment unit")
        return ("heng-evidence/v0 R1-R6 + 结构层，17 案例（4 正 13 负）")
    run("heng-evidence", check_heng_evidence)

    # 15. detect_kind 自动识别新格式
    def check_detect_new_kinds() -> str:
        syn = {"id": "x", "claim": "y", "ontClass": "metric", "judgmentState": "pass",
               "evidenceLevel": "executed", "synthetic": True}
        assert detect_kind(syn) == "synthesis"
        refp = {"registry": "x", "cases": [{"id": "RP-001"}],
                "audit_date": "2026-11-27", "doctrine": "SID"}
        assert detect_kind(refp) == "reference-positive"
        mc = {"id": "m1", "product": "p", "claims": [{"text": "t"}]}
        assert detect_kind(mc) == "model-claim"
        heng = {"schema": "heng-evidence/v0", "unit": "u", "statement_fp": "b" * 64,
                "status": "UNPROVEN"}
        assert detect_kind(heng) == "heng-evidence"
        return "four new kinds auto-detected"
    run("detect_kind for new schemas", check_detect_new_kinds)

    print("== evidence-schema selftest ==")
    for line in lines:
        print(line)
    print("SUMMARY %d/%d checks passed" % (checks - failures, checks))
    return 0 if failures == 0 else 1


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="evidence-schema",
        description="Validate evidence files against the yimeng2026 evidence schemas. Zero dependencies.",
    )
    parser.add_argument("--version", action="version", version="evidence-schema " + VERSION)
    parser.add_argument("--schema-dir", default=DEFAULT_SCHEMA_DIR, help=argparse.SUPPRESS)
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--color", action="store_true", help="colorize terminal output")
    parser.add_argument("--quiet", action="store_true", help="only print the summary")
    sub = parser.add_subparsers(dest="command")

    check = sub.add_parser("check", help="validate evidence files")
    check.add_argument("files", nargs="+")
    check.add_argument("--schema", choices=sorted(KIND_LABELS), help="force a schema instead of auto-detection")

    repo = sub.add_parser("check-repo", help="scan a repository for evidence files")
    repo.add_argument("path")
    repo.add_argument("--all-json", action="store_true", help="also inspect JSON files without a $schema")
    repo.add_argument("--policy", action="store_true", help="also scan source files for policy blocks")
    repo.add_argument("--schema", choices=sorted(KIND_LABELS), help="force a schema for JSON files")

    github = sub.add_parser("check-github", help="validate evidence files in a GitHub repo")
    github.add_argument("repo", help="OWNER/REPO[@REF]")
    github.add_argument("--path", default="", help="file or directory inside the repo")
    github.add_argument("--schema", choices=sorted(KIND_LABELS), help="force a schema for JSON files")

    snapshot = sub.add_parser("snapshot", help="verify snapshots")
    snapshot.add_argument("files", nargs="+")
    snapshot.add_argument("--no-files", action="store_true", help="do not verify referenced local files")

    upstream = sub.add_parser("upstream", help="validate UPSTREAM.md tables")
    upstream.add_argument("files", nargs="+")
    upstream.add_argument("--json-file", help="also validate a machine-readable registry")

    policy = sub.add_parser("policy-block", help="validate policy blocks in source files")
    policy.add_argument("files", nargs="+")

    sub.add_parser("levels", help="print the five-level scale")

    mapping = sub.add_parser("map", help="inspect the ecosystem format mapping table (7 formats)")
    mapping.add_argument("format", help="format id or a substring")
    mapping.add_argument("native", nargs="?", default="", help="filter by native term")

    sub.add_parser("selftest", help="run the built-in conformance suite")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "command", None):
        parser.print_help()
        return 2
    validator = SchemaValidator(args.schema_dir)
    commands = {
        "check": cmd_check,
        "check-repo": cmd_check_repo,
        "check-github": cmd_check_github,
        "snapshot": cmd_snapshot,
        "upstream": cmd_upstream,
        "policy-block": cmd_policy,
        "levels": cmd_levels,
        "map": cmd_map,
    }
    if args.command == "selftest":
        return selftest(validator)
    handler = commands.get(args.command)
    if handler is None:
        parser.print_help()
        return 2
    try:
        return handler(args, validator)
    except EvidenceError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
