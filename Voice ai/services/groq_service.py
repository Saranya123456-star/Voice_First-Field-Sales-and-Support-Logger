import json
import os
import re

from groq import Groq

from models.schemas import ExtractionBatch


DEFAULT_TRANSCRIPTION_MODEL = "whisper-large-v3-turbo"
DEFAULT_EXTRACTION_MODEL = "openai/gpt-oss-20b"


def _get_setting(name: str) -> str | None:
    try:
        import streamlit as st
        configured = st.secrets.get(name)
    except Exception:
        configured = None
    return configured or os.getenv(name)


def get_api_key() -> str | None:
    return _get_setting("GROQ_API_KEY")


def _get_model(setting_name: str, default: str, override: str | None = None) -> str:
    return override or _get_setting(setting_name) or default


def _safe_error_detail(error: Exception, api_key: str | None = None) -> str:
    detail = str(error)
    if api_key:
        detail = detail.replace(api_key, "[REDACTED]")
    detail = re.sub(
        r"(?i)(api[_ -]?key|x-goog-api-key)\s*[:=]\s*[^,\s]+",
        r"\1=[REDACTED]",
        detail,
    )
    detail = re.sub(
        r"(?:gsk_[0-9A-Za-z_-]{20,}|AIza[0-9A-Za-z_-]{20,}|AQ\.[0-9A-Za-z_.-]{20,})",
        "[REDACTED]",
        detail,
    )
    return detail[:400]


def _error_message(error: Exception, stage: str, api_key: str) -> str:
    detail = str(error).casefold()
    status_code = getattr(error, "status_code", None) or getattr(error, "code", None)
    safe_detail = _safe_error_detail(error, api_key)
    if status_code in (401, 403) or any(
        phrase in detail for phrase in ("invalid api key", "unauthorized", "authentication")
    ):
        return f"Groq rejected the API key. Check GROQ_API_KEY in Streamlit secrets. Details: {safe_detail}"
    if status_code == 429 or any(
        phrase in detail for phrase in ("rate_limit", "rate limit", "quota")
    ):
        return (
            "Groq's API quota or rate limit was reached. Check the Groq console, then retry "
            f"{stage} after the limit resets or is increased. "
            "Rate limits: https://console.groq.com/docs/rate-limits. "
            f"Details: {safe_detail}"
        )
    if status_code == 413 or any(
        phrase in detail for phrase in ("file too large", "request too large", "payload too large")
    ):
        return f"The audio file exceeds Groq's upload limit. Try a shorter or smaller file. Details: {safe_detail}"
    if status_code == 404 or "model_not_found" in detail:
        return f"The configured Groq model is unavailable for this API key during {stage}. Details: {safe_detail}"
    if status_code == 503 or "service unavailable" in detail:
        return f"Groq is temporarily unavailable during {stage}. Retry in a few minutes. Details: {safe_detail}"
    if any(phrase in detail for phrase in ("timeout", "timed out", "connection", "network")):
        return f"Could not connect to Groq during {stage}. Check your internet connection. Details: {safe_detail}"
    return f"Groq failed during {stage} ({status_code or type(error).__name__}). Details: {safe_detail}"


def _client(api_key: str):
    return Groq(api_key=api_key, max_retries=0)


def _build_extraction_prompt(transcript: str, reference_date: str, output_language: str) -> str:
    return f"""
You are a B2B field-sales visit logger. Extract customer visits from the transcript below.
Reference date: {reference_date}. Output language: {output_language}.
The transcript may switch between multiple languages, including within a sentence. Understand
all languages in the transcript. Do not require the transcript to be in the output language.
Translate extracted summaries and requirements into the output language, while preserving
customer names, product names, quantities, and the original spoken follow-up date expression.
When any customer interaction or visit is described, return a record even if some details are
unclear; use empty fields and Unclear mood for missing details. Return an empty records list
only when the transcript contains no customer interaction.
Separate each customer mentioned into independent records.
Respect corrections; use the final stated fact when a quantity or detail is corrected.
Extract only facts stated in the transcript. Never invent prices, commitments, or dates.
Mood is exactly Positive, Neutral, At risk, or Unclear.
Match_status is exactly Matched, Possible match, or New or unmatched.
Original date expression must preserve the spoken phrase.
Always set follow_up_date to null; the application resolves dates from original_date_expression.
Set original_date_expression to null only when no follow-up date was mentioned.
Return strict JSON with this shape:
{{"transcript":"...", "records":[{{"client_name":"...", "summary":"...", "requirements":[],
"mood":"Unclear", "concerns":[],"next_action":"","follow_up_date":null,
"original_date_expression":null,"match_status":"New or unmatched","needs_manual_review":false}}]}}

Transcript:
{transcript}
"""


