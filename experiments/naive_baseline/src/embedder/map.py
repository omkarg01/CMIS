from __future__ import annotations

from collections.abc import Mapping
from typing import Sequence


class MapEmbedder:
    """Test embedder with explicit text → vector mappings."""

    def __init__(self, vectors: Mapping[str, Sequence[float]]) -> None:
        self._vectors = dict(vectors)

    def embed(self, text: str) -> list[float]:
        if text not in self._vectors:
            raise KeyError(f"no vector for text: {text!r}")
        return list(self._vectors[text])
