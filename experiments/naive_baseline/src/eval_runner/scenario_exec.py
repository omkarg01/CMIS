"""Execute JSON scenarios against the naive baseline pipeline."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from chat_loop import MockLLM, run_turn
from chat_loop.turn import TurnResult
from context_builder import ContextBuilder
from embedder import MapEmbedder
from memory_store import InMemoryMemoryStore
from retriever import NaiveSimilarityRetriever

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SCENARIOS_DIR = REPO_ROOT / "scenarios"


def load_scenario(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def execute_scenario(data: dict[str, Any]) -> TurnResult:
    user_id = data["user_id"]
    session_id = data["session_id"]
    query = data["query"]
    k = int(data.get("k", 5))
    max_memory_chars = int(data.get("max_memory_chars", 2000))
    if "retrieve_session_id" in data:
        retrieve_session_id = data["retrieve_session_id"]
    else:
        retrieve_session_id = session_id

    embedder = MapEmbedder(data["embeddings"])
    store = InMemoryMemoryStore()
    for entry in data.get("seed_memories", []):
        if isinstance(entry, str):
            store.add(user_id, session_id, entry)
        else:
            store.add(entry["user_id"], entry["session_id"], entry["text"])

    retriever = NaiveSimilarityRetriever(embedder, default_k=k)
    builder = ContextBuilder(max_memory_chars=max_memory_chars)
    llm = MockLLM()

    if retrieve_session_id is None:
        stored_text = query.strip()
        store.add(user_id, session_id, stored_text)
        hits = retriever.retrieve(store, user_id=user_id, query=query, k=k, session_id=None)
        built = builder.build(query=query, hits=hits)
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

    return run_turn(
        store,
        retriever,
        builder,
        llm,
        user_id=user_id,
        session_id=session_id,
        query=query,
        k=k,
        store_user_message=data.get("store_user_message", True),
    )


def run_scenario_file(path: Path) -> TurnResult:
    return execute_scenario(load_scenario(path))


def list_failure_scenarios(scenarios_dir: Path | None = None) -> list[Path]:
    root = scenarios_dir or DEFAULT_SCENARIOS_DIR
    return sorted(root.glob("failure_*.json"))