def _parse_extraction_response(response_text: str, transcript: str) -> ExtractionBatch:
    try:
        batch = ExtractionBatch.model_validate(json.loads(response_text))
    except Exception:
        raise RuntimeError("Groq returned an invalid visit extraction response.") from None
    batch.transcript = transcript
    return batch


def transcribe_audio(
    audio_bytes: bytes,
    mime_type: str,
    model_name: str | None = None,
    language: str | None = None,
) -> str:
    if not audio_bytes:
        raise RuntimeError("The audio recording is empty. Record or upload audio and try again.")
    api_key = get_api_key()
    if not api_key:
        raise RuntimeError("Groq API key is not configured. Set GROQ_API_KEY in Streamlit secrets.")

    extension = {
        "audio/wav": ".wav",
        "audio/mpeg": ".mp3",
        "audio/mp4": ".m4a",
    }.get(mime_type)
    if extension is None:
        raise RuntimeError(f"Unsupported audio MIME type: {mime_type}")

    model = _get_model(
        "GROQ_TRANSCRIPTION_MODEL",
        DEFAULT_TRANSCRIPTION_MODEL,
        model_name,
    )
    try:
        transcription_options = {}
        if language:
            transcription_options["language"] = language
        result = _client(api_key).audio.transcriptions.create(
            file=(f"recording{extension}", audio_bytes),
            model=model,
            prompt=(
                "Transcribe speech faithfully in its original language, including speech that "
                "switches between multiple languages. Do not translate or omit non-English speech. "
                "Preserve customer names, "
                "quantities, product names, requirements, concerns, and spoken follow-up dates."
            ),
            response_format="json",
            temperature=0,
            **transcription_options,
        )
    except Exception as exc:
        raise RuntimeError(_error_message(exc, "audio transcription", api_key)) from None

    transcript = (result.text or "").strip()
    if not transcript:
        raise RuntimeError("No understandable speech was detected. Try a clearer recording.")
    return transcript


def extract_from_transcript(
    transcript: str,
    reference_date: str,
    output_language: str,
    model_name: str | None = None,
) -> ExtractionBatch:
    api_key = get_api_key()
    if not api_key:
        raise RuntimeError("Groq API key is not configured. Set GROQ_API_KEY in Streamlit secrets.")

    model = _get_model(
        "GROQ_EXTRACTION_MODEL",
        DEFAULT_EXTRACTION_MODEL,
        model_name,
    )
    prompt = _build_extraction_prompt(transcript, reference_date, output_language)
    try:
        response = _client(api_key).chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": "Return one JSON object only. Do not invent facts."},
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0,
        )
    except Exception as exc:
        raise RuntimeError(_error_message(exc, "visit extraction", api_key)) from None

    try:
        response_text = response.choices[0].message.content
    except (AttributeError, IndexError, TypeError):
        raise RuntimeError("Groq returned an invalid visit extraction response.") from None
    if not response_text:
        raise RuntimeError("Groq returned an empty visit extraction response.")
    return _parse_extraction_response(response_text, transcript)


def transcribe_and_extract(
    audio_bytes: bytes,
    mime_type: str,
    reference_date: str,
    output_language: str,
) -> ExtractionBatch:
    transcript = transcribe_audio(audio_bytes, mime_type)
    return extract_from_transcript(
        transcript,
        reference_date,
        output_language,
    )
