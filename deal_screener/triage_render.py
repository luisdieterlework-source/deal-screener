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
    ("Score-Matrix", lambda i: scores_detail(i)),
    ("Kernzahlen", lambda i: "; ".join(i.key_figures)), ("Bewertung", lambda i: i.valuation),
    ("Wachstumsstory", lambda i: i.growth_story),
    ("Renditerechnung (Code)", lambda i: i.returns.summary() if i.returns else ""),
    ("Rendite-Einordnung", lambda i: i.return_view),
    ("Pro", lambda i: i.pro), ("Contra", lambda i: i.contra), ("Warnungen", lambda i: "; ".join(i.warnings)),
    ("Nächste Frage", lambda i: i.next_question), ("Investment Case", lambda i: i.investment_case),
    ("Identität (unbestätigt)", lambda i: i.identity_guess),
    ("Zahlen nicht im Dokument", lambda i: ", ".join(i.unverified_numbers)), ("Fehler", lambda i: i.error),
]


URTEIL_COL = [c for c, _ in COLUMNS].index("Urteil")
COLUMN_WIDTHS = {"Rang": 6, "Projekt": 22, "Datei": 26, "Typ": 16, "Mandat": 11, "Mandat-Grund": 30, "Urteil": 16,
                 "Score": 7, "Score-Matrix": 60, "Kernzahlen": 40, "Bewertung": 30, "Wachstumsstory": 35,
                 "Renditerechnung (Code)": 50, "Rendite-Einordnung": 35, "Pro": 40, "Contra": 40, "Warnungen": 50,
                 "Nächste Frage": 35, "Investment Case": 50, "Identität (unbestätigt)": 25,
                 "Zahlen nicht im Dokument": 20, "Fehler": 25}


def _esc(text: object) -> str:
    return str(text).replace("|", "/").replace("$", "\\$").replace("\n", " ")


def score_text(item: TriageItem) -> str:
    return f"{item.score:.1f}".replace(".", ",") + "/5"


def scores_detail(item: TriageItem) -> str:
    """One line per criterion: 'Qualität 4 (Modell): reason'."""
    if item.scores is None:
        return ""
    return "\n".join(f"{label} {c.value} ({c.source}): {c.reason}" for label, c in item.scores.criteria())


def number_note(item: TriageItem) -> str:
    """Hint for figures the code could not find in the document; empty if there are none."""
    return f"Zahlen nicht im Dokument gefunden, bitte prüfen: {'; '.join(item.unverified_numbers)}" \
        if item.unverified_numbers else ""


def reject_reason(item: TriageItem) -> str:
    """Why an item was sorted out: the mandate reason if it does not fit, else the main contra."""
    if item.error:
        return f"Fehler: {item.error}"
    return item.mandate_reason if item.mandate_fit != "passt" else (item.contra or item.mandate_reason)


FUND_NOTE = ("Keine Rendite berechnet (Fonds). Track Record ist Selbstauskunft des Managers; der "
             "Vergleich mit Fonds desselben Auflagejahrs (Vintage) fehlt.")
RETURN_LEGEND = ("Rendite-Check: vom Code gerechnet, nicht vom Sprachmodell. Annahmen: 5 Jahre halten, Gewinn "
                 "wächst wie in der Vergangenheit oder laut Plan (das Vorsichtigere), Verkauf zum Einstiegspreis, "
                 "höchstens zum 8-fachen EBITDA. Family Office ohne Kredit für den Kaufpreis, Private Equity mit "
                 "Kredit bis zum 3,5-fachen EBITDA. Details: docs/METHODIK.md.")


def returns_line(item: TriageItem) -> str:
    """Return check in plain language for cards and the PDF (empty if nothing was computed)."""
    r = item.returns
    if r is not None and r.applicable and r.base is not None:
        return r.plain_text()
    if item.deal_type == "Fonds":
        return FUND_NOTE
    return ""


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
                   f"{ICON[i.decision]} {i.decision} | {score_text(i)} | {_esc(i.pro)} | {_esc(i.contra)} |")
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
        row[URTEIL_COL].fill = PatternFill("solid", fgColor=fills.get(row[URTEIL_COL].value, "FFFFFF"))
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    from openpyxl.utils import get_column_letter

    for idx, (name, _) in enumerate(COLUMNS, start=1):
        ws.column_dimensions[get_column_letter(idx)].width = COLUMN_WIDTHS.get(name, 35)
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

    def _x(text: object) -> str:
        return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    def p(text: object, style) -> Paragraph:
        return Paragraph(_x(text), style)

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
                p(f"Score {score_text(i)}" + (f" ({i.scores.compact()})" if i.scores else ""), small)]

    items = result.items
    keep = [i for i in items if i.decision != "Aussortieren" and not i.error]
    out = [i for i in items if i not in keep]
    counts = " · ".join(f"{sum(1 for i in items if i.decision == d)}× {d}" for d in color)
    story = [p(f"Deal-Flow-Triage ({result.role})", title), p(f"{len(items)} Anfragen: {counts}", base),
             Spacer(1, 4)]
    if keep:
        rows = [[p(h, bold) for h in ("#", "Projekt", "Urteil", "Rendite-Check (Code)", "Pro",
                                      "Contra", "Nächste Frage")]]
        rows += [[p(i.rank, base), project_cell(i), verdict_cell(i), p(returns_line(i) or f"Keine Rendite berechnet ({i.deal_type}).", base),
                  p(i.pro, base), p(i.contra, base), p(i.next_question, base)] for i in keep]
        story += [p(f"Lohnt die Vertiefung ({len(keep)})", h2), Spacer(1, 2),
                  Table(rows, colWidths=[w * width for w in (0.028, 0.105, 0.097, 0.195, 0.185, 0.193, 0.197)],
                        repeatRows=1, style=style)]
    if out:
        rows = [[p(h, bold) for h in ("#", "Projekt · Typ", "Grund")]]
        rows += [[p(i.rank, base), Paragraph(f"<b>{_x(i.project)}</b> · {_x(i.deal_type)}", base),
                  p(reject_reason(i), base)] for i in out]
        story += [Spacer(1, 6), p(f"Aussortiert ({len(out)})", h2), Spacer(1, 2),
                  Table(rows, colWidths=[w * width for w in (0.028, 0.24, 0.732)], repeatRows=1, style=style)]
    flagged = " · ".join(f"#{i.rank} {'; '.join(i.unverified_numbers)}" for i in items if i.unverified_numbers)
    if flagged:
        story += [Spacer(1, 4), p(f"Zahlen nicht im Dokument gefunden, bitte prüfen: {flagged}", small)]
    story += [Spacer(1, 4), p(RETURN_LEGEND, small),
              p("Score: Mittelwert aus Mandat und Preis (vom Code) sowie Qualität, Risiko und Datenlage (vom "
                "Modell nach festen Stufen); bei Mandatsverstoß höchstens 2,0. Begründungen im Excel.", small),
              p("Ersteinschätzung, keine Investitionsentscheidung und keine Anlageberatung. Aussagen aus Teasern "
                "sind Angaben des Verkäufers.", small)]
    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=10 * mm, rightMargin=10 * mm,
                      topMargin=8 * mm, bottomMargin=8 * mm, title="Deal-Flow-Triage", invariant=True).build(story)
    return buf.getvalue()
