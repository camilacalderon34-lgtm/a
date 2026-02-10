"""Tests for the voiceover generation step."""

from __future__ import annotations

from pathlib import Path

from videopipe.models import PipelineStatus, Project
from videopipe.steps import voiceover


class FakeTTS:
    """Mock TTS provider that creates empty audio files."""

    def __init__(self, duration: float = 6.5) -> None:
        self.duration = duration
        self.calls: list[tuple[str, Path]] = []

    def synthesize(self, text: str, output_path: Path) -> float:
        self.calls.append((text, output_path))
        output_path.write_bytes(b"fake audio content")
        return self.duration


class TestVoiceoverStep:
    def test_generates_audio_for_all_scenes(
        self, project_with_script: Project
    ):
        tts = FakeTTS(duration=7.0)

        result = voiceover.run(project_with_script, tts)

        assert result.status == PipelineStatus.VOICEOVER_DONE
        assert len(result.voiceover_segments) == 2
        assert len(tts.calls) == 2

        for seg in result.voiceover_segments:
            assert seg.duration_seconds == 7.0
            assert seg.audio_path.exists()

    def test_skips_existing_audio(self, project_with_script: Project):
        # Pre-create one audio file
        audio_dir = project_with_script.output_dir / "audio"
        audio_dir.mkdir(parents=True)
        existing = audio_dir / "scene_000.mp3"
        existing.write_bytes(b"pre-existing audio")

        tts = FakeTTS(duration=5.0)

        # Patch get_media_duration for the existing file
        import videopipe.steps.voiceover as vo_module

        original_get_duration = vo_module.get_media_duration

        def mock_duration(path):
            return 5.0

        vo_module.get_media_duration = mock_duration
        try:
            result = voiceover.run(project_with_script, tts)
        finally:
            vo_module.get_media_duration = original_get_duration

        # Only scene 1 should have been synthesized (scene 0 was skipped)
        assert len(tts.calls) == 1
        assert tts.calls[0][0] == project_with_script.script.scenes[1].narration

    def test_saves_state(self, project_with_script: Project):
        tts = FakeTTS()
        result = voiceover.run(project_with_script, tts)

        loaded = Project.load(result.state_file())
        assert loaded.status == PipelineStatus.VOICEOVER_DONE
        assert len(loaded.voiceover_segments) == 2
