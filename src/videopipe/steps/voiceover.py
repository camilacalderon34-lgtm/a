"""Step 2: Generate voiceover audio for each scene."""

from __future__ import annotations

import logging
from pathlib import Path

from videopipe.models import PipelineStatus, Project, VoiceoverSegment
from videopipe.providers.tts.base import TTSProvider
from videopipe.utils.ffmpeg import get_media_duration

logger = logging.getLogger(__name__)


def run(project: Project, tts: TTSProvider) -> Project:
    """Generate voiceover audio for every scene in the script.

    Skips scenes that already have audio files on disk (idempotent).

    Args:
        project: Current project state (must have script).
        tts: TTS provider to use for audio synthesis.

    Returns:
        Updated project with voiceover_segments populated.
    """
    logger.info("=== Step 2: Voiceover Generation ===")
    assert project.script is not None, "Script must be generated first"

    audio_dir = Path(project.output_dir) / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)

    segments: list[VoiceoverSegment] = []

    for scene in project.script.scenes:
        out_path = audio_dir / f"scene_{scene.index:03d}.mp3"

        if out_path.exists():
            logger.info("Skipping existing audio: %s", out_path.name)
            duration = get_media_duration(out_path)
        else:
            logger.info(
                "Generating audio for scene %d: %.60s...",
                scene.index,
                scene.narration,
            )
            duration = tts.synthesize(scene.narration, out_path)

        segments.append(
            VoiceoverSegment(
                scene_index=scene.index,
                audio_path=out_path,
                duration_seconds=duration,
            )
        )
        logger.info(
            "  Scene %d audio: %.1fs", scene.index, duration
        )

    project.voiceover_segments = segments
    project.status = PipelineStatus.VOICEOVER_DONE
    project.save()

    total_duration = sum(s.duration_seconds for s in segments)
    logger.info(
        "Voiceover complete: %d segments, %.1fs total",
        len(segments),
        total_duration,
    )
    return project
