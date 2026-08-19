from __future__ import annotations

from dataclasses import dataclass

from chat_loop.llm import MockLLM, MockLLMResponse
from context_builder.builder import ContextBuilder
from memory_store.store import InMemoryMemoryStore
from retriever.models import RetrievalHit
from retriever.naive import NaiveSimilarityRetriever


@dataclass(frozen=True, slots=True)
class TurnResult:
    query: str
    hits: list[RetrievalHit]
    memory_block: str
    overflow_truncated: bool
    prompt: str
    llm_response: MockLLMResponse
    stored_memory_text: str


def run_turn(
    store: InMemoryMemoryStore,
    retriever: NaiveSimilarityRetriever,
    context_builder: ContextBuilder,
    llm: MockLLM,
    *,
    user_id: str,
    session_id: str,
    query: str,
    k: int = 5,
    store_user_message: bool = True,
) -> TurnResult:
    stored_text = query.strip()
    if store_user_message:
        store.add(user_id, session_id, stored_text)

    hits = retriever.retrieve(store, user_id=user_id, query=query, k=k, session_id=session_id)
    built = context_builder.build(query=query, hits=hits)
    llm_response = llm.complete(built.prompt)

    return TurnResult(
        query=query,
        hits=hits,
        memory_block=built.memory_block,
        overflow_truncated=built.overflow_truncated,
        prompt=built.prompt,
        llm_response=llm_response,
        stored_memory_text=stored_text,
    )
