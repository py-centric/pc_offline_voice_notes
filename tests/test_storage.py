"""Tests for storage module."""

from pc_offline_voice_notes.models import Note, NoteStatus
from pc_offline_voice_notes.storage import NoteStorage


class TestNoteStorage:
    """Tests for NoteStorage class."""

    def setup_method(self) -> None:
        self.storage = NoteStorage()

    def test_save_and_get(self) -> None:
        note = Note.create("Test Title", "Test content")
        saved = self.storage.save(note)
        assert saved is note

        retrieved = self.storage.get(note.id)
        assert retrieved is note
        assert retrieved.title == "Test Title"
        assert retrieved.content == "Test content"

    def test_get_nonexistent(self) -> None:
        result = self.storage.get("nonexistent-id")
        assert result is None

    def test_get_all_empty(self) -> None:
        notes = self.storage.get_all()
        assert notes == []

    def test_get_all_sorted_by_created_desc(self) -> None:
        note1 = Note.create("First")
        note2 = Note.create("Second")
        note3 = Note.create("Third")

        self.storage.save(note1)
        self.storage.save(note2)
        self.storage.save(note3)

        notes = self.storage.get_all()
        assert len(notes) == 3
        assert notes[0].title == "Third"
        assert notes[1].title == "Second"
        assert notes[2].title == "First"

    def test_get_by_status(self) -> None:
        note1 = Note.create("Pending 1")
        note1.update_status(NoteStatus.PENDING)

        note2 = Note.create("Completed 1")
        note2.update_status(NoteStatus.COMPLETED)

        note3 = Note.create("Pending 2")
        note3.update_status(NoteStatus.PENDING)

        note4 = Note.create("Processing 1")
        note4.update_status(NoteStatus.PROCESSING)

        self.storage.save(note1)
        self.storage.save(note2)
        self.storage.save(note3)
        self.storage.save(note4)

        pending = self.storage.get_by_status(NoteStatus.PENDING)
        assert len(pending) == 2
        assert all(n.status == NoteStatus.PENDING for n in pending)

        completed = self.storage.get_by_status(NoteStatus.COMPLETED)
        assert len(completed) == 1
        assert completed[0].title == "Completed 1"

        failed = self.storage.get_by_status(NoteStatus.FAILED)
        assert failed == []

    def test_delete_existing(self) -> None:
        note = Note.create("Test Title")
        self.storage.save(note)
        assert self.storage.count() == 1

        result = self.storage.delete(note.id)
        assert result is True
        assert self.storage.count() == 0
        assert self.storage.get(note.id) is None

    def test_delete_nonexistent(self) -> None:
        result = self.storage.delete("nonexistent-id")
        assert result is False

    def test_clear(self) -> None:
        for i in range(5):
            note = Note.create(f"Note {i}")
            self.storage.save(note)

        assert self.storage.count() == 5
        deleted_count = self.storage.clear()
        assert deleted_count == 5
        assert self.storage.count() == 0
        assert self.storage.get_all() == []

    def test_count(self) -> None:
        assert self.storage.count() == 0

        self.storage.save(Note.create("Note 1"))
        assert self.storage.count() == 1

        self.storage.save(Note.create("Note 2"))
        assert self.storage.count() == 2

        self.storage.delete(self.storage.get_all()[0].id)
        assert self.storage.count() == 1