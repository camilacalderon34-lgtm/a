"""Tests for the video editing step."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from videopipe.models import PipelineStatus, Project
from videopipe.steps import video_edit


class TestVideoEditStep:
    @patch("videopipe.steps.video_edit.get_media_duration", return_value=6.5)
    @patch("videopipe.steps.video_edit.concatenate_videos")
    @patch("videopipe.steps.video_edit.combine_video_audio")
    def test_composes_all_scenes(
        self,
        mock_combine,
        mock_concat,
        mock_duration,
        project_with_video_clips: Project,
    ):
        # Make combine_video_audio create the output file
        def create_output(*args, **kwargs):
            kwargs["output_path"].write_bytes(b"composed")

        mock_combine.side_effect = create_output

        result = video_edit.run(project_with_video_clips)

        assert result.status == PipelineStatus.COMPLETE
        assert len(result.composed_segments) == 2
        assert result.final_video_path is not None
        assert mock_combine.call_count == 2
        assert mock_concat.call_count == 1

    @patch("videopipe.steps.video_edit.get_media_duration", return_value=6.5)
    @patch("videopipe.steps.video_edit.concatenate_videos")
    @patch("videopipe.steps.video_edit.combine_video_audio")
    def test_uses_voiceover_duration_as_target(
        self,
        mock_combine,
        mock_concat,
        mock_duration,
        project_with_video_clips: Project,
    ):
        def create_output(*args, **kwargs):
            kwargs["output_path"].write_bytes(b"composed")

        mock_combine.side_effect = create_output

        video_edit.run(project_with_video_clips)

        # Check that combine_video_audio was called with the voiceover duration
        for call in mock_combine.call_args_list:
            assert call.kwargs["target_duration"] == 6.5

    @patch("videopipe.steps.video_edit.get_media_duration", return_value=6.5)
    @patch("videopipe.steps.video_edit.concatenate_videos")
    @patch("videopipe.steps.video_edit.combine_video_audio")
    def test_saves_state(
        self,
        mock_combine,
        mock_concat,
        mock_duration,
        project_with_video_clips: Project,
    ):
        def create_output(*args, **kwargs):
            kwargs["output_path"].write_bytes(b"composed")

        mock_combine.side_effect = create_output

        result = video_edit.run(project_with_video_clips)

        loaded = Project.load(result.state_file())
        assert loaded.status == PipelineStatus.COMPLETE
        assert loaded.final_video_path is not None
