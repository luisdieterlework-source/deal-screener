"""Render a Memo as a compact PDF (reportlab, no system dependencies). Target: max. 2 pages."""

from __future__ import annotations

import io
import re
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import ListFlowable, ListItem, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from deal_screener.models import FOUND, NOTHING_FOUND, Claim, Memo
from deal_screener.parsing import is_uncited
from deal_screener.render_md import DISCLAIMER

ACCENT = colors.HexColor("#1f3a5f")
LINK = "#1f5fa8"
GRID = colors.HexColor("#dddddd")
DECISION_COLOR = {"Aussortieren": "#b00020", "Prüfen": "#b26a00", "Starkes Interesse": "#1b7f3b"}
STATUS_TEXT = {FOUND: '<font color="#b00020"><b>gefunden</b></font>',
               NOTHING_FOUND: '<font color="#1b7f3b">gesucht, nichts gefunden</font>'}


def _styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    body = ParagraphStyle("body", parent=base["BodyText"], fontSize=8, leading=10, spaceAfter=0, spaceBefore=0)
    return {
        "title": ParagraphStyle("title", parent=base["Title"], fontSize=14, leading=17, alignment=0, textColor=ACCENT, spaceAfter=1),
        "h2": ParagraphStyle("h2", parent=base["Heading2"], fontSize=9.5, leading=11, textColor=ACCENT, spaceBefore=5, spaceAfter=2),
        "body": body,
        "small": ParagraphStyle("small", parent=body, fontSize=6.5, leading=8, textColor=colors.HexColor("#555555")),
    }


def _cite(ids: list[int], memo: Memo) -> str:
    by_id = {s.id: s for s in memo.sources}
    return "".join(
        f' <link href="{escape(by_id[i].url)}" color="{LINK}">[{i}]</link>' if by_id[i].url
        else f' <font color="{LINK}">[{i}]</font>'
        for i in ids if i in by_id
    )


def _flag(item) -> str:
    return ' <font color="#b00020"><i>(unbelegt)</i></font>' if is_uncited(item) else ""


def _claim(claim: Claim, memo: Memo) -> str:
    return f"{escape(claim.text.strip())}{_cite(claim.sources, memo)}{_flag(claim)}"


def _bullets(items: list[str], st: dict[str, ParagraphStyle], numbered: bool = False) -> ListFlowable:
    return ListFlowable(
        [ListItem(Paragraph(t, st["body"]), leftIndent=9) for t in items],
        bulletType="1" if numbered else "bullet", start="1" if numbered else None,
        bulletFontSize=6 if not numbered else 7.5, leftIndent=9,
    )


def _table(rows: list[list[str]], widths: list, st: dict[str, ParagraphStyle], header: bool = True) -> Table:
    data = [[Paragraph(c, st["body"]) for c in row] for row in rows]
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    style = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 0), (-1, -1), 0.25, GRID),
        ("TOPPADDING", (0, 0), (-1, -1), 1.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3),
    ]
    if header:
        style.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef2f7")))
    t.setStyle(TableStyle(style))
    return t


