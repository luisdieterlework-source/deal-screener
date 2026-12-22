"""Render a triage result as Markdown, Excel and a PDF overview (one to two pages)."""

from __future__ import annotations

import io

from deal_screener.triage import DECISIONS, GROUPS, TriageItem, TriageResult, group_of, ticket_of, verdict_doubt


def verdict_label(decision: str) -> str:
    """Reader's wording; the stored verdict stays "Aussortieren"."""
    return decision.replace("Aussortieren", "Nicht weiterverfolgen")


def _round(x: float | None) -> float | None:
    return None if x is None else round(x, 1)


COLUMNS = [
    ("Vergleichsgruppe", lambda i: group_of(i)), ("Rang", lambda i: i.rank), ("Projekt", lambda i: i.project), ("Datei", lambda i: i.file),
    ("Typ", lambda i: i.deal_type), ("Land", lambda i: i.country), ("Branche", lambda i: i.sector),
    ("Umsatz (Mio.)", lambda i: i.revenue), ("Ticket (Mio.)", lambda i: _round(ticket_of(i))),
    ("Urteil", lambda i: verdict_label(i.decision)), ("Grund", lambda i: i.decision_reason), ("Score", lambda i: i.score),
    ("Score-Matrix", lambda i: scores_detail(i)),
    ("Kriterien (nur Abgleich)", lambda i: criteria_line(i)),
    ("Kriterien im Detail", lambda i: "\n".join(f"{c.name}: {c.status} ({c.note})" for c in i.criteria_checks)),
    ("Kernzahlen", lambda i: "; ".join(i.key_figures)), ("Bewertung", lambda i: i.valuation),
    ("Wachstumsstory", lambda i: i.growth_story),
    ("Renditerechnung (Code)", lambda i: i.returns.summary() if i.returns else ""),
    ("Rendite-Einordnung", lambda i: i.return_view),
    ("Kernargument", lambda i: i.pro), ("Wesentliches Risiko", lambda i: i.contra), ("Warnungen", lambda i: "; ".join(i.warnings)),
    ("Ihre Hinweise", lambda i: "\n".join(i.hint_notes)),
    ("Dublette", lambda i: duplicate_note(i)),
    ("Zweite Prüfung", lambda i: "\n".join([check_line(i), *check_findings(i)]).strip()),
    ("Diligence-Frage", lambda i: i.next_question), ("Investment Case", lambda i: i.investment_case),
    ("Identität (unbestätigt)", lambda i: i.identity_guess),
    ("Zahlen nicht im Dokument", lambda i: ", ".join(i.unverified_numbers)), ("Fehler", lambda i: i.error),
]


