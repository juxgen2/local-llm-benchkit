"""Parse package sources (JSON, JSONL, CSV) into a package document.

Parsers only normalise shape; semantic validation is delegated to
:func:`app.benchmarks.validation.validate_package`. All parsing is strict:
UTF-8 only, duplicate JSON keys and non-finite constants rejected.
JSONL carries ``expected`` as a native JSON value; CSV carries
``expected_json`` as a serialised JSON string in each cell.
"""

import csv
import io
from dataclasses import dataclass, field
from typing import Any

from app.benchmarks.validation import ValidationIssue, parse_json_strict

FORMATS = ("json", "jsonl", "csv")
COMMON_FIELDS = (
    "slug",
    "version",
    "kind",
    "system_prompt",
    "output_format",
    "pass_threshold",
    "rules",
    "output_schema",
    "description",
    "tags",
    "provenance",
)


@dataclass
class ParseResult:
    package: dict[str, Any] | None = None
    errors: list[ValidationIssue] = field(default_factory=list)

    @property
    def valid(self) -> bool:
        return not self.errors


def detect_format(filename: str | None, content_type: str | None) -> str | None:
    name = (filename or "").lower()
    if name.endswith(".jsonl"):
        return "jsonl"
    if name.endswith(".csv"):
        return "csv"
    if name.endswith(".json"):
        return "json"
    ctype = (content_type or "").split(";")[0].strip().lower()
    if ctype in ("application/json", "text/json"):
        return "json"
    if ctype in ("text/csv", "application/csv"):
        return "csv"
    if ctype in ("application/x-ndjson", "text/x-ndjson", "application/ndjson"):
        return "jsonl"
    return None


def _decode_utf8(data: bytes) -> tuple[str, ValidationIssue | None]:
    try:
        return data.decode("utf-8"), None
    except UnicodeDecodeError as exc:
        return "", ValidationIssue("$", "invalid_utf8", f"input is not valid UTF-8: {exc}")


def _parse_json_field(raw: Any, path: str, errors: list[ValidationIssue]) -> Any:
    if not isinstance(raw, str):
        errors.append(ValidationIssue(path, "invalid_type", f"{path} must be a JSON string"))
        return None
    value, issue = parse_json_strict(raw)
    if issue is not None:
        errors.append(ValidationIssue(path, issue.code, issue.message))
        return None
    return value


def _build_common(common: dict[str, Any] | None, errors: list[ValidationIssue]) -> dict[str, Any]:
    """Turn assistant-supplied common properties into package fields."""
    if not common:
        errors.append(
            ValidationIssue(
                "common", "missing_common", "JSONL and CSV imports require common properties"
            )
        )
        return {}
    package: dict[str, Any] = {"schema_version": 1, "kind": common.get("kind", "task")}
    for key in ("slug", "system_prompt", "output_format"):
        if key in common:
            package[key] = common[key]
        else:
            errors.append(
                ValidationIssue(key, "missing_field", f"common property {key} is required")
            )
    if "version" in common:
        try:
            package["version"] = (
                int(str(common["version"]), 10)
                if isinstance(common["version"], str)
                else common["version"]
            )
        except ValueError:
            errors.append(
                ValidationIssue("version", "invalid_version", "version must be an integer")
            )
    else:
        errors.append(
            ValidationIssue("version", "missing_field", "common property version is required")
        )
    if "pass_threshold" in common:
        try:
            package["pass_threshold"] = (
                float(str(common["pass_threshold"]))
                if isinstance(common["pass_threshold"], str)
                else common["pass_threshold"]
            )
        except ValueError:
            errors.append(
                ValidationIssue(
                    "pass_threshold", "invalid_threshold", "pass_threshold must be a number"
                )
            )
    else:
        errors.append(
            ValidationIssue(
                "pass_threshold", "missing_field", "common property pass_threshold is required"
            )
        )
    if "rules" in common:
        rules = (
            _parse_json_field(common["rules"], "rules", errors)
            if isinstance(common["rules"], str)
            else common["rules"]
        )
        if rules is not None:
            package["rules"] = rules
    else:
        errors.append(
            ValidationIssue("rules", "missing_field", "common property rules is required")
        )
    if "output_schema" in common and common["output_schema"] not in (None, ""):
        schema = (
            _parse_json_field(common["output_schema"], "output_schema", errors)
            if isinstance(common["output_schema"], str)
            else common["output_schema"]
        )
        if schema is not None:
            package["output_schema"] = schema
    for key in ("description", "tags", "provenance"):
        if key in common and common[key] not in (None, ""):
            value = (
                _parse_json_field(common[key], key, errors)
                if key in ("tags", "provenance") and isinstance(common[key], str)
                else common[key]
            )
            if value is not None:
                package[key] = value
    return package


def _parse_json(data: bytes) -> ParseResult:
    text, issue = _decode_utf8(data)
    if issue is not None:
        return ParseResult(errors=[issue])
    value, issue = parse_json_strict(text)
    if issue is not None:
        return ParseResult(errors=[issue])
    if not isinstance(value, dict):
        return ParseResult(
            errors=[ValidationIssue("$", "invalid_type", "package must be a JSON object")]
        )
    return ParseResult(package=value)


