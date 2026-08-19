# Wiki Index — naive_baseline

The project knowledge base. Same schema as the agentic-swe-kit wiki: concept pages in `concepts/`,
each with frontmatter and ≥2 `[[wikilinks]]`. The L3 RESEARCH loop writes here; G0 reads here first.

> **Read this file before any milestone (G0 step 1).** Pick candidate pages by name-matching the
> milestone's nouns, then drill in. The wiki is what prevents rebuilding work that already exists.

## Entities (the things this system has)
- [[concepts/CandidateMemory]] — atomic stored fact/preference utterance with embedding + principal scope
- [[concepts/FailureScenario]] — scripted conversation that should expose a known naive-memory failure mode

## Concepts (how it works)
- [[concepts/NaiveSimilarityRetrieval]] — top-k cosine (or equivalent) over all memories, no rerank
- [[concepts/MemoryInjection]] — prepend/format retrieved items into the model context window

## Sources (research distilled by L3)
<!-- - [[concepts/<source-slug>]] — one-line summary | filed <date> -->

## Seeded from agentic-swe-kit
Relevant global concept pages for this project's phases (pointers only — read on demand):

- `$AGENTIC_SWE_WIKI_ROOT/llmops-ai-agents/concepts/RAG-Architecture.md` — retrieval + grounding patterns (contrast with naive baseline)
- `$AGENTIC_SWE_WIKI_ROOT/llmops-ai-agents/concepts/Evaluation-Frameworks.md` — structuring failure-mode evals (Phase 9)
- `$AGENTIC_SWE_WIKI_ROOT/llmops-ai-agents/concepts/Observability-and-Cost-Control.md` — trace retrieval/injection + token budget (Phase 10)
- `$AGENTIC_SWE_WIKI_ROOT/llmops-ai-agents/concepts/Conversational-Agents.md` — turn loop + memory in dialog systems
- `$AGENTIC_SWE_WIKI_ROOT/llmops-ai-agents/concepts/LLMOps-Essentials.md` — context budgeting, model calls
- `$AGENTIC_SWE_WIKI_ROOT/security-engineering/overview.md` — trust boundary, sensitive retention (Phase 11)
- `$AGENTIC_SWE_WIKI_ROOT/data-systems-engineering/overview.md` — persistence + schema for memory store (Phase 14)
- `$AGENTIC_SWE_WIKI_ROOT/clean-architecture/overview.md` — dependency direction for store/retriever/injector split (Phase 1)
