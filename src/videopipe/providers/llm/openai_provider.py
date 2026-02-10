"""OpenAI GPT implementation of LLMProvider."""

from __future__ import annotations

import json
import logging

from openai import OpenAI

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
- style_notes should define the overall visual tone
- Return ONLY valid JSON, no markdown or extra text
"""


class OpenAILLM:
    """Generate video scripts using OpenAI GPT."""

    def __init__(self, api_key: str, model: str) -> None:
        self.client = OpenAI(api_key=api_key)
        self.model = model

    def generate_script(self, topic: str, num_scenes: int = 5) -> Script:
        """Generate a structured video script from a topic."""
        logger.info("Generating script with OpenAI %s", self.model)

        response = self.client.chat.completions.create(
            model=self.model,
            max_tokens=4096,
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT.format(num_scenes=num_scenes),
                },
                {"role": "user", "content": topic},
            ],
        )

        raw_text = response.choices[0].message.content
        data = json.loads(raw_text)
        script = Script.model_validate(data)

        logger.info(
            "Script generated: '%s' with %d scenes",
            script.title,
            len(script.scenes),
        )
        return script