def _parse_jsonl(data: bytes, common: dict[str, Any] | None) -> ParseResult:
    text, issue = _decode_utf8(data)
    if issue is not None:
        return ParseResult(errors=[issue])
    errors: list[ValidationIssue] = []
    cases: list[dict[str, Any]] = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        row, issue = parse_json_strict(line)
        if issue is not None:
            errors.append(ValidationIssue(f"line {line_number}", issue.code, issue.message))
            continue
        if not isinstance(row, dict):
            errors.append(
                ValidationIssue(
                    f"line {line_number}", "invalid_type", "each JSONL line must be an object"
                )
            )
            continue
        for key in row:
            if key not in ("id", "input", "expected", "expected_json"):
                errors.append(
                    ValidationIssue(
                        f"line {line_number}", "unknown_field", f"unknown JSONL field: {key}"
                    )
                )
        case: dict[str, Any] = {}
        for key in ("id", "input"):
            if key not in row:
                errors.append(
                    ValidationIssue(
                        f"line {line_number}", "missing_field", f"JSONL line is missing {key}"
                    )
                )
            else:
                case[key] = row[key]
        if "expected" in row and "expected_json" in row:
            errors.append(
                ValidationIssue(
                    f"line {line_number}",
                    "ambiguous_expected",
                    "use either expected or expected_json, not both",
                )
            )
        elif "expected" in row:
            case["expected"] = row["expected"]
        elif "expected_json" in row:
            parsed = _parse_json_field(row["expected_json"], f"line {line_number}", errors)
            if parsed is not None:
                case["expected"] = parsed
        else:
            errors.append(
                ValidationIssue(
                    f"line {line_number}", "missing_field", "JSONL line is missing expected"
                )
            )
        cases.append(case)
    if errors:
        return ParseResult(errors=errors)
    package = _build_common(common, errors)
    if errors:
        return ParseResult(errors=errors)
    package["cases"] = cases
    return ParseResult(package=package)


def _parse_csv(data: bytes, common: dict[str, Any] | None) -> ParseResult:
    text, issue = _decode_utf8(data)
    if issue is not None:
        return ParseResult(errors=[issue])
    errors: list[ValidationIssue] = []
    try:
        reader = csv.DictReader(io.StringIO(text, newline=""), strict=True)
        if reader.fieldnames is None:
            return ParseResult(
                errors=[ValidationIssue("line 1", "invalid_csv", "CSV header is missing")]
            )
        for required in ("id", "input", "expected_json"):
            if required not in reader.fieldnames:
                errors.append(
                    ValidationIssue(
                        "line 1", "missing_column", f"CSV is missing required column: {required}"
                    )
                )
        for column in reader.fieldnames:
            if column not in ("id", "input", "expected_json"):
                errors.append(
                    ValidationIssue("line 1", "unknown_column", f"unknown CSV column: {column}")
                )
        cases: list[dict[str, Any]] = []
        for row in reader:
            line_number = reader.line_num
            if row is None or all(value in (None, "") for value in row.values()):
                continue
            if None in row and row[None]:
                errors.append(
                    ValidationIssue(
                        f"line {line_number}", "invalid_csv", "row has more fields than the header"
                    )
                )
            case: dict[str, Any] = {}
            for key in ("id", "input"):
                value = row.get(key)
                if value is None or value == "":
                    errors.append(
                        ValidationIssue(
                            f"line {line_number}", "missing_field", f"CSV row is missing {key}"
                        )
                    )
                else:
                    case[key] = value
            raw_expected = row.get("expected_json")
            if raw_expected is None or raw_expected == "":
                errors.append(
                    ValidationIssue(
                        f"line {line_number}", "missing_field", "CSV row is missing expected_json"
                    )
                )
            else:
                parsed = _parse_json_field(raw_expected, f"line {line_number}", errors)
                if parsed is not None:
                    case["expected"] = parsed
            cases.append(case)
    except csv.Error as exc:
        return ParseResult(errors=[ValidationIssue("$", "invalid_csv", str(exc))])
    if errors:
        return ParseResult(errors=errors)
    package = _build_common(common, errors)
    if errors:
        return ParseResult(errors=errors)
    package["cases"] = cases
    return ParseResult(package=package)


def parse_package(
    data: bytes, fmt: str, *, max_bytes: int, common: dict[str, Any] | None = None
) -> ParseResult:
    """Parse raw bytes of the given format into a package document."""
    if len(data) > max_bytes:
        return ParseResult(
            errors=[ValidationIssue("$", "package_too_large", f"package exceeds {max_bytes} bytes")]
        )
    if fmt == "json":
        return _parse_json(data)
    if fmt == "jsonl":
        return _parse_jsonl(data, common)
    if fmt == "csv":
        return _parse_csv(data, common)
    return ParseResult(errors=[ValidationIssue("$", "unknown_format", f"unknown format: {fmt}")])
