"""Abstract interface for LLM providers."""

from typing import Protocol, runtime_checkable

from videopipe.models import Script


@runtime_checkable
class LLMProvider(Protocol):
    """Any LLM that can generate a structured video script."""

    def generate_script(self, topic: str, num_scenes: int = 5) -> Script:
        """Generate a structured video script from a topic description."""
        ...
