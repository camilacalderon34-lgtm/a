"""Tests for the script generation step."""

from __future__ import annotations

from pathlib import Path

from videopipe.models import PipelineStatus, Project, Script
from videopipe.steps import script_gen


class FakeLLM:
    """Mock LLM provider that returns a fixed script."""

    def __init__(self, script: Script) -> None:
        self.script = script
        self.calls: list[tuple[str, int]] = []

    def generate_script(self, topic: str, num_scenes: int = 5) -> Script:
        self.calls.append((topic, num_scenes))
        return self.script


class TestScriptGenStep:
    def test_generates_script(
        self, sample_project: Project, sample_script: Script
    ):
        llm = FakeLLM(sample_script)

        result = script_gen.run(sample_project, llm, num_scenes=2)

        assert result.script is not None
        assert result.script.title == "Test Video"
        assert result.status == PipelineStatus.SCRIPT_DONE
        assert len(llm.calls) == 1
        assert llm.calls[0] == (sample_project.topic, 2)

    def test_saves_state(
        self, sample_project: Project, sample_script: Script
    ):
        llm = FakeLLM(sample_script)
        result = script_gen.run(sample_project, llm)

        state_file = result.state_file()
        assert state_file.exists()

        loaded = Project.load(state_file)
        assert loaded.status == PipelineStatus.SCRIPT_DONE
        assert loaded.script.title == "Test Video"
