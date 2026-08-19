from __future__ import annotations

from typing import Any
from uuid import UUID, uuid4

from memory_store.models import CandidateMemory


class InMemoryMemoryStore:
    """In-process candidate memory persistence only."""

    def __init__(self) -> None:
        self._by_id: dict[UUID, CandidateMemory] = {}

    def add(
        self,
        user_id: str,
        session_id: str,
        text: str,
        *,
        metadata: dict[str, Any] | None = None,
        memory_id: UUID | None = None,
    ) -> CandidateMemory:
        if not user_id or not user_id.strip():
            raise ValueError("user_id is required")
        if not session_id or not session_id.strip():
            raise ValueError("session_id is required")
        if not text or not text.strip():
            raise ValueError("text is required")
        mid = memory_id or uuid4()
        if mid in self._by_id:
            raise ValueError(f"memory id already exists: {mid}")
        memory = CandidateMemory(
            id=mid,
            user_id=user_id,
            session_id=session_id,
            text=text,
            metadata=dict(metadata or {}),
        )
        self._by_id[mid] = memory
        return memory

    def get(self, memory_id: UUID, *, user_id: str | None = None) -> CandidateMemory | None:
        memory = self._by_id.get(memory_id)
        if memory is None:
            return None
        if user_id is not None and memory.user_id != user_id:
            return None
        return memory

    def update(
        self,
        memory_id: UUID,
        *,
        user_id: str,
        text: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> CandidateMemory | None:
        existing = self.get(memory_id, user_id=user_id)
        if existing is None:
            return None
        updated = CandidateMemory(
            id=existing.id,
            user_id=existing.user_id,
            session_id=existing.session_id,
            text=text if text is not None else existing.text,
            metadata=dict(metadata if metadata is not None else existing.metadata),
        )
        self._by_id[memory_id] = updated
        return updated

    def delete(self, memory_id: UUID, *, user_id: str | None = None) -> bool:
        if user_id is not None:
            memory = self.get(memory_id, user_id=user_id)
            if memory is None:
                return False
        return self._by_id.pop(memory_id, None) is not None

    def list_by_user(
        self,
        user_id: str,
        *,
        session_id: str | None = None,
    ) -> list[CandidateMemory]:
        rows = [m for m in self._by_id.values() if m.user_id == user_id]
        if session_id is not None:
            rows = [m for m in rows if m.session_id == session_id]
        return rows
