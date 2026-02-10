"""Tests for the video generation step."""

from __future__ import annotations

from pathlib import Path

from videopipe.models import PipelineStatus, Project
from videopipe.steps import video_gen


class FakeVideoGen:
    """Mock video generation provider."""

    def __init__(self, duration: float = 8.0) -> None:
        self.duration = duration
        self.calls: list[tuple[str, Path, int]] = []

    def generate(
        self, prompt: str, output_path: Path, duration_seconds: int = 8
    ) -> float:
        self.calls.append((prompt, output_path, duration_seconds))
        output_path.write_bytes(b"fake video content")
        return self.duration


class TestVideoGenStep:
    def test_generates_video_for_all_scenes(
        self, project_with_voiceover: Project
    ):
        vgen = FakeVideoGen(duration=8.0)

        result = video_gen.run(project_with_voiceover, vgen)

        assert result.status == PipelineStatus.VIDEO_GEN_DONE
        assert len(result.video_clips) == 2
        assert len(vgen.calls) == 2

        for clip in result.video_clips:
            assert clip.duration_seconds == 8.0
            assert clip.video_path.exists()

    def test_includes_style_notes_in_prompt(
        self, project_with_voiceover: Project
    ):
        vgen = FakeVideoGen()

        video_gen.run(project_with_voiceover, vgen)

        # Check that style notes are prepended to the prompt
        for prompt, _, _ in vgen.calls:
            assert prompt.startswith("cinematic, warm tones.")

    def test_clamps_duration_to_veo3_range(
        self, project_with_voiceover: Project
    ):
        vgen = FakeVideoGen()

        video_gen.run(project_with_voiceover, vgen)

        for _, _, duration in vgen.calls:
            assert 5 <= duration <= 8

    def test_skips_existing_clips(self, project_with_voiceover: Project):
        # Pre-create one video file
        video_dir = project_with_voiceover.output_dir / "video_clips"
        video_dir.mkdir(parents=True)
        existing = video_dir / "scene_000.mp4"
        existing.write_bytes(b"pre-existing video")

        vgen = FakeVideoGen()

        import videopipe.steps.video_gen as vg_module

        original_get_duration = vg_module.get_media_duration

        def mock_duration(path):
            return 8.0

        vg_module.get_media_duration = mock_duration
        try:
            result = video_gen.run(project_with_voiceover, vgen)
        finally:
            vg_module.get_media_duration = original_get_duration

        # Only scene 1 should have been generated
        assert len(vgen.calls) == 1

    def test_saves_state(self, project_with_voiceover: Project):
        vgen = FakeVideoGen()
        result = video_gen.run(project_with_voiceover, vgen)

        loaded = Project.load(result.state_file())
        assert loaded.status == PipelineStatus.VIDEO_GEN_DONE
        assert len(loaded.video_clips) == 2
