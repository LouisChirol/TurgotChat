"""Mistral chat-model configuration loaded from environment variables.

Defaults target Mistral 5 (Public Preview). Rollback to the previous
non-reasoning stack is done by changing env vars only, for example::

    MISTRAL_SYNTHESIS_MODEL=mistral-medium-latest
    MISTRAL_CLASSIFIER_MODEL=mistral-small-latest
    MISTRAL_REASONING_EFFORT=
    MISTRAL_SYNTHESIS_TEMPERATURE=0
    MISTRAL_CLASSIFIER_TEMPERATURE=0
"""

from __future__ import annotations

import os
from typing import Any

from langchain_mistralai import ChatMistralAI

DEFAULT_SYNTHESIS_MODEL = "mistral-5-flash"
DEFAULT_CLASSIFIER_MODEL = "mistral-5-nano"
DEFAULT_REASONING_EFFORT = "low"
DEFAULT_EMBEDDING_MODEL = "mistral-embed"

_DISABLED_REASONING_VALUES = frozenset(
    {"", "none", "off", "disabled", "unset", "false", "0", "null"}
)


def _env(name: str, default: str | None = None) -> str | None:
    value = os.getenv(name)
    if value is None:
        return default
    return value


def parse_reasoning_effort(
    raw: str | None, *, default: str | None = DEFAULT_REASONING_EFFORT
) -> str | None:
    """Return a reasoning effort, or None when reasoning should be omitted."""
    if raw is None:
        value = default
    else:
        value = raw.strip().lower()
        if value in _DISABLED_REASONING_VALUES:
            return None
    if value is None:
        return None
    value = value.strip().lower()
    if value in _DISABLED_REASONING_VALUES:
        return None
    return value


def parse_temperature(raw: str | None, *, reasoning_effort: str | None) -> float:
    """Use an explicit temperature, otherwise 1.0 for reasoning and 0.0 otherwise."""
    if raw is not None and raw.strip() != "":
        return float(raw)
    return 1.0 if reasoning_effort else 0.0


def get_synthesis_model() -> str:
    return (
        _env("MISTRAL_SYNTHESIS_MODEL")
        or _env("MISTRAL_MODEL")
        or DEFAULT_SYNTHESIS_MODEL
    ).strip()


def get_classifier_model() -> str:
    return (_env("MISTRAL_CLASSIFIER_MODEL") or DEFAULT_CLASSIFIER_MODEL).strip()


def get_embedding_model() -> str:
    return (
        _env("EMBEDDING_MODEL")
        or _env("MISTRAL_EMBEDDING_MODEL")
        or DEFAULT_EMBEDDING_MODEL
    ).strip()


def get_reasoning_effort(*, role: str = "synthesis") -> str | None:
    role_var = (
        "MISTRAL_CLASSIFIER_REASONING_EFFORT"
        if role == "classifier"
        else "MISTRAL_SYNTHESIS_REASONING_EFFORT"
    )
    role_raw = os.getenv(role_var)
    if role_raw is not None and role_raw.strip() != "":
        return parse_reasoning_effort(role_raw, default=None)
    return parse_reasoning_effort(os.getenv("MISTRAL_REASONING_EFFORT"))


def get_synthesis_temperature() -> float:
    return parse_temperature(
        os.getenv("MISTRAL_SYNTHESIS_TEMPERATURE") or os.getenv("MISTRAL_TEMPERATURE"),
        reasoning_effort=get_reasoning_effort(role="synthesis"),
    )


def get_classifier_temperature() -> float:
    return parse_temperature(
        os.getenv("MISTRAL_CLASSIFIER_TEMPERATURE") or os.getenv("MISTRAL_TEMPERATURE"),
        reasoning_effort=get_reasoning_effort(role="classifier"),
    )


def build_chat_mistral_ai(
    *,
    model: str,
    temperature: float,
    reasoning_effort: str | None,
    api_key: str,
    timeout: int | None = None,
    max_retries: int = 2,
) -> ChatMistralAI:
    """Create a ChatMistralAI client compatible with langchain-mistralai 0.2.x.

    ``reasoning_effort`` is forwarded through ``model_kwargs`` because the
    current LangChain 0.3 integration talks to the Mistral HTTP API directly
    and does not expose a first-class constructor field. The official
    ``mistralai`` Python SDK is unused on this chat path.
    """
    kwargs: dict[str, Any] = {
        "model": model,
        "temperature": temperature,
        "max_retries": max_retries,
        "api_key": api_key,
    }
    if timeout is not None:
        kwargs["timeout"] = timeout
    if reasoning_effort:
        kwargs["model_kwargs"] = {"reasoning_effort": reasoning_effort}
    return ChatMistralAI(**kwargs)


def build_synthesis_llm(api_key: str) -> ChatMistralAI:
    return build_chat_mistral_ai(
        model=get_synthesis_model(),
        temperature=get_synthesis_temperature(),
        reasoning_effort=get_reasoning_effort(role="synthesis"),
        api_key=api_key,
        timeout=120,
    )


def build_classifier_llm(api_key: str) -> ChatMistralAI:
    return build_chat_mistral_ai(
        model=get_classifier_model(),
        temperature=get_classifier_temperature(),
        reasoning_effort=get_reasoning_effort(role="classifier"),
        api_key=api_key,
    )
