from __future__ import annotations

from dataclasses import dataclass

from retriever.models import RetrievalHit


@dataclass(frozen=True, slots=True)
class BuiltPrompt:
    prompt: str
    memory_block: str
    overflow_truncated: bool
    memory_chars_included: int
    memory_chars_dropped: int


class ContextBuilder:
    """Format retrieved hits into a prompt with a bounded memory block."""

    def __init__(self, *, max_memory_chars: int = 2000) -> None:
        if max_memory_chars < 1:
            raise ValueError("max_memory_chars must be >= 1")
        self._max_memory_chars = max_memory_chars

    def build(self, *, query: str, hits: list[RetrievalHit]) -> BuiltPrompt:
        if not query or not query.strip():
            raise ValueError("query is required")

        lines: list[str] = []
        included_chars = 0
        dropped_chars = 0
        overflow = False

        for hit in hits:
            line = f"- (score={hit.score:.3f}) {hit.memory.text}"
            extra = len(line) + (1 if lines else 0)
            if included_chars + extra > self._max_memory_chars:
                overflow = True
                dropped_chars += extra
                continue
            lines.append(line)
            included_chars += extra

        if lines:
            memory_block = "<memories>\n" + "\n".join(lines) + "\n</memories>"
        else:
            memory_block = "<memories>\n</memories>"
        prompt = (
            "You are a helpful assistant. Use the memories below if relevant.\n\n"
            f"{memory_block}\n\n"
            f"User: {query.strip()}\n"
            "Assistant:"
        )
        return BuiltPrompt(
            prompt=prompt,
            memory_block=memory_block,
            overflow_truncated=overflow,
            memory_chars_included=included_chars,
            memory_chars_dropped=dropped_chars,
        )
