"""Tests for data models and serialization."""

from __future__ import annotations

from pathlib import Path

from videopipe.models import (
    PipelineStatus,
    Project,
    Scene,
    Script,
    VoiceoverSegment,
)


class TestScene:
    def test_create_scene(self):
        scene = Scene(
            index=0,
            narration="Test narration",
            visual_description="A visual description",
        )
        assert scene.index == 0
        assert scene.duration_hint_seconds == 8.0  # default

    def test_custom_duration(self):
        scene = Scene(
            index=1,
            narration="Text",
            visual_description="Visual",
            duration_hint_seconds=5.0,
        )
        assert scene.duration_hint_seconds == 5.0


class TestScript:
    def test_create_script(self, sample_script: Script):
        assert sample_script.title == "Test Video"
        assert len(sample_script.scenes) == 2
        assert sample_script.style_notes == "cinematic, warm tones"

    def test_script_serialization(self, sample_script: Script):
        json_str = sample_script.model_dump_json()
        restored = Script.model_validate_json(json_str)
        assert restored.title == sample_script.title
        assert len(restored.scenes) == len(sample_script.scenes)


class TestProject:
    def test_create_project(self, sample_project: Project):
        assert sample_project.project_id == "test123"
        assert sample_project.status == PipelineStatus.PENDING
        assert sample_project.script is None
        assert sample_project.voiceover_segments == []

    def test_save_and_load(self, sample_project: Project):
        sample_project.save()
        state_file = sample_project.state_file()
        assert state_file.exists()

        loaded = Project.load(state_file)
        assert loaded.project_id == sample_project.project_id
        assert loaded.topic == sample_project.topic
        assert loaded.status == sample_project.status

    def test_save_with_script(self, project_with_script: Project):
        project_with_script.save()
        loaded = Project.load(project_with_script.state_file())
        assert loaded.script is not None
        assert loaded.script.title == "Test Video"
        assert len(loaded.script.scenes) == 2
        assert loaded.status == PipelineStatus.SCRIPT_DONE

    def test_save_with_voiceover(self, project_with_voiceover: Project):
        project_with_voiceover.save()
        loaded = Project.load(project_with_voiceover.state_file())
        assert len(loaded.voiceover_segments) == 2
        assert loaded.status == PipelineStatus.VOICEOVER_DONE

    def test_state_file_path(self, sample_project: Project):
        expected = sample_project.output_dir / "project_state.json"
        assert sample_project.state_file() == expected


class TestPipelineStatus:
    def test_status_values(self):
        assert PipelineStatus.PENDING.value == "pending"
        assert PipelineStatus.SCRIPT_DONE.value == "script_done"
        assert PipelineStatus.VOICEOVER_DONE.value == "voiceover_done"
        assert PipelineStatus.VIDEO_GEN_DONE.value == "video_gen_done"
        assert PipelineStatus.COMPLETE.value == "complete"
        assert PipelineStatus.FAILED.value == "failed"