def render_pdf(memo: Memo) -> bytes:
    """Return the memo as PDF bytes."""
    st = _styles()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4, leftMargin=13 * mm, rightMargin=13 * mm, topMargin=10 * mm, bottomMargin=10 * mm,
        title=f"Screening: {memo.company_name}", author="Deal Screener", invariant=True,
    )
    v = memo.verdict
    color = DECISION_COLOR.get(v.decision, "#333333")
    flow: list = [
        Paragraph(f"Screening: {escape(memo.company_name)}", st["title"]),
        Paragraph(f"{escape(memo.website)} · Stand {escape(memo.as_of)}", st["small"]),
    ]
    if memo.one_liner:
        flow.append(Paragraph(f"<i>{escape(memo.one_liner)}</i>", st["body"]))

    flow.append(Paragraph(f'Urteil: <font color="{color}">{escape(v.decision)}</font>', st["h2"]))
    if v.reasons:
        flow.append(_bullets([_claim(c, memo) for c in v.reasons], st))
    if v.scores:
        rows = [["<b>Kriterium</b>", "<b>Score</b>", "<b>Begründung</b>"]]
        rows += [[escape(s.dimension), f"<b>{s.score}</b>/5", escape(s.rationale)] for s in v.scores]
        flow += [Spacer(1, 2), _table(rows, [38 * mm, 16 * mm, None], st)]

    flow.append(Paragraph("1. Kennzahlen", st["h2"]))
    rows = [["<b>Kennzahl</b>", "<b>Wert</b>", "<b>Jahr</b>"]]
    rows += [[f"<b>{escape(k.label)}</b>", f"{escape(k.value)}{_cite(k.sources, memo)}{_flag(k)}", escape(k.year)]
             for k in memo.key_facts]
    flow.append(_table(rows, [34 * mm, None, 18 * mm], st))

    for title, claims in [("2. Geschäftsmodell und Marktposition", memo.business),
                          ("3. Eigentümer, Management, Nachfolge", memo.ownership)]:
        flow.append(Paragraph(title, st["h2"]))
        flow.append(_bullets([_claim(c, memo) for c in claims] or ["Unbekannt"], st))

    flow.append(Paragraph("4. Wettbewerb", st["h2"]))
    if memo.competitors:
        rows = [["<b>Wettbewerber</b>", "<b>Größe</b>", "<b>Eigentümer</b>", "<b>Unterschied</b>"]]
        rows += [[f"<b>{escape(c.name)}</b>", escape(c.size), escape(c.owner),
                  f"{escape(c.note)}{_cite(c.sources, memo)}"] for c in memo.competitors]
        flow.append(_table(rows, [32 * mm, 28 * mm, 30 * mm, None], st))
    else:
        flow.append(Paragraph("Unbekannt", st["body"]))

    flow.append(Paragraph("5. Investment-These und Werttreiber", st["h2"]))
    flow.append(_bullets([_claim(c, memo) for c in memo.thesis] or ["Unbekannt"], st))

    flow.append(Paragraph("6. Red Flags", st["h2"]))
    rows = [["<b>Kategorie</b>", "<b>Ergebnis</b>", "<b>Befund</b>"]]
    rows += [[escape(f.category), STATUS_TEXT.get(f.status, '<font color="#777777">nicht geprüft</font>'),
              f"{escape(f.finding)}{_cite(f.sources, memo)}"] for f in memo.red_flags]
    flow.append(_table(rows, [42 * mm, 32 * mm, None], st))

    ic = memo.ic_simulation
    flow.append(Paragraph("7. IC-Simulation", st["h2"]))
    if ic.panel:
        items = []
        for view in ic.panel:
            cond = f" <b>Bedingung:</b> {escape(view.condition)}" if view.condition else ""
            items.append(f"<b>{escape(view.role)}: {escape(view.decision)}.</b> "
                         f"{escape('; '.join(a.strip().rstrip('.;') for a in view.arguments))}.{cond}")
        flow.append(_bullets(items, st))
        for label, text in [("Einig", ic.consensus), ("Uneinig", ic.dissent)]:
            if text:
                flow.append(Paragraph(f"<b>{label}:</b> {escape(text)}", st["body"]))
    else:
        flow.append(Paragraph("Keine IC-Simulation verfügbar.", st["body"]))

    flow.append(Paragraph("8. Fragen an Eigentümer und Management", st["h2"]))
    flow.append(_bullets([escape(q) for q in memo.open_questions] or ["(keine)"], st, numbered=True))

    flow.append(Paragraph("9. Mögliche Käufer und Co-Investoren", st["h2"]))
    acq = [f"<b>{escape(a.name)}:</b> {escape(a.reason)}{_cite(a.sources, memo)}" for a in memo.acquirers]
    flow.append(_bullets(acq or ["Unbekannt"], st))

    flow.append(Paragraph("10. Quellen", st["h2"]))
    for src in sorted(memo.sources, key=lambda x: x.id):
        if src.is_document:
            page = f", S. {escape(src.page)}" if src.page else ""
            line = f"[{src.id}] {escape(src.title)} ({escape(src.document)}{page}, hochgeladenes Dokument)"
        else:
            line = (f'[{src.id}] {escape(src.title)} '
                    f'<link href="{escape(src.url)}" color="{LINK}">{escape(src.url)}</link>')
        flow.append(Paragraph(line, st["small"]))
    if memo.research_log:
        searches = sum(1 for s in memo.research_log if s.startswith("Suche"))
        flow.append(Paragraph(
            f"<b>Recherche-Protokoll:</b> {len(memo.research_log)} Schritte ({searches} Suchen, "
            f"{len(memo.research_log) - searches} gelesene Seiten); vollständig in der Markdown-/JSON-Fassung.",
            st["small"]))
    flow.append(Spacer(1, 3))
    flow.append(Paragraph(escape(DISCLAIMER), st["small"]))
    doc.build(flow)
    return buf.getvalue()


def count_pages(pdf: bytes) -> int:
    """Number of pages in a PDF produced by render_pdf."""
    return len(re.findall(rb"/Type\s*/Page[^s]", pdf))
