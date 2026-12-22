"""Render a triage result as Markdown, Excel and a one-page PDF overview."""

from __future__ import annotations

import io

from deal_screener.triage import TriageItem, TriageResult

ICON = {"Starkes Interesse": "🟢", "Prüfen": "🟡", "Aussortieren": "🔴"}
TOP_N = 3

COLUMNS = [
    ("Rang", lambda i: i.rank), ("Projekt", lambda i: i.project), ("Datei", lambda i: i.file),
    ("Typ", lambda i: i.deal_type), ("Mandat", lambda i: i.mandate_fit),
    ("Mandat-Grund", lambda i: i.mandate_reason), ("Urteil", lambda i: i.decision), ("Score", lambda i: i.score),
    ("Kernzahlen", lambda i: "; ".join(i.key_figures)), ("Bewertung", lambda i: i.valuation),
    ("Wachstumsstory", lambda i: i.growth_story),
    ("Renditerechnung (Code)", lambda i: i.returns.summary() if i.returns else ""),
    ("Rendite-Einordnung", lambda i: i.return_view),
    ("Pro", lambda i: i.pro), ("Contra", lambda i: i.contra), ("Warnungen", lambda i: "; ".join(i.warnings)),
    ("Nächste Frage", lambda i: i.next_question), ("Investment Case", lambda i: i.investment_case),
    ("Identität (unbestätigt)", lambda i: i.identity_guess),
    ("Zahlen nicht im Dokument", lambda i: ", ".join(i.unverified_numbers)), ("Fehler", lambda i: i.error),
]


def _esc(text: object) -> str:
    return str(text).replace("|", "/").replace("$", "\\$").replace("\n", " ")


def reject_reason(item: TriageItem) -> str:
    """Why an item was sorted out: the mandate reason if it does not fit, else the main contra."""
    if item.error:
        return f"Fehler: {item.error}"
    return item.mandate_reason if item.mandate_fit != "passt" else (item.contra or item.mandate_reason)


def returns_line(item: TriageItem) -> str:
    """Short return line for cards and the PDF: base case and price limit from the code."""
    r = item.returns
    if r is None or not r.applicable or r.base is None:
        return ""
    irr = f"{r.base.irr * 100:.0f} %" if r.base.irr is not None else "–"
    line = f"Basisfall {r.base.moic:.1f}x, IRR {irr}".replace(".", ",")
    if r.target_irr is not None:
        line += " · " + r.price_limit_text()
    return line


def top_items(result: TriageResult) -> list[TriageItem]:
    return [i for i in result.items if i.decision != "Aussortieren" and not i.error][:TOP_N]


