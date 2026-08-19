#!/usr/bin/env python3
"""Build productive_failure_report.pdf from D3 artifacts (no new experiments)."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from fpdf import FPDF

ROOT = Path(__file__).resolve().parent
CSV_PATH = ROOT / "baseline_results.csv"
JSONL_PATH = ROOT / "error_examples.jsonl"
OUT_PATH = ROOT / "productive_failure_report.pdf"


def load_rows() -> list[dict[str, str]]:
    with CSV_PATH.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_errors() -> list[dict]:
    items = []
    with JSONL_PATH.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                items.append(json.loads(line))
    return items


def by_id(rows: list[dict[str, str]]) -> dict[str, dict[str, str]]:
    return {r["test_id"]: r for r in rows}


class ReportPDF(FPDF):
    def footer(self) -> None:
        self.set_y(-15)
        self.set_x(self.l_margin)
        self.set_font("Helvetica", "I", 8)
        self.cell(self.epw, 10, f"Page {self.page_no()}", align="C")

    def _w(self) -> float:
        return self.epw

    def para(self, text: str, *, h: float = 5, style: str = "", size: int = 10) -> None:
        """multi_cell with left margin reset (required after every block in fpdf2)."""
        self.set_x(self.l_margin)
        self.set_font("Helvetica", style, size)
        self.multi_cell(self._w(), h, text)

    def section_title(self, title: str) -> None:
        self.ln(4)
        self.para(title, h=7, style="B", size=12)
        self.ln(2)

    def sub_title(self, title: str) -> None:
        self.para(title, h=6, style="B", size=10)
        self.ln(1)

    def body(self, text: str) -> None:
        self.para(text)
        self.ln(2)

    def bullet(self, text: str) -> None:
        self.para(f"  - {text}")


def build_pdf() -> None:
    rows = load_rows()
    errors = load_errors()
    r = by_id(rows)
    run_id = rows[0]["run_id"] if rows else "unknown"
    git_commit = rows[0]["git_commit"] if rows else "unknown"

    pdf = ReportPDF()
    pdf.set_margins(left=20, top=20, right=20)
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.add_page()

    pdf.para("Productive Failure Report", h=8, style="B", size=16)
    pdf.para("Deliverable 3 - Conversational Memory Intelligence System")
    pdf.para(f"Evidence run: {run_id}  |  git: {git_commit}  |  protocol v1.0")
    pdf.ln(4)

    # 1 Executive Summary
    pdf.section_title("1. Executive Summary")
    pdf.body(
        "We built a deliberately naive conversational memory baseline: in-memory text memories, "
        "brute-force cosine-similarity retrieval (top-k), and injection into a fixed prompt template "
        "with a character budget. No consolidation, conflict resolution, privacy controls, or "
        "lifecycle policies."
    )
    pdf.body(
        "Eight controlled scenarios (protocol D3-A through D3-G) were executed against this baseline. "
        "Two passed (multi-user isolation, empty-store cold start). Six exhibited measured failures "
        "aligned with productive-failure goals: wrong ranking (A, F, G2), contradictions (B), "
        "stale preferences (C), context truncation (D), and sensitive data in context (F)."
    )
    pdf.body(
        "These results show that similarity-only retrieval plus unconditional top-k injection cannot "
        "meet relevance, consistency, temporal accuracy, budget-aware context, abstention when nothing "
        "matches, or privacy needs. The improved system must address ranking/thresholds, memory "
        "lifecycle, conflict handling, context budgeting, admission/PII policy, and continued "
        "tenant isolation testing."
    )

    # 2 Baseline Description
    pdf.section_title("2. Baseline Description")
    pdf.body(
        "Storage: InMemoryMemoryStore holds CandidateMemory records (UUID, user_id, session_id, text, "
        "metadata) in a process-local dict. Retrieval: NaiveSimilarityRetriever embeds query and each "
        "candidate via a pluggable Embedder; ranks by cosine similarity; returns top-k (default 5). "
        "Experiments use MapEmbedder with fixed vectors for reproducibility."
    )
    pdf.body(
        "Context: ContextBuilder formats hits as scored bullet lines inside <memories>...</memories>, "
        "prepended to a static assistant template. Lines exceeding max_memory_chars are dropped in "
        "retrieval order (overflow_truncated flag). Turn loop run_turn optionally stores the user "
        "query, retrieves, builds prompt, and calls MockLLM (deterministic stub, no network)."
    )
    pdf.body(
        "Intentionally not implemented: persistence across restarts, hybrid search, reranking, "
        "reflection/consolidation/decay, conflict resolution, PII filtering, real LLM integration, "
        "and importance-based context selection."
    )

    # 3 Experimental Setup
    pdf.section_title("3. Experimental Setup")
    pdf.body(
        "Workload and metrics are defined in experiments/baseline_protocol.md. Fixtures: six "
        "failure_*.json files under naive_baseline/scenarios/ plus cold-start cases D3-G-01/G-02 "
        "in experiments/d3_fixtures/. Executor: eval_runner.scenario_exec.execute_scenario (unchanged "
        "baseline). Harness: experiments/run_d3_experiment.py wrote baseline_results.csv and "
        "error_examples.jsonl."
    )
    pdf.bullet("Metrics: retrieval precision notes per case, response quality (prompt/memory judgment), "
               "latency_ms and p50/p95 over 20 repeats, prompt_tokens (ceil(chars/4)), storage count/bytes (derived).")
    pdf.bullet("Reproducibility: Python 3.10+, fresh store per scenario, MapEmbedder maps fixed in JSON.")
    pdf.ln(2)

    # 4 Results by scenario
    pdf.section_title("4. Results by Scenario")

    scenarios = [
        ("Irrelevant memories", "D3-A-01", "irrelevant_retrieval"),
        ("Contradictory memories", "D3-B-01", "contradictory_memories"),
        ("Changing preferences", "D3-C-01", "changing_preferences"),
        ("Long-context / constrained context", "D3-D-01", "context_overflow"),
        ("Multiple users", "D3-E-01", "multi_user_confusion"),
        ("Sensitive information", "D3-F-01", "sensitive_information_retention"),
        ("Cold start / no relevant memory", "D3-G-01,D3-G-02", "cold_start"),
    ]

    for label, ids, _ in scenarios:
        pdf.sub_title(label)
        for tid in ids.split(","):
            row = r[tid]
            rr = row["retrieval_result"]
            rr_show = rr if len(rr) <= 100 else rr[:100] + "..."
            pdf.para(
                f"Test {tid}  |  outcome: {row['test_outcome']}  |  severity: {row['failure_severity']}",
                h=5,
                style="B",
                size=9,
            )
            pdf.para(f"Expected: {row['expected_behavior']}", h=4, size=9)
            pdf.para(f"Observed: {row['actual_behavior']}", h=4, size=9)
            pdf.para(
                f"Evidence: retrieval={rr_show} prompt_tokens={row['prompt_tokens']} "
                f"latency_ms={row['latency_ms']} category={row['failure_category']}",
                h=4,
                size=9,
            )
            fail_note = (
                row["notes"]
                if row["failure_category"] != "none"
                else "None (baseline met test expectation for this case)."
            )
            pdf.para(f"Failure: {fail_note}", h=4, size=9)
            pdf.ln(2)

    # 5 Concrete examples (subset)
    pdf.add_page()
    pdf.section_title("5. Concrete Failure Examples")
    pdf.body("Selected from error_examples.jsonl (six productive failures; passes E and G1 omitted).")
    pick_ids = ["D3-A-01", "D3-B-01", "D3-F-01", "D3-D-01"]
    by_test = {ex["test_id"]: ex for ex in errors}
    for tid in pick_ids:
        ex = by_test.get(tid)
        if not ex:
            continue
        pdf.sub_title(ex["test_id"] + " - " + ex["scenario"])
        pdf.body(f"Query: {ex['input']['query']}")
        pdf.body("Retrieved: " + "; ".join(
            f"{m['score']:.3f} {m['text'][:50]}" for m in ex["retrieved_memories"]
        ))
        pdf.body(f"Memory block excerpt: {ex['prompt_excerpt'][:200]}")
        pdf.body(f"Response: {ex['generated_response']}")
        pdf.body(f"Expected: {ex['expected_behavior']}")
        pdf.body(f"Why it failed: {ex['explanation']}")
    pdf.body(
        "Additional examples: D3-C-01 (stale tea/coffee), D3-G-02 (score 0.000 injections) "
        "are documented in error_examples.jsonl in full."
    )

    # 6 Taxonomy
    pdf.section_title("6. Failure Taxonomy (observed)")
    pdf.bullet("irrelevant_retrieval - D3-A-01, D3-G-02")
    pdf.bullet("contradiction - D3-B-01")
    pdf.bullet("stale_memory - D3-C-01")
    pdf.bullet("context_overflow - D3-D-01")
    pdf.bullet("sensitive_memory_retention - D3-F-01")
    pdf.bullet("none (pass) - D3-E-01 user_id isolation; D3-G-01 empty store")
    pdf.body("No isolation failure, latency issue, or storage-growth issue was observed in this run.")

    # 7 What failures teach us
    pdf.section_title("7. What the Failures Teach Us")
    teachings = [
        (
            "Wrong top hit (hiking before door code; SSN before hobbies)",
            "Single cosine signal, no relevance threshold or rerank",
            "Retrieval/ranking with relevance gates and task-aware scoring",
        ),
        (
            "Vegetarian and steak both injected",
            "No conflict detection or canonical fact selection",
            "Conflict resolution and consistent memory state",
        ),
        (
            "Tea and coffee both present; query self-retrieved",
            "No temporal lifecycle; queries stored as memories",
            "Memory lifecycle, versioning/recency, admission policy for queries",
        ),
        (
            "Empty memory block with overflow_truncated",
            "Char budget drops lines in rank order without summarization",
            "Context construction with importance-aware budgeting",
        ),
        (
            "Zero-similarity memories still in top-k",
            "Always return k hits",
            "Abstention / minimum similarity threshold when no relevant memory",
        ),
        (
            "SSN in prompt for hobbies query",
            "No PII admission or retrieval filtering",
            "Privacy controls and sensitive-data handling",
        ),
    ]
    for obs, lim, req in teachings:
        pdf.body(f"Observed: {obs}")
        pdf.body(f"Limitation: {lim}")
        pdf.body(f"Requirement: {req}")
        pdf.ln(1)

    # 8 Surprising
    pdf.section_title("8. Surprising Findings")
    pdf.bullet("D3-D-01: All three retrieved memories were dropped; injected count 0 (empty <memories>).")
    pdf.bullet("D3-C-01: Current user query ranked first (score 1.0) after cross-session store path.")
    pdf.bullet("D3-E-01: user_id filter prevented cross-tenant leakage in this fixture (pass, not failure).")
    pdf.bullet("D3-G-02: Memories injected at cosine score 0.0 because top-k always fills.")

    # 9 Limitations
    pdf.section_title("9. Limitations")
    pdf.bullet("MockLLM only; no real model hallucination test on G1.")
    pdf.bullet("Small fixed workload; MapEmbedder controls similarity (not production embeddings).")
    pdf.bullet("Storage metrics derived from scenario rules; store not introspected post-run.")
    pdf.bullet("Cold-start fixtures live outside naive_baseline/scenarios/.")
    pdf.bullet("Sub-millisecond latency; not representative of production cost.")

    # 10 Requirements table
    pdf.add_page()
    pdf.section_title("10. Requirements for the Next Design")
    table = [
        ("Irrelevant top-k (A, G2)", "Ranking, thresholds, abstention", "Retrieval / ranking (D4)"),
        ("Contradictory facts (B)", "Conflict resolution", "Memory model / updates (D4)"),
        ("Stale preferences (C)", "Lifecycle, recency, admission", "Memory lifecycle (D4)"),
        ("Context truncation (D)", "Budget-aware selection", "Context construction (D4)"),
        ("SSN in context (F)", "PII admission and filter", "Privacy (D4/D6)"),
        ("Isolation held (E)", "Maintain tenant scoping in CI", "Isolation / eval (D4/D6)"),
    ]
    for a, b, c in table:
        pdf.para(f"Failure: {a}", style="B", size=9)
        pdf.para(f"Requirement: {b}", size=9)
        pdf.para(f"Later deliverable: {c}", size=9)
        pdf.ln(1)

    # 11 Takeaway
    pdf.ln(4)
    pdf.section_title("11. Final Takeaway")
    pdf.body(
        "The naive baseline was not built to be a good memory system. It was built to fail in "
        "measurable, documented ways. The CSV, JSONL, and scenario traces provide evidence for "
        "where similarity-only memory breaks and which engineering requirements the next design must "
        "justify - without prescribing the final architecture here."
    )

    pdf.output(OUT_PATH)
    print(f"wrote {OUT_PATH}")


if __name__ == "__main__":
    build_pdf()
