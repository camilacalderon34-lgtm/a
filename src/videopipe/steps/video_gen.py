"""Step 3: Generate video clips for each scene using Veo 3."""

from __future__ import annotations

import logging
from pathlib import Path

from videopipe.models import PipelineStatus, Project, VideoClip
from videopipe.providers.video.base import VideoGenProvider
from videopipe.utils.ffmpeg import get_media_duration

logger = logging.getLogger(__name__)


def run(project: Project, video_gen: VideoGenProvider) -> Project:
    """Generate a video clip for every scene using AI video generation.

    Uses voiceover durations to determine clip length (capped at Veo 3's
    5-8 second range). The editing step handles duration mismatches.

    Skips scenes that already have video files on disk (idempotent).

    Args:
        project: Current project state (must have script and voiceover).
        video_gen: Video generation provider.

    Returns:
        Updated project with video_clips populated.
    """
    logger.info("=== Step 3: Video Generation (Veo 3) ===")
    assert project.script is not None, "Script must be generated first"
    assert len(project.voiceover_segments) > 0, "Voiceover must be generated first"

    video_dir = Path(project.output_dir) / "video_clips"
    video_dir.mkdir(parents=True, exist_ok=True)

    # Map scene index -> voiceover duration for clip length hints
    vo_durations = {
        s.scene_index: s.duration_seconds for s in project.voiceover_segments
    }

    clips: list[VideoClip] = []

    for scene in project.script.scenes:
        out_path = video_dir / f"scene_{scene.index:03d}.mp4"

        if out_path.exists():
            logger.info("Skipping existing clip: %s", out_path.name)
            duration = get_media_duration(out_path)
        else:
            # Build the full prompt with style notes
            full_prompt = scene.visual_description
            if project.script.style_notes:
                full_prompt = f"{project.script.style_notes}. {full_prompt}"

            # Veo 3 supports 5-8s clips
            desired = min(int(vo_durations.get(scene.index, 8)), 8)
            desired = max(desired, 5)

            logger.info(
                "Generating video for scene %d (%ds): %.80s...",
                scene.index,
                desired,
                full_prompt,
            )
            duration = video_gen.generate(
                prompt=full_prompt,
                output_path=out_path,
                duration_seconds=desired,
            )

        clips.append(
            VideoClip(
                scene_index=scene.index,
                video_path=out_path,
                duration_seconds=duration,
            )
        )
        logger.info("  Scene %d video: %.1fs", scene.index, duration)

    project.video_clips = clips
    project.status = PipelineStatus.VIDEO_GEN_DONE
    project.save()

    logger.info("Video generation complete: %d clips", len(clips))
    return project
