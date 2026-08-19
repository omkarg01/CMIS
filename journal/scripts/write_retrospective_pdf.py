#!/usr/bin/env python3
"""Generate journal/project_retrospective.pdf from structured sections."""
from pathlib import Path

from fpdf import FPDF

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "journal" / "project_retrospective.pdf"

LINES = [
    "CMIS Project Retrospective (D7)",
    "",
    "Conversational Memory Intelligence System",
    "Compiled: 2026-08-12",
    "Evidence: repository artifacts only",
    "",
    "1. Initial beliefs",
    "- Cosine similarity alone selects memories (D3 naive baseline).",
    "- Storing utterances builds useful memory (disconfirmed C-01, F-01).",
    "- user_id scoping sufficient (partially validated E-01 PASS).",
    "- SQLite for fast D5 loops (revised to Postgres + pgvector).",
    "",
    "2. Evidence challenging beliefs",
    "- D3 run 20260810: 6/8 scenarios FAIL (baseline_results.csv).",
    "- A-01 hiking 0.999 vs door code 0.251; F-01 SSN in hobbies context.",
    "- G-02 zero-similarity injection; B-01/C-01 contradictions and stale prefs.",
    "- D6: CMIS 9/9 eval PASS; naive reproduces 4/6 comparable failures.",
    "",
    "3. Changed assumptions",
    "- Similarity-only to multi-signal rank + abstention (ADR-002, M3).",
    "- Store all to gated admission (ADR-003, M2).",
    "- Peer memories to ACTIVE/SUPERSEDED + MemoryEvent (ADR-001/005, M4).",
    "- PII unguarded to layered admit/retrieve/context (ADR-004).",
    "",
    "4. Largest D3 architectural impact",
    "- F-01 PII (high severity) drives ADR-004 and M2-M3.",
    "- C-01 stale/query pollution drives ADR-001/003/005.",
    "- B-01 contradictions drive ADR-005 and M4.",
    "- A-01/G-02 drive ADR-002 and M3.",
    "",
    "5. Genesis workflow",
    "- Milestone loops with L4 VERIFY and gate evidence.",
    "- Pre-M2 checkpoint for PII; separate genesis spine (D5-002).",
    "- Deviations: SQLite to Postgres; char budget in M3 tests.",
    "",
    "6. Worked / did not work",
    "- Worked: D3 to D4 traceability; milestone regression; eval dataset.",
    "- Gaps: no D1/D2 session journals; productive_failure_report.pdf missing;",
    "  ranking A/B not run; Lost-in-the-Middle placement not implemented.",
    "",
    "7. Second iteration (concrete)",
    "- Hybrid dense+BM25 retrieval; validate precision@k on expanded eval.",
    "- Cross-encoder rerank top-50 (ADR-002 middle ground vs full LLM).",
    "- Edge-anchored context sections (research adopted, not in M3).",
    "- HTTP gateway + JWT (security_report residual).",
    "- Adaptive relevance threshold beyond fixed 0.3.",
    "",
    "8. Validated vs hypothetical",
    "- Validated: query reject, PII layers, abstention, supersession,",
    "  tenant isolation, GDPR delete (27/27 pytest, 9/9 eval).",
    "- Hypothesis: ranking weights/threshold, LLM conflict accuracy,",
    "  pgvector scale, hybrid retrieval (no evidence in repo).",
    "",
    "9. Evidence gaps",
    "- productive_failure_report.pdf not in repo.",
    "- D1/D2 session dates unavailable; D4 PDF exports not found.",
    "- Full narrative: journal/project_retrospective.md",
]


def main() -> None:
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=10)
    for line in LINES:
        pdf.cell(0, 6, line, new_x="LMARGIN", new_y="NEXT")
    pdf.output(str(OUT))
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
