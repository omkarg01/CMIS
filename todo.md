# Week 5 Deliverables — Todo

> Source files: deliverable-1.pdf (Learning Through Reconstruction Handbook), deliverable-2.pdf (Sunday Session — Career & Market Positioning), Prompt.docx, memory-system-w5.html
> Primary project: **Conversational Memory Intelligence System**

---

## Deliverable 1 — Learning Through Reconstruction (22-page Handbook)

A problem-first engineering project: build a Conversational Memory Intelligence System. 8 deliverables, done in sequence.

### Repository Setup

- [ ] Create repo with required structure:
  ```
  project/
  ├── README.md
  ├── reconstruction/
  ├── research/
  ├── design/
  ├── experiments/
  ├── implementation/
  ├── verification/
  ├── transfer/
  ├── journal/
  └── .genesis/
  ```

---

### D1 — Problem Reconstruction

- [ ] Write the problem without naming the intended solution
- [ ] Build historical chain: implicit model context → external memory → RAG → managed conversational memory
- [ ] Identify 3+ previous/simpler approaches
- [ ] For each approach: state assumptions + construct a failure case
- [ ] Derive minimum capabilities a better system needs
- [ ] Write unresolved questions that shape the design

Required artifacts:
- [ ] `reconstruction/problem_reconstruction.pdf`
- [ ] `reconstruction/historical_timeline.pdf`
- [ ] `reconstruction/failure_analysis.md`
- [ ] `reconstruction/first_principles.md`

---

### D2 — Weekly Research-to-Design Scan

Each week, scan the research landscape across 10 system components:

- [ ] Review current architecture — identify weakest/least certain components
- [ ] Scan starting papers + recent work across all components:
  - [ ] Memory model and representation
  - [ ] Attention and context
  - [ ] Memory extraction and admission
  - [ ] Retrieval augmentation
  - [ ] Index and storage layer
  - [ ] Ranking and conflict resolution
  - [ ] Context construction
  - [ ] Reflection and lifecycle
  - [ ] Evaluation and observability
  - [ ] Privacy, safety, and isolation
- [ ] Shortlist most relevant ideas → targeted validation
- [ ] For each idea: classify as **adopt / prototype / defer / reject**
- [ ] Prepare **20-minute design-opportunity presentation**
- [ ] Record challenges, answers that changed, final dispositions

Required artifacts:
- [ ] `research/research_landscape.md`
- [ ] `research/week-N/component_scan.md`
- [ ] `research/week-N/idea_evaluation_matrix.md`
- [ ] `research/week-N/design_opportunities.pdf`
- [ ] `research/week-N/challenge_notes.md`
- [ ] `research/design_backlog.md`

---

### D3 — Productive Failure Baseline

- [ ] Build naive baseline: store all memories, single similarity signal, no consolidation/decay, no sophisticated context allocation
- [ ] Test with required scenarios:
  - [ ] Irrelevant and contradictory memories
  - [ ] Preferences that change over time
  - [ ] Long conversations with constrained context budget
  - [ ] Multiple users with similar wording
  - [ ] Sensitive information that should not be retained
  - [ ] Cold-start and no-relevant-memory cases
- [ ] Record: retrieval quality, response quality, p50/p95 latency, storage growth, token usage, failure categories

Required artifacts:
- [ ] `experiments/naive_baseline/` (runnable code)
- [ ] `experiments/baseline_protocol.md`
- [ ] `experiments/baseline_results.csv`
- [ ] `experiments/productive_failure_report.pdf`
- [ ] `experiments/error_examples.jsonl`

---

### D4 — First-Principles System Design

- [ ] Design must cover:
  - [ ] Inputs, outputs, actors, boundaries, trust assumptions
  - [ ] Memory admission policy and representation
  - [ ] Storage and retrieval index
  - [ ] Ranking signals and conflict resolution
  - [ ] Context selection and token budgeting
  - [ ] Update, consolidation, reflection, expiration, deletion
  - [ ] PII filtering, authorization, tenant isolation, auditability
  - [ ] Online observability and offline evaluation
  - [ ] Scale, latency, cost, failure recovery
  - [ ] API contracts and data migrations
  - [ ] Milestones with acceptance tests

