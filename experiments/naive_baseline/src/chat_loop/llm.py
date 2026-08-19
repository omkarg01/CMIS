from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class MockLLMResponse:
    text: str
    prompt_chars_seen: int


class MockLLM:
    """Records prompt size; returns a deterministic stub reply (no network)."""

    def complete(self, prompt: str) -> MockLLMResponse:
        return MockLLMResponse(
            text=f"[mock] received prompt ({len(prompt)} chars)",
            prompt_chars_seen=len(prompt),
        )
