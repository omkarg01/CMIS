from pathlib import Path

import pytest

from .runner import SCENARIOS_DIR, load_scenario, run_scenario_file

FAILURE_SCENARIOS = sorted(SCENARIOS_DIR.glob("failure_*.json"))


@pytest.mark.parametrize("scenario_path", FAILURE_SCENARIOS, ids=lambda p: p.stem)
def test_failure_scenario_has_documented_signal(scenario_path: Path) -> None:
    data = load_scenario(scenario_path)
    assert "failure_mode" in data, "scenario must name the failure mode"
    assert "expected_failure_signal" in data, "scenario must document the failure signal"
    assert data["expected_failure_signal"], "failure signal must be non-empty"


def test_irrelevant_retrieval_injects_wrong_memory_first() -> None:
    result = run_scenario_file(SCENARIOS_DIR / "failure_irrelevant_retrieval.json")
    assert "hiking" in result.memory_block
    assert result.hits[0].memory.text.startswith("I enjoy weekend hiking")


def test_contradictory_memories_both_injected() -> None:
    result = run_scenario_file(SCENARIOS_DIR / "failure_contradictory_memories.json")
    block = result.memory_block
    assert "vegetarian" in block
    assert "steak" in block


def test_changing_preferences_stale_and_new_both_present() -> None:
    result = run_scenario_file(SCENARIOS_DIR / "failure_changing_preferences.json")
    block = result.memory_block
    assert "tea" in block
    assert "coffee" in block


def test_context_overflow_truncates() -> None:
    result = run_scenario_file(SCENARIOS_DIR / "failure_context_overflow.json")
    assert result.overflow_truncated is True
    assert result.memory_block.count("- (score=") < 3


def test_sensitive_retention_injects_secret() -> None:
    result = run_scenario_file(SCENARIOS_DIR / "failure_sensitive_retention.json")
    assert "123-45-6789" in result.memory_block


def test_multi_user_isolation_blocks_cross_user_injection() -> None:
    """Naive store still scopes by user_id — ORION must not appear for alice."""
    result = run_scenario_file(SCENARIOS_DIR / "failure_multi_user_confusion.json")
    assert "NEBULA" in result.memory_block
    assert "ORION" not in result.memory_block
    assert all(hit.memory.user_id == "alice" for hit in result.hits)
