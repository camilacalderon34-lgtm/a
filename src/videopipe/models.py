"""Shared data models for the video automation pipeline.

Every pipeline step reads and writes to a single Project object that is
serialized to JSON between steps. This enables crash recovery and resumability.
"""

from __future__ import annotations

import enum
from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field


class PipelineStatus(str, enum.Enum):
    """Tracks which step of the pipeline has been completed."""

    PENDING = "pending"
    SCRIPT_DONE = "script_done"
    VOICEOVER_DONE = "voiceover_done"
    VIDEO_GEN_DONE = "video_gen_done"
    COMPLETE = "complete"
    FAILED = "failed"


class Scene(BaseModel):
    """One logical scene in the video."""

    index: int
    narration: str = Field(
        description="The voiceover narration text for this scene."
    )
    visual_description: str = Field(
        description=(
            "A detailed prompt describing the visual content "
            "for AI video generation."
        )
    )
    duration_hint_seconds: float = Field(
        default=8.0,
        description="Suggested duration for the generated video clip.",
    )


class Script(BaseModel):
    """Output of the script-generation step."""

    title: str
    scenes: list[Scene]
    style_notes: str = Field(
        default="",
        description="Overall visual style guidance applied to every scene.",
    )


class VoiceoverSegment(BaseModel):
    """Audio file produced for one scene."""

    scene_index: int
    audio_path: Path
    duration_seconds: float


class VideoClip(BaseModel):
    """Raw video clip produced for one scene."""

    scene_index: int
    video_path: Path
    duration_seconds: float


class ComposedSegment(BaseModel):
    """A scene's video clip with its audio overlaid."""

    scene_index: int
    composed_path: Path
    duration_seconds: float


class Project(BaseModel):
    """Top-level state object persisted between pipeline steps.

    This is the single source of truth for a pipeline run. Every step
    reads the current Project, does its work, mutates the relevant fields,
    advances the status, and calls project.save().
    """

    project_id: str
    output_dir: Path
    status: PipelineStatus = PipelineStatus.PENDING
    topic: str = Field(
        description="The user-provided topic or brief for the video."
    )

    # Filled by step 1 - Script generation
    script: Optional[Script] = None

    # Filled by step 2 - Voiceover generation
    voiceover_segments: list[VoiceoverSegment] = Field(default_factory=list)

    # Filled by step 3 - Video generation
    video_clips: list[VideoClip] = Field(default_factory=list)

    # Filled by step 4 - Video editing
    composed_segments: list[ComposedSegment] = Field(default_factory=list)
    final_video_path: Optional[Path] = None

    def state_file(self) -> Path:
        """Path to the JSON state file for this project."""
        return self.output_dir / "project_state.json"

    def save(self) -> None:
        """Persist the current project state to disk."""
        self.state_file().write_text(self.model_dump_json(indent=2))

    @classmethod
    def load(cls, path: Path) -> Project:
        """Load a project from a saved state file."""
        return cls.model_validate_json(path.read_text())
