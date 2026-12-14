"""Storage layer for voice notes."""

import sqlite3
from datetime import datetime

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


class SqliteNoteStorage:
    """SQLite-backed storage for voice notes with FTS5 search.

    Uses a SQLite database with an FTS5 virtual table for fast
    full-text search against note title and content, plus tag filtering.
    The FTS5 table stores ``note_id`` as a text column mapping to
    ``notes.id``.
    """

    def __init__(self, db_path: str | None = None) -> None:
        self.db_path = db_path or ":memory:"
        self._conn = sqlite3.connect(self.db_path)
        self._conn.execute(
            "CREATE TABLE IF NOT EXISTS notes "
            "(id TEXT PRIMARY KEY, title TEXT, content TEXT, "
            "status TEXT, created_at TEXT, updated_at TEXT, "
            "duration_seconds REAL)"
        )
        self._conn.execute(
            "CREATE VIRTUAL TABLE IF NOT EXISTS notes_fts "
            "USING fts5(note_id, title, content)"
        )
        self._conn.execute(
            "CREATE TABLE IF NOT EXISTS note_tags "
            "(note_id TEXT NOT NULL, tag TEXT NOT NULL, "
            "PRIMARY KEY (note_id, tag))"
        )
        self._conn.commit()

    def _load_tags(self, note_id: str) -> set[str]:
        """Load the tags for a note from the note_tags table."""
        rows = self._conn.execute(
            "SELECT tag FROM note_tags WHERE note_id = ? ORDER BY tag",
            (note_id,),
        ).fetchall()
        return {row[0] for row in rows}

    def _reindex_note(self, note: Note) -> None:
        """Sync a note's title and content into the FTS5 index.

        The FTS row stores ``note_id`` so it can be joined back to
        ``notes.id`` in ``search_notes``.
        """
        self._conn.execute(
            "DELETE FROM notes_fts WHERE note_id = ?", (note.id,)
        )
        self._conn.execute(
            "INSERT INTO notes_fts(note_id, title, content) VALUES (?, ?, ?)",
            (note.id, note.title, note.content),
        )
        self._conn.commit()

    def save(self, note: Note) -> Note:
        """Save a note to storage, updating FTS5 index."""
        self._conn.execute(
            "INSERT OR REPLACE INTO notes (id, title, content, status, created_at, updated_at, duration_seconds) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                note.id,
                note.title,
                note.content,
                note.status.value,
                note.created_at.isoformat(),
                note.updated_at.isoformat(),
                note.duration_seconds,
            ),
        )
        self._conn.execute("DELETE FROM note_tags WHERE note_id = ?", (note.id,))
        for tag in sorted(note.tags):
            self._conn.execute(
                "INSERT OR IGNORE INTO note_tags (note_id, tag) VALUES (?, ?)",
                (note.id, tag),
            )
        self._reindex_note(note)
        self._conn.commit()
        return note

    def get(self, note_id: str) -> Note | None:
        """Retrieve a note by ID."""
        row = self._conn.execute(
            "SELECT id, title, content, status, created_at, updated_at, duration_seconds FROM notes WHERE id = ?",
            (note_id,),
        ).fetchone()
        if row is None:
            return None
        note = Note(
            id=row[0],
            title=row[1],
            content=row[2],
            status=NoteStatus(row[3]),
            created_at=datetime.fromisoformat(row[4]),
            updated_at=datetime.fromisoformat(row[5]),
            duration_seconds=row[6] or 0.0,
            tags=self._load_tags(row[0]),
        )
        return note

    def get_all(self) -> list[Note]:
        """Get all notes sorted by creation time (newest first)."""
        rows = self._conn.execute(
            "SELECT id, title, content, status, created_at, updated_at, duration_seconds FROM notes ORDER BY created_at DESC"
        ).fetchall()
        notes: list[Note] = []
        for row in rows:
            note = Note(
                id=row[0],
                title=row[1],
                content=row[2],
                status=NoteStatus(row[3]),
                created_at=datetime.fromisoformat(row[4]),
                updated_at=datetime.fromisoformat(row[5]),
                duration_seconds=row[6] or 0.0,
                tags=self._load_tags(row[0]),
            )
            notes.append(note)
        return notes

    def get_by_status(self, status: NoteStatus) -> list[Note]:
        """Get all notes with a specific status."""
        rows = self._conn.execute(
            "SELECT id, title, content, status, created_at, updated_at, duration_seconds FROM notes WHERE status = ? ORDER BY created_at DESC",
            (status.value,),
        ).fetchall()
        notes: list[Note] = []
        for row in rows:
            note = Note(
                id=row[0],
                title=row[1],
                content=row[2],
                status=NoteStatus(row[3]),
                created_at=datetime.fromisoformat(row[4]),
                updated_at=datetime.fromisoformat(row[5]),
                duration_seconds=row[6] or 0.0,
                tags=self._load_tags(row[0]),
            )
            notes.append(note)
        return notes

    def delete(self, note_id: str) -> bool:
        """Delete a note by ID. Returns True if deleted."""
        cur = self._conn.execute("SELECT 1 FROM notes WHERE id = ?", (note_id,))
        if cur.fetchone() is None:
            return False
        self._conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))
        self._conn.execute("DELETE FROM notes_fts WHERE note_id = ?", (note_id,))
        self._conn.execute("DELETE FROM note_tags WHERE note_id = ?", (note_id,))
        self._conn.commit()
        return True

    def clear(self) -> int:
        """Clear all notes. Returns count of deleted notes."""
        count = self._conn.execute("SELECT COUNT(*) FROM notes").fetchone()[0]
        self._conn.execute("DELETE FROM notes")
        self._conn.execute("DELETE FROM notes_fts")
        self._conn.execute("DELETE FROM note_tags")
        self._conn.commit()
        return count

    def count(self) -> int:
        """Return total number of notes."""
        return self._conn.execute("SELECT COUNT(*) FROM notes").fetchone()[0]

    def add_tag(self, note_id: str, tag: str) -> bool:
        """Add a tag to a note. Returns True if tag was added."""
        if self._conn.execute("SELECT 1 FROM notes WHERE id = ?", (note_id,)).fetchone() is None:
            return False
        self._conn.execute(
            "INSERT OR IGNORE INTO note_tags (note_id, tag) VALUES (?, ?)", (note_id, tag)
        )
        self._conn.commit()
        return True

    def remove_tag(self, note_id: str, tag: str) -> bool:
        """Remove a tag from a note. Returns True if tag was removed."""
        cur = self._conn.execute(
            "DELETE FROM note_tags WHERE note_id = ? AND tag = ?", (note_id, tag)
        )
        self._conn.commit()
        return cur.rowcount > 0

    def search_notes(self, query: str, tag: str | None = None) -> list[Note]:
        """Search notes by query string, optionally filtered by tag.

        Uses FTS5 full-text search against title and content,
        optionally filtered by tag. Results are mapped back to note
        records via the FTS ``note_id`` column joined to ``notes.id``.
        """
        if query:
            fts_query = f'"{query}"'
            rows = self._conn.execute(
                "SELECT n.id, n.title, n.content, n.status, n.created_at, n.updated_at, n.duration_seconds "
                "FROM notes n "
                "WHERE n.id IN (SELECT note_id FROM notes_fts WHERE notes_fts MATCH ?) "
                "ORDER BY n.created_at DESC",
                (fts_query,),
            ).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT id, title, content, status, created_at, updated_at, duration_seconds "
                "FROM notes ORDER BY created_at DESC"
            ).fetchall()
        notes: list[Note] = []
        for row in rows:
            note = Note(
                id=row[0],
                title=row[1],
                content=row[2],
                status=NoteStatus(row[3]),
                created_at=datetime.fromisoformat(row[4]),
                updated_at=datetime.fromisoformat(row[5]),
                duration_seconds=row[6] or 0.0,
                tags=self._load_tags(row[0]),
            )
            notes.append(note)
        if tag:
            notes = [n for n in notes if tag in n.tags]
        return notes

    def export_markdown(self, note_id: str) -> str | None:
        """Export a single note as Markdown format. Returns None if not found."""
        note = self.get(note_id)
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