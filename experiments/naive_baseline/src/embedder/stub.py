from __future__ import annotations

import hashlib


class HashingStubEmbedder:
    """Deterministic local embedder (no network). For experiments only."""

    def __init__(self, *, dimensions: int = 16) -> None:
        if dimensions < 2:
            raise ValueError("dimensions must be >= 2")
        self._dimensions = dimensions

    def embed(self, text: str) -> list[float]:
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        values: list[float] = []
        for i in range(self._dimensions):
            byte = digest[i % len(digest)]
            values.append((byte / 127.5) - 1.0)
        return values