Required artifacts:
- [ ] `design/system_design.pdf`
- [ ] `design/architecture.pdf`
- [ ] `design/data_flow.pdf`
- [ ] `design/data_model.md`
- [ ] `design/api_contracts.md`
- [ ] `design/threat_model.md`
- [ ] `design/decision_records/`
- [ ] `design/sprint_plan.md`

---

### D5 — Genesis Engineering Workflow

- [ ] Initialize Genesis spine after stable system design
- [ ] Divide work into milestones with scoped goals
- [ ] Complete **at least 3 build loops** (goal → change → gate → update state)
- [ ] Create checkpoint before a high-risk change
- [ ] Document 1 recovery, rollback, or design revision
- [ ] Link verification evidence from each gate

Required artifacts:
- [ ] `.genesis/done.html`
- [ ] `.genesis/plan.md`
- [ ] `.genesis/implementation_notes.html`
- [ ] `.genesis/context_graph/`
- [ ] `.genesis/loops/`
- [ ] `.genesis/checkpoints/`
- [ ] `.genesis/wiki/`
- [ ] `.genesis/decisions/`

---

### D6 — Implementation and Independent Verification

At minimum, implement:
- [ ] Memory extraction and admission
- [ ] Typed persistence with provenance
- [ ] Retrieval and multi-signal ranking
- [ ] Context selection within token budget
- [ ] Correction, deletion, and expiration paths
- [ ] Background consolidation or reflection
- [ ] Logs/traces for memory decisions
- [ ] Isolation and sensitive-data controls

Acceptance checks:
- [ ] Relevant memories outrank distractors on evaluation set
- [ ] Stale preferences don't override current ones
- [ ] No cross-tenant memory under adversarial queries
- [ ] Deletion removes from both storage and retrieval
- [ ] Context selection respects token budget
- [ ] Sensitive-data policy tested with positive and negative cases
- [ ] Benchmark results compared with naive baseline

Required artifacts:
- [ ] `implementation/` (runnable source code)
- [ ] `README.md` (setup, architecture, commands)
- [ ] `verification/test_plan.md`
- [ ] `verification/evaluation_dataset.jsonl`
- [ ] `verification/results/`
- [ ] `verification/security_report.md`
- [ ] `verification/final_verification.pdf`

---

### D7 — Engineering Journal and Retrospective

- [ ] Write `journal/YYYY-MM-DD.md` for each work session (while reasoning is current, not after the fact)
- [ ] Write `design/decision_records/ADR-NNN-title.md` for each consequential design choice
- [ ] Write `journal/project_retrospective.pdf` — which assumptions changed, what evidence caused it, what you'd do differently

---

### D8 — Knowledge Transfer and Contribution

- [ ] **Transfer study** — pick a domain not used in the project (robotics, healthcare, recommendation, education, finance, long-running agents):
  - [ ] What is the analogous memory problem?
  - [ ] Which invariants remain? Which assumptions break?
  - [ ] What changes in storage, retrieval, ranking, context, security, evaluation?
  - [ ] Which part of original architecture should be removed?
  - [ ] What experiment would falsify the transfer?
- [ ] **Contribution** — submit one: Genesis improvement proposal, PR, reusable loop, verification tool, evaluation dataset, technical guide, or workflow improvement

Required artifacts:
- [ ] `transfer/transfer_study.pdf`
- [ ] `transfer/adapted_architecture.pdf`
- [ ] `transfer/falsification_experiment.md`
- [ ] `contribution/proposal.md`

---

## Deliverable 2 — Sunday Session: Career & Market Positioning (11-page PDF)

Flow: **Domain → Market → ICP → Opportunity → Positioning → Outreach**

### 1. AI Career Positioning Document

- [ ] Choose one primary domain (Healthcare AI, Finance AI, GTM AI, Robotics, Manufacturing, Supply Chain, Education, etc.)
- [ ] Write why this domain (personal, technical, market reasons — separate long-term interest from short-term popularity)
- [ ] Company landscape: 20 established companies + 10 startups (location, customer, product, AI use case, cited source)
- [ ] AI problems in the domain — group into categories (prediction, recommendation, automation, search, generation, etc.)
- [ ] Skills required — split into: domain knowledge, ML/AI, software/data engineering, product/communication, regulatory/safety
- [ ] Common job titles used by target companies
- [ ] Three project directions — each with: target user, business problem, proposed AI capability, data required, measurable outcome, why it demonstrates relevant ability

