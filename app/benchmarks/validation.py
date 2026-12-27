"""Strict validation of package file format 1 (spec 5.1).

Pure functions over plain Python values. Every problem is reported as a
:class:`ValidationIssue` carrying a JSON path (or a line number when the
source is JSONL/CSV) and a stable code, so callers can return all errors
at once instead of failing on the first one.
"""

import json
import math
import re
from dataclasses import dataclass, field
from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError

OUTPUT_FORMATS = ("text", "number", "boolean", "json", "scores")
# Operations attested by the contract example and the reference packages.
# The full op catalogue belongs to the scoring lot (03).
RULE_OPTIONS: dict[str, tuple[str, ...]] = {
    "abs_tol": ("tolerance",),
    "exact": (),
    "normalized": (),
}
SLUG_RE = re.compile(r"^[a-z0-9-]+$")
PACKAGE_FIELDS = {
    "schema_version",
    "slug",
    "version",
    "kind",
    "system_prompt",
    "output_format",
    "pass_threshold",
    "rules",
    "cases",
    "description",
    "tags",
    "provenance",
    "output_schema",
}
CASE_FIELDS = {"id", "input", "expected"}
RULE_COMMON_FIELDS = {"id", "op", "pointer", "weight", "required"}


@dataclass(frozen=True)
class ValidationIssue:
    path: str
    code: str
    message: str

    def to_dict(self) -> dict[str, str]:
        return {"path": self.path, "code": self.code, "message": self.message}


@dataclass
class ValidationResult:
    errors: list[ValidationIssue] = field(default_factory=list)
    warnings: list[ValidationIssue] = field(default_factory=list)

    @property
    def valid(self) -> bool:
        return not self.errors

    def error(self, path: str, code: str, message: str) -> None:
        self.errors.append(ValidationIssue(path, code, message))

    def warning(self, path: str, code: str, message: str) -> None:
        self.warnings.append(ValidationIssue(path, code, message))


# --- strict JSON parsing -------------------------------------------------


class _DuplicateKeyError(ValueError):
    pass


class _NonFiniteConstantError(ValueError):
    pass


def _no_duplicate_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    for key, value in pairs:
        if key in obj:
            raise _DuplicateKeyError(f"duplicate key: {key!r}")
        obj[key] = value
    return obj


def _reject_constant(name: str) -> Any:
    raise _NonFiniteConstantError(f"non-finite constant: {name}")


def parse_json_strict(text: str) -> tuple[Any, ValidationIssue | None]:
    """Parse JSON rejecting duplicate keys and non-finite constants."""
    try:
        return json.loads(
            text,
            object_pairs_hook=_no_duplicate_object,
            parse_constant=_reject_constant,
        ), None
    except _DuplicateKeyError as exc:
        return None, ValidationIssue("$", "duplicate_key", str(exc))
    except _NonFiniteConstantError as exc:
        return None, ValidationIssue("$", "non_finite", str(exc))
    except json.JSONDecodeError as exc:
        return None, ValidationIssue("$", "invalid_json", str(exc))


# --- helpers --------------------------------------------------------------


def is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _check_finite(value: Any, path: str, result: ValidationResult) -> None:
    if isinstance(value, float) and not math.isfinite(value):
        result.error(path, "non_finite", "non-finite number")
    elif isinstance(value, dict):
        for key, item in value.items():
            _check_finite(item, f"{path}.{key}", result)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            _check_finite(item, f"{path}[{index}]", result)


def _split_pointer(pointer: str) -> list[str] | None:
    """Split a JSON Pointer into unescaped segments, or None if malformed."""
    if pointer == "":
        return []
    if not pointer.startswith("/"):
        return None
    segments: list[str] = []
    for raw in pointer[1:].split("/"):
        if re.search(r"~(?![01])", raw):
            return None
        segments.append(raw.replace("~1", "/").replace("~0", "~"))
    return segments


def _pointer_resolves(expected: Any, segments: list[str]) -> bool:
    current = expected
    for segment in segments:
        if isinstance(current, dict):
            if segment not in current:
                return False
            current = current[segment]
        elif isinstance(current, list):
            if not segment.isdigit() or (len(segment) > 1 and segment.startswith("0")):
                return False
            index = int(segment)
            if index >= len(current):
                return False
            current = current[index]
        else:
            return False
    return True


def _check_remote_refs(schema: Any, path: str, result: ValidationResult) -> None:
    """Reject any JSON Schema reference that could be resolved remotely."""
    if isinstance(schema, dict):
        for key, value in schema.items():
            if key in ("$ref", "$dynamicRef"):
                if not isinstance(value, str) or not value.startswith("#"):
                    result.error(
                        f"{path}.{key}",
                        "remote_ref",
                        "only local JSON Schema references (#/...) are allowed",
                    )
            elif (
                key == "$id"
                and isinstance(value, str)
                and re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", value)
            ):
                result.error(
                    f"{path}.$id", "remote_ref", "schema base identifiers must not be remote URIs"
                )
            _check_remote_refs(value, f"{path}.{key}", result)
    elif isinstance(schema, list):
        for index, item in enumerate(schema):
            _check_remote_refs(item, f"{path}[{index}]", result)


