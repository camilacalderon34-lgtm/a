"""Google Veo 3 video generation provider via google-genai SDK."""

from __future__ import annotations

import logging
import time
from pathlib import Path

from google import genai
from google.genai import types

from videopipe.utils.ffmpeg import get_media_duration

logger = logging.getLogger(__name__)


class Veo3Provider:
    """Generate video clips using Google's Veo 3 model.

    Supports both Vertex AI (project-based) and AI Studio (API key-based)
    authentication.
    """

    POLL_INTERVAL = 20  # seconds between status checks

    def __init__(
        self,
        *,
        api_key: str | None = None,
        project_id: str | None = None,
        location: str = "us-central1",
        model: str = "veo-3.0-generate-001",
        aspect_ratio: str = "16:9",
        person_generation: str = "allow_adult",
    ) -> None:
        if api_key:
            # AI Studio authentication
            self.client = genai.Client(api_key=api_key)
        elif project_id:
            # Vertex AI authentication
            self.client = genai.Client(
                vertexai=True,
                project=project_id,
                location=location,
            )
        else:
            raise ValueError(
                "Either api_key or project_id must be provided for Veo 3"
            )

        self.model = model
        self.aspect_ratio = aspect_ratio
        self.person_generation = person_generation

    def generate(
        self,
        prompt: str,
        output_path: Path,
        duration_seconds: int = 8,
    ) -> float:
        """Generate a video clip from a text prompt using Veo 3.

        This is an async operation - the method polls until the video
        is ready, then downloads it.
        """
        logger.info(
            "Requesting Veo 3 video (%ds): %.80s...",
            duration_seconds,
            prompt,
        )

        operation = self.client.models.generate_videos(
            model=self.model,
            prompt=prompt,
            config=types.GenerateVideosConfig(
                number_of_videos=1,
                duration_seconds=duration_seconds,
                aspect_ratio=self.aspect_ratio,
                person_generation=self.person_generation,
            ),
        )

        # Poll until the operation completes
        poll_count = 0
        while not operation.done:
            poll_count += 1
            logger.info(
                "Waiting for Veo 3 (poll #%d, %ds intervals)...",
                poll_count,
                self.POLL_INTERVAL,
            )
            time.sleep(self.POLL_INTERVAL)
            operation = self.client.operations.get(operation)

        # Download the generated video
        generated_video = operation.response.generated_videos[0]
        self.client.files.download(file=generated_video.video)
        generated_video.video.save(str(output_path))

        duration = get_media_duration(output_path)
        logger.info(
            "Video generated: %.1fs -> %s", duration, output_path.name
        )
        return duration
