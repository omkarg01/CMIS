from __future__ import annotations

from embedder.base import Embedder, cosine_similarity
from memory_store.store import InMemoryMemoryStore
from retriever.models import RetrievalHit


class NaiveSimilarityRetriever:
    """Brute-force top-k cosine similarity over a principal's memory corpus."""

    def __init__(self, embedder: Embedder, *, default_k: int = 5) -> None:
        if default_k < 1:
            raise ValueError("default_k must be >= 1")
        self._embedder = embedder
        self._default_k = default_k

    def retrieve(
        self,
        store: InMemoryMemoryStore,
        *,
        user_id: str,
        query: str,
        k: int | None = None,
        session_id: str | None = None,
    ) -> list[RetrievalHit]:
        if not user_id or not user_id.strip():
            raise ValueError("user_id is required")
        if not query or not query.strip():
            raise ValueError("query is required")
        limit = k if k is not None else self._default_k
        if limit < 1:
            raise ValueError("k must be >= 1")

        query_vec = self._embedder.embed(query)
        candidates = store.list_by_user(user_id, session_id=session_id)
        scored: list[RetrievalHit] = []
        for memory in candidates:
            score = cosine_similarity(query_vec, self._embedder.embed(memory.text))
            scored.append(RetrievalHit(memory=memory, score=score))

        scored.sort(key=lambda hit: (-hit.score, hit.memory.id.int))
        return scored[:limit]