def _validate_output_schema(package: dict[str, Any], result: ValidationResult) -> None:
    fmt = package.get("output_format")
    has_schema = "output_schema" in package
    if fmt in ("json", "scores"):
        if not has_schema:
            result.error(
                "output_schema",
                "missing_field",
                "output_schema is required for json and scores formats",
            )
            return
    elif has_schema:
        result.error(
            "output_schema",
            "unexpected_field",
            "output_schema is only allowed for json and scores formats",
        )
        return
    if not has_schema:
        return
    schema = package["output_schema"]
    if not isinstance(schema, (dict, bool)):
        result.error("output_schema", "invalid_type", "output_schema must be a JSON Schema object")
        return
    if isinstance(schema, dict):
        before = len(result.errors)
        _check_remote_refs(schema, "output_schema", result)
        if len(result.errors) != before:
            # Never instantiate a validator for a schema with remote
            # references: it would attempt to resolve them over the network.
            return
    try:
        Draft202012Validator.check_schema(schema)
    except SchemaError as exc:
        result.error("output_schema", "invalid_schema", exc.message)
        return
    # The $ref pre-scan guarantees no remote resolution can be attempted;
    # local references resolve inside the document itself.
    validator = Draft202012Validator(schema)
    for index, case in enumerate(package.get("cases") or []):
        if isinstance(case, dict) and "expected" in case:
            for error in validator.iter_errors(case["expected"]):
                location = ".".join(str(part) for part in error.absolute_path)
                path = f"cases[{index}].expected" + (f".{location}" if location else "")
                result.error(path, "schema_mismatch", error.message)


def validate_cases(
    cases: Any, *, max_cases: int = 10_000, output_format: str | None = None
) -> ValidationResult:
    """Validate a bare cases list (draft dataset publication)."""
    result = ValidationResult()
    _check_finite(cases, "cases", result)
    _validate_cases({"cases": cases, "output_format": output_format}, result, max_cases)
    return result


def _validate_cases(package: dict[str, Any], result: ValidationResult, max_cases: int) -> None:
    cases = package.get("cases")
    if not isinstance(cases, list):
        result.error("cases", "invalid_type", "cases must be an array")
        return
    if not cases:
        result.error("cases", "empty_cases", "cases must contain at least one case")
    if len(cases) > max_cases:
        result.error("cases", "too_many_cases", f"at most {max_cases} cases are allowed")
    fmt = package.get("output_format")
    seen_ids: set[str] = set()
    seen_contents: set[bytes] = set()
    for index, case in enumerate(cases):
        path = f"cases[{index}]"
        if not isinstance(case, dict):
            result.error(path, "invalid_type", "each case must be an object")
            continue
        for key in case:
            if key not in CASE_FIELDS:
                result.error(f"{path}.{key}", "unknown_field", f"unknown case field: {key}")
        if "id" not in case:
            result.error(f"{path}.id", "missing_field", "case id is required")
        elif not isinstance(case["id"], str) or not case["id"]:
            result.error(f"{path}.id", "invalid_type", "case id must be a non-empty string")
        elif case["id"] in seen_ids:
            result.error(f"{path}.id", "duplicate_case_id", f"duplicate case id: {case['id']}")
        else:
            seen_ids.add(case["id"])
        if "input" not in case:
            result.error(f"{path}.input", "missing_field", "case input is required")
        elif not isinstance(case["input"], str) or case["input"] == "":
            result.error(f"{path}.input", "invalid_input", "case input must be a non-empty string")
        if "expected" not in case:
            result.error(f"{path}.expected", "missing_field", "expected is required (V1)")
        elif fmt == "text" and not isinstance(case["expected"], str):
            result.error(
                f"{path}.expected", "invalid_type", "expected must be a string for text format"
            )
        elif fmt == "number" and not is_number(case["expected"]):
            result.error(f"{path}.expected", "invalid_type", "expected must be a finite number")
        elif fmt == "boolean" and not isinstance(case["expected"], bool):
            result.error(f"{path}.expected", "invalid_type", "expected must be a boolean")
        elif fmt == "scores" and not isinstance(case["expected"], dict):
            result.error(
                f"{path}.expected", "invalid_type", "expected must be an object for scores format"
            )
        if "id" in case and "input" in case and "expected" in case:
            from app.benchmarks.canonical import canonical_bytes

            try:
                key = canonical_bytes({"input": case["input"], "expected": case["expected"]})
            except ValueError:
                # Non-finite value: already reported by the finite check.
                continue
            if key in seen_contents:
                result.warning(path, "duplicate_content", "duplicate case content (kept as-is)")
            else:
                seen_contents.add(key)


