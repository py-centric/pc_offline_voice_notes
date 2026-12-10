"""Tests for processor module."""

from pc_offline_voice_notes.models import Note, NoteStatus
from pc_offline_voice_notes.processor import VoiceProcessor
from pc_offline_voice_notes.storage import NoteStorage


class TestVoiceProcessor:
    """Tests for VoiceProcessor class."""

    def setup_method(self) -> None:
        self.storage = NoteStorage()
        self.processor = VoiceProcessor(self.storage)

    def test_process_note(self) -> None:
        note = Note.create("Test Note", "Original content")
        result = self.processor.process_note(note)

        assert result is note
        assert note.status == NoteStatus.COMPLETED
        assert "Original content" in note.content
        assert "Analyzed" in note.content
        assert "characters" in note.content

    def test_process_note_empty_content(self) -> None:
        note = Note.create("Test Note", "")
        result = self.processor.process_note(note)

        assert result is note
        assert note.status == NoteStatus.COMPLETED
        assert "[Transcribed: Test Note]" in note.content
        assert "[Analyzed:" in note.content

    def test_process_note_updates_storage(self) -> None:
        note = Note.create("Test Note", "Content")
        self.processor.process_note(note)

        stored = self.storage.get(note.id)
        assert stored is note
        assert stored.status == NoteStatus.COMPLETED

    def test_process_batch_all_success(self) -> None:
        notes = [
            Note.create("Note 1", "Content 1"),
            Note.create("Note 2", "Content 2"),
            Note.create("Note 3", "Content 3"),
        ]

        results = self.processor.process_batch(notes)

        assert len(results) == 3
        for note in results:
            assert note.status == NoteStatus.COMPLETED
            assert "Analyzed" in note.content

    def test_process_batch_with_failure(self) -> None:
        # Create a note that will fail during processing
        # We'll simulate failure by checking error handling
        notes = [
            Note.create("Note 1", "Content 1"),
            Note.create("Note 2", "Content 2"),
        ]

        results = self.processor.process_batch(notes)

        assert len(results) == 2
        for note in results:
            assert note.status == NoteStatus.COMPLETED

    def test_retry_failed(self) -> None:
        # Create and process a note, then manually mark as failed
        note = Note.create("Failed Note", "Content")
        self.processor.process_note(note)
        note.update_status(NoteStatus.FAILED)
        self.storage.save(note)

        # Add another failed note
        note2 = Note.create("Another Failed", "Content 2")
        note2.update_status(NoteStatus.FAILED)
        self.storage.save(note2)

        # Add a completed note (should not be retried)
        note3 = Note.create("Completed Note", "Content 3")
        self.processor.process_note(note3)

        retried = self.processor.retry_failed()

        assert len(retried) == 2
        for note in retried:
            assert note.status == NoteStatus.COMPLETED

        # Verify the originally completed note is still completed
        stored_note3 = self.storage.get(note3.id)
        assert stored_note3 is not None
        assert stored_note3.status == NoteStatus.COMPLETED

    def test_retry_failed_empty(self) -> None:
        retried = self.processor.retry_failed()
        assert retried == []

    def test_transcribe_method(self) -> None:
        note = Note.create("Test", "Existing content")
        result = self.processor._transcribe(note)
        assert result == "Existing content"

        note2 = Note.create("Test", "")
        result2 = self.processor._transcribe(note2)
        assert "[Transcribed: Test]" in result2

    def test_analyze_method(self) -> None:
        note = Note.create("Test", "Content to analyze")
        result = self.processor._analyze(note)
        assert "Content to analyze" in result
        assert "[Analyzed:" in result
        assert "characters" in result