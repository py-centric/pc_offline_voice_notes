"""Storage layer for voice notes."""

from .models import Note, NoteStatus


class NoteStorage:
    """In-memory storage for voice notes."""

    def __init__(self) -> None:
        self._notes: dict[str, Note] = {}

    def save(self, note: Note) -> Note:
        """Save a note to storage."""
        self._notes[note.id] = note
        return note

    def get(self, note_id: str) -> Note | None:
        """Retrieve a note by ID."""
        return self._notes.get(note_id)

    def get_all(self) -> list[Note]:
        """Get all notes sorted by creation time (newest first)."""
        return sorted(self._notes.values(), key=lambda n: n.created_at, reverse=True)

    def get_by_status(self, status: NoteStatus) -> list[Note]:
        """Get all notes with a specific status."""
        return [note for note in self._notes.values() if note.status == status]

    def delete(self, note_id: str) -> bool:
        """Delete a note by ID. Returns True if deleted."""
        if note_id in self._notes:
            del self._notes[note_id]
            return True
        return False

    def clear(self) -> int:
        """Clear all notes. Returns count of deleted notes."""
        count = len(self._notes)
        self._notes.clear()
        return count

    def count(self) -> int:
        """Return total number of notes."""
        return len(self._notes)

    def add_tag(self, note_id: str, tag: str) -> bool:
        """Add a tag to a note. Returns True if tag was added."""
        note = self._notes.get(note_id)
        if note is None:
            return False
        note.tags.add(tag)
        return True

    def remove_tag(self, note_id: str, tag: str) -> bool:
        """Remove a tag from a note. Returns True if tag was removed."""
        note = self._notes.get(note_id)
        if note is None:
            return False
        note.tags.discard(tag)
        return True

    def search_notes(self, query: str, tag: str | None = None) -> list[Note]:
        """Search notes by query string, optionally filtered by tag.

        The query is matched against note title and content (case-insensitive).
        If tag is provided, only notes containing that tag are additionally filtered.
        """
        query_lower = query.lower()
        results: list[Note] = []
        for note in self._notes.values():
            # Filter by tag if provided
            if tag is not None and tag not in note.tags:
                continue
            # Match against title and content (case-insensitive)
            if query_lower in note.title.lower() or query_lower in note.content.lower():
                results.append(note)
        return sorted(results, key=lambda n: n.created_at, reverse=True)

    def export_markdown(self, note_id: str) -> str | None:
        """Export a single note as Markdown format. Returns None if not found."""
        note = self._notes.get(note_id)
        if note is None:
            return None
        lines: list[str] = []
        lines.append(f"# {note.title}")
        lines.append("")
        if note.content:
            lines.append(note.content)
        lines.append("")
        # Metadata
        lines.append("## Metadata")
        lines.append("")
        lines.append(f"- **ID**: {note.id}")
        lines.append(f"- **Status**: {note.status.value}")
        lines.append(f"- **Created**: {note.created_at.isoformat()}")
        if note.tags:
            tags_str = ", ".join(sorted(note.tags))
            lines.append(f"- **Tags**: {tags_str}")
        lines.append(f"- **Duration**: {note.duration_seconds}s")
        lines.append("")
        lines.append("---\n")
        return "\n".join(lines)

    def export_all_markdown(self, out_dir: str) -> list[str]:
        """Export all notes as Markdown files to out_dir. Returns list of file paths created."""
        import os

        os.makedirs(out_dir, exist_ok=True)
        created: list[str] = []
        for note in self.get_all():
            markdown = self.export_markdown(note.id)
            if markdown is not None:
                safe_title = "".join(c if c.isalnum() or c in "-_" else "_" for c in note.title)
                safe_title = safe_title[:50]  # truncate if too long
                filepath = os.path.join(out_dir, f"{note.id}_{safe_title}.md")
                with open(filepath, "w", encoding="utf-8") as f:
                    f.write(markdown)
                created.append(filepath)
        return created