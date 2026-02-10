"""Shared test fixtures."""

from __future__ import annotations

from pathlib import Path

import pytest

from videopipe.models import (
    PipelineStatus,
    Project,
    Scene,
    Script,
    VideoClip,
    VoiceoverSegment,
)


@pytest.fixture
def tmp_output(tmp_path: Path) -> Path:
    """Temporary output directory for tests."""
    out = tmp_path / "output"
    out.mkdir()
    return out


@pytest.fixture
def sample_script() -> Script:
    """A minimal sample script for testing."""
    return Script(
        title="Test Video",
        style_notes="cinematic, warm tones",
        scenes=[
            Scene(
                index=0,
                narration="Welcome to our test video. This is the first scene.",
                visual_description="A sweeping aerial shot of a city at sunset.",
                duration_hint_seconds=6.0,
            ),
            Scene(
                index=1,
                narration="And here is the second scene with more content.",
                visual_description="Close-up of a person walking through a garden.",
                duration_hint_seconds=7.0,
            ),
        ],
    )


@pytest.fixture
def sample_project(tmp_output: Path, sample_script: Script) -> Project:
    """A sample project at PENDING status."""
    project = Project(
        project_id="test123",
        output_dir=tmp_output,
        topic="A test topic for video generation",
    )
    return project


@pytest.fixture
def project_with_script(sample_project: Project, sample_script: Script) -> Project:
    """A project with script already generated."""
    sample_project.script = sample_script
    sample_project.status = PipelineStatus.SCRIPT_DONE
    return sample_project


@pytest.fixture
def project_with_voiceover(
    project_with_script: Project,
    tmp_output: Path,
) -> Project:
    """A project with script and voiceover generated."""
    audio_dir = tmp_output / "audio"
    audio_dir.mkdir(exist_ok=True)

    segments = []
    for scene in project_with_script.script.scenes:
        audio_path = audio_dir / f"scene_{scene.index:03d}.mp3"
        audio_path.write_bytes(b"fake audio data")
        segments.append(
            VoiceoverSegment(
                scene_index=scene.index,
                audio_path=audio_path,
                duration_seconds=6.5,
            )
        )

    project_with_script.voiceover_segments = segments
    project_with_script.status = PipelineStatus.VOICEOVER_DONE
    return project_with_script


@pytest.fixture
def project_with_video_clips(
    project_with_voiceover: Project,
    tmp_output: Path,
) -> Project:
    """A project with script, voiceover, and video clips generated."""
    video_dir = tmp_output / "video_clips"
    video_dir.mkdir(exist_ok=True)

    clips = []
    for scene in project_with_voiceover.script.scenes:
        video_path = video_dir / f"scene_{scene.index:03d}.mp4"
        video_path.write_bytes(b"fake video data")
        clips.append(
            VideoClip(
                scene_index=scene.index,
                video_path=video_path,
                duration_seconds=8.0,
            )
        )

    project_with_voiceover.video_clips = clips
    project_with_voiceover.status = PipelineStatus.VIDEO_GEN_DONE
    return project_with_voiceover
