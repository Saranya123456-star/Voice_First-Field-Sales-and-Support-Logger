import json
from types import SimpleNamespace

from services import groq_service


def test_groq_transcribes_audio_when_key_is_configured(monkeypatch):
    class Transcriptions:
        def create(self, **kwargs):
            assert kwargs["file"] == ("recording.wav", b"audio")
            assert kwargs["model"] == "whisper-large-v3-turbo"
            return SimpleNamespace(text="Customer needs 20 bags.")

    client = SimpleNamespace(audio=SimpleNamespace(transcriptions=Transcriptions()))
    monkeypatch.setattr(groq_service, "get_api_key", lambda: "test-groq-key")
    monkeypatch.setattr(groq_service, "Groq", lambda **kwargs: client)

    transcript = groq_service.transcribe_audio(b"audio", "audio/wav")

    assert transcript == "Customer needs 20 bags."


def test_groq_extracts_structured_visit_data(monkeypatch):
    payload = json.dumps({
        "records": [{
            "client_name": "Sharma",
            "summary": "Needs 20 cement bags.",
            "requirements": ["20 cement bags"],
            "mood": "Neutral",
            "concerns": [],
            "next_action": "Call tomorrow",
            "follow_up_date": None,
            "original_date_expression": "tomorrow",
            "match_status": "New or unmatched",
            "needs_manual_review": False,
        }],
    })
    request = {}

    class Completions:
        def create(self, **kwargs):
            request.update(kwargs)
            message = SimpleNamespace(content=payload)
            choice = SimpleNamespace(message=message)
            return SimpleNamespace(choices=[choice])

    client = SimpleNamespace(
        chat=SimpleNamespace(completions=Completions())
    )
    monkeypatch.setattr(groq_service, "get_api_key", lambda: "test-groq-key")
    monkeypatch.setattr(groq_service, "Groq", lambda **kwargs: client)

    batch = groq_service.extract_from_transcript(
        "Sharma needs 20 cement bags. Call tomorrow.",
        "2026-12-22",
        "English",
    )

    assert request["model"] == "openai/gpt-oss-20b"
    assert request["response_format"] == {"type": "json_object"}
    assert batch.records[0].client_name == "Sharma"
    assert batch.transcript == "Sharma needs 20 cement bags. Call tomorrow."


def test_groq_error_redacts_key():
    secret = "gsk_exampleKeyValue123456789012345678"
    error = groq_service._error_message(
        RuntimeError(f"request failed with token {secret}"),
        "audio transcription",
        secret,
    )

    assert secret not in error
    assert "[REDACTED]" in error


def test_missing_groq_key_is_actionable(monkeypatch):
    monkeypatch.setattr(groq_service, "get_api_key", lambda: None)

    try:
        groq_service.transcribe_audio(b"audio", "audio/wav")
    except RuntimeError as error:
        message = str(error)
    else:
        raise AssertionError("Expected missing-key error")

    assert "GROQ_API_KEY" in message


def test_groq_quota_error_points_to_limits():
    class RateLimitError(Exception):
        status_code = 429

    message = groq_service._error_message(
        RateLimitError("rate_limit_exceeded"),
        "visit extraction",
        "test-groq-key",
    )

    assert "quota or rate limit was reached" in message
    assert "console.groq.com/docs/rate-limits" in message
