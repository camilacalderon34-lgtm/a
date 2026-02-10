"""FFmpeg/ffprobe subprocess wrappers for media processing."""

from __future__ import annotations

import json
import logging
import subprocess
from pathlib import Path

logger = logging.getLogger(__name__)


def get_media_duration(
    path: Path,
    ffprobe_path: str = "ffprobe",
) -> float:
    """Get the duration of an audio or video file using ffprobe.

    Args:
        path: Path to the media file.
        ffprobe_path: Path to the ffprobe binary.

    Returns:
        Duration in seconds.
    """
    result = subprocess.run(
        [
            ffprobe_path,
            "-v", "quiet",
            "-print_format", "json",
            "-show_format",
            str(path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    info = json.loads(result.stdout)
    return float(info["format"]["duration"])


def combine_video_audio(
    video_path: Path,
    audio_path: Path,
    output_path: Path,
    target_duration: float,
    ffmpeg_path: str = "ffmpeg",
) -> None:
    """Overlay audio onto video, adjusting video to match audio duration.

    Strategy:
    - Loop the video if it's shorter than the audio
    - Trim to the audio duration
    - Replace any existing audio track with the voiceover

    Args:
        video_path: Path to the source video clip.
        audio_path: Path to the voiceover audio.
        output_path: Path to write the composed output.
        target_duration: Duration to trim to (usually the audio duration).
        ffmpeg_path: Path to the ffmpeg binary.
    """
    logger.info(
        "Combining video=%s + audio=%s -> %s (%.1fs)",
        video_path.name,
        audio_path.name,
        output_path.name,
        target_duration,
    )

    cmd = [
        ffmpeg_path, "-y",
        "-stream_loop", "-1",       # loop video indefinitely
        "-i", str(video_path),
        "-i", str(audio_path),
        "-map", "0:v:0",            # video from first input
        "-map", "1:a:0",            # audio from second input
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "23",
        "-c:a", "aac",
        "-b:a", "192k",
        "-t", str(target_duration),  # trim to audio duration
        "-movflags", "+faststart",
        str(output_path),
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        logger.error("ffmpeg stderr: %s", result.stderr)
        raise RuntimeError(
            f"ffmpeg combine failed (exit {result.returncode}): {result.stderr}"
        )


def concatenate_videos(
    video_paths: list[Path],
    output_path: Path,
    ffmpeg_path: str = "ffmpeg",
) -> None:
    """Concatenate multiple video files into one using ffmpeg concat filter.

    All inputs are re-encoded to ensure compatible codec parameters.

    Args:
        video_paths: Ordered list of video files to concatenate.
        output_path: Path to write the final concatenated video.
        ffmpeg_path: Path to the ffmpeg binary.
    """
    if not video_paths:
        raise ValueError("No video paths provided for concatenation")

    if len(video_paths) == 1:
        # Single file - just copy it
        import shutil

        shutil.copy2(video_paths[0], output_path)
        return

    logger.info("Concatenating %d videos -> %s", len(video_paths), output_path.name)

    # Build the filter_complex for concat
    inputs: list[str] = []
    filter_parts: list[str] = []

    for i, vp in enumerate(video_paths):
        inputs.extend(["-i", str(vp)])
        filter_parts.append(f"[{i}:v:0][{i}:a:0]")

    n = len(video_paths)
    filter_complex = (
        "".join(filter_parts) + f"concat=n={n}:v=1:a=1[outv][outa]"
    )

    cmd = [
        ffmpeg_path, "-y",
        *inputs,
        "-filter_complex", filter_complex,
        "-map", "[outv]",
        "-map", "[outa]",
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "23",
        "-c:a", "aac",
        "-b:a", "192k",
        "-movflags", "+faststart",
        str(output_path),
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        logger.error("ffmpeg stderr: %s", result.stderr)
        raise RuntimeError(
            f"ffmpeg concat failed (exit {result.returncode}): {result.stderr}"
        )
