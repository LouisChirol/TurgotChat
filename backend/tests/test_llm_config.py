from app.core.llm_config import (
    DEFAULT_CLASSIFIER_MODEL,
    DEFAULT_REASONING_EFFORT,
    DEFAULT_SYNTHESIS_MODEL,
    build_chat_mistral_ai,
    get_classifier_model,
    get_classifier_temperature,
    get_embedding_model,
    get_reasoning_effort,
    get_synthesis_model,
    get_synthesis_temperature,
    parse_reasoning_effort,
)


def test_default_mistral_5_configuration(monkeypatch):
    for name in (
        "MISTRAL_SYNTHESIS_MODEL",
        "MISTRAL_MODEL",
        "MISTRAL_CLASSIFIER_MODEL",
        "MISTRAL_REASONING_EFFORT",
        "MISTRAL_SYNTHESIS_REASONING_EFFORT",
        "MISTRAL_CLASSIFIER_REASONING_EFFORT",
        "MISTRAL_SYNTHESIS_TEMPERATURE",
        "MISTRAL_CLASSIFIER_TEMPERATURE",
        "MISTRAL_TEMPERATURE",
        "EMBEDDING_MODEL",
        "MISTRAL_EMBEDDING_MODEL",
    ):
        monkeypatch.delenv(name, raising=False)

    assert get_synthesis_model() == DEFAULT_SYNTHESIS_MODEL == "mistral-5-flash"
    assert get_classifier_model() == DEFAULT_CLASSIFIER_MODEL == "mistral-5-nano"
    assert get_reasoning_effort(role="synthesis") == DEFAULT_REASONING_EFFORT == "low"
    assert get_reasoning_effort(role="classifier") == "low"
    assert get_synthesis_temperature() == 1.0
    assert get_classifier_temperature() == 1.0
    assert get_embedding_model() == "mistral-embed"


def test_rollback_to_non_reasoning_models(monkeypatch):
    monkeypatch.setenv("MISTRAL_SYNTHESIS_MODEL", "mistral-medium-latest")
    monkeypatch.setenv("MISTRAL_CLASSIFIER_MODEL", "mistral-small-latest")
    monkeypatch.setenv("MISTRAL_REASONING_EFFORT", "")
    monkeypatch.setenv("MISTRAL_SYNTHESIS_TEMPERATURE", "0")
    monkeypatch.setenv("MISTRAL_CLASSIFIER_TEMPERATURE", "0")

    assert get_synthesis_model() == "mistral-medium-latest"
    assert get_classifier_model() == "mistral-small-latest"
    assert get_reasoning_effort(role="synthesis") is None
    assert get_reasoning_effort(role="classifier") is None
    assert get_synthesis_temperature() == 0.0
    assert get_classifier_temperature() == 0.0


def test_disabled_reasoning_defaults_temperature_to_zero(monkeypatch):
    monkeypatch.setenv("MISTRAL_REASONING_EFFORT", "none")
    monkeypatch.delenv("MISTRAL_SYNTHESIS_TEMPERATURE", raising=False)
    monkeypatch.delenv("MISTRAL_TEMPERATURE", raising=False)

    assert parse_reasoning_effort("none") is None
    assert get_synthesis_temperature() == 0.0


def test_build_chat_mistral_ai_forwards_reasoning_effort():
    llm = build_chat_mistral_ai(
        model="mistral-5-flash",
        temperature=1.0,
        reasoning_effort="low",
        api_key="test-key",
    )
    assert llm.model == "mistral-5-flash"
    assert llm.temperature == 1.0
    assert llm.model_kwargs.get("reasoning_effort") == "low"
    assert llm._default_params["reasoning_effort"] == "low"


def test_build_chat_mistral_ai_omits_reasoning_effort_on_rollback():
    llm = build_chat_mistral_ai(
        model="mistral-medium-latest",
        temperature=0.0,
        reasoning_effort=None,
        api_key="test-key",
    )
    assert llm.model == "mistral-medium-latest"
    assert llm.temperature == 0.0
    assert "reasoning_effort" not in llm.model_kwargs
    assert "reasoning_effort" not in llm._default_params
