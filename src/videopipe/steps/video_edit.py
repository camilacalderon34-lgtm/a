"""Step 4: Edit and compose video clips with voiceover audio."""

from __future__ import annotations

import logging
from pathlib import Path

from videopipe.models import ComposedSegment, PipelineStatus, Project
from videopipe.utils.ffmpeg import (
    combine_video_audio,
    concatenate_videos,
    get_media_duration,
)

logger = logging.getLogger(__name__)


def run(project: Project) -> Project:
    """Compose each video clip with its voiceover and concatenate into final video.

    For each scene:
    1. Overlays the voiceover audio onto the video clip
    2. Loops the video if it's shorter than the audio
    3. Trims to match the audio duration exactly

    Then concatenates all composed segments into the final video.

    Args:
        project: Current project state (must have video clips and voiceover).

    Returns:
        Updated project with composed_segments and final_video_path.
    """
    logger.info("=== Step 4: Video Editing ===")
    assert project.script is not None
    assert len(project.video_clips) > 0, "Video clips must be generated first"
    assert len(project.voiceover_segments) > 0, "Voiceover must be generated first"

    composed_dir = Path(project.output_dir) / "composed"
    composed_dir.mkdir(parents=True, exist_ok=True)

    # Build lookup maps
    vo_map = {s.scene_index: s for s in project.voiceover_segments}
    clip_map = {c.scene_index: c for c in project.video_clips}

    composed: list[ComposedSegment] = []

    for scene in project.script.scenes:
        vo = vo_map[scene.index]
        clip = clip_map[scene.index]
        out_path = composed_dir / f"composed_{scene.index:03d}.mp4"

        if out_path.exists():
            logger.info("Skipping existing composed: %s", out_path.name)
        else:
            logger.info(
                "Composing scene %d: video(%.1fs) + audio(%.1fs)",
                scene.index,
                clip.duration_seconds,
                vo.duration_seconds,
            )
            combine_video_audio(
                video_path=clip.video_path,
                audio_path=vo.audio_path,
                output_path=out_path,
                target_duration=vo.duration_seconds,
            )

        duration = get_media_duration(out_path)
        composed.append(
            ComposedSegment(
                scene_index=scene.index,
                composed_path=out_path,
                duration_seconds=duration,
            )
        )

    # Concatenate all composed segments into the final video
    final_path = Path(project.output_dir) / "final_video.mp4"

    if final_path.exists():
        logger.info("Final video already exists: %s", final_path)
    else:
        logger.info("Concatenating %d segments into final video", len(composed))
        concatenate_videos(
            [seg.composed_path for seg in composed],
            final_path,
        )

    project.composed_segments = composed
    project.final_video_path = final_path
    project.status = PipelineStatus.COMPLETE
    project.save()

    total_duration = sum(s.duration_seconds for s in composed)
    logger.info(
        "Editing complete! Final video: %s (%.1fs)",
        final_path,
        total_duration,
    )
    return project
