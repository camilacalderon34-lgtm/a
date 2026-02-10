"""Step 1: Generate a structured video script using an LLM."""

from __future__ import annotations

import logging

from videopipe.models import PipelineStatus, Project
from videopipe.providers.llm.base import LLMProvider

logger = logging.getLogger(__name__)


def run(project: Project, llm: LLMProvider, num_scenes: int = 5) -> Project:
    """Generate a video script and save it to the project.

    Args:
        project: Current project state.
        llm: LLM provider to use for script generation.
        num_scenes: Number of scenes to generate.

    Returns:
        Updated project with script populated.
    """
    logger.info("=== Step 1: Script Generation ===")
    logger.info("Topic: %s", project.topic)
    logger.info("Requested scenes: %d", num_scenes)

    script = llm.generate_script(project.topic, num_scenes=num_scenes)

    project.script = script
    project.status = PipelineStatus.SCRIPT_DONE
    project.save()

    logger.info(
        "Script complete: '%s' (%d scenes)", script.title, len(script.scenes)
    )
    for scene in script.scenes:
        logger.info(
            "  Scene %d: %.60s...", scene.index, scene.narration
        )

    return project
