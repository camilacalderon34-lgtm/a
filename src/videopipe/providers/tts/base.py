"""Abstract interface for TTS providers."""

from pathlib import Path
from typing import Protocol, runtime_checkable


@runtime_checkable
class TTSProvider(Protocol):
    """Any text-to-speech engine that produces audio files."""

    def synthesize(self, text: str, output_path: Path) -> float:
        """Convert text to speech and save to output_path.

        Returns the duration of the generated audio in seconds.
        """
        ...
