import html
import json
import logging
from datetime import date

import streamlit as st

from audit import log_audit
from services.audio_service import get_audio_payload, validate_audio
from services.client_matching import load_clients, match_client
from services.database_service import DatabaseService
from services.date_service import resolve_relative_date
from services.extraction_service import demo_extraction
from services.groq_service import extract_from_transcript, transcribe_audio
from services.message_service import generate_message

with open("assets/styles.css", encoding="utf-8") as css:
    st.markdown(f"<style>{css.read()}</style>", unsafe_allow_html=True)

db = DatabaseService("voice_sales.db")
st.title("New Voice Log")
st.markdown(
    '<p class="page-subtitle">Capture the conversation. We’ll transcribe it and prepare editable visit notes.</p>',
    unsafe_allow_html=True,
)

date_col, speech_col, language_col = st.columns(3)
reference = date_col.date_input("Reference date", value=date(2026, 12, 22))
speech_languages = {
    "Auto-detect": None,
    "Mixed languages / code-switching": None,
    "English": "en",
    "Hindi": "hi",
    "Telugu": "te",
    "Tamil": "ta",
    "Kannada": "kn",
    "Malayalam": "ml",
    "Bengali": "bn",
    "Marathi": "mr",
    "Gujarati": "gu",
    "Urdu": "ur",
}
speech_language = speech_col.selectbox("Spoken language", list(speech_languages))
language = language_col.selectbox(
    "Preferred output language",
    [name for name in speech_languages if name not in {"Auto-detect", "Mixed languages / code-switching"}],
)

def select_microphone():
    st.session_state["audio_source"] = "microphone"


def select_upload():
    st.session_state["audio_source"] = "upload"


st.session_state.setdefault("audio_source", "microphone")
mic_tab, upload_tab = st.tabs(["Microphone", "Upload audio"])
recorded = None
uploaded = None

with mic_tab:
    st.markdown("#### Record a customer debrief")
    st.caption("Record up to 30–90 seconds, then review playback before processing.")
    recorded = st.audio_input(
        "Start recording",
        key="microphone_recording",
        on_change=select_microphone,
    )
    if recorded:
        st.audio(recorded, format="audio/wav")

with upload_tab:
    st.markdown("#### Upload a recording")
    st.caption("Supported formats: WAV, MP3, and M4A.")
    uploaded = st.file_uploader(
        "Choose an audio file",
        type=["wav", "mp3", "m4a"],
        key="audio_upload",
        on_change=select_upload,
    )
    if uploaded:
        error = validate_audio(uploaded.name)
        if error:
            st.error(error)
        else:
            st.markdown(f"**Selected file:** {html.escape(uploaded.name)}")
            st.audio(uploaded)

audio_bytes, mime_type = get_audio_payload(
    st.session_state["audio_source"],
    recording=recorded,
    uploaded=uploaded,
)
selected_source = st.session_state["audio_source"]
st.caption(
    "Audio to process: "
    + ("microphone recording" if selected_source == "microphone" else uploaded.name if uploaded else "no upload selected")
)

process_col, demo_col = st.columns([1.5, 1])
process = process_col.button("Process Audio", type="primary", width="stretch")
load_demo = demo_col.button("Load demo example", width="stretch")
demo_col.caption("Loads sample visits only; it does not process your recording.")


def add_record_context(batch):
    clients = load_clients()
    for record in batch.records:
        match = match_client(record.client_name, clients)
        record.client_id = match["client_id"] if match["status"] == "Matched" else None
        record.match_status = match["status"]
        record.follow_up_date = (
            resolve_relative_date(record.original_date_expression, reference)
            if record.original_date_expression else None
        )
        record.visit_date = reference
        record.reference_date = reference
        record.message_language = language
        record.follow_up_message = generate_message(record, language)
    return batch


if load_demo:
    st.session_state.pop("batch", None)
    st.session_state.pop("processing_error", None)
    st.session_state.pop("saved_message", None)
    batch = demo_extraction(reference, language)
    st.session_state["batch"] = batch
    st.info("Demo visits loaded. Your audio was not processed.")
