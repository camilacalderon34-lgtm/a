"""ElevenLabs TTS implementation."""

from __future__ import annotations

import logging
from pathlib import Path

from elevenlabs.client import ElevenLabs

from videopipe.utils.ffmpeg import get_media_duration

logger = logging.getLogger(__name__)


class ElevenLabsTTS:
    """Generate voiceovers using ElevenLabs text-to-speech API."""

    def __init__(
        self,
        api_key: str,
        voice_id: str,
        model_id: str = "eleven_multilingual_v2",
    ) -> None:
        self.client = ElevenLabs(api_key=api_key)
        self.voice_id = voice_id
        self.model_id = model_id

    def synthesize(self, text: str, output_path: Path) -> float:
        """Convert text to speech, save as MP3, return duration."""
        logger.info(
            "Generating TTS with ElevenLabs voice=%s", self.voice_id
        )

        audio_iter = self.client.text_to_speech.convert(
            text=text,
            voice_id=self.voice_id,
            model_id=self.model_id,
            output_format="mp3_44100_128",
        )

        with open(output_path, "wb") as f:
            for chunk in audio_iter:
                f.write(chunk)

        duration = get_media_duration(output_path)
        logger.info("Audio generated: %.1fs -> %s", duration, output_path.name)
        return duration
