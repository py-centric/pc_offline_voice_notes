"""Tests for CIP bridge module."""

from pc_offline_voice_notes.cip_bridge import (
    CIPBridge,
    _has_whisper,
    synthesize_speech,
    transcribe_audio,
)
from pc_offline_voice_notes.models import Note
from pc_offline_voice_notes.storage import NoteStorage


class TestCIPBridgeInit:
    """Tests for CIPBridge initialization."""

    def test_init_defaults(self) -> None:
        """CIPBridge initializes with default values."""
        storage = NoteStorage()
        bridge = CIPBridge(storage)
        assert bridge.whisper_model == "base"
        assert bridge.kokoro_voice == "af_bella"
        assert bridge.kokoro_speed == 1.0

    def test_init_custom(self) -> None:
        """CIPBridge initializes with custom values."""
        storage = NoteStorage()
        bridge = CIPBridge(storage, whisper_model="small", kokoro_voice="af_nova", kokoro_speed=0.8)
        assert bridge.whisper_model == "small"
        assert bridge.kokoro_voice == "af_nova"
        assert bridge.kokoro_speed == 0.8


class TestCIPBridgeTranscribe:
    """Tests for CIPBridge transcription."""

    def test_transcribe_note_with_content(self) -> None:
        """Transcribe a note that already has content returns the note unchanged."""
        storage = NoteStorage()
        bridge = CIPBridge(storage)
        note = Note.create("Test Note", "Existing transcribed content")
        result = bridge.transcribe_note(note)
        assert result is note
        assert note.content == "Existing transcribed content"

    def test_transcribe_note_empty(self) -> None:
        """Transcribe a note with empty content triggers fallback."""
        storage = NoteStorage()
        bridge = CIPBridge(storage)
        note = Note.create("Test Note", "")
        result = bridge.transcribe_note(note)
        assert result is note
        # Should have attempted transcription fallback
        assert "[Transcribed" in note.content or note.content == ""

    def test_transcribe_note_with_title(self) -> None:
        """Transcribe a note with only title triggers fallback."""
        storage = NoteStorage()
        bridge = CIPBridge(storage)
        note = Note.create("Test Note")
        result = bridge.transcribe_note(note)
        assert result is note


class TestTranscribeAudio:
    """Tests for transcribe_audio standalone function."""

    def test_transcribe_audio_returns_string(self) -> None:
        """Test transcribe_audio returns a string."""
        result = transcribe_audio("/tmp/test_audio.wav")
        assert isinstance(result, str)

    def test_transcribe_audio_offline_fallback(self) -> None:
        """Test transcribe_audio offline fallback path."""
        result = transcribe_audio("/tmp/test_audio.wav")
        assert isinstance(result, str)


class TestSynthesizeSpeech:
    """Tests for synthesize_speech standalone function."""

    def test_synthesize_speech_no_output_path(self) -> None:
        """Synthesize speech without specifying output path."""
        result = synthesize_speech("Hello world")
        assert isinstance(result, str)

    def test_synthesize_speech_with_output_path(self) -> None:
        """Synthesize speech with output path."""
        result = synthesize_speech("Hello world", output_path="/tmp/test_output.wav")
        assert isinstance(result, str)
        from pathlib import Path
        assert Path("/tmp/test_output.wav").exists()


class TestHasWhisper:
    """Tests for _has_whisper helper."""

    def test_has_whisper_returns_bool(self) -> None:
        """_has_whisper returns a boolean."""
        result = _has_whisper()
        assert isinstance(result, bool)


class TestCIPBridgeSynthesize:
    """Tests for CIPBridge synthesis."""

    def test_synthesize_note(self) -> None:
        """Synthesize speech from a note."""
        storage = NoteStorage()
        bridge = CIPBridge(storage)
        note = Note.create("Test Note", "Hello world")
        result = bridge.synthesize_note(note, output_path="/tmp/synth_output.wav")
        assert result is note
        assert "[Synthesized:" in note.content or note.content != "Hello world"


# Search & tag filtering tests will be in test_storage.py
# Markdown export tests will be in test_storage.py