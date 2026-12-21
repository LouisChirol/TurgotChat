from types import SimpleNamespace

from app.core.graph_agent import GraphState, TurgotGraphAgent
from app.utils.llm_content import extract_visible_text, message_visible_text

THINKING_THEN_TEXT = [
    {
        "type": "thinking",
        "thinking": [{"type": "text", "text": "internal chain of thought"}],
    },
    {"type": "text", "text": "Réponse visible"},
]


def test_extract_visible_text_from_plain_string():
    assert extract_visible_text("OUI") == "OUI"
    assert extract_visible_text("") == ""
    assert extract_visible_text(None) == ""


def test_extract_visible_text_filters_thinking_blocks():
    assert extract_visible_text(THINKING_THEN_TEXT) == "Réponse visible"
    assert "internal" not in extract_visible_text(THINKING_THEN_TEXT)


def test_extract_visible_text_from_streaming_thinking_chunk():
    thinking_chunk = [
        {"type": "thinking", "thinking": [{"type": "text", "text": "still thinking"}]}
    ]
    text_chunk = [{"type": "text", "text": "Bonjour"}]
    assert extract_visible_text(thinking_chunk) == ""
    assert extract_visible_text(text_chunk) == "Bonjour"
    assert extract_visible_text(" suite") == " suite"


def test_message_visible_text_from_ai_message_like_objects():
    reasoning_message = SimpleNamespace(content=THINKING_THEN_TEXT)
    plain_message = SimpleNamespace(content="NON")
    assert message_visible_text(reasoning_message) == "Réponse visible"
    assert message_visible_text(plain_message) == "NON"


def test_classify_query_parses_visible_text_only():
    agent = TurgotGraphAgent.__new__(TurgotGraphAgent)
    agent._is_non_administrative_question = lambda _: False
    agent.classifier_llm = SimpleNamespace(
        invoke=lambda _: SimpleNamespace(
            content=THINKING_THEN_TEXT[:1] + [{"type": "text", "text": "OUI"}]
        )
    )
    state = GraphState(message="Quels justificatifs pour un passeport ?", session_id="s1")

    result = agent._classify_query(state)

    assert result.needs_rag is True
    assert result.is_non_administrative is False


def test_stream_answer_yields_only_visible_text():
    agent = TurgotGraphAgent.__new__(TurgotGraphAgent)
    agent.redis_service = SimpleNamespace(
        get_history=lambda _sid: SimpleNamespace(messages=[]),
        store_message=lambda *_args, **_kwargs: None,
    )
    agent.classifier_llm = SimpleNamespace(
        invoke=lambda _messages: SimpleNamespace(content="fr")
    )
    agent._is_non_administrative_question = lambda _message: True
    agent._summarize_history = lambda _messages: ""
    agent.message_trimmer = SimpleNamespace(
        trim_messages_with_summary=lambda *args, **kwargs: ([], 0, None)
    )
    agent.llm = SimpleNamespace(
        stream=lambda _messages: iter(
            [
                SimpleNamespace(
                    content=[
                        {
                            "type": "thinking",
                            "thinking": [{"type": "text", "text": "hidden reasoning"}],
                        }
                    ]
                ),
                SimpleNamespace(content=[{"type": "text", "text": "Bonjour"}]),
                SimpleNamespace(content=" !"),
            ]
        )
    )

    events = list(agent.stream_answer("salut", "session-1"))
    chunks = [event["content"] for event in events if event.get("type") == "chunk"]

    assert chunks == ["Bonjour", " !"]
    assert all("hidden" not in chunk and "secret" not in chunk for chunk in chunks)
    assert events[-1] == {"type": "done"}