elif process:
    st.session_state.pop("batch", None)
    st.session_state.pop("processing_error", None)
    st.session_state.pop("saved_message", None)
    st.session_state.pop("pending_transcript", None)
    try:
        if not audio_bytes:
            st.error("Record a debrief or upload an audio file first.")
            st.stop()
        progress = st.progress(0, text="Preparing audio")
        progress.progress(20, text="Transcribing speech")
        transcript = transcribe_audio(
            audio_bytes, mime_type, language=speech_languages[speech_language]
        )
        st.session_state["pending_transcript"] = transcript
        progress.progress(55, text="Extracting customer requirements")
        try:
            batch = extract_from_transcript(
                transcript, reference.isoformat(), language
            )
            batch = add_record_context(batch)
            st.session_state["batch"] = batch
            st.session_state.pop("processing_error", None)
        except RuntimeError as exc:
            st.session_state["processing_error"] = str(exc)
        if "processing_error" in st.session_state:
            progress.progress(100, text="Transcript ready; extraction needs a retry")
        else:
            progress.progress(100, text="Ready for review")
            st.session_state["batch"] = batch
    except RuntimeError as exc:
        st.error(str(exc))
        if "temporarily overloaded" in str(exc):
            st.info(
                "The recording is still selected. Wait a few minutes, then click "
                "Process Audio again; you do not need to record or upload it again."
            )
        st.stop()
    except Exception as exc:
        logging.error("Unexpected voice-log processing error (%s)", type(exc).__name__)
        st.error(
            "The audio could not be processed. Try a WAV or MP3 recording, "
            "or check the app terminal for an unexpected processing error."
        )
        st.stop()

if st.session_state.get("processing_error"):
    st.error(
        "The recording was transcribed, but visit extraction did not finish. "
        + st.session_state["processing_error"]
    )
    with st.expander("Transcript captured from your audio", expanded=True):
        st.write(st.session_state.get("pending_transcript", ""))
    if "quota or rate limit was reached" in st.session_state["processing_error"]:
        st.info(
            "Your transcript is preserved above. Retry extraction after your Groq quota "
            "resets or you increase its available quota."
        )
    if st.button("Retry extraction from this transcript", type="primary"):
        try:
            batch = extract_from_transcript(
                st.session_state["pending_transcript"],
                reference.isoformat(),
                language,
            )
            batch = add_record_context(batch)
            st.session_state["batch"] = batch
            st.session_state.pop("processing_error", None)
            st.session_state.pop("saved_message", None)
            st.rerun()
        except RuntimeError as exc:
            st.error(str(exc))

if st.session_state.get("saved_message"):
    st.success(st.session_state["saved_message"])

batch = st.session_state.get("batch")
if batch:
    st.subheader("Review extracted visits")
    with st.expander("Transcript generated from audio", expanded=True):
        st.write(batch.transcript or "No transcript was returned.")

    if not batch.records:
        st.warning("No customer visits were detected. Try a clearer recording or review the transcript.")

    for index, record in enumerate(batch.records):
        with st.container(border=True):
            title_col, badge_col = st.columns([4, 1])
            title_col.markdown(f"### Visit {index + 1} · {record.client_name or 'New customer'}")
            mood_class = record.mood.lower().replace(" ", "-")
            badge_col.markdown(
                f'<span class="mood-badge mood-{mood_class}">{record.mood}</span>',
                unsafe_allow_html=True,
            )

            name_col, status_col, id_col = st.columns([1.5, 1, 1])
            record.client_name = name_col.text_input(
                "Client name", record.client_name, key=f"name_{index}"
            )
            statuses = ["Matched", "Possible match", "New or unmatched"]
            status_index = statuses.index(record.match_status)
            record.match_status = status_col.selectbox(
                "Match status", statuses, index=status_index, key=f"match_{index}"
            )
            record.client_id = id_col.text_input(
                "Client ID", record.client_id or "", key=f"id_{index}"
            ) or None

            suggestion = match_client(record.client_name)
            st.caption(
                f"Suggested customer: {suggestion['matched_name'] or 'No match'}"
                f" · Similarity {suggestion['score']}%"
            )

            details_left, details_right = st.columns(2)
            record.requirements = [
                item.strip() for item in details_left.text_area(
                    "Requirements (one per line)",
                    "\n".join(record.requirements),
                    key=f"requirements_{index}",
                ).splitlines() if item.strip()
            ]
            record.summary = details_right.text_area(
                "Visit summary", record.summary, key=f"summary_{index}"
            )
            mood_options = ["Positive", "Neutral", "At risk", "Unclear"]
            record.mood = details_left.selectbox(
                "Customer mood",
                mood_options,
                index=mood_options.index(record.mood),
                key=f"mood_{index}",
            )
            record.concerns = [
                item.strip() for item in details_right.text_area(
                    "Concerns (one per line)",
                    "\n".join(record.concerns),
                    key=f"concerns_{index}",
                ).splitlines() if item.strip()
            ]
            record.next_action = details_left.text_input(
                "Next agreed action", record.next_action, key=f"action_{index}"
            )
            record.original_date_expression = details_right.text_input(
                "Original follow-up expression",
                record.original_date_expression or "",
                key=f"original_date_{index}",
            ) or None

            has_follow_up = st.checkbox(
                "Follow-up date mentioned",
                value=record.follow_up_date is not None,
                key=f"has_followup_{index}",
            )
            record.follow_up_date = (
                st.date_input(
                    "Resolved follow-up date",
                    value=record.follow_up_date or reference,
                    key=f"followup_{index}",
                )
                if has_follow_up else None
            )

            st.markdown("#### Follow-up draft")
            channel_col, message_language_col = st.columns(2)
            channel = channel_col.selectbox(
                "Draft type", ["WhatsApp", "Email"], key=f"channel_{index}"
            )
            message_language = message_language_col.selectbox(
                "Message language",
                ["English", "Hindi", "Telugu"],
                index=["English", "Hindi", "Telugu"].index(language),
                key=f"message_language_{index}",
            )
            message_key = f"message_{index}"
            draft_config_key = f"draft_config_{index}"
            draft_config = (channel, message_language)
            if st.session_state.get(draft_config_key) != draft_config:
                st.session_state[message_key] = generate_message(
                    record, message_language, channel
                )
                st.session_state[draft_config_key] = draft_config
            if st.button("Generate draft", key=f"generate_message_{index}"):
                st.session_state[message_key] = generate_message(
                    record, message_language, channel
                )
            record.follow_up_message = st.text_area(
                "Edit message", 
                value=st.session_state.get(
                    message_key,
                    record.follow_up_message or generate_message(record, message_language, channel),
                ),
                key=message_key,
                height=110,
            )
            safe_message = json.dumps(record.follow_up_message).replace("<", "\\u003c")
            st.components.v1.html(
                f"""
                <button onclick='navigator.clipboard.writeText({safe_message})'
                    style="background:#1769AA;color:white;border:0;border-radius:8px;
                    padding:9px 16px;font-weight:600;cursor:pointer">
                    Copy message
                </button>
                """,
                height=42,
            )
            record.message_language = message_language
            record.needs_manual_review = st.checkbox(
                "Flag for manual review",
                value=record.needs_manual_review,
                key=f"review_{index}",
            )

    if batch.records and st.button("Save visits", type="primary", width="stretch"):
        saved_visit_ids = []
        try:
            for record in batch.records:
                record.reference_date = reference
                record.visit_date = reference
                record.transcript = batch.transcript
                saved_visit_ids.append(db.save_visit(record))
        except Exception as exc:
            logging.exception("Could not save voice-log visits")
            st.error(f"Could not save visits to the database: {exc}")
        else:
            try:
                for visit_id in saved_visit_ids:
                    log_audit(
                        action="CREATE",
                        module="Voice Logs",
                        record_id=visit_id,
                        details="New voice log saved",
                    )
            except Exception as exc:
                logging.exception("Voice logs were saved but audit logging failed")
                st.error(f"Visits were saved, but audit logging failed: {exc}")
            else:
                st.session_state["saved_message"] = (
                    f"Saved {len(saved_visit_ids)} visit record(s)."
                )
                st.rerun()
