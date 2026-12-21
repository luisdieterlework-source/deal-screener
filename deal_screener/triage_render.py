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
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    def p(text: object, style) -> Paragraph:
        return Paragraph(str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"), style)

    base = ParagraphStyle("b", fontName="Helvetica", fontSize=7.2, leading=8.8)
    bold = ParagraphStyle("bb", parent=base, fontName="Helvetica-Bold")
    title = ParagraphStyle("t", parent=base, fontName="Helvetica-Bold", fontSize=13, leading=16)
    color = {"Starkes Interesse": "#2e7d32", "Prüfen": "#b26a00", "Aussortieren": "#c62828"}
    rows = [[p(h, bold) for h in ("#", "Projekt", "Typ", "Mandat", "Urteil", "Score", "Pro", "Contra")]]
    for i in result.items:
        mandate = i.mandate_fit if i.mandate_fit == "passt" else f"{i.mandate_fit}: {i.mandate_reason}"
        rows.append([p(i.rank, base), p(i.project, bold), p(i.deal_type, base), p(mandate, base),
                     Paragraph(f'<font color="{color[i.decision]}"><b>{i.decision}</b></font>', base),
                     p(f"{i.score}/5", base), p(i.pro, base), p(i.contra, base)])
    width = landscape(A4)[0] - 20 * mm
    table = Table(rows, colWidths=[w * width for w in (0.03, 0.12, 0.08, 0.16, 0.08, 0.04, 0.245, 0.245)],
                  repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8eef6")),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#b0b8c4")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story = [p(f"Deal-Flow-Triage ({result.role})", title), Spacer(1, 4), table]
    tops = top_items(result)
    if tops:
        story += [Spacer(1, 6), p("Top-Kandidaten: Investment Case", bold)]
        story += [p(f"{i.rank}. {i.project}: {i.investment_case}", base) for i in tops if i.investment_case]
    story += [Spacer(1, 4), p("Automatische Erstsichtung. Keine Anlageberatung. Aussagen aus Teasern sind "
                               "Angaben des Verkäufers.", base)]
    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=10 * mm, rightMargin=10 * mm,
                      topMargin=9 * mm, bottomMargin=9 * mm, title="Deal-Flow-Triage", invariant=True).build(story)
    return buf.getvalue()
