from io import BytesIO

from services.audio_service import get_audio_payload, validate_audio


def audio_file(name: str, data: bytes):
    file = BytesIO(data)
    file.name = name
    return file


def test_microphone_source_takes_precedence_over_stale_upload():
    recording = audio_file("recording.wav", b"new microphone audio")
    old_upload = audio_file("old.mp3", b"previous uploaded audio")

    content, mime_type = get_audio_payload("microphone", recording, old_upload)

    assert content == b"new microphone audio"
    assert mime_type == "audio/wav"


def test_upload_source_uses_uploaded_file():
    uploaded = audio_file("visit.m4a", b"uploaded audio")

    content, mime_type = get_audio_payload("upload", uploaded=uploaded)

    assert content == b"uploaded audio"
    assert mime_type == "audio/mp4"


def test_unsupported_upload_is_rejected():
    assert validate_audio("visit.txt") is not None
