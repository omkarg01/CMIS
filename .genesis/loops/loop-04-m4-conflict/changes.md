# Loop 4 changes — M4 Conflict + Lifecycle

## New modules

- `src/cmis/conflict/patterns.py` — temporal keywords, contradiction pairs, topic groups
- `src/cmis/conflict/resolver.py` — deterministic fast path (ADR-005)
- `src/cmis/conflict/llm.py` — mock LLM resolver + async queue
- `src/cmis/conflict/service.py` — related-memory detection + queue processing
- `src/cmis/lifecycle/jobs.py` — decay and expiration jobs

## Modified

- `src/cmis/formation/admission.py` — conflict check before/after create; supersession
- `src/cmis/formation/extraction.py` — vegetarian/vegan as preference markers
- `src/cmis/storage/repository.py` — supersede, archive, expire, decay helpers

## Tests

- `tests/test_m4_conflict_lifecycle.py` — M4-T1 through M4-T5