def render_triage_markdown(result: TriageResult) -> str:
    items = result.items
    counts = {d: sum(1 for i in items if i.decision == d) for d in ICON}
    out = [
        f"# Deal-Flow-Triage ({result.role})",
        "",
        f"**{len(items)} Anfragen:** " + " · ".join(f"{ICON[d]} {n}× {d}" for d, n in counts.items()),
        "",
        "## Rangliste",
        "",
        "| # | Projekt | Typ | Mandat | Urteil | Score | Pro | Contra |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for i in items:
        mandate = i.mandate_fit if i.mandate_fit == "passt" else f"{i.mandate_fit}: {i.mandate_reason}"
        out.append(f"| {i.rank} | **{_esc(i.project)}** | {i.deal_type} | {_esc(mandate)} | "
                   f"{ICON[i.decision]} {i.decision} | {i.score}/5 | {_esc(i.pro)} | {_esc(i.contra)} |")
    for i in top_items(result):
        out += ["", f"## {i.rank}. {i.project}", ""]
        if i.investment_case:
            out += [f"> {_esc(i.investment_case)}", ""]
        out += [f"- **Kernzahlen:** {_esc('; '.join(i.key_figures) or 'nicht genannt')}",
                f"- **Bewertung:** {_esc(i.valuation)}",
                f"- **Wachstumsstory:** {_esc(i.growth_story or 'nicht genannt')}",
                f"- **Renditerechnung (Code):** {_esc(i.returns.summary() if i.returns else 'nicht berechnet')}",
                f"- **Einordnung:** {_esc(i.return_view)}"]
        out += [f"- ⚠ {_esc(w)}" for w in i.warnings]
        out.append(f"- **Nächste Frage:** {_esc(i.next_question)}")
    flagged = [i for i in items if i.warnings and i not in top_items(result)]
    if flagged:
        out += ["", "## Warnungen bei den übrigen Anfragen", ""]
        out += [f"- **{_esc(i.project)}:** {_esc('; '.join(i.warnings))}" for i in flagged]
    checks = [i for i in items if i.unverified_numbers or i.error]
    if checks:
        out += ["", "## Prüfhinweise", ""]
        for i in checks:
            if i.error:
                out.append(f"- **{_esc(i.file)}:** nicht bewertet ({_esc(i.error)})")
            else:
                out.append(f"- **{_esc(i.project)}:** Zahlen nicht im Dokument gefunden: "
                           f"{', '.join(i.unverified_numbers)}. Bitte prüfen.")
    out += ["", "*Automatische Erstsichtung. Keine Anlageberatung. Aussagen aus Teasern sind Angaben "
            "des Verkäufers. Renditerechnung: vereinfachtes Modell, siehe docs/METHODIK.md.*"]
    return "\n".join(out) + "\n"


def render_triage_xlsx(result: TriageResult) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill

    wb = Workbook()
    ws = wb.active
    ws.title = "Triage"
    ws.append([c for c, _ in COLUMNS])
    for item in result.items:
        ws.append([get(item) for _, get in COLUMNS])
    fills = {"Starkes Interesse": "C6EFCE", "Prüfen": "FFEB9C", "Aussortieren": "FFC7CE"}
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for row in ws.iter_rows(min_row=2):
        row[6].fill = PatternFill("solid", fgColor=fills.get(row[6].value, "FFFFFF"))
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    widths = [6, 22, 26, 16, 11, 30, 16, 7, 40, 30, 35, 50, 35, 40, 40, 50, 35, 50, 25, 20, 25]
    for col, width in zip("ABCDEFGHIJKLMNOPQRSTU", widths):
        ws.column_dimensions[col].width = width
    ws.freeze_panes = "C2"
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def render_triage_pdf(result: TriageResult) -> bytes:
    """One page for a typical week: deals worth a deeper look in detail, rejections in one line each."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    def p(text: object, style) -> Paragraph:
        return Paragraph(str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"), style)

    base = ParagraphStyle("b", fontName="Helvetica", fontSize=6.8, leading=8.2)
    small = ParagraphStyle("s", parent=base, fontSize=6.2, leading=7.4, textColor=colors.HexColor("#555555"))
    bold = ParagraphStyle("bb", parent=base, fontName="Helvetica-Bold")
    h2 = ParagraphStyle("h2", parent=base, fontName="Helvetica-Bold", fontSize=9, leading=11)
    title = ParagraphStyle("t", parent=base, fontName="Helvetica-Bold", fontSize=13, leading=16)
    color = {"Starkes Interesse": "#2e7d32", "Prüfen": "#b26a00", "Aussortieren": "#c62828"}
    width = landscape(A4)[0] - 20 * mm
    style = TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8eef6")),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#b0b8c4")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ])

    def project_cell(i: TriageItem) -> list:
        return [p(i.project, bold), p(i.deal_type, small)]

    def verdict_cell(i: TriageItem) -> list:
        return [Paragraph(f'<font color="{color[i.decision]}"><b>{i.decision}</b></font>', base),
                p(f"Score {i.score}/5 · Mandat {i.mandate_fit}", small)]

    items = result.items
    keep = [i for i in items if i.decision != "Aussortieren" and not i.error]
    out = [i for i in items if i not in keep]
    counts = " · ".join(f"{sum(1 for i in items if i.decision == d)}× {d}" for d in color)
    story = [p(f"Deal-Flow-Triage ({result.role})", title), p(f"{len(items)} Anfragen: {counts}", base),
             Spacer(1, 4)]
    if keep:
        rows = [[p(h, bold) for h in ("#", "Projekt", "Urteil", "Rendite (Code) und Preisgrenze", "Pro",
                                      "Contra", "Nächste Frage")]]
        rows += [[p(i.rank, base), project_cell(i), verdict_cell(i), p(returns_line(i) or f"nicht berechnet ({i.deal_type})", base),
                  p(i.pro, base), p(i.contra, base), p(i.next_question, base)] for i in keep]
        story += [p(f"Lohnt die Vertiefung ({len(keep)})", h2), Spacer(1, 2),
                  Table(rows, colWidths=[w * width for w in (0.025, 0.115, 0.095, 0.145, 0.2, 0.21, 0.21)],
                        repeatRows=1, style=style)]
    if out:
        rows = [[p(h, bold) for h in ("#", "Projekt", "Grund")]]
        rows += [[p(i.rank, base), project_cell(i), p(reject_reason(i), base)] for i in out]
        story += [Spacer(1, 6), p(f"Aussortiert ({len(out)})", h2), Spacer(1, 2),
                  Table(rows, colWidths=[w * width for w in (0.025, 0.16, 0.815)], repeatRows=1, style=style)]
    story += [Spacer(1, 4), p("Ersteinschätzung, keine Investitionsentscheidung und keine Anlageberatung. "
                               "Aussagen aus Teasern sind Angaben des Verkäufers. Rendite: vereinfachtes Modell "
                               "(5 Jahre, Exit höchstens 8x EBITDA), Details im Excel und in docs/METHODIK.md.",
                               small)]
    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=10 * mm, rightMargin=10 * mm,
                      topMargin=8 * mm, bottomMargin=8 * mm, title="Deal-Flow-Triage", invariant=True).build(story)
    return buf.getvalue()
