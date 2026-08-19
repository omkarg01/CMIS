# Loop 2 changes — M2 Admission + PII

## New modules

- `src/cmis/formation/extraction.py` — query/filler rejection, memory type classification
- `src/cmis/formation/admission.py` — `AdmissionService.admit()` orchestrates extract → PII scan → create_memory
- `src/cmis/privacy/pii.py` — regex PII detection; `allows_confidential_retrieval()` for Layer 2

## Modified

- `src/cmis/retrieval/service.py` — exclude `CONFIDENTIAL` memories unless query has explicit secret intent
- `tests/conftest.py` — `admission` fixture
- `tests/test_m2_admission.py` — M2-T1 through M2-T5

## Design alignment

- ADR-003: admission gate rejects non-memory-worthy utterances
- ADR-004: ADMIT+TAG for PII; Layer 2 retrieval filter for CONFIDENTIAL