**Ships:** `career_positioning.pdf`

---

### 2. Target Market Research

- [ ] Industry — narrow market, not "all AI companies"
- [ ] Company stage and size (startup/growth/enterprise, employee count, funding stage)
- [ ] Geography (country, region, city)
- [ ] Decision makers (Founder, CTO, Head of AI, Hiring Manager, etc.)
- [ ] Trigger conditions (active AI hiring, recent funding, new AI product, data initiative, rapid growth)
- [ ] Why this ICP — 1 page explaining fit with your domain, skills, evidence, projects, and access
- [ ] Exclusion criteria — what makes a company NOT a fit

**Ships:** `target_market.md`

---

### 3. Market Research Report

- [ ] Research from multiple sources (YC directory, VC portfolios, job boards, company websites, funding announcements, industry reports)
- [ ] Record URL, access date, and evidence from each source
- [ ] Contents: company count, distribution by stage/size/geography, hiring trends, recurring AI use cases, commonly requested skills, market observations
- [ ] **5 opportunities** — for each: problem + affected user, evidence it exists, companies experiencing it, AI intervention, required skills, measurable value, next validation step

**Ships:** `market_research.pdf`

---

### 4. Personalised Outreach Campaign

- [ ] **Initial message** — why this person, why this company, why now, useful next step
- [ ] **Follow-up 1** — add new value or evidence (don't just ask if they saw msg 1)
- [ ] **Follow-up 2** — introduce relevant project, insight, teardown, benchmark
- [ ] **Follow-up 3** — close respectfully with low-friction CTA
- [ ] Campaign rationale: why messaging works for this ICP, why recipient has reason to reply, personalisation fields, expected reply rate, positive/neutral/negative response definitions, underperformance plan
- [ ] SBL configuration: messaging fields, follow-up sequence, sending schedule, stop conditions, reply handling

**Ships:** `outreach_campaign.md`

---

### 5. Domain Knowledge Report

- [ ] Industry overview — actors, customers, products, economic model, constraints
- [ ] Key terminology — defined in context, not isolated glossary
- [ ] Common workflows — 2-3 mapped trigger to outcome with people, systems, data, delays, handoffs
- [ ] Largest business problems — prioritized by frequency, cost, risk, strategic importance
- [ ] Where AI can create value — connected to specific workflow changes + measurable outcomes + constraints
- [ ] Existing AI products — users, value props, limitations
- [ ] Future opportunities — from gaps, tech changes, regulation, market structure

**Ships:** `domain_primer.pdf` (3-5 pages)

---

### 6. Personal Positioning

- [ ] Core statement: "I help ___ solve ___ using ___."
- [ ] Selected version + 3 alternative versions considered
- [ ] Why audience and problem are sufficiently specific
- [ ] Proof of work that makes the claim credible
- [ ] 3 skills or insights that create differentiation
- [ ] 1 sentence for profile headline
- [ ] 1 paragraph for intro/outreach

**Ships:** `positioning.md`

---

## Submission Checklist

### Deliverable 1 (Handbook)
- [ ] Problem reconstruction + historical timeline
- [ ] Weekly component scans + research landscape
- [ ] Reproducible naive baseline + failure report
- [ ] Complete system design + threat model
- [ ] Genesis project spine + 3 completed loops
- [ ] Runnable implementation + setup docs
- [ ] Verification report + benchmark comparison
- [ ] Engineering journal + ADRs
- [ ] Design-opportunity presentations + challenge notes
- [ ] Knowledge-transfer study + adapted architecture
- [ ] Genesis/ecosystem contribution
- [ ] Source citations, licences, AI-assistance disclosure

### Deliverable 2 (Sunday Session)
- [ ] `career_positioning.pdf`
- [ ] `target_market.md`
- [ ] `market_research.pdf`
- [ ] `outreach_campaign.md`
- [ ] `domain_primer.pdf`
- [ ] `positioning.md`
- [ ] All company/hiring/market claims include sources and dates
- [ ] Same domain + market logic consistent across all files
