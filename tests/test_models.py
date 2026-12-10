"""Tests for models module."""

from datetime import datetime

from pc_offline_voice_notes.models import Note, NoteStatus


class TestNoteStatus:
    """Tests for NoteStatus enum."""

    def test_status_values(self) -> None:
        assert NoteStatus.PENDING.value == "pending"
        assert NoteStatus.PROCESSING.value == "processing"
        assert NoteStatus.COMPLETED.value == "completed"
        assert NoteStatus.FAILED.value == "failed"


class TestNote:
    """Tests for Note class."""

    def test_create_note(self) -> None:
        note = Note.create("Test Title", "Test content")
        assert note.title == "Test Title"
        assert note.content == "Test content"
        assert note.status == NoteStatus.PENDING
        assert note.id is not None
        assert len(note.id) > 0
        assert isinstance(note.created_at, datetime)
        assert isinstance(note.updated_at, datetime)
        assert note.duration_seconds == 0.0

    def test_create_note_empty_content(self) -> None:
        note = Note.create("Test Title")
        assert note.content == ""

    def test_update_content(self) -> None:
        note = Note.create("Test Title", "Original")
        original_updated = note.updated_at
        note.update_content("Updated content")
        assert note.content == "Updated content"
        assert note.updated_at > original_updated

    def test_update_status(self) -> None:
        note = Note.create("Test Title")
        original_updated = note.updated_at
        note.update_status(NoteStatus.PROCESSING)
        assert note.status == NoteStatus.PROCESSING
        assert note.updated_at > original_updated

    def test_set_duration_valid(self) -> None:
        note = Note.create("Test Title")
        note.set_duration(10.5)
        assert note.duration_seconds == 10.5

    def test_set_duration_zero(self) -> None:
        note = Note.create("Test Title")
        note.set_duration(0.0)
        assert note.duration_seconds == 0.0

    def test_set_duration_negative_raises(self) -> None:
        note = Note.create("Test Title")
        try:
            note.set_duration(-1.0)
            assert False, "Expected ValueError"
        except ValueError:
            pass

    def test_is_complete_true(self) -> None:
        note = Note.create("Test Title")
        note.update_status(NoteStatus.COMPLETED)
        assert note.is_complete() is True

    def test_is_complete_false(self) -> None:
        note = Note.create("Test Title")
        assert note.is_complete() is False

        note.update_status(NoteStatus.PROCESSING)
        assert note.is_complete() is False

        note.update_status(NoteStatus.FAILED)
        assert note.is_complete() is False

    def test_str_representation(self) -> None:
        note = Note.create("Test Title")
        str_repr = str(note)
        assert "Note(" in str_repr
        assert note.id[:8] in str_repr
        assert "Test Title" in str_repr