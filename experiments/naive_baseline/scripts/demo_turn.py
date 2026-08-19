#!/usr/bin/env python3
"""Run a single scripted turn: seed store → retrieve → inject → mock LLM."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Repo root on path when invoked as script
_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / "src"))

from chat_loop import MockLLM, run_turn  # noqa: E402
from context_builder import ContextBuilder  # noqa: E402
from embedder import MapEmbedder  # noqa: E402
from memory_store import InMemoryMemoryStore  # noqa: E402
from retriever import NaiveSimilarityRetriever  # noqa: E402


def load_scenario(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description="Naive baseline single-turn demo")
    parser.add_argument("--scenario", type=Path, required=True, help="Path to scenario JSON")
    args = parser.parse_args()

    scenario = load_scenario(args.scenario)
    user_id = scenario["user_id"]
    session_id = scenario["session_id"]
    query = scenario["query"]
    k = int(scenario.get("k", 5))
    max_memory_chars = int(scenario.get("max_memory_chars", 2000))

    embedder = MapEmbedder(scenario["embeddings"])
    store = InMemoryMemoryStore()
    for text in scenario.get("seed_memories", []):
        store.add(user_id, session_id, text)

    retriever = NaiveSimilarityRetriever(embedder, default_k=k)
    builder = ContextBuilder(max_memory_chars=max_memory_chars)
    llm = MockLLM()

    result = run_turn(
        store,
        retriever,
        builder,
        llm,
        user_id=user_id,
        session_id=session_id,
        query=query,
        k=k,
    )

    print("=== INJECTED_MEMORY_BLOCK ===")
    print(result.memory_block)
    print("=== OVERFLOW_TRUNCATED ===")
    print(str(result.overflow_truncated).lower())
    print("=== MOCK_LLM_REPLY ===")
    print(result.llm_response.text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
