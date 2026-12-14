"""Tests for storage module."""

from pathlib import Path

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

    # ---- Search & tag filtering ----

    def test_search_by_query(self) -> None:
        """Search notes by query string matches title and content."""
        self.storage.save(Note.create("Hello World", "Content about apples"))
        self.storage.save(Note.create("Goodbye World", "Content about bananas"))
        self.storage.save(Note.create("Different Title", "Content about carrots"))

        results = self.storage.search_notes("hello")
        assert len(results) == 1
        assert results[0].title == "Hello World"

        results = self.storage.search_notes("world")
        assert len(results) == 2
        titles = {n.title for n in results}
        assert "Hello World" in titles
        assert "Goodbye World" in titles

    def test_search_by_query_case_insensitive(self) -> None:
        """Search is case-insensitive."""
        self.storage.save(Note.create("Hello World", "Content about apples"))

        results = self.storage.search_notes("HELLO")
        assert len(results) == 1

        results = self.storage.search_notes("Hello")
        assert len(results) == 1

    def test_search_with_tag_filter(self) -> None:
        """Search with tag filter only returns notes with that tag."""
        note1 = Note.create("Tagged Note 1")
        note1.tags.add("important")
        note2 = Note.create("Tagged Note 2")
        note2.tags.add("important")
        note3 = Note.create("Untagged Note")

        self.storage.save(note1)
        self.storage.save(note2)
        self.storage.save(note3)

        results = self.storage.search_notes("note", tag="important")
        assert len(results) == 2
        assert all("important" in n.tags for n in results)

    def test_search_with_tag_filter_no_match(self) -> None:
        """Search with tag filter returns no notes when no notes have the tag."""
        note1 = Note.create("Note 1")
        note2 = Note.create("Note 2")

        self.storage.save(note1)
        self.storage.save(note2)

        results = self.storage.search_notes("note", tag="missing")
        assert len(results) == 0

    def test_search_empty_query_with_tag(self) -> None:
        """Search with empty query and tag filter returns notes with that tag."""
        note1 = Note.create("Note 1")
        note1.tags.add("python")
        note2 = Note.create("Note 2")
        note2.tags.add("python")
        note3 = Note.create("Note 3")

        self.storage.save(note1)
        self.storage.save(note2)
        self.storage.save(note3)

        results = self.storage.search_notes("", tag="python")
        assert len(results) == 2
        assert all("python" in n.tags for n in results)

    # ---- Markdown export ----

    def test_export_markdown_single(self) -> None:
        """Export a single note as Markdown format."""
        note = Note.create("Test Title", "Test content")
        note.tags.add("tag1")
        note.tags.add("tag2")
        self.storage.save(note)

        markdown = self.storage.export_markdown(note.id)
        assert markdown is not None
        assert "# Test Title" in markdown
        assert "Test content" in markdown
        assert "## Metadata" in markdown
        assert "- **ID**: " in markdown
        assert "- **Status**: " in markdown
        assert "- **Created**: " in markdown
        assert "- **Tags**: tag1, tag2" in markdown
        assert "- **Duration**: 0.0s" in markdown
        assert "---\n" in markdown

    def test_export_markdown_no_tags(self) -> None:
        """Export a single note without tags."""
        note = Note.create("Test Title", "Test content")
        self.storage.save(note)

        markdown = self.storage.export_markdown(note.id)
        assert markdown is not None
        assert "# Test Title" in markdown
        assert "Test content" in markdown

    def test_export_markdown_nonexistent(self) -> None:
        """Export a non-existent note returns None."""
        markdown = self.storage.export_markdown("nonexistent-id")
        assert markdown is None

    def test_export_all_markdown(self) -> None:
        """Export all notes as Markdown files to a directory."""
        note1 = Note.create("First Note", "Content 1")
        note2 = Note.create("Second Note", "Content 2")
        self.storage.save(note1)
        self.storage.save(note2)

        import tempfile

        with tempfile.TemporaryDirectory() as tmpdir:
            created = self.storage.export_all_markdown(tmpdir)
            assert len(created) == 2
            # Verify files exist using open()
            for filepath in created:
                with open(filepath, "r") as f:
                    content = f.read()
                assert "#" in content  # Should have a title

    def test_export_all_markdown_empty(self) -> None:
        """Export all markdown with no notes creates no files."""
        import tempfile

        with tempfile.TemporaryDirectory() as tmpdir:
            created = self.storage.export_all_markdown(tmpdir)
            assert created == []
            # Verify no files were created
            assert len(list(Path(tmpdir).glob("*.md"))) == 0