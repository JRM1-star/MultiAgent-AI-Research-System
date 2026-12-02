"""Markdown report -> PDF bytes (pure Python via fpdf2, no system dependencies)."""
import re

from fpdf import FPDF

_REPLACEMENTS = {
    "\u2013": "-", "\u2014": "-", "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
    "\u2022": "-", "\u2026": "...", "\u00a0": " ", "\u2192": "->", "\u2265": ">=", "\u2264": "<=",
}


def _clean(text: str) -> str:
    for old, new in _REPLACEMENTS.items():
        text = text.replace(old, new)
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"`([^`]*)`", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r"\1 (\2)", text)
    return text.encode("latin-1", "ignore").decode("latin-1")  # core PDF fonts are latin-1 only


def markdown_to_pdf(markdown: str, title: str = "Research Report") -> bytes:
    pdf = FPDF()
    pdf.set_auto_page_break(True, margin=15)
    pdf.add_page()
    nxt = {"new_x": "LMARGIN", "new_y": "NEXT", "align": "L"}

    pdf.set_font("Helvetica", "B", 18)
    pdf.multi_cell(0, 9, _clean(title) or "Research Report", **nxt)
    pdf.ln(3)

    sizes = {1: 16, 2: 14, 3: 12, 4: 11}
    for raw in markdown.splitlines():
        line = _clean(raw.rstrip())
        if not line.strip() or re.fullmatch(r"\s*[-*_]{3,}\s*", line):
            pdf.ln(3)
            continue
        heading = re.match(r"^(#{1,4})\s+(.*)", line)
        bullet = re.match(r"^\s*[-*]\s+(.*)", line)
        if heading:
            size = sizes[len(heading.group(1))]
            pdf.ln(2)
            pdf.set_font("Helvetica", "B", size)
            pdf.multi_cell(0, size * 0.6, heading.group(2), **nxt)
        elif bullet:
            pdf.set_font("Helvetica", "", 11)
            pdf.set_x(pdf.l_margin + 4)
            pdf.multi_cell(0, 6, "- " + bullet.group(1), **nxt)
        else:
            pdf.set_font("Helvetica", "", 11)
            pdf.multi_cell(0, 6, line, **nxt)
    return bytes(pdf.output())