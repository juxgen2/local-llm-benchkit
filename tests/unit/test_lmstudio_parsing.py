import json
from pathlib import Path

from app.providers.lmstudio import LmStudioError, parse_model_entry, parse_models_payload

RECIPE = Path(__file__).resolve().parents[2] / "recette"


def load_fixture(name: str) -> dict:
    return json.loads((RECIPE / name).read_text(encoding="utf-8"))


def test_server_a_parses_llm_and_embedding_with_distinct_eligibility() -> None:
    parsed = parse_models_payload(load_fixture("server-a.json"))
    by_key = {entry.model_key: entry for entry in parsed}
    assert set(by_key) == {"fixture/alpha", "fixture/beta", "fixture/embed"}
    assert by_key["fixture/alpha"].eligible is True
    assert by_key["fixture/beta"].eligible is True
    assert by_key["fixture/embed"].eligible is False


def test_fallback_variant_key_is_stable_across_servers() -> None:
    alpha_a = parse_models_payload(load_fixture("server-a.json"))[0]
    alpha_b = parse_models_payload(load_fixture("server-b.json"))[0]
    assert alpha_a.model_key == alpha_b.model_key == "fixture/alpha"
    assert alpha_a.variant_key == alpha_b.variant_key
    assert alpha_a.variant_key.startswith("fp:")


def test_loaded_instances_extracted_and_not_in_metadata() -> None:
    alpha = parse_models_payload(load_fixture("server-a.json"))[0]
    assert [(i.remote_id, i.config) for i in alpha.instances] == [
        ("fixture/alpha", {"context_length": 8192})
    ]
    assert "loaded_instances" not in alpha.metadata
    assert alpha.metadata["quantization"] == {"name": "4bit", "bits_per_weight": 4}
    assert alpha.metadata["display_name"] == "Alpha"


def test_unloaded_model_has_no_instances() -> None:
    beta = parse_models_payload(load_fixture("server-a.json"))[1]
    assert beta.instances == []
    assert beta.eligible is True


def test_selected_variant_takes_precedence_over_fingerprint() -> None:
    (entry,) = parse_model_entry(
        {
            "type": "llm",
            "key": "fixture/gamma",
            "format": "mlx",
            "quantization": {"name": "8bit", "bits_per_weight": 8},
            "selected_variant": "mlx-8bit",
            "loaded_instances": [],
        }
    )
    assert entry.variant_key == "mlx-8bit"


def test_distinguishable_variants_expand_to_separate_entries() -> None:
    entries = parse_model_entry(
        {
            "type": "llm",
            "key": "fixture/delta",
            "format": "mlx",
            "quantization": {"name": "4bit", "bits_per_weight": 4},
            "variants": [{"id": "mlx-4bit"}, {"id": "gguf-4bit"}],
            "loaded_instances": [],
        }
    )
    assert [e.variant_key for e in entries] == ["mlx-4bit", "gguf-4bit"]


def test_ambiguous_variants_fall_back_to_fingerprint_unverified() -> None:
    (entry,) = parse_model_entry(
        {
            "type": "llm",
            "key": "fixture/epsilon",
            "format": "mlx",
            "quantization": {"name": "4bit", "bits_per_weight": 4},
            "variants": [{}, {}],
            "loaded_instances": [],
        }
    )
    assert entry.variant_key.startswith("fp:")
    assert entry.metadata["variant_verified"] is False


def test_malformed_payload_is_incompatible() -> None:
    for payload in ({"no_models": []}, {"models": "not-a-list"}, [], {"models": [{"type": "llm"}]}):
        try:
            parse_models_payload(payload)
        except LmStudioError as exc:
            assert exc.kind == "incompatible"
        else:
            raise AssertionError(f"expected incompatible for {payload!r}")
