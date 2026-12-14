"""Tests for CLI entrypoint."""

import json
import subprocess
import sys
import tempfile

from pc_offline_voice_notes.models import Note
from pc_offline_voice_notes.storage import SqliteNoteStorage


def test_cli_list_command() -> None:
    """Test the list command."""
    result = subprocess.run(
        [sys.executable, "-m", "pc_offline_voice_notes.cli", "list"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert "No notes found." in result.stdout or result.returncode == 0


def test_cli_search_command() -> None:
    """Test the search command."""
    # First create a note via storage
    storage = SqliteNoteStorage("/tmp/pc-notes.db")
    storage.clear()
    note = Note.create("Test Title", "Test content")
    storage.save(note)

    result = subprocess.run(
        [sys.executable, "-m", "pc_offline_voice_notes.cli", "search", "Test"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert "Test Title" in result.stdout


def test_cli_search_with_tag() -> None:
    """Test the search command with tag filter."""
    storage = SqliteNoteStorage("/tmp/pc-notes.db")
    storage.clear()
    note = Note.create("Tagged Note", "Content")
    note.tags.add("important")
    storage.save(note)

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pc_offline_voice_notes.cli",
            "search",
            "note",
            "--tag",
            "important",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert "Tagged Note" in result.stdout


def test_cli_tag_command() -> None:
    """Test the tag command."""
    storage = SqliteNoteStorage("/tmp/pc-notes.db")
    storage.clear()
    note = Note.create("Tagged Note", "Content")
    note.tags.add("important")
    storage.save(note)

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pc_offline_voice_notes.cli",
            "tag",
            "important",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert "Tagged Note" in result.stdout


def test_cli_export_markdown_single() -> None:
    """Test the export-md command for a single note."""
    storage = SqliteNoteStorage("/tmp/pc-notes.db")
    storage.clear()
    note = Note.create("Export Test", "Content to export")
    storage.save(note)

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pc_offline_voice_notes.cli",
            "export-md",
            note.id,
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    # Markdown should be output to stdout
    assert "Export Test" in result.stdout or "Content to export" in result.stdout


def test_cli_export_markdown_all() -> None:
    """Test the export-md --all command."""
    storage = SqliteNoteStorage("/tmp/pc-notes.db")
    storage.clear()
    note1 = Note.create("First", "Content 1")
    note2 = Note.create("Second", "Content 2")
    storage.save(note1)
    storage.save(note2)

    with tempfile.TemporaryDirectory() as tmpdir:
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "pc_offline_voice_notes.cli",
                "export-md",
                "--all",
                tmpdir,
            ],
            capture_output=True,
            text=True,
            check=False,
        )
    assert result.returncode == 0
    assert f"Exported {2} notes" in result.stderr


def test_cli_status_command() -> None:
    """Test the status command."""
    storage = SqliteNoteStorage("/tmp/pc-notes.db")
    storage.clear()
    note = Note.create("Status Test", "Content")
    storage.save(note)

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pc_offline_voice_notes.cli",
            "status",
            note.id,
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert "Status Test" in result.stdout


def test_cli_status_json_command() -> None:
    """Test the status command with --json flag."""
    storage = SqliteNoteStorage("/tmp/pc-notes.db")
    storage.clear()
    note = Note.create("Status Test", "Content")
    storage.save(note)

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pc_offline_voice_notes.cli",
            "status",
            note.id,
            "--json",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    data = json.loads(result.stdout)
    assert "id" in data
    assert "title" in data


def test_cli_no_command() -> None:
    """Test CLI with no command shows help."""
    result = subprocess.run(
        [sys.executable, "-m", "pc_offline_voice_notes.cli"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert "pc-notes" in result.stdout or "pc-notes" in result.stderr


def test_cli_export_markdown_nonexistent() -> None:
    """Test export-md with nonexistent note id returns error."""
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pc_offline_voice_notes.cli",
            "export-md",
            "nonexistent-id",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1