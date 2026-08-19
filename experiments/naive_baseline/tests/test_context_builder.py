
from chat_loop import MockLLM, run_turn
from context_builder import ContextBuilder
from embedder import MapEmbedder
from memory_store import InMemoryMemoryStore
from retriever import NaiveSimilarityRetriever


def test_context_builder_includes_memory_block() -> None:
    embedder = MapEmbedder({"q": [1.0, 0.0], "mem": [1.0, 0.0]})
    store = InMemoryMemoryStore()
    store.add("u", "s", "mem")
    retriever = NaiveSimilarityRetriever(embedder)
    hits = retriever.retrieve(store, user_id="u", query="q", session_id="s")
    built = ContextBuilder(max_memory_chars=500).build(query="q", hits=hits)
    assert "<memories>" in built.memory_block
    assert "mem" in built.memory_block
    assert built.memory_block in built.prompt


def test_context_builder_overflow_truncates_low_priority_hits() -> None:
    embedder = MapEmbedder(
        {
            "q": [1.0, 0.0],
            "short": [1.0, 0.0],
            "longer memory text here": [0.5, 0.5],
        }
    )
    store = InMemoryMemoryStore()
    store.add("u", "s", "short")
    store.add("u", "s", "longer memory text here")
    hits = NaiveSimilarityRetriever(embedder).retrieve(
        store, user_id="u", query="q", session_id="s", k=2
    )
    built = ContextBuilder(max_memory_chars=40).build(query="q", hits=hits)
    assert built.overflow_truncated is True
    assert "short" in built.memory_block


def test_run_turn_stores_query_and_calls_mock_llm() -> None:
    embedder = MapEmbedder({"hello": [1.0, 0.0], "seed": [0.0, 1.0]})
    store = InMemoryMemoryStore()
    store.add("u", "s", "seed")
    result = run_turn(
        store,
        NaiveSimilarityRetriever(embedder),
        ContextBuilder(),
        MockLLM(),
        user_id="u",
        session_id="s",
        query="hello",
    )
    assert result.memory_block
    assert result.llm_response.prompt_chars_seen == len(result.prompt)
    assert store.list_by_user("u", session_id="s")
