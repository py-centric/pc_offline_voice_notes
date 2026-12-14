"""CLI entrypoint for pc_offline_voice_notes."""

from __future__ import annotations

import argparse
import json
import sys

from .models import Note
from .storage import NoteStorage, SqliteNoteStorage


def _format_note_json(note: Note) -> dict:
    """Format a note as a JSON-safe dictionary."""
    return {
        "id": note.id,
        "title": note.title,
        "content": note.content,
        "status": note.status.value,
        "created_at": note.created_at.isoformat(),
        "updated_at": note.updated_at.isoformat(),
        "duration_seconds": note.duration_seconds,
        "tags": sorted(note.tags),
    }


def _run_list(args: argparse.Namespace, storage: NoteStorage) -> int:
    """Run the list command."""
    notes = storage.get_all()
    if args.json:
        output = [{"id": n.id, "title": n.title, "status": n.status.value} for n in notes]
        print(json.dumps(output), file=sys.stdout)
        return 0
    if not notes:
        print("No notes found.", file=sys.stderr)
        return 0
    for note in notes:
        tags_str = f" tags={sorted(note.tags)}" if note.tags else ""
        print(f"{note.id}: {note.title} (status={note.status.value}{tags_str})")
    return 0


def _run_search(args: argparse.Namespace, storage: NoteStorage) -> int:
    """Run the search command."""
    notes = storage.search_notes(args.query, args.tag)
    if args.json:
        output = [_format_note_json(n) for n in notes]
        print(json.dumps(output), file=sys.stdout)
        return 0
    if not notes:
        print(f"No notes matching query '{args.query}'", file=sys.stderr)
        if args.tag:
            print(f"(tag filter: {args.tag})", file=sys.stderr)
        return 0
    for note in notes:
        tags_str = f" tags={sorted(note.tags)}" if note.tags else ""
        print(f"{note.id}: {note.title} (status={note.status.value}{tags_str})")
    return 0


def _run_tag_cmd(args: argparse.Namespace, storage: NoteStorage) -> int:
    """Run the tag command (filter notes by tag)."""
    notes = storage.search_notes("", tag=args.tag)
    if args.json:
        output = [_format_note_json(n) for n in notes]
        print(json.dumps(output), file=sys.stdout)
        return 0
    if not notes:
        print(f"No notes found with tag '{args.tag}'", file=sys.stderr)
        return 0
    for note in notes:
        tags_str = f" tags={sorted(note.tags)}" if note.tags else ""
        print(f"{note.id}: {note.title} (status={note.status.value}{tags_str})")
    return 0


def _run_export_markdown(args: argparse.Namespace, storage: NoteStorage) -> int:
    """Run the export-md command."""
    if args.all_dir:
        out_dir = args.all_dir
        import os

        os.makedirs(out_dir, exist_ok=True)
        created: list[str] = []
        for note in storage.get_all():
            markdown = storage.export_markdown(note.id)
            if markdown is not None:
                safe_title = "".join(
                    c if c.isalnum() or c in "-_" else "_" for c in note.title
                )
                safe_title = safe_title[:50]
                filepath = os.path.join(out_dir, f"{note.id}_{safe_title}.md")
                with open(filepath, "w", encoding="utf-8") as f:
                    f.write(markdown)
                created.append(filepath)
        if args.json:
            print(json.dumps(created), file=sys.stdout)
        else:
            print(f"Exported {len(created)} notes to {out_dir}", file=sys.stderr)
        return 0
    else:
        note_id = args.note_id
        markdown = storage.export_markdown(note_id)
        if markdown is None:
            print(f"Note '{note_id}' not found", file=sys.stderr)
            return 1
        if args.json:
            print(json.dumps({"markdown": markdown}), file=sys.stdout)
        else:
            # Output markdown to stdout, any diagnostics to stderr
            print(markdown, file=sys.stdout)
        return 0


def _run_status_cmd(args: argparse.Namespace, storage: NoteStorage) -> int:
    """Run the status command."""
    note = storage.get(args.note_id)
    if note is None:
        print(f"Note '{args.note_id}' not found", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(_format_note_json(note)), file=sys.stdout)
        return 0
    tags = sorted(note.tags) if note.tags else []
    print(f"Note {note.id}: {note.title}")
    print(f"  Status: {note.status.value}")
    print(f"  Created: {note.created_at.isoformat()}")
    print(f"  Updated: {note.updated_at.isoformat()}")
    print(f"  Duration: {note.duration_seconds}s")
    if tags:
        print(f"  Tags: {', '.join(tags)}")
    return 0


def main(argv: list[str] | None = None) -> int:
    """Main CLI entrypoint."""
    parser = argparse.ArgumentParser(
        prog="pc-notes",
        description="pc_offline_voice_notes: Offline voice notes subsystem",
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # list command
    list_parser = subparsers.add_parser("list", help="List all notes")
    list_parser.add_argument("--json", action="store_true", help="Machine-readable JSON output")

    # search command
    search_parser = subparsers.add_parser("search", help="Search notes")
    search_parser.add_argument("query", help="Search query string")
    search_parser.add_argument(
        "--tag", type=str, default=None, help="Filter by tag"
    )
    search_parser.add_argument("--json", action="store_true", help="Machine-readable JSON output")

    # tag command
    tag_parser = subparsers.add_parser("tag", help="Filter notes by tag")
    tag_parser.add_argument("tag", help="Tag to filter by")
    tag_parser.add_argument("--json", action="store_true", help="Machine-readable JSON output")

    # export-md command
    export_parser = subparsers.add_parser("export-md", help="Export notes as Markdown")
    export_parser.add_argument("note_id", nargs="?", help="Note ID to export")
    export_parser.add_argument(
        "--all", dest="all_dir", help="Export all notes to directory"
    )
    export_parser.add_argument("--json", action="store_true", help="Machine-readable JSON output")

    # status command
    status_parser = subparsers.add_parser("status", help="Show note status")
    status_parser.add_argument("note_id", help="Note ID to show status for")
    status_parser.add_argument("--json", action="store_true", help="Machine-readable JSON output")

    args = parser.parse_args(argv)

    if args.command is None:
        parser.print_help()
        return 0

    # Use a persistent SQLite database so notes persist across CLI invocations
    storage = SqliteNoteStorage("/tmp/pc-notes.db")

    cmd_map = {
        "list": lambda: _run_list(args, storage),
        "search": lambda: _run_search(args, storage),
        "tag": lambda: _run_tag_cmd(args, storage),
        "export-md": lambda: _run_export_markdown(args, storage),
        "status": lambda: _run_status_cmd(args, storage),
    }

    result = cmd_map[args.command]()

    return result


if __name__ == "__main__":
    sys.exit(main())