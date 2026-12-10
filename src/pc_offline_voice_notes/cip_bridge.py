"""CIP bridge: hybrid local Whisper STT + Kokoro TTS with graceful offline fallback."""

from __future__ import annotations

import json
import urllib.error
import urllib.request

from .models import Note, NoteStatus
from .storage import NoteStorage


class CIPBridge:
    """Hybrid CIP Whisper STT + Kokoro TTS bridge.

    Attempts to connect to CIP HTTP services first (/v1/tts/transcribe,
    /v1/tts/synthesize). Falls back gracefully to local offline processing
    when the services are unavailable.
    """

    # CIP service endpoints
    CIP_TRANScribe_URL = "http://localhost:8000/v1/tts/transcribe"
    CIP_SYNTHESIZE_URL = "http://localhost:8000/v1/tts/synthesize"

    def __init__(self, storage: NoteStorage | None = None) -> None:
        self.storage = storage or NoteStorage()

    def set_storage(self, storage: NoteStorage) -> None:
        """Set the note storage layer."""
        self.storage = storage

    def transcribe(self, audio_text: str) -> str:
        """Transcribe audio text via CIP service with offline fallback.

        Tries the CIP /v1/tts/transcribe endpoint first. If the service is
        unavailable (network error, timeout, etc.), falls back to local
        offline processing.

        Args:
            audio_text: The audio text or identifier to transcribe.

        Returns:
            Transcribed text string.
        """
        try:
            result = self._call_transcribe_cip(audio_text)
            if result is not None:
                return result
        except (urllib.error.URLError, urllib.error.HTTPError, OSError, TimeoutError):
            pass

        # Graceful offline fallback
        return self._offline_transcribe(audio_text)

    def _call_transcribe_cip(self, audio_text: str) -> str | None:
        """Call the CIP /v1/tts/transcribe endpoint."""
        payload = json.dumps({"audio_text": audio_text}).encode("utf-8")
        req = urllib.request.Request(
            self.CIP_TRANScribe_URL,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        if not self.CIP_TRANScribe_URL.startswith(("http://", "https://")):
            return None
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:  # nosec B310
                data = json.loads(resp.read().decode("utf-8"))
                return data.get("transcribed_text") or data.get("text")
        except (urllib.error.HTTPError, urllib.error.URLError, OSError, ValueError):
            return None

    def synthesize(self, text: str) -> str:
        """Synthesize text via CIP Kokoro TTS with offline fallback.

        Tries the CIP /v1/tts/synthesize endpoint first. If the service is
        unavailable, falls back to local offline processing.

        Args:
            text: The text to synthesize.

        Returns:
            Synthesized audio identifier or path string.
        """
        try:
            result = self._call_synthesize_cip(text)
            if result is not None:
                return result
        except (urllib.error.URLError, urllib.error.HTTPError, OSError, TimeoutError):
            pass

        # Graceful offline fallback
        return self._offline_synthesize(text)

    def _call_synthesize_cip(self, text: str) -> str | None:
        """Call the CIP /v1/tts/synthesize endpoint."""
        payload = json.dumps({"text": text}).encode("utf-8")
        req = urllib.request.Request(
            self.CIP_SYNTHESIZE_URL,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        if not self.CIP_SYNTHESIZE_URL.startswith(("http://", "https://")):
            return None
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:  # nosec B310
                data = json.loads(resp.read().decode("utf-8"))
                return data.get("audio_file") or data.get("audio_url")
        except (urllib.error.HTTPError, urllib.error.URLError, OSError, ValueError):
            return None

    def _offline_transcribe(self, audio_text: str) -> str:
        """Local offline transcription fallback.

        In the absence of a CIP Whisper service, returns a formatted
        transcription marker.
        """
        return f"[Transcribed offline: {audio_text}]"

    def _offline_synthesize(self, text: str) -> str:
        """Local offline TTS fallback.

        In the absence of a CIP Kokoro TTS service, returns a marker
        indicating the synthesis target text.
        """
        return f"[Synthesized offline: {text}]"

    def process_note_with_cip(
        self, note: Note, storage: NoteStorage | None = None
    ) -> Note:
        """Process a note using CIP services with offline fallback.

        Transcribes any audio content via CIP Whisper STT, then synthesizes
        a response via CIP Kokoro TTS. Falls back gracefully if services
        are unavailable.

        Args:
            note: The note to process.
            storage: Optional storage layer override.

        Returns:
            The processed note with updated content and status.
        """
        stg = storage or self.storage
        note.update_status(NoteStatus.PROCESSING)
        stg.save(note)

        # Step 1: Transcribe (STT)
        transcribed = self.transcribe(note.content or "")
        note.update_content(transcribed)

        # Step 2: Synthesize (TTS) - re-synthesize the transcribed content
        synthesized = self.synthesize(note.content)
        note.update_content(
            f"{note.content}\n[TTS: {synthesized}]"
        )

        note.update_status(NoteStatus.COMPLETED)
        stg.save(note)
        return note