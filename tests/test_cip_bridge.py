"""Tests for CIP bridge module."""

import json
import urllib.error
from unittest.mock import MagicMock, patch

from pc_offline_voice_notes.cip_bridge import CIPBridge


class MockResponse:
    """Mock HTTP response for urllib."""

    def __init__(self, data: str) -> None:
        self._data = data

    def read(self) -> bytes:
        return self._data.encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass


class TestCIPBridge:
    """Tests for CIPBridge class."""

    def test_transcribe_offline_fallback(self) -> None:
        """Transcribe falls back to offline when CIP service unavailable."""
        bridge = CIPBridge()
        result = bridge.transcribe("test audio")
        assert result == "[Transcribed offline: test audio]"

    def test_synthesize_offline_fallback(self) -> None:
        """Synthesize falls back to offline when CIP service unavailable."""
        bridge = CIPBridge()
        result = bridge.synthesize("hello world")
        assert result == "[Synthesized offline: hello world]"

    @patch("pc_offline_voice_notes.cip_bridge.urllib.request")
    def test_transcribe_cip_success(self, mock_urllib: MagicMock) -> None:
        """Transcribe succeeds when CIP service returns valid response."""
        mock_response = MockResponse(json.dumps({"transcribed_text": "hello world"}))
        mock_urllib.urlopen.return_value = mock_response

        bridge = CIPBridge()
        result = bridge.transcribe("test audio")
        assert result == "hello world"

    @patch("pc_offline_voice_notes.cip_bridge.urllib.request")
    def test_synthesize_cip_success(self, mock_urllib: MagicMock) -> None:
        """Synthesize succeeds when CIP service returns valid response."""
        mock_response = MockResponse(json.dumps({"audio_file": "audio_path.mp3"}))
        mock_urllib.urlopen.return_value = mock_response

        bridge = CIPBridge()
        result = bridge.synthesize("hello world")
        assert result == "audio_path.mp3"

    @patch("pc_offline_voice_notes.cip_bridge.urllib.request")
    def test_transcribe_cip_timeout_falls_back(self, mock_urllib: MagicMock) -> None:
        """Transcribe falls back to offline on timeout."""
        mock_urllib.urlopen.side_effect = TimeoutError("Timeout")

        bridge = CIPBridge()
        result = bridge.transcribe("test audio")
        assert result == "[Transcribed offline: test audio]"

    @patch("pc_offline_voice_notes.cip_bridge.urllib.request")
    def test_synthesize_cip_http_error_falls_back(self, mock_urllib: MagicMock) -> None:
        """Synthesize falls back to offline on HTTP error."""
        mock_urllib.urlopen.side_effect = urllib.error.URLError("Service unavailable")

        bridge = CIPBridge()
        result = bridge.synthesize("hello world")
        assert result == "[Synthesized offline: hello world]"