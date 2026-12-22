from pathlib import Path


SUPPORTED_EXTENSIONS = {".wav", ".mp3", ".m4a"}


def validate_audio(filename: str) -> str | None:
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        return "Unsupported audio format. Please upload WAV, MP3, or M4A."
    return None


def get_audio_payload(source: str, recording=None, uploaded=None):
    if source == "microphone":
        if recording is None:
            return None, None
        return recording.getvalue(), "audio/wav"

    if source == "upload":
        if uploaded is None:
            return None, None
        error = validate_audio(uploaded.name)
        if error:
            raise ValueError(error)
        suffix = Path(uploaded.name).suffix.lower()
        mime_type = {
            ".m4a": "audio/mp4",
            ".mp3": "audio/mpeg",
            ".wav": "audio/wav",
        }[suffix]
        return uploaded.getvalue(), mime_type

    raise ValueError("Choose microphone recording or audio upload.")
