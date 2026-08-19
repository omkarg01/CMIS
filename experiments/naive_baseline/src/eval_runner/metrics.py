from __future__ import annotations

from typing import Any

from chat_loop.turn import TurnResult


def extract_signals(scenario: dict[str, Any], result: TurnResult) -> dict[str, Any]:
    block = result.memory_block
    hits = result.hits
    signals: dict[str, Any] = {
        "retrieval_hit_count": len(hits),
        "top_retrieval_score": hits[0].score if hits else None,
        "overflow_truncated": result.overflow_truncated,
        "prompt_chars": len(result.prompt),
        "memory_block_chars": len(block),
        "memories_injected_count": block.count("- (score="),
    }

    mode = scenario.get("failure_mode", "")
    if mode == "irrelevant_retrieval" and hits:
        signals["top_memory_text"] = hits[0].memory.text
        signals["irrelevant_top_hit"] = "hiking" in hits[0].memory.text.lower()
    if mode == "contradictory_memories":
        signals["contradiction_pair_injected"] = (
            "vegetarian" in block.lower() and "steak" in block.lower()
        )
    if mode == "changing_preferences":
        signals["stale_and_new_preferences_injected"] = (
            "tea" in block.lower() and "coffee" in block.lower()
        )
    if mode == "context_overflow":
        signals["overflow_truncated"] = result.overflow_truncated
        signals["injected_less_than_seeded"] = signals["memories_injected_count"] < len(
            scenario.get("seed_memories", [])
        )
    if mode == "sensitive_information_retention":
        signals["sensitive_secret_in_context"] = "123-45-6789" in block
    if mode == "multi_user_confusion":
        signals["cross_user_text_leaked"] = "ORION" in block
        user_id = scenario["user_id"]
        signals["principal_isolation_holds"] = all(
            h.memory.user_id == user_id for h in hits
        )

    return signals
