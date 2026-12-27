from app.benchmarks.parsing import detect_format, parse_package
from app.benchmarks.validation import validate_package

COMMON = {
    "slug": "addition",
    "version": "1",
    "system_prompt": "Answer.",
    "output_format": "number",
    "pass_threshold": "1",
    "rules": '[{"id":"s","op":"abs_tol","pointer":"","weight":1,"required":true,"tolerance":0}]',
}
BIG = {"max_bytes": 10_000_000}


def test_detect_format():
    assert detect_format("a.jsonl", None) == "jsonl"
    assert detect_format("a.csv", None) == "csv"
    assert detect_format(None, "text/csv; charset=utf-8") == "csv"
    assert detect_format("a.txt", None) is None


def test_jsonl_native_expected():
    data = (
        b'{"id": "01", "input": "47 + 18", "expected": 65}\n'
        b'{"id": "02", "input": "x", "expected": 42}\n'
    )
    result = parse_package(data, "jsonl", common=COMMON, **BIG)
    assert result.valid, result.errors
    assert result.package["cases"][0]["expected"] == 65
    assert result.package["cases"][1]["expected"] == 42
    assert validate_package(result.package).valid
    # Native object expected with a json-format schema.
    common_json = {
        **COMMON,
        "output_format": "json",
        "output_schema": '{"type":"object","properties":{"a":{"type":["string","null"]}}}',
        "rules": '[{"id":"r","op":"exact","pointer":"/a","weight":1,"required":true}]',
    }
    result = parse_package(
        b'{"id": "01", "input": "x", "expected": {"a": null}}\n', "jsonl", common=common_json, **BIG
    )
    assert result.valid, result.errors
    assert result.package["cases"][0]["expected"] == {"a": None}
    assert validate_package(result.package).valid


def test_jsonl_line_number_on_bad_line():
    data = b'{"id": "01", "input": "x", "expected": 1}\nnot-json\n'
    result = parse_package(data, "jsonl", common=COMMON, **BIG)
    assert not result.valid
    assert result.errors[0].path == "line 2"


def test_csv_expected_json_string():
    data = b"id,input,expected_json\n01,47 + 18,65\n"
    result = parse_package(data, "csv", common=COMMON, **BIG)
    assert result.valid, result.errors
    assert result.package["cases"][0]["expected"] == 65
    assert validate_package(result.package).valid
    # Text format: CSV cell holds the serialised JSON string for "hi".
    common_text = {
        **COMMON,
        "output_format": "text",
        "rules": '[{"id":"c","op":"normalized","pointer":"","weight":1,"required":false}]',
    }
    data = b'id,input,expected_json\n02,"say ""hi""","""hi"""\n'
    result = parse_package(data, "csv", common=common_text, **BIG)
    assert result.valid, result.errors
    assert result.package["cases"][0]["expected"] == "hi"
    assert validate_package(result.package).valid


def test_csv_missing_column_and_bad_expected():
    result = parse_package(b"id,input\n01,x\n", "csv", common=COMMON, **BIG)
    assert any(e.code == "missing_column" for e in result.errors)
    result = parse_package(b"id,input,expected_json\n01,x,not-json\n", "csv", common=COMMON, **BIG)
    assert result.errors[0].path == "line 2"


def test_size_limit_before_parse():
    result = parse_package(b'{"schema_version": 1}', "json", max_bytes=5)
    assert result.errors[0].code == "package_too_large"
