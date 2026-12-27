import copy
import json

from app.benchmarks.canonical import (
    benchmark_content_hash,
    dataset_content_hash,
    package_hash,
)
from app.benchmarks.validation import parse_json_strict, validate_package

BASE = {
    "schema_version": 1,
    "slug": "addition",
    "version": 1,
    "kind": "task",
    "system_prompt": "Réponds uniquement par le résultat numérique.",
    "output_format": "number",
    "pass_threshold": 1,
    "rules": [
        {
            "id": "somme",
            "op": "abs_tol",
            "pointer": "",
            "weight": 1,
            "required": True,
            "tolerance": 0,
        }
    ],
    "cases": [
        {"id": "01", "input": "47 + 18", "expected": 65},
        {"id": "02", "input": "-5 + 2", "expected": -3},
    ],
}


def codes(result):
    return {issue.code for issue in result.errors}


def test_valid_package_and_reference_packages():
    assert validate_package(BASE).valid
    for name in ("calcul", "myxp", "scores", "tri-support"):
        data = json.loads(open(f"examples/{name}.json", encoding="utf-8").read())
        result = validate_package(data)
        assert result.valid, (name, result.errors)


def test_slug_version_kind_and_threshold():
    for mutate, code in [
        (lambda p: p.update(slug="Bad_Slug"), "invalid_slug"),
        (lambda p: p.update(version=0), "invalid_version"),
        (lambda p: p.update(version=True), "invalid_version"),
        (lambda p: p.update(kind="other"), "invalid_kind"),
        (lambda p: p.update(pass_threshold=1.5), "invalid_threshold"),
        (lambda p: p.update(schema_version=2), "invalid_schema_version"),
    ]:
        package = copy.deepcopy(BASE)
        mutate(package)
        assert code in codes(validate_package(package))


def test_duplicate_case_id_and_missing_expected():
    package = copy.deepcopy(BASE)
    package["cases"].append({"id": "01", "input": "1+1", "expected": 2})
    assert "duplicate_case_id" in codes(validate_package(package))
    package = copy.deepcopy(BASE)
    del package["cases"][0]["expected"]
    assert "missing_field" in codes(validate_package(package))


def test_duplicate_content_is_warning_not_error():
    package = copy.deepcopy(BASE)
    package["cases"].append({"id": "03", "input": "47 + 18", "expected": 65})
    result = validate_package(package)
    assert result.valid
    assert {w.code for w in result.warnings} == {"duplicate_content"}


def test_rules_weight_pointer_and_ops():
    package = copy.deepcopy(BASE)
    package["rules"][0]["weight"] = 0
    assert "invalid_weight" in codes(validate_package(package))
    package = copy.deepcopy(BASE)
    package["output_format"] = "json"
    package["output_schema"] = {"type": "object"}
    package["cases"] = [{"id": "01", "input": "x", "expected": {"a": 1}}]
    package["rules"] = [
        {"id": "r", "op": "exact", "pointer": "/missing", "weight": 1, "required": False}
    ]
    assert "pointer_not_resolvable" in codes(validate_package(package))
    package["rules"][0]["pointer"] = "/a"
    package["rules"][0]["op"] = "bogus"
    assert "unknown_op" in codes(validate_package(package))


def test_pointer_absent_differs_from_null():
    package = copy.deepcopy(BASE)
    package["output_format"] = "json"
    package["output_schema"] = {"type": "object", "properties": {"a": {"type": ["string", "null"]}}}
    package["cases"] = [{"id": "01", "input": "x", "expected": {"a": None}}]
    package["rules"] = [{"id": "r", "op": "exact", "pointer": "/a", "weight": 1, "required": True}]
    assert validate_package(package).valid


def test_json_schema_required_and_expected_mismatch():
    package = copy.deepcopy(BASE)
    package["output_format"] = "json"
    assert "missing_field" in codes(validate_package(package))
    package["output_schema"] = {"type": "object", "required": ["ville"]}
    package["cases"] = [{"id": "01", "input": "x", "expected": {}}]
    package["rules"] = [
        {"id": "r", "op": "exact", "pointer": "/ville", "weight": 1, "required": True}
    ]
    assert "schema_mismatch" in codes(validate_package(package))


def test_remote_schema_refs_rejected():
    package = copy.deepcopy(BASE)
    package["output_format"] = "json"
    package["output_schema"] = {"$ref": "https://example.com/schema.json"}
    package["cases"] = [{"id": "01", "input": "x", "expected": {}}]
    package["rules"] = [{"id": "r", "op": "exact", "pointer": "", "weight": 1, "required": False}]
    assert "remote_ref" in codes(validate_package(package))
    package["output_schema"] = {"$defs": {"x": {"type": "string"}}, "$ref": "#/$defs/x"}
    package["cases"] = [{"id": "01", "input": "x", "expected": "ok"}]
    assert validate_package(package).valid


def test_strict_json_duplicate_keys_and_non_finite():
    _, issue = parse_json_strict('{"a": 1, "a": 2}')
    assert issue.code == "duplicate_key"
    _, issue = parse_json_strict('{"a": NaN}')
    assert issue.code == "non_finite"
    package = copy.deepcopy(BASE)
    package["cases"][0]["expected"] = float("inf")
    assert "non_finite" in codes(validate_package(package))


def test_hashes_distinguish_content_from_package():
    cases = BASE["cases"]
    assert dataset_content_hash(cases) == dataset_content_hash(copy.deepcopy(cases))
    package_a = copy.deepcopy(BASE)
    package_b = copy.deepcopy(BASE)
    package_b["version"] = 2
    assert package_hash(package_a) != package_hash(package_b)
    kwargs = dict(
        system_prompt=BASE["system_prompt"],
        output_format="number",
        pass_threshold=1,
        rules=BASE["rules"],
        output_schema=None,
        dataset_content_hash_value=dataset_content_hash(cases),
    )
    assert benchmark_content_hash(**kwargs) == benchmark_content_hash(**kwargs)
    assert benchmark_content_hash(**{**kwargs, "system_prompt": "Other"}) != benchmark_content_hash(
        **kwargs
    )


def test_output_schema_forbidden_for_scalar_formats():
    for fmt in ("text", "number", "boolean"):
        package = copy.deepcopy(BASE)
        package["output_format"] = fmt
        package["output_schema"] = {"type": "string"}
        assert "unexpected_field" in codes(validate_package(package))
