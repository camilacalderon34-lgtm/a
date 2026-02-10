"""Pipeline orchestrator - runs all steps in sequence with resumability."""

from __future__ import annotations

import logging
import uuid
from pathlib import Path

from videopipe.config import Settings
from videopipe.models import PipelineStatus, Project
from videopipe.steps import script_gen, video_edit, video_gen, voiceover

logger = logging.getLogger(__name__)


def _build_llm(settings: Settings):
    """Build the configured LLM provider."""
    if settings.llm_provider == "anthropic":
        from videopipe.providers.llm.anthropic_provider import AnthropicLLM

        if not settings.anthropic_api_key:
            raise ValueError("ANTHROPIC_API_KEY is required when llm_provider=anthropic")
        return AnthropicLLM(
            api_key=settings.anthropic_api_key,
            model=settings.anthropic_model,
        )

    from videopipe.providers.llm.openai_provider import OpenAILLM

    if not settings.openai_api_key:
        raise ValueError("OPENAI_API_KEY is required when llm_provider=openai")
    return OpenAILLM(
        api_key=settings.openai_api_key,
        model=settings.openai_model,
    )


def _build_tts(settings: Settings):
    """Build the configured TTS provider."""
    if settings.tts_provider == "elevenlabs":
        from videopipe.providers.tts.elevenlabs_tts import ElevenLabsTTS

        if not settings.elevenlabs_api_key:
            raise ValueError(
                "ELEVENLABS_API_KEY is required when tts_provider=elevenlabs"
            )
        return ElevenLabsTTS(
            api_key=settings.elevenlabs_api_key,
            voice_id=settings.elevenlabs_voice_id,
            model_id=settings.elevenlabs_model_id,
        )

    from videopipe.providers.tts.openai_tts import OpenAITTS

    if not settings.openai_api_key:
        raise ValueError("OPENAI_API_KEY is required when tts_provider=openai")
    return OpenAITTS(
        api_key=settings.openai_api_key,
        voice=settings.tts_voice,
        model=settings.tts_model,
    )


def _build_video_gen(settings: Settings):
    """Build the Veo 3 video generation provider."""
    from videopipe.providers.video.veo3_provider import Veo3Provider

    return Veo3Provider(
        api_key=settings.google_api_key,
        project_id=settings.google_cloud_project,
        location=settings.google_cloud_location,
        model=settings.veo_model,
        aspect_ratio=settings.veo_aspect_ratio,
        person_generation=settings.veo_person_generation,
    )


# Ordered list of (status_required, step_name) for pipeline execution.
# Each step runs only when the project is at the required status.
_STEP_ORDER: list[tuple[PipelineStatus, str]] = [
    (PipelineStatus.PENDING, "script_gen"),
    (PipelineStatus.SCRIPT_DONE, "voiceover"),
    (PipelineStatus.VOICEOVER_DONE, "video_gen"),
    (PipelineStatus.VIDEO_GEN_DONE, "video_edit"),
]


def run_pipeline(
    topic: str,
    settings: Settings | None = None,
    resume_from: Path | None = None,
    num_scenes: int = 5,
) -> Project:
    """Run the full video generation pipeline.

    Args:
        topic: The video topic or brief.
        settings: Pipeline settings (loaded from .env if not provided).
        resume_from: Path to a project_state.json to resume from.
        num_scenes: Number of scenes to generate in the script.

    Returns:
        The completed Project with final_video_path set.
    """
    if settings is None:
        settings = Settings()

    # Resume existing project or create a new one
    if resume_from and resume_from.exists():
        project = Project.load(resume_from)
        logger.info(
            "Resumed project %s at status: %s",
            project.project_id,
            project.status.value,
        )
    else:
        project_id = uuid.uuid4().hex[:12]
        output_dir = Path(settings.output_base_dir) / project_id
        output_dir.mkdir(parents=True, exist_ok=True)

        project = Project(
            project_id=project_id,
            output_dir=output_dir,
            topic=topic,
        )
        project.save()
        logger.info("Created new project: %s", project_id)
        logger.info("Output directory: %s", output_dir)

    # Build providers (lazy - only when their step is reached)
    llm = None
    tts = None
    vgen = None

    # Status ordering for comparison
    status_order = [s.value for s in PipelineStatus]

    for required_status, step_name in _STEP_ORDER:
        # Skip steps that are already completed
        current_idx = status_order.index(project.status.value)
        required_idx = status_order.index(required_status.value)

        if current_idx > required_idx:
            logger.info("Skipping completed step: %s", step_name)
            continue

        if project.status != required_status:
            continue

        logger.info("Running step: %s", step_name)

        try:
            if step_name == "script_gen":
                if llm is None:
                    llm = _build_llm(settings)
                project = script_gen.run(project, llm, num_scenes=num_scenes)

            elif step_name == "voiceover":
                if tts is None:
                    tts = _build_tts(settings)
                project = voiceover.run(project, tts)

            elif step_name == "video_gen":
                if vgen is None:
                    vgen = _build_video_gen(settings)
                project = video_gen.run(project, vgen)

            elif step_name == "video_edit":
                project = video_edit.run(project)

        except Exception:
            project.status = PipelineStatus.FAILED
            project.save()
            logger.exception("Pipeline failed at step: %s", step_name)
            raise

    logger.info("Pipeline complete!")
    logger.info("Final video: %s", project.final_video_path)
    return project