URTEIL_COL = [c for c, _ in COLUMNS].index("Urteil")
COLUMN_WIDTHS = {"Vergleichsgruppe": 16, "Rang": 6, "Projekt": 22, "Datei": 26, "Typ": 16, "Land": 14, "Branche": 20,
                 "Umsatz (Mio.)": 10, "Ticket (Mio.)": 10, "Urteil": 16, "Grund": 35,
                 "Score": 7, "Score-Matrix": 60, "Kriterien (nur Abgleich)": 30,
                 "Kriterien im Detail": 45, "Kernzahlen": 40, "Bewertung": 30, "Wachstumsstory": 35,
                 "Renditerechnung (Code)": 50, "Rendite-Einordnung": 35, "Kernargument": 40, "Wesentliches Risiko": 40, "Warnungen": 50, "Ihre Hinweise": 40,
                 "Zweite Prüfung": 45,
                 "Diligence-Frage": 35, "Investment Case": 50, "Identität (unbestätigt)": 25,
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
    """Why an item was sorted out: the deciding reason, else the main contra."""
    if item.error:
        return f"Fehler: {item.error}"
    return item.decision_reason or item.contra


FUND_NOTE = ("Keine Rendite berechnet (Fonds). Track Record ist Selbstauskunft des Managers; "
             "Vergleich mit Fonds desselben Jahrgangs (Vintage) fehlt.")
RETURN_LEGEND = ("Renditeindikation: vom Code gerechnet, nicht vom Sprachmodell. Annahmen: 5 Jahre halten, 4 % Kaufnebenkosten, Pensionen zählen zum Preis, Gewinn "
                 "wächst wie in der Vergangenheit oder laut Plan (das Vorsichtigere), Verkauf zum Einstiegspreis, "
                 "höchstens zum 8-fachen EBITDA. Software mit Abonnements: Multiple auf ARR statt EBITDA, Verkauf höchstens zum 4,5-fachen ARR. Preisgrenze: Family Office 12 % pro Jahr ohne "
                 "Kredit, Private Equity 20 % mit Kredit. Kredit: bis zum 3,5-fachen EBITDA, nur bei Mehrheiten. Details: docs/METHODIK.md.")
SCORE_LEGEND = ("Score: Mittelwert aus Preis (vom Code, falls ein Kaufpreis genannt ist), Qualität, Risiko und "
                "Datenlage (vom Modell nach festen Stufen). Ist Qualität oder Risiko 1, höchstens 2,0. Rang gilt "
                "innerhalb der Vergleichsgruppe. Die eigenen Kriterien (Region, Größe usw.) werden erst "
                "nach dem Urteil abgeglichen und ändern weder Urteil noch Score.")


def returns_line(item: TriageItem) -> str:
    """Return check in plain language for cards and the PDF (empty if nothing was computed)."""
    r = item.returns
    if r is not None and r.applicable and r.base is not None:
        return r.plain_text()
    if item.deal_type == "Fonds":
        return FUND_NOTE
    return ""


def criteria_line(item: TriageItem) -> str:
    """'5 von 6 erfüllt; nicht erfüllt: Region; unklar: Kunden' (empty if no criteria were compared)."""
    checks = item.criteria_checks
    if not checks:
        return ""
    def names(status: str) -> str:
        return ", ".join(c.name for c in checks if c.status == status)
    parts = [f"{sum(c.status == 'erfüllt' for c in checks)} von {len(checks)} erfüllt"]
    parts += [f"{label}: {n}" for label in ("nicht erfüllt", "unklar") if (n := names(label))]
    return "; ".join(parts)


def check_line(item: TriageItem) -> str:
    """Second checker in one line: '9 Aussagen geprüft: 8 belegt, 1 Warnung bestritten'."""
    if item.check_error:
        return f"Zweite Prüfung fehlt ({item.check_error})"
    checks = item.claim_checks
    if not checks:
        return ""
    def count(status: str, warnings: bool | None = None) -> int:
        return sum(c.status == status and (warnings is None or (c.field == "Warnung") == warnings) for c in checks)
    parts = [f"{count('belegt')} belegt", f"{count('ungenau')} korrigiert", f"{count('falsch', True)} Warnung(en) bestritten",
             f"{count('falsch', False)} Begründung(en) falsch", f"{count('nicht geprüft')} nicht geprüft"]
    text = f"{len(checks)} Aussagen geprüft: " + ", ".join(x for x in parts if not x.startswith("0 "))
    return text + (". Urteil bitte selbst prüfen" if verdict_doubt(item) else "")


def check_findings(item: TriageItem) -> list[str]:
    """What the second checker objected to, including the disputed warnings."""
    label = {"falsch": "falsch", "ungenau": "ungenau"}
    return [f"{c.field} {label[c.status]}{' (bestritten)' if c.status == 'falsch' and c.field == 'Warnung' else ''}: "
            f"{c.text} → {c.note or 'nicht im Dokument'}" for c in item.claim_checks if c.status in label]


def duplicate_note(item: TriageItem) -> str:
    return f"Vermutlich dieselbe Opportunity wie {', '.join(item.duplicate_of)} (gleiche Zahlen)" if item.duplicate_of else ""


def no_return_reason(item: TriageItem) -> str:
    if item.deal_type in ("Direktbeteiligung", "Wachstum") and item.returns is not None and item.returns.reason:
        return item.returns.reason
    return item.deal_type


def kept(items: list[TriageItem]) -> list[TriageItem]:
    return [i for i in items if i.decision != "Aussortieren" and not i.error]


def by_group(items: list[TriageItem]) -> list[tuple[str, list[TriageItem]]]:
    """Items per comparison group, empty groups left out."""
    return [(g, sub) for g in GROUPS if (sub := [i for i in items if group_of(i) == g])]


def facts_line(item: TriageItem) -> str:
    """Neutral facts: sector, country, revenue, ticket."""
    def mio(x: float) -> str:
        return f"{x:,.1f}".replace(",", "X").replace(".", ",").replace("X", ".") + " Mio."
    ticket = ticket_of(item)
    parts = [item.sector, item.country if item.country != "nicht genannt" else "",
             f"Umsatz {mio(item.revenue)}" if item.revenue else "", f"Ticket {mio(ticket)}" if ticket else ""]
    return " · ".join(x for x in parts if x)


def render_triage_markdown(result: TriageResult) -> str:
    items = result.items
    counts = {d: sum(1 for i in items if i.decision == d) for d in DECISIONS}
    out = [
        f"# Dealflow-Triage ({result.role})",
        "",
        f"**{len(items)} Opportunitäten:** " + " · ".join(f"{n}× {verdict_label(d)}" for d, n in counts.items()),
        "",
        "## Rangliste",
        "",
    ]
    if result.notes:
        out[4:4] = [f"**Nicht bewertet ({len(result.notes)}):**", "", *(f"- {_esc(n)}" for n in result.notes), ""]
    if result.hints:
        out[4:4] = [f"**Hinweise für diesen Lauf:** {_esc(result.hints)}", ""]
    for group, sub in by_group(items):
        out += [f"### {group}", "", "| # | Projekt | Fakten | Urteil | Score | Kriterien | Grund | Kernargument | Wesentliches Risiko |",
                "|---|---|---|---|---|---|---|---|---|"]
        out += [f"| {i.rank} | **{_esc(i.project)}** | {_esc(facts_line(i))} | {verdict_label(i.decision)} | "
                f"{score_text(i)} | {_esc(criteria_line(i) or '–')} | {_esc(reject_reason(i))} | {_esc(i.pro)} | {_esc(i.contra)} |" for i in sub]
        out.append("")
    for i in kept(items):
        out += ["", f"## {i.project} ({group_of(i)}, Rang {i.rank})", ""]
        if i.investment_case:
            out += [f"> {_esc(i.investment_case)}", ""]
        out += [f"- **Kernzahlen:** {_esc('; '.join(i.key_figures) or 'nicht genannt')}",
                f"- **Bewertung:** {_esc(i.valuation)}",
                f"- **Wachstumsstory:** {_esc(i.growth_story or 'nicht genannt')}",
                f"- **Renditerechnung (Code):** {_esc(i.returns.summary() if i.returns else 'nicht berechnet')}",
                f"- **Einordnung:** {_esc(i.return_view)}"]
        if i.duplicate_of:
            out.append(f"- **Dublette:** {_esc(duplicate_note(i))}")
        out += [f"- **Ihr Hinweis:** {_esc(h)}" for h in i.hint_notes]
        out += [f"- ⚠ {_esc(w)}" for w in i.warnings]
        if check_line(i):
            out.append(f"- **Zweite Prüfung:** {_esc(check_line(i))}")
        out.append(f"- **Diligence-Frage:** {_esc(i.next_question)}")
    flagged = [i for i in items if i.warnings and i not in kept(items)]
    if flagged:
        out += ["", "## Warnungen bei den übrigen Opportunitäten", ""]
        out += [f"- **{_esc(i.project)}:** {_esc('; '.join(i.warnings))}" for i in flagged]
    objections = [(i, f) for i in items for f in check_findings(i)]
    if objections:
        out += ["", "## Einwände der zweiten Prüfung", ""]
        out += [f"- **{_esc(i.project)}:** {_esc(f)}" for i, f in objections]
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
    from openpyxl.styles import Alignment, Font

    wb = Workbook()
    ws = wb.active
    ws.title = "Triage"
    ws.append([c for c, _ in COLUMNS])
    for item in result.items:
        ws.append([get(item) for _, get in COLUMNS])
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for row in ws.iter_rows(min_row=2):
        row[URTEIL_COL].font = Font(bold=row[URTEIL_COL].value == "Starkes Interesse")
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    if result.notes:
        extra = wb.create_sheet("Nicht bewertet")
        for note in result.notes:
            extra.append([note])
        extra.column_dimensions["A"].width = 120
    from openpyxl.utils import get_column_letter

    for idx, (name, _) in enumerate(COLUMNS, start=1):
        ws.column_dimensions[get_column_letter(idx)].width = COLUMN_WIDTHS.get(name, 35)
    ws.freeze_panes = "D2"
    ws.auto_filter.ref = ws.dimensions
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def render_triage_pdf(result: TriageResult) -> bytes:
    """Deals worth a deeper look in detail first, then rejections in one line each (one to two pages)."""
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
    width = landscape(A4)[0] - 20 * mm
    style_cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8eef6")),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#b0b8c4")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]
    style = TableStyle(style_cmds)

    def project_cell(i: TriageItem) -> list:
        return [p(i.project, bold), p(" · ".join(x for x in (i.deal_type, i.country if i.country != "nicht genannt" else "") if x),
                                     small)] + ([p(duplicate_note(i), small)] if i.duplicate_of else [])

    def verdict_cell(i: TriageItem) -> list:
        return [p(i.decision, bold),
                p(f"Score {score_text(i)}" + (f" ({i.scores.compact()})" if i.scores else ""), small)] + (
                    [p(f"Kriterien: {criteria_line(i)}", small)] if i.criteria_checks else []) + (
                    [p(f"Ihre Hinweise: {' '.join(i.hint_notes)}", small)] if i.hint_notes else [])

    items = result.items
    keep = kept(items)
    out = [i for i in items if i not in keep]
    counts = " · ".join(f"{sum(1 for i in items if i.decision == d)}× {verdict_label(d)}" for d in DECISIONS)
    story = [p(f"Dealflow-Triage ({result.role})", title), p(f"{len(items)} Opportunitäten: {counts}", base),
             Spacer(1, 4)]
    if result.hints:
        story += [p(f"Hinweise für diesen Lauf: {result.hints}", small), Spacer(1, 4)]
    if result.notes:
        story += [p("Nicht bewertet: " + " · ".join(result.notes), bold), Spacer(1, 4)]
    if keep:
        rows = [[p(h, bold) for h in ("#", "Projekt", "Urteil", "Renditeindikation (Code)", "Kernargument",
                                      "Wesentliches Risiko", "Diligence-Frage")]]
        keep_style = TableStyle(style_cmds)
        for group, sub in by_group(keep):
            n = len(rows)
            keep_style.add("SPAN", (0, n), (-1, n))
            keep_style.add("BACKGROUND", (0, n), (-1, n), colors.HexColor("#f4f6f9"))
            rows.append([group] + [""] * 6)   # plain string: a paragraph would wrap in the narrow first column
            keep_style.add("NOSPLIT", (0, n), (-1, n + 1))   # no group title alone at the page end
            keep_style.add("FONT", (0, n), (-1, n), "Helvetica-Bold", 6.8, 8.2)
            rows += [[p(i.rank, base), project_cell(i), verdict_cell(i),
                      p(returns_line(i) or f"Keine Rendite berechnet ({no_return_reason(i)}).", base),
                      p(i.pro, base), p(i.contra, base), p(i.next_question, base)] for i in sub]
        story += [p(f"Weiterverfolgen ({len(keep)})", h2), Spacer(1, 2),
                  Table(rows, colWidths=[w * width for w in (0.022, 0.115, 0.13, 0.155, 0.19, 0.193, 0.195)],
                        repeatRows=1, style=keep_style)]
    if out:
        rows = [[p(h, bold) for h in ("Projekt · Typ", "Grund")]]
        rows += [[Paragraph(f"<b>{_x(i.project)}</b> · {_x(i.deal_type)}", base),
                  p(reject_reason(i), base)] for i in out]
        story += [Spacer(1, 6), p(f"Nicht weiterverfolgen ({len(out)})", h2), Spacer(1, 2),
                  Table(rows, colWidths=[w * width for w in (0.268, 0.732)], repeatRows=1, style=style)]
    flagged = " · ".join(f"{i.project} {'; '.join(i.unverified_numbers)}" for i in items if i.unverified_numbers)
    if flagged:
        story += [Spacer(1, 4), p(f"Zahlen nicht im Dokument gefunden, bitte prüfen: {flagged}", small)]
    total = sum(len(i.claim_checks) for i in items)
    if total:
        bad = [i.project for i in items if verdict_doubt(i)]
        dropped = sum(c.status == "falsch" and c.field == "Warnung" for i in items for c in i.claim_checks)
        fixed = sum(c.status == "ungenau" for i in items for c in i.claim_checks)
        story += [Spacer(1, 4), p(f"Zweite Prüfung: {total} Aussagen gegen das Dokument geprüft, {fixed} korrigiert, "
                                  f"{dropped} Warnung(en) bestritten."
                                  + (f" Begründung falsch, Urteil bitte selbst prüfen: {', '.join(bad)}." if bad else "")
                                  + " Details im Excel.", small)]
    story += [Spacer(1, 4), p(RETURN_LEGEND, small),
              p(SCORE_LEGEND, small),
              p("Ersteinschätzung, keine Investitionsentscheidung und keine Anlageberatung. Aussagen aus Teasern "
                "sind Angaben des Verkäufers.", small)]
    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=10 * mm, rightMargin=10 * mm,
                      topMargin=5 * mm, bottomMargin=5 * mm, title="Dealflow-Triage", invariant=True).build(story)
    return buf.getvalue()
