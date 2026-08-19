from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
from uuid import UUID


@dataclass(frozen=True, slots=True)
class CandidateMemory:
    """A single candidate memory utterance scoped to a principal and session."""

    id: UUID
    user_id: str
    session_id: str
    text: str
    metadata: dict[str, Any] = field(default_factory=dict)
