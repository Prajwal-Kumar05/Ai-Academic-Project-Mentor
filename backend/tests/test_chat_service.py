from datetime import datetime
from uuid import uuid4

import pytest

from ai_engine.mentor import chat_service


def test_default_gemini_model_is_account_verified(monkeypatch):
    from ai_engine import llm_client

    monkeypatch.delenv("GEMINI_MODEL", raising=False)

    assert llm_client.get_model_name() == "gemini-3.5-flash-lite"


def test_chat_service_serializes_uuid_and_datetime_context(monkeypatch):
    project_id = uuid4()
    created_at = datetime(2026, 11, 18, 12, 30)
    prompts = []

    def fake_generate_text(prompt):
        prompts.append(prompt)
        return '{"answer":"Start with the first pending milestone.","suggested_actions":[],"evidence_used":[],"follow_up_question":null}'

    monkeypatch.setattr(chat_service, "generate_text", fake_generate_text)
    result = chat_service.chat_with_mentor(
        "What should I complete this week?",
        project_context={"project_id": project_id, "blueprint": {"created_at": created_at}},
    )

    assert str(project_id) in prompts[0]
    assert "2026-11-18T12:30:00" in prompts[0]
    assert result["answer"] == "Start with the first pending milestone."


def test_chat_service_rejects_malformed_json(monkeypatch):
    def malformed_response(prompt):
        assert prompt
        return '{"answer":'

    monkeypatch.setattr(chat_service, "generate_text", malformed_response)

    with pytest.raises(chat_service.MentorResponseError, match="malformed JSON"):
        chat_service.chat_with_mentor("Explain my project.")


def test_chat_service_accepts_plain_text_answer(monkeypatch):
    def plain_text_response(prompt):
        assert prompt
        return "Start by reviewing the next pending milestone in your saved weekly plan."

    monkeypatch.setattr(
        chat_service,
        "generate_text",
        plain_text_response,
    )

    result = chat_service.chat_with_mentor("What should I do next?")

    assert result["answer"].startswith("Start by reviewing")
    assert result["suggested_actions"] == []


def test_chat_service_rejects_empty_response(monkeypatch):
    def empty_response(prompt):
        assert prompt
        return "  "

    monkeypatch.setattr(chat_service, "generate_text", empty_response)

    with pytest.raises(chat_service.MentorResponseError, match="empty"):
        chat_service.chat_with_mentor("What should I do next?")


def test_gemini_request_failure_logs_status_and_redacts_key(monkeypatch, caplog):
    import logging

    secret = "AIza" + "A" * 35

    class FailedRequestError(Exception):
        code = 404
        message = f"Model unavailable; key={secret}"

        def __str__(self):
            return self.message

    class FailedModel:
        def generate_content(self, **kwargs):
            assert kwargs["model"] == "gemini-3.8-flash"
            raise FailedRequestError("Gemini request failed")

    class FailedClient:
        models = FailedModel()

    from ai_engine import llm_client

    monkeypatch.setattr(llm_client, "get_client", lambda: FailedClient())
    monkeypatch.setattr(llm_client, "get_model_name", lambda: "gemini-3.8-flash")
    monkeypatch.setenv("GEMINI_API_KEY", secret)

    with caplog.at_level(logging.ERROR, logger="ai_engine.llm_client"):
        with pytest.raises(FailedRequestError, match="Model unavailable"):
            llm_client.generate_text("A test prompt.", max_attempts=1)

    assert "status=404" in caplog.text
    assert "Model unavailable" in caplog.text
    assert secret not in caplog.text
    assert "[REDACTED]" in caplog.text


def test_gemini_failure_does_not_log_prompt(monkeypatch, caplog):
    import logging

    class FailedRequestError(Exception):
        code = 400
        message = "INVALID_ARGUMENT"

    class FailedModel:
        def generate_content(self, **kwargs):
            assert kwargs["model"] == "gemini-3.8-flash"
            raise FailedRequestError()

    from ai_engine import llm_client

    monkeypatch.setattr(llm_client, "get_client", lambda: type("Client", (), {"models": FailedModel()})())
    monkeypatch.setattr(llm_client, "get_model_name", lambda: "gemini-3.8-flash")
    prompt = "private project details must not appear in logs"
    with caplog.at_level(logging.ERROR, logger="ai_engine.llm_client"):
        with pytest.raises(FailedRequestError):
            llm_client.generate_text(prompt, max_attempts=1)

    assert "status=400" in caplog.text
    assert "INVALID_ARGUMENT" in caplog.text
    assert prompt not in caplog.text


def test_gemini_response_extracts_candidate_text(monkeypatch):
    from types import SimpleNamespace

    from ai_engine import llm_client

    response = SimpleNamespace(
        text=None,
        candidates=[
            SimpleNamespace(
                content=SimpleNamespace(parts=[SimpleNamespace(text="Candidate answer.")])
            )
        ],
    )

    def generate_content(**kwargs):
        assert kwargs["contents"] == "A test prompt."
        return response

    client = SimpleNamespace(models=SimpleNamespace(generate_content=generate_content))
    monkeypatch.setattr(llm_client, "get_client", lambda: client)
    monkeypatch.setattr(llm_client, "get_model_name", lambda: "gemini-3.8-flash")

    assert llm_client.generate_text("A test prompt.", max_attempts=1) == "Candidate answer."
