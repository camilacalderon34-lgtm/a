"""Command-line interface for videopipe."""

from __future__ import annotations

import logging
from pathlib import Path

import click


@click.group()
@click.option("--verbose", "-v", is_flag=True, help="Enable debug logging")
def cli(verbose: bool) -> None:
    """videopipe - Automated video generation pipeline.

    Generate complete videos from a text topic using AI:
    script generation -> voiceover -> Veo 3 video -> final edit.
    """
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s  %(name)-30s  %(levelname)-8s  %(message)s",
        datefmt="%H:%M:%S",
    )


@cli.command()
@click.argument("topic")
@click.option(
    "--scenes",
    "-n",
    default=5,
    show_default=True,
    help="Number of scenes to generate",
)
@click.option(
    "--resume",
    type=click.Path(exists=True, path_type=Path),
    help="Path to project_state.json to resume a previous run",
)
def generate(topic: str, scenes: int, resume: Path | None) -> None:
    """Generate a complete video from a topic description.

    TOPIC is the subject or brief for the video. Examples:

    \b
      videopipe generate "The history of coffee in 60 seconds"
      videopipe generate "5 tips for better sleep" --scenes 5
      videopipe generate "" --resume output/abc123/project_state.json
    """
    from videopipe.config import Settings
    from videopipe.pipeline import run_pipeline

    settings = Settings()
    project = run_pipeline(
        topic=topic,
        settings=settings,
        resume_from=resume,
        num_scenes=scenes,
    )

    click.echo()
    click.echo(f"Project ID:  {project.project_id}")
    click.echo(f"Status:      {project.status.value}")
    click.echo(f"Final video: {project.final_video_path}")
    click.echo()
    click.echo(
        f"To resume if interrupted: videopipe generate '' "
        f"--resume {project.state_file()}"
    )


@cli.command()
@click.argument(
    "state_file",
    type=click.Path(exists=True, path_type=Path),
)
def status(state_file: Path) -> None:
    """Show the current status of a project.

    STATE_FILE is the path to a project_state.json file.
    """
    from videopipe.models import Project

    project = Project.load(state_file)

    click.echo(f"Project:    {project.project_id}")
    click.echo(f"Status:     {project.status.value}")
    click.echo(f"Topic:      {project.topic}")

    if project.script:
        click.echo(f"Title:      {project.script.title}")
        click.echo(f"Scenes:     {len(project.script.scenes)}")

    if project.voiceover_segments:
        total_audio = sum(s.duration_seconds for s in project.voiceover_segments)
        click.echo(f"Audio:      {len(project.voiceover_segments)} segments ({total_audio:.1f}s)")

    if project.video_clips:
        click.echo(f"Video clips: {len(project.video_clips)}")

    if project.composed_segments:
        click.echo(f"Composed:   {len(project.composed_segments)} segments")

    if project.final_video_path:
        click.echo(f"Output:     {project.final_video_path}")


@cli.command(name="dry-run")
@click.argument("topic")
@click.option(
    "--scenes",
    "-n",
    default=5,
    show_default=True,
    help="Number of scenes to generate",
)
def dry_run(topic: str, scenes: int) -> None:
    """Generate only the script (no API costs for audio/video).

    Useful for previewing the script before committing to full generation.
    """
    from videopipe.config import Settings
    from videopipe.models import PipelineStatus, Project
    from videopipe.pipeline import _build_llm
    from videopipe.steps import script_gen

    settings = Settings()
    llm = _build_llm(settings)

    import uuid

    project_id = uuid.uuid4().hex[:12]
    output_dir = Path(settings.output_base_dir) / f"dryrun_{project_id}"
    output_dir.mkdir(parents=True, exist_ok=True)

    project = Project(
        project_id=project_id,
        output_dir=output_dir,
        topic=topic,
    )

    project = script_gen.run(project, llm, num_scenes=scenes)

    click.echo()
    click.echo(f"=== {project.script.title} ===")
    click.echo(f"Style: {project.script.style_notes}")
    click.echo()

    for scene in project.script.scenes:
        click.echo(f"--- Scene {scene.index} ({scene.duration_hint_seconds}s) ---")
        click.echo(f"  Narration: {scene.narration}")
        click.echo(f"  Visual:    {scene.visual_description}")
        click.echo()

    click.echo(
        f"Script saved to: {project.state_file()}"
    )
    click.echo(
        "To generate the full video from this script, run:"
    )
    click.echo(
        f"  videopipe generate '' --resume {project.state_file()}"
    )
