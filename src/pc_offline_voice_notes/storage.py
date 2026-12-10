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