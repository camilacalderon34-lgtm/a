"""Anthropic Claude implementation of LLMProvider."""

from __future__ import annotations

import json
import logging

import anthropic

from videopipe.models import Script

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """\
You are a professional video scriptwriter. Given a topic, produce a structured \
video script in JSON format.

The JSON must have this exact structure:
{{
  "title": "Video title",
  "style_notes": "Overall visual style guidance for all scenes",
  "scenes": [
    {{
      "index": 0,
      "narration": "What the voiceover says for this scene",
      "visual_description": "Detailed text-to-video prompt describing the visuals",
      "duration_hint_seconds": 8.0
    }}
  ]
}}

Rules:
- Generate exactly {num_scenes} scenes
- Each narration should be 2-4 sentences, natural and engaging
- Each visual_description should be a detailed, cinematic prompt suitable for \
AI video generation (describe camera angles, lighting, mood, subjects, actions)
- duration_hint_seconds should be between 5 and 8 seconds
- style_notes should define the overall visual tone (e.g. "cinematic, warm \
color grading, shallow depth of field")
- Return ONLY valid JSON, no markdown or extra text
"""


class AnthropicLLM:
    """Generate video scripts using Anthropic Claude."""

    def __init__(self, api_key: str, model: str) -> None:
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model

    def generate_script(self, topic: str, num_scenes: int = 5) -> Script:
        """Generate a structured video script from a topic."""
        logger.info("Generating script with Anthropic %s", self.model)

        response = self.client.messages.create(
            model=self.model,
            max_tokens=4096,
            system=SYSTEM_PROMPT.format(num_scenes=num_scenes),
            messages=[{"role": "user", "content": topic}],
        )

        raw_text = response.content[0].text
        data = json.loads(raw_text)
        script = Script.model_validate(data)

        logger.info(
            "Script generated: '%s' with %d scenes",
            script.title,
            len(script.scenes),
        )
        return script
