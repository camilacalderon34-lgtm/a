"""Pipeline configuration loaded from environment variables / .env file."""

from pathlib import Path
from typing import Literal, Optional

from pydantic_settings import BaseSettings


def _find_env_file() -> str:
    """Search for .env file in current dir and parent directories."""
    cwd = Path.cwd()
    for directory in [cwd, *cwd.parents]:
        env_path = directory / ".env"
        if env_path.is_file():
            return str(env_path)
    return ".env"


class Settings(BaseSettings):
    """All configurable values for the pipeline.

    Values are loaded from environment variables and/or a .env file.
    Searches for .env in the current directory and parent directories.
    """

    model_config = {"env_file": _find_env_file(), "env_file_encoding": "utf-8"}

    # --- LLM provider ---
    llm_provider: Literal["openai", "anthropic"] = "anthropic"
    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-4o"
    anthropic_api_key: Optional[str] = None
    anthropic_model: str = "claude-sonnet-4-5-20250514"

    # --- TTS provider ---
    tts_provider: Literal["openai", "elevenlabs"] = "openai"
    tts_voice: str = "coral"
    tts_model: str = "gpt-4o-mini-tts"
    elevenlabs_api_key: Optional[str] = None
    elevenlabs_voice_id: str = "JBFqnCBsd6RMkjVDRZzb"
    elevenlabs_model_id: str = "eleven_multilingual_v2"

    # --- Video generation (Google Veo 3) ---
    google_api_key: Optional[str] = None
    google_cloud_project: Optional[str] = None
    google_cloud_location: str = "us-central1"
    veo_model: str = "veo-3.0-generate-001"
    veo_aspect_ratio: str = "16:9"
    veo_person_generation: str = "allow_adult"

    # --- Pipeline ---
    output_base_dir: str = "./output"
    ffmpeg_path: str = "ffmpeg"
    ffprobe_path: str = "ffprobe"
