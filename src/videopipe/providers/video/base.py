"""Abstract interface for video generation providers."""

from pathlib import Path
from typing import Protocol, runtime_checkable


@runtime_checkable
class VideoGenProvider(Protocol):
    """Any AI video generator that produces clips from text prompts."""

    def generate(
        self,
        prompt: str,
        output_path: Path,
        duration_seconds: int = 8,
    ) -> float:
        """Generate a video clip from a text prompt.

        Save the video to output_path and return the actual duration
        in seconds.
        """
        ...
