from __future__ import annotations

from dataclasses import dataclass

from memory_store.models import CandidateMemory


@dataclass(frozen=True, slots=True)
class RetrievalHit:
    memory: CandidateMemory
    score: float
