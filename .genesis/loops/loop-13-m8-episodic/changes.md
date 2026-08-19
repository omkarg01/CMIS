# Loop 13 — changes (M8.1)

- `migrations/005_canonical_state.sql` — canonical state table
- `src/cmis/episodic/semantics.py` — event vs state vs transition validation
- `src/cmis/episodic/intent.py` — CURRENT_STATE / HISTORICAL / NEUTRAL
- `src/cmis/episodic/resolution.py` — replaces blind chain expansion
- `conflict/resolver.py` — validated links; supersession before link
- `formation/admission.py` — canonical upsert on admit
- `formation/extraction.py` — episodic event classification
- `storage/repository.py` — canonical + linked predecessor queries
- `context/service.py` — `resolve_memories_for_query`
- `tests/test_m8_episodic.py` — 7 integration tests
- `tests/test_m8_semantics_unit.py` — 4 unit tests
- `design/decision_records/ADR-014-episodic-memory-links.md`
