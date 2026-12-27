"""Canonical JSON and content hashes (spec 5.1).

Two distinct hashes are kept apart:

* *content hashes* identify the business content of a dataset or a
  benchmark, independent of the version number and of the export layout.
  They detect a publication with no modification even when the version
  number changes.
* the *package hash* identifies the exported package document as a whole
  (including slug and version), used for import idempotency.
"""

import hashlib
import json
from typing import Any

EVALUATOR_VERSION = "1"


def canonical_bytes(value: Any) -> bytes:
    """Canonical JSON: UTF-8, sorted keys, compact separators, no NaN."""
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")


def _sha256_hex(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def dataset_content_hash(cases: list[dict[str, Any]]) -> str:
    """Hash of the ordered cases only: id, input, expected."""
    return _sha256_hex(
        {
            "cases": [
                {"id": case["id"], "input": case["input"], "expected": case["expected"]}
                for case in cases
            ]
        }
    )


def benchmark_content_hash(
    *,
    system_prompt: str,
    output_format: str,
    pass_threshold: float,
    rules: list[dict[str, Any]],
    output_schema: Any,
    dataset_content_hash_value: str,
) -> str:
    """Hash of the benchmark business content plus its dataset content.

    The version number, slug and provenance are excluded, so a draft whose
    business content is unchanged hashes identically under any version.
    """
    return _sha256_hex(
        {
            "dataset_content_hash": dataset_content_hash_value,
            "output_format": output_format,
            "output_schema": output_schema,
            "pass_threshold": pass_threshold,
            "rules": rules,
            "system_prompt": system_prompt,
        }
    )


def package_hash(package: dict[str, Any]) -> str:
    """Hash of the complete exported package document."""
    return _sha256_hex(package)