def _validate_rules(package: dict[str, Any], result: ValidationResult) -> None:
    rules = package.get("rules")
    if not isinstance(rules, list):
        result.error("rules", "invalid_type", "rules must be an array")
        return
    if not rules:
        result.error("rules", "empty_rules", "rules must contain at least one rule")
    seen_ids: set[str] = set()
    cases = package.get("cases") if isinstance(package.get("cases"), list) else []
    for index, rule in enumerate(rules):
        path = f"rules[{index}]"
        if not isinstance(rule, dict):
            result.error(path, "invalid_type", "each rule must be an object")
            continue
        if "id" not in rule:
            result.error(f"{path}.id", "missing_field", "rule id is required")
        elif not isinstance(rule["id"], str) or not rule["id"]:
            result.error(f"{path}.id", "invalid_type", "rule id must be a non-empty string")
        elif rule["id"] in seen_ids:
            result.error(f"{path}.id", "duplicate_rule_id", f"duplicate rule id: {rule['id']}")
        else:
            seen_ids.add(rule["id"])
        op = rule.get("op")
        if op not in RULE_OPTIONS:
            result.error(f"{path}.op", "unknown_op", f"unknown rule op: {op!r}")
        pointer = rule.get("pointer")
        segments: list[str] | None = None
        if not isinstance(pointer, str):
            result.error(f"{path}.pointer", "invalid_type", "rule pointer must be a string")
        else:
            segments = _split_pointer(pointer)
            if segments is None:
                result.error(
                    f"{path}.pointer", "invalid_pointer", f"invalid JSON Pointer: {pointer!r}"
                )
        if not is_number(rule.get("weight")) or rule["weight"] <= 0:
            result.error(
                f"{path}.weight", "invalid_weight", "rule weight must be strictly positive"
            )
        if not isinstance(rule.get("required"), bool):
            result.error(f"{path}.required", "invalid_type", "rule required must be a boolean")
        if op in RULE_OPTIONS:
            for key in rule:
                if key not in RULE_COMMON_FIELDS and key not in RULE_OPTIONS[op]:
                    result.error(
                        f"{path}.{key}", "unknown_option", f"unknown option for op {op}: {key}"
                    )
            if op == "abs_tol" and (not is_number(rule.get("tolerance")) or rule["tolerance"] < 0):
                result.error(
                    f"{path}.tolerance",
                    "invalid_tolerance",
                    "abs_tol tolerance must be a finite number >= 0",
                )
        if segments is not None:
            for case_index, case in enumerate(cases):
                if (
                    isinstance(case, dict)
                    and "expected" in case
                    and not _pointer_resolves(case["expected"], segments)
                ):
                    result.error(
                        f"{path}.pointer",
                        "pointer_not_resolvable",
                        f"pointer does not resolve in cases[{case_index}].expected",
                    )


def validate_package(package: Any, *, max_cases: int = 10_000) -> ValidationResult:
    """Validate a complete package document (format 1)."""
    result = ValidationResult()
    if not isinstance(package, dict):
        result.error("$", "invalid_type", "package must be a JSON object")
        return result
    _check_finite(package, "$", result)
    for key in package:
        if key not in PACKAGE_FIELDS:
            result.error(str(key), "unknown_field", f"unknown package field: {key}")
    if package.get("schema_version") != 1 or not is_int(package.get("schema_version")):
        result.error(
            "schema_version", "invalid_schema_version", "schema_version must be the integer 1"
        )
    slug = package.get("slug")
    if not isinstance(slug, str) or not SLUG_RE.match(slug):
        result.error("slug", "invalid_slug", "slug must match [a-z0-9-]+")
    if not is_int(package.get("version")) or package["version"] < 1:
        result.error("version", "invalid_version", "version must be a positive integer")
    if package.get("kind") != "task":
        result.error("kind", "invalid_kind", 'kind must be "task"')
    if not isinstance(package.get("system_prompt"), str):
        result.error("system_prompt", "invalid_type", "system_prompt must be a string")
    if package.get("output_format") not in OUTPUT_FORMATS:
        result.error(
            "output_format",
            "invalid_output_format",
            f"output_format must be one of: {', '.join(OUTPUT_FORMATS)}",
        )
    threshold = package.get("pass_threshold")
    if not is_number(threshold) or not 0 <= threshold <= 1:
        result.error("pass_threshold", "invalid_threshold", "pass_threshold must be in [0, 1]")
    if "description" in package and not isinstance(package["description"], str):
        result.error("description", "invalid_type", "description must be a string")
    if "tags" in package and (
        not isinstance(package["tags"], list)
        or not all(isinstance(t, str) for t in package["tags"])
    ):
        result.error("tags", "invalid_type", "tags must be an array of strings")
    if "provenance" in package and not isinstance(package["provenance"], dict):
        result.error("provenance", "invalid_type", "provenance must be an object")
    _validate_cases(package, result, max_cases)
    _validate_rules(package, result)
    _validate_output_schema(package, result)
    return result
