"""Voice processing logic."""

from .models import Note, NoteStatus
from .storage import NoteStorage


class VoiceProcessor:
    """Processes voice notes through various stages."""

    def __init__(self, storage: NoteStorage) -> None:
        self.storage = storage

    def process_note(self, note: Note) -> Note:
        """Process a note through the pipeline."""
        note.update_status(NoteStatus.PROCESSING)
        self.storage.save(note)

        # Simulate transcription
        transcribed = self._transcribe(note)
        note.update_content(transcribed)

        # Simulate analysis
        analyzed = self._analyze(note)
        note.update_content(analyzed)

        note.update_status(NoteStatus.COMPLETED)
        self.storage.save(note)
        return note

    def _transcribe(self, note: Note) -> str:
        """Simulate transcription of audio to text."""
        if not note.content:
            return f"[Transcribed: {note.title}]"
        return note.content

    def _analyze(self, note: Note) -> str:
        """Simulate content analysis."""
        return f"{note.content}\n[Analyzed: {len(note.content)} characters]"

    def process_batch(self, notes: list[Note]) -> list[Note]:
        """Process multiple notes."""
        results = []
        for note in notes:
            try:
                processed = self.process_note(note)
                results.append(processed)
            except (ValueError, RuntimeError, OSError):
                note.update_status(NoteStatus.FAILED)
                self.storage.save(note)
                results.append(note)
        return results

    def retry_failed(self) -> list[Note]:
        """Retry all failed notes."""
        failed_notes = self.storage.get_by_status(NoteStatus.FAILED)
        return self.process_batch(failed_notes)

    def search_notes(self, query: str, tag: str | None = None) -> list[Note]:
        """Search notes using the storage layer's search method."""
        return self.storage.search_notes(query, tag)