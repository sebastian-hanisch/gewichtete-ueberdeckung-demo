"""PDF zur Hauptansicht: Instanz, Verfahren, Zähler und die gewählte Auswahl (fpdf2, Kernschrift; keine Gedankenstriche
und kein Euro-Zeichen, die die Kernschrift nicht kennt)."""

from __future__ import annotations

from fpdf import FPDF
from fpdf.enums import XPos, YPos


def _clean(text: str) -> str:
    for old, new in (("–", "-"), ("—", "-"), ("…", "..."), ("„", '"'), ("“", '"'), ("**", ""), ("≥", ">="), ("≤", "<="),
                     ("·", "*"), ("×", "x"), ("∞", "unendlich"), ("✓", "ok"), (" ", " "), (" ", " "), ("→", "->")):
        text = text.replace(old, new)
    return text.encode("latin-1", "replace").decode("latin-1")


def build_pdf(title: str, instance_line: str, summary: str, rows) -> bytes:
    """rows: (Option, Items, Kosten)."""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 15)
    pdf.multi_cell(0, 8, _clean(title), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 5.5, _clean(instance_line), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(2)
    pdf.multi_cell(0, 5.5, _clean(summary), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(3)
    widths = (25, 120, 25)
    pdf.set_font("Helvetica", "B", 10)
    for text, width in zip(("Option", "Items", "Kosten"), widths):
        pdf.cell(width, 7, text, border=1)
    pdf.ln()
    pdf.set_font("Helvetica", "", 10)
    for option, items, cost in rows:
        for text, width in zip((option, items, str(cost)), widths):
            pdf.cell(width, 6.5, _clean(str(text)), border=1)
        pdf.ln()
    if rows:
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(widths[0] + widths[1], 7, "Summe", border=1)
        pdf.cell(widths[2], 7, str(sum(r[2] for r in rows)), border=1)
    return bytes(pdf.output())
