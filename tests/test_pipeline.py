"""Tests for the pipeline orchestrator."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

from videopipe.config import Settings
from videopipe.models import PipelineStatus, Project, Scene, Script


class TestPipelineResumability:
    def test_creates_new_project(self, tmp_path: Path):
        """Test that run_pipeline creates a new project when no resume path."""
        from videopipe.pipeline import run_pipeline

        settings = Settings(
            llm_provider="anthropic",
            anthropic_api_key="fake-key",
            openai_api_key="fake-key",
            google_api_key="fake-key",
            output_base_dir=str(tmp_path / "output"),
        )

        mock_script = Script(
            title="Test",
            style_notes="test style",
            scenes=[
                Scene(
                    index=0,
                    narration="Test narration",
                    visual_description="Test visual",
                    duration_hint_seconds=6.0,
                )
            ],
        )

        with (
            patch("videopipe.pipeline._build_llm") as mock_llm_builder,
            patch("videopipe.pipeline._build_tts") as mock_tts_builder,
            patch("videopipe.pipeline._build_video_gen") as mock_vgen_builder,
            patch("videopipe.steps.video_edit.combine_video_audio") as mock_combine,
            patch("videopipe.steps.video_edit.concatenate_videos"),
            patch("videopipe.steps.video_edit.get_media_duration", return_value=6.0),
        ):
            # Configure LLM mock
            mock_llm = MagicMock()
            mock_llm.generate_script.return_value = mock_script
            mock_llm_builder.return_value = mock_llm

            # Configure TTS mock
            mock_tts = MagicMock()

            def tts_side_effect(text, output_path):
                output_path.write_bytes(b"audio")
                return 6.0

            mock_tts.synthesize.side_effect = tts_side_effect
            mock_tts_builder.return_value = mock_tts

            # Configure video gen mock
            mock_vgen = MagicMock()

            def vgen_side_effect(prompt, output_path, duration_seconds=8):
                output_path.write_bytes(b"video")
                return 8.0

            mock_vgen.generate.side_effect = vgen_side_effect
            mock_vgen_builder.return_value = mock_vgen

            # Configure combine mock
            def combine_side_effect(*args, **kwargs):
                kwargs["output_path"].write_bytes(b"composed")

            mock_combine.side_effect = combine_side_effect

            project = run_pipeline(
                topic="Test topic",
                settings=settings,
                num_scenes=1,
            )

        assert project.status == PipelineStatus.COMPLETE
        assert project.final_video_path is not None

    def test_resumes_from_saved_state(self, tmp_path: Path):
        """Test that pipeline skips completed steps when resuming."""
        output_dir = tmp_path / "output" / "resume_test"
        output_dir.mkdir(parents=True)

        # Create a project that already has a script
        project = Project(
            project_id="resume_test",
            output_dir=output_dir,
            topic="Resume test topic",
            status=PipelineStatus.SCRIPT_DONE,
            script=Script(
                title="Resumed Script",
                style_notes="test",
                scenes=[
                    Scene(
                        index=0,
                        narration="Test",
                        visual_description="Test visual",
                    )
                ],
            ),
        )
        project.save()

        settings = Settings(
            openai_api_key="fake-key",
            google_api_key="fake-key",
            output_base_dir=str(tmp_path / "output"),
        )

        with (
            patch("videopipe.pipeline._build_llm") as mock_llm_builder,
            patch("videopipe.pipeline._build_tts") as mock_tts_builder,
            patch("videopipe.pipeline._build_video_gen") as mock_vgen_builder,
            patch("videopipe.steps.video_edit.combine_video_audio") as mock_combine,
            patch("videopipe.steps.video_edit.concatenate_videos"),
            patch("videopipe.steps.video_edit.get_media_duration", return_value=6.0),
        ):
            mock_tts = MagicMock()

            def tts_side_effect(text, output_path):
                output_path.write_bytes(b"audio")
                return 6.0

            mock_tts.synthesize.side_effect = tts_side_effect
            mock_tts_builder.return_value = mock_tts

            mock_vgen = MagicMock()

            def vgen_side_effect(prompt, output_path, duration_seconds=8):
                output_path.write_bytes(b"video")
                return 8.0

            mock_vgen.generate.side_effect = vgen_side_effect
            mock_vgen_builder.return_value = mock_vgen

            def combine_side_effect(*args, **kwargs):
                kwargs["output_path"].write_bytes(b"composed")

            mock_combine.side_effect = combine_side_effect

            result = run_pipeline(
                topic="",
                settings=settings,
                resume_from=project.state_file(),
            )

        # LLM should NOT have been built (script step was skipped)
        mock_llm_builder.assert_not_called()
        assert result.status == PipelineStatus.COMPLETE


# Import here to avoid issues with patches
from videopipe.pipeline import run_pipeline
