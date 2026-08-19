import pytest

from embedder import HashingStubEmbedder, MapEmbedder, cosine_similarity
from memory_store import InMemoryMemoryStore
from retriever import NaiveSimilarityRetriever


def test_cosine_similarity_orthogonal_and_identical() -> None:
    assert cosine_similarity([1.0, 0.0], [1.0, 0.0]) == pytest.approx(1.0)
    assert cosine_similarity([1.0, 0.0], [0.0, 1.0]) == pytest.approx(0.0)


def test_retriever_ranks_by_fixed_vectors() -> None:
    embedder = MapEmbedder(
        {
            "query": [1.0, 0.0],
            "cats": [1.0, 0.0],
            "dogs": [0.0, 1.0],
            "near": [0.9, 0.1],
        }
    )
    store = InMemoryMemoryStore()
    store.add("alice", "s1", "cats")
    store.add("alice", "s1", "dogs")
    store.add("alice", "s1", "near")

    retriever = NaiveSimilarityRetriever(embedder, default_k=2)
    hits = retriever.retrieve(store, user_id="alice", query="query", session_id="s1")

    assert len(hits) == 2
    assert hits[0].memory.text == "cats"
    assert hits[0].score == pytest.approx(1.0)
    assert hits[1].memory.text == "near"
    assert hits[1].score > hits[0].score * 0.5


def test_k_override_limits_results() -> None:
    embedder = MapEmbedder({"q": [1.0, 0.0], "a": [1.0, 0.0], "b": [1.0, 0.0]})
    store = InMemoryMemoryStore()
    store.add("u", "s", "a")
    store.add("u", "s", "b")
    retriever = NaiveSimilarityRetriever(embedder, default_k=5)
    hits = retriever.retrieve(store, user_id="u", query="q", session_id="s", k=1)
    assert len(hits) == 1


def test_retriever_scoped_to_user_and_optional_session() -> None:
    embedder = MapEmbedder(
        {
            "q": [1.0, 0.0],
            "alice-secret": [1.0, 0.0],
            "bob-secret": [1.0, 0.0],
        }
    )
    store = InMemoryMemoryStore()
    store.add("alice", "s1", "alice-secret")
    store.add("bob", "s1", "bob-secret")
    store.add("alice", "s2", "alice-secret")

    retriever = NaiveSimilarityRetriever(embedder)
    hits = retriever.retrieve(store, user_id="alice", query="q", session_id="s1")
    assert len(hits) == 1
    assert hits[0].memory.user_id == "alice"
    assert hits[0].memory.session_id == "s1"
    assert hits[0].memory.text == "alice-secret"


def test_retriever_full_corpus_for_user_when_session_omitted() -> None:
    embedder = MapEmbedder(
        {
            "q": [1.0, 0.0],
            "old-pref": [1.0, 0.0],
            "new-pref": [0.9, 0.1],
            "other-user": [1.0, 0.0],
        }
    )
    store = InMemoryMemoryStore()
    store.add("alice", "session-old", "old-pref")
    store.add("alice", "session-new", "new-pref")
    store.add("bob", "session-new", "other-user")

    retriever = NaiveSimilarityRetriever(embedder, default_k=5)
    hits = retriever.retrieve(store, user_id="alice", query="q")

    assert len(hits) == 2
    assert {h.memory.session_id for h in hits} == {"session-old", "session-new"}
    assert all(h.memory.user_id == "alice" for h in hits)
    assert hits[0].memory.text == "old-pref"


def test_hashing_stub_embedder_deterministic() -> None:
    embedder = HashingStubEmbedder(dimensions=8)
    a = embedder.embed("same text")
    b = embedder.embed("same text")
    c = embedder.embed("other")
    assert a == b
    assert a != c


def test_retriever_with_hashing_stub_embedder() -> None:
    store = InMemoryMemoryStore()
    store.add("u", "s", "hello world")
    retriever = NaiveSimilarityRetriever(HashingStubEmbedder())
    hits = retriever.retrieve(store, user_id="u", query="hello world", k=1)
    assert len(hits) == 1
    assert hits[0].score == pytest.approx(1.0)


def test_returns_fewer_than_k_when_corpus_smaller() -> None:
    embedder = MapEmbedder({"q": [1.0, 0.0], "only": [1.0, 0.0]})
    store = InMemoryMemoryStore()
    store.add("u", "s", "only")
    retriever = NaiveSimilarityRetriever(embedder, default_k=5)
    hits = retriever.retrieve(store, user_id="u", query="q")
    assert len(hits) == 1


def test_retriever_deterministic_on_tie() -> None:
    embedder = MapEmbedder({"q": [1.0, 0.0], "x": [1.0, 0.0], "y": [1.0, 0.0]})
    store = InMemoryMemoryStore()
    first = store.add("u", "s", "x")
    second = store.add("u", "s", "y")
    retriever = NaiveSimilarityRetriever(embedder)
    hits_a = retriever.retrieve(store, user_id="u", query="q", session_id="s", k=2)
    hits_b = retriever.retrieve(store, user_id="u", query="q", session_id="s", k=2)
    assert [h.memory.id for h in hits_a] == [h.memory.id for h in hits_b]
    assert hits_a[0].memory.id == min(first.id, second.id, key=lambda u: u.int)
