# LOOPS — CMIS Build Harness

How `implementation/` gets built across bounded sessions. Loops are **engineering discipline**, not product features.

## Read order (every session)
1. `done.html` — locked spec + definition of done
2. `plan.md` — active milestone + demo command
3. `wiki/index.md` — what exists
4. `implementation_notes.html` — rolling live state
5. `checkpoints/CURRENT.md` — where we are
6. This file

---

## G0 — Existence Pre-Flight (before any milestone)

1. Read wiki pages matching milestone nouns
2. Search `implementation_notes.html`
3. Grep codebase for proposed symbols
4. Write G0 block in `checkpoints/<milestone>.md`
5. Verdict: UNBUILT | PARTIAL | BUILT

No G0 block = milestone didn't start.

---

## Gates (every iteration)

| Gate | Pass criterion |
|------|----------------|
| G1 Skill | Required skills loaded; logged in checkpoint |
| G2 Progress | Measurable delta (files, tests, errors down) |
| G3 Cost | Under token budget |
| G4 Quality | Demo command or milestone tests green |
| G5 Verify | L4 independent APPROVE |

---

## Loop types

| Loop | Purpose |
|------|---------|
| L1 BUILD | Ship one milestone; exit through L4 VERIFY |
| L2 DEBUG | Sub-loop on test/typecheck failure |
| L3 RESEARCH | Sub-loop; writes to wiki |
| L4 VERIFY | Independent checker; never same context as maker |
| L5 HEALTH | Periodic wiki/invariant audit |

---

## L1 BUILD procedure

```
load_skills(tdd, data-systems-engineering, modular-architecture)
read(plan.md milestone, design refs, G0 checkpoint)
while not milestone_done and iter < 10:
    implement smallest slice toward demo command
    run demo command; paste exit code in checkpoint
    if fail: spawn L2 DEBUG
spawn L4 VERIFY
if APPROVE:
    write loops/loop-NN-<slug>/gate-evidence.txt
    update implementation_notes.html
    mark milestone done in done.html
```

---

## Checkpoint protocol

- `checkpoints/CURRENT.md` — overwritten each session
- `checkpoints/M<N>.md` — append-only per milestone
- `checkpoints/pre-m2-admission-pii.md` — **required** before M2 (high-risk)

---

## D5 minimum evidence

| Loop | Folder | Milestone |
|------|--------|-----------|
| 1 | `loops/loop-01-m1-foundation/` | M1 |
| 2 | `loops/loop-02-m2-admission/` | M2 |
| 3 | `loops/loop-03-m3-ranking/` | M3 |

Each folder must contain: `goal.md`, `changes.md`, `gate-evidence.txt`, `verify-summary.md`

---

## Recovery / rollback

When a loop fails gate or violates invariant:
1. Stop BUILD
2. Document in `checkpoints/<milestone>.md` and `implementation_notes.html` deviation log
3. Rollback to last checkpoint commit or revert freeze boundary
4. Re-run previous milestone demo command
5. Record recovery in `decisions/` if design changed

Example documented: D5-001 stack revision (SQLite → Postgres + pgvector per user direction, 2026-08-12).

---

## Milestone vs enhancement (post-D6)

| Kind | New `M<N>` checkpoint? | `plan.md` entry? | Loop folder + L4? | Decision doc? |
|------|------------------------|------------------|-------------------|---------------|
| **Feature** (M6+) | Yes | Yes | Yes | D5-00X + ADR |
| **Enhancement** (I1+) | No | Roadmap table only | Yes | D5-00X + ADR |

**Rule:** Any shipped change — feature or enhancement — exits through **L4 VERIFY** with `verify-summary.md` and `gate-evidence.txt`. Enhancements do **not** edit `done.html` or reopen M1–M5 loops.

**Test:** New user-visible capability or trust boundary → **feature**. Same capability, better implementation → **enhancement**.

See `design/production_roadmap.md` for execution order.
