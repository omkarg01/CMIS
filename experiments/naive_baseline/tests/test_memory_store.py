import importlib
import pkgutil
from uuid import uuid4

import pytest

from memory_store import CandidateMemory, InMemoryMemoryStore


def test_add_get_delete_round_trip() -> None:
    store = InMemoryMemoryStore()
    created = store.add(
        "user-a",
        "sess-1",
        "I prefer tea over coffee",
        metadata={"source": "turn-1"},
    )
    assert isinstance(created, CandidateMemory)
    assert created.user_id == "user-a"
    assert created.session_id == "sess-1"
    assert created.text == "I prefer tea over coffee"
    assert created.metadata["source"] == "turn-1"

    fetched = store.get(created.id)
    assert fetched == created

    assert store.delete(created.id) is True
    assert store.get(created.id) is None
    assert store.delete(created.id) is False


def test_isolation_fields_present_on_every_stored_memory() -> None:
    store = InMemoryMemoryStore()
    m = store.add("u1", "s1", "hello", metadata={"k": "v"})
    assert m.user_id == "u1"
    assert m.session_id == "s1"
    assert m.metadata == {"k": "v"}


def test_list_by_user_and_session_isolates_principals() -> None:
    store = InMemoryMemoryStore()
    store.add("alice", "morning", "likes cats")
    store.add("alice", "morning", "works remotely")
    store.add("alice", "evening", "likes wine")
    store.add("bob", "morning", "likes dogs")

    alice_all = store.list_by_user("alice")
    alice_morning = store.list_by_user("alice", session_id="morning")
    bob = store.list_by_user("bob")

    assert len(alice_all) == 3
    assert len(alice_morning) == 2
    assert len(bob) == 1
    assert all(m.user_id == "alice" for m in alice_morning)
    assert bob[0].text == "likes dogs"


def test_get_and_delete_respect_user_scope() -> None:
    store = InMemoryMemoryStore()
    mid = uuid4()
    store.add("alice", "s1", "secret", memory_id=mid)

    assert store.get(mid, user_id="bob") is None
    assert store.get(mid, user_id="alice") is not None
    assert store.delete(mid, user_id="bob") is False
    assert store.delete(mid, user_id="alice") is True


def test_update_text_and_metadata() -> None:
    store = InMemoryMemoryStore()
    created = store.add("u1", "s1", "v1", metadata={"a": 1})
    updated = store.update(created.id, user_id="u1", text="v2", metadata={"b": 2})
    assert updated is not None
    assert updated.text == "v2"
    assert updated.metadata == {"b": 2}
    assert updated.session_id == "s1"
    assert store.get(created.id) == updated


def test_rejects_empty_user_session_or_text() -> None:
    store = InMemoryMemoryStore()
    with pytest.raises(ValueError, match="user_id"):
        store.add("", "s", "hello")
    with pytest.raises(ValueError, match="session_id"):
        store.add("u", "  ", "hello")
    with pytest.raises(ValueError, match="text"):
        store.add("u1", "s1", "   ")


def test_duplicate_id_rejected() -> None:
    store = InMemoryMemoryStore()
    mid = uuid4()
    store.add("u1", "s1", "first", memory_id=mid)
    with pytest.raises(ValueError, match="already exists"):
        store.add("u1", "s1", "second", memory_id=mid)


def test_memory_store_package_has_no_retrieval_modules() -> None:
    """M1 boundary: no embedder/retriever/similarity code in memory_store."""
    import memory_store as pkg

    forbidden = ("embed", "retriev", "similar", "cosine", "vector")
    for mod in pkgutil.walk_packages(pkg.__path__, prefix=f"{pkg.__name__}."):
        if any(part in mod.name for part in forbidden):
            raise AssertionError(f"unexpected module in memory_store: {mod.name}")
        loaded = importlib.import_module(mod.name)
        source_path = getattr(loaded, "__file__", "") or ""
        if source_path.endswith(".py"):
            text = open(source_path, encoding="utf-8").read().lower()
            for token in forbidden:
                assert token not in text, f"{token} found in {source_path}"
