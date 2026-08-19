# Loop 3 changes — M3 Ranking + Context

## New modules

- `src/cmis/ranking/ranker.py` — combined_rank = 0.6·sim + 0.3·imp + 0.1·rec; threshold 0.3; abstention
- `src/cmis/context/builder.py` — char/token budget packing; Layer 3 PII failsafe
- `src/cmis/context/service.py` — `ContextService.build_context()` pipeline

## Model additions

- `RankedMemory`, `RankingResult`, `RankingWeights`, `ContextBlock`
- `MemoryRecord.updated_at`, `MemoryRecord.valid_until`

## Tests

- `tests/test_m3_ranking.py` — M3-T1 through M3-T5

## Design alignment

- ADR-002: multi-signal ranking + abstention
- ADR-004 Layer 3: context failsafe re-scan before injection
