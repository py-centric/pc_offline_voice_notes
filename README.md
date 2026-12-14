# pc_offline_voice_notes

Offline voice notes subsystem (Layer 2 domain engine). Zero-cloud sovereignty: local Whisper STT + Kokoro TTS, SQLite FTS5 search, Markdown export. No network required.

Real exported Python APIs:

- `pc_offline_voice_notes.cli:main` - CLI entrypoint (`pc-notes`)
- `pc_offline_voice_notes.models.Note`, `NoteStatus`
- `pc_offline_voice_notes.processor.VoiceProcessor`
- `pc_offline_voice_notes.storage.NoteStorage` (in-memory)
- `pc_offline_voice_notes.storage.SqliteNoteStorage` (SQLite + FTS5)
- `pc_offline_voice_notes.cip_bridge.CIPBridge`

## Quickstart (Time-to-First-Success < 5 min)

Install from this directory:

```
uv sync --dev
```

Run a note end-to-end (in-memory storage):

```
python - <<'PY'
from pc_offline_voice_notes.models import Note
from pc_offline_voice_notes.storage import NoteStorage
from pc_offline_voice_notes.processor import VoiceProcessor

storage = NoteStorage()
note = Note.create("Meeting", "Discuss Q3 roadmap")
processor = VoiceProcessor(storage)
note = processor.process_note(note)
print(json.dumps({"id": note.id, "status": note.status.value, "content": note.content}))
PY
```

Expected JSON output:

```
{"id": "550e8400-e29b-41d4-a716-446655440000", "status": "completed", "content": "Discuss Q3 roadmap\n[Analyzed: 19 characters]"}
```

Use the CLI:

```
pc-notes list --json
pc-notes search roadmap --json
pc-notes tag meeting --json
pc-notes export-md <NOTE_ID> --json
pc-notes status <NOTE_ID> --json
```

SQLite FTS5 search (offline persistence):

```
python - <<'PY'
from pc_offline_voice_notes.models import Note
from pc_offline_voice_notes.storage import SqliteNoteStorage

storage = SqliteNoteStorage("/tmp/notes.db")
note = Note.create("Invoice", "Pay vendor ACME by Friday")
storage.save(note)
results = storage.search_notes("vendor")
print([r.id for r in results])
PY
```

Run tests:

```
uv run --with ruff ruff check src tests
uv run --with pytest pytest -q
```

No network calls are made by default; all processing stays local.
