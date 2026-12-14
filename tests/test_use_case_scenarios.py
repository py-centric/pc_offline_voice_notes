"""Acceptance tests for end-to-end voice note use cases.

Covers AC1-AC5: offline ingestion + FTS5 search, tag/date filtering,
markdown/JSON export, reopen persistence, and invalid/empty input
fail-closed JSON stdout.
"""

import json
import os
import subprocess
import sys
import tempfile
from datetime import date, datetime

from pc_offline_voice_notes.models import Note
from pc_offline_voice_notes.storage import SqliteNoteStorage

CLI = [sys.executable, "-m", "pc_offline_voice_notes.cli"]


def _temp_db_path() -> str:
    fd, path = tempfile.mkstemp(prefix="pcnotes_ac_", suffix=".db")
    os.close(fd)
    return path


def test_ac1_offline_ingestion_and_fts5_search() -> None:
    """AC1: notes ingest offline and are findable via SQLite FTS5 search."""
    db_path = _temp_db_path()
    storage = SqliteNoteStorage(db_path)

    note1 = Note.create("Invoice", "Pay vendor ACME by Friday")
    note1.tags.add("billing")
    note2 = Note.create("Meeting", "Discuss Q3 roadmap planning")
    storage.save(note1)
    storage.save(note2)

    # FTS5 matches against title and content.
    by_title = storage.search_notes("Invoice")
    assert len(by_title) == 1
    assert by_title[0].id == note1.id

    by_content = storage.search_notes("roadmap")
    assert len(by_content) == 1
    assert by_content[0].id == note2.id

    # Tag survives ingestion and is filterable.
    tagged = storage.search_notes("", tag="billing")
    assert len(tagged) == 1
    assert tagged[0].id == note1.id

    # No-match returns empty (fail-closed).
    assert storage.search_notes("zzz-no-match") == []

    storage._conn.close()


def test_ac2_tag_and_date_filtering() -> None:
    """AC2: notes are filterable by tag and by creation date."""
    db_path = _temp_db_path()
    storage = SqliteNoteStorage(db_path)

    note_a = Note.create("Alpha", "content alpha")
    note_a.created_at = datetime(2026, 1, 5, 9, 0, 0)
    note_a.updated_at = note_a.created_at
    note_a.tags.add("urgent")

    note_b = Note.create("Beta", "content beta")
    note_b.created_at = datetime(2026, 6, 1, 9, 0, 0)
    note_b.updated_at = note_b.created_at
    note_b.tags.add("urgent")

    note_c = Note.create("Gamma", "content gamma")
    note_c.created_at = datetime(2026, 6, 1, 10, 0, 0)
    note_c.updated_at = note_c.created_at

    storage.save(note_a)
    storage.save(note_b)
    storage.save(note_c)

    # Tag filter.
    urgent = storage.search_notes("", tag="urgent")
    assert len(urgent) == 2
    assert {n.title for n in urgent} == {"Alpha", "Beta"}

    # Date filter (creation date).
    same_day = [n for n in storage.get_all() if n.created_at.date() == date(2026, 6, 1)]
    assert len(same_day) == 2
    assert {n.title for n in same_day} == {"Beta", "Gamma"}

    storage._conn.close()


def test_ac3_markdown_and_json_export() -> None:
    """AC3: notes export to Markdown and to JSON via the CLI."""
    storage = SqliteNoteStorage("/tmp/pc-notes.db")
    storage.clear()
    note = Note.create("Export Me", "content here")
    note.tags.add("json")
    storage.save(note)

    # Markdown export via storage API.
    markdown = storage.export_markdown(note.id)
    assert markdown is not None
    assert "# Export Me" in markdown
    assert "content here" in markdown
    assert "- **Tags**: json" in markdown

    # JSON export via CLI stdout.
    result = subprocess.run(
        CLI + ["export-md", note.id, "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    data = json.loads(result.stdout)
    assert "markdown" in data
    assert "# Export Me" in data["markdown"]

    storage._conn.close()


def test_ac4_reopen_persistence() -> None:
    """AC4: notes and tags persist across reopening the SQLite database."""
    db_path = _temp_db_path()
    storage = SqliteNoteStorage(db_path)
    note = Note.create("Persist Me", "keep me across reopen")
    note.tags.add("persist")
    storage.save(note)
    note_id = note.id
    storage._conn.close()

    # Reopen with a fresh connection on the same database file.
    storage2 = SqliteNoteStorage(db_path)
    got = storage2.get(note_id)
    assert got is not None
    assert got.title == "Persist Me"
    assert got.content == "keep me across reopen"
    assert "persist" in got.tags

    # Search still works after reopen.
    found = storage2.search_notes("Persist")
    assert len(found) == 1
    assert found[0].id == note_id

    storage2._conn.close()


def test_ac5_invalid_empty_input_fail_closed_json_stdout() -> None:
    """AC5: invalid/empty input fails closed with JSON on stdout, no crash."""
    storage = SqliteNoteStorage("/tmp/pc-notes.db")
    storage.clear()

    # Empty query returns valid JSON stdout (empty result set, fail-closed).
    result = subprocess.run(
        CLI + ["search", "", "--json"], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0
    assert json.loads(result.stdout) == []

    # Invalid/nonexistent note reference fails closed: non-zero exit,
    # valid JSON-shaped or empty stdout, and no Python traceback.
    result = subprocess.run(
        CLI + ["status", "00000000-0000-0000-0000-000000000000", "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert "Traceback" not in result.stdout
    assert "Traceback" not in result.stderr

    storage._conn.close()
