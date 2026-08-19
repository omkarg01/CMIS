#!/usr/bin/env python3
"""Generate transfer/*.pdf from markdown sources."""
from pathlib import Path

from fpdf import FPDF

ROOT = Path(__file__).resolve().parents[1]


def sanitize(s: str) -> str:
    return (
        s.replace("\u2014", "-")
        .replace("\u2192", "->")
        .replace("\u2264", "<=")
        .replace("\u2265", ">=")
        .replace("\u2248", "~")
        .encode("ascii", "replace")
        .decode("ascii")
    )


def md_to_pdf_lines(md_path: Path, max_lines: int = 120) -> list[str]:
    text = md_path.read_text(encoding="utf-8")
    lines: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("```"):
            continue
        if line.startswith("#"):
            line = line.lstrip("#").strip()
        line = line.replace("|", " ").replace("**", "").replace("`", "")
        line = sanitize(line)
        if len(line) > 95:
            line = line[:92] + "..."
        if line:
            lines.append(line)
        if len(lines) >= max_lines:
            lines.append("[... see .md for full text]")
            break
    return lines


def write_pdf(out_name: str, title: str, md_name: str) -> None:
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", style="B", size=12)
    pdf.cell(0, 8, sanitize(title), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", size=9)
    for line in md_to_pdf_lines(ROOT / md_name):
        pdf.cell(0, 5, line, new_x="LMARGIN", new_y="NEXT")
    out = ROOT / out_name
    pdf.output(str(out))
    print(f"Wrote {out}")


def main() -> None:
    write_pdf("transfer_study.pdf", "D8 Transfer Study - CMIS to Healthcare", "transfer_study.md")
    write_pdf("adapted_architecture.pdf", "D8 Adapted Architecture - Clinical Patient Context", "adapted_architecture.md")


if __name__ == "__main__":
    main()
