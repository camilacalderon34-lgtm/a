"""OpenAI TTS implementation."""

from __future__ import annotations

import logging
from pathlib import Path

from openai import OpenAI

from videopipe.utils.ffmpeg import get_media_duration

logger = logging.getLogger(__name__)


class OpenAITTS:
    """Generate voiceovers using OpenAI's text-to-speech API."""

    def __init__(
        self,
        api_key: str,
        voice: str = "coral",
        model: str = "gpt-4o-mini-tts",
    ) -> None:
        self.client = OpenAI(api_key=api_key)
        self.voice = voice
        self.model = model

    def synthesize(self, text: str, output_path: Path) -> float:
        """Convert text to speech, save as MP3, return duration."""
        logger.info("Generating TTS with OpenAI voice=%s", self.voice)

        with self.client.audio.speech.with_streaming_response.create(
            model=self.model,
            voice=self.voice,
            input=text,
            response_format="mp3",
        ) as response:
            response.stream_to_file(str(output_path))

        duration = get_media_duration(output_path)
        logger.info("Audio generated: %.1fs -> %s", duration, output_path.name)
        return duration
