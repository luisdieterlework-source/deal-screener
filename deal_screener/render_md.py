"""Render a Memo as a compact Markdown document (German, max. 2 pages when printed)."""

from __future__ import annotations

from deal_screener.models import FOUND, NOTHING_FOUND, Claim, Memo, Source
from deal_screener.parsing import is_uncited

DISCLAIMER = (
    "Automatisches Screening aus öffentlichen Quellen und hochgeladenen Dokumenten. Keine Anlageberatung. "
    "Zahlen vor Verwendung prüfen."
)
UNVERIFIED = " *(unbelegt)*"
STATUS_ICON = {FOUND: "🔴 gefunden", NOTHING_FOUND: "🟢 gesucht, nichts gefunden"}
DECISION_ICON = {"Aussortieren": "⛔", "Prüfen": "🟡", "Starkes Interesse": "🟢"}


def esc(text: str) -> str:
    """Escape `$` so Markdown viewers (GitHub, Streamlit) don't render amounts as LaTeX math."""
    return text.strip().replace("\\$", "$").replace("$", "\\$")


def cell(text: str) -> str:
    """Make text safe inside a Markdown table cell."""
    return esc(text).replace("|", "/").replace("\n", " ")


def cite(ids: list[int], memo: Memo) -> str:
    """Render source ids as clickable links (web) or plain markers (documents), e.g. ` [[1]](https://...)`."""
    by_id = {s.id: s for s in memo.sources}
    links = [
        f"[[{i}]]({by_id[i].url})" if by_id[i].url else f"\\[{i}\\]"
        for i in ids if i in by_id
    ]
    return (" " + "".join(links)) if links else ""


def source_line(src: Source) -> str:
    """One entry of the sources list."""
    if src.is_document:
        page = f", S. {src.page}" if src.page else ""
        return f"{src.id}. 📄 {esc(src.title)} ({src.document}{page}, hochgeladenes Dokument)"
    return f"{src.id}. [{esc(src.title)}]({src.url})"


def claim_md(claim: Claim, memo: Memo) -> str:
    suffix = UNVERIFIED if is_uncited(claim) else ""
    return f"{esc(claim.text)}{cite(claim.sources, memo)}{suffix}"


def _bullets(claims: list[Claim], memo: Memo) -> list[str]:
    if not claims:
        return ["- Unbekannt: keine belastbaren öffentlichen Informationen gefunden."]
    return [f"- {claim_md(c, memo)}" for c in claims]


def render_markdown(memo: Memo) -> str:
    """Return the full memo as Markdown."""
    v = memo.verdict
    lines: list[str] = [f"# Screening: {esc(memo.company_name)}", ""]
    lines += [f"**Website:** {memo.website} · **Stand:** {memo.as_of}", ""]
    if memo.one_liner:
        lines += [f"> {esc(memo.one_liner)}", ""]

    lines += [f"## Urteil: {DECISION_ICON.get(v.decision, '')} {v.decision}", ""]
    lines += [f"- {claim_md(c, memo)}" for c in v.reasons]
    if v.scores:
        lines += ["", "| Kriterium | Score | Begründung |", "|---|---|---|"]
        lines += [f"| {cell(s.dimension)} | {'●' * s.score}{'○' * (5 - s.score)} {s.score}/5 | {cell(s.rationale)} |" for s in v.scores]
    lines.append("")

    lines += ["## 1. Kennzahlen", "", "| Kennzahl | Wert | Jahr |", "|---|---|---|"]
    for k in memo.key_facts:
        flag = UNVERIFIED if is_uncited(k) else ""
        lines.append(f"| **{cell(k.label)}** | {cell(k.value)}{cite(k.sources, memo)}{flag} | {cell(k.year)} |")
    if not memo.key_facts:
        lines.append("| – | Unbekannt | |")
    lines.append("")

    lines += ["## 2. Geschäftsmodell und Marktposition", ""] + _bullets(memo.business, memo) + [""]
    lines += ["## 3. Eigentümer, Management, Nachfolge", ""] + _bullets(memo.ownership, memo) + [""]

    lines += ["## 4. Wettbewerb", ""]
    if memo.competitors:
        lines += ["| Wettbewerber | Größe | Eigentümer | Unterschied |", "|---|---|---|---|"]
        for c in memo.competitors:
            flag = UNVERIFIED if not c.sources else ""
            lines.append(f"| **{cell(c.name)}** | {cell(c.size)} | {cell(c.owner)} | {cell(c.note)}{cite(c.sources, memo)}{flag} |")
    else:
        lines.append("- Unbekannt: keine Wettbewerber belastbar identifiziert.")
    lines.append("")

    lines += ["## 5. Investment-These und Werttreiber", ""] + _bullets(memo.thesis, memo) + [""]

    lines += ["## 6. Red Flags", "", "| Kategorie | Ergebnis | Befund |", "|---|---|---|"]
    for f in memo.red_flags:
        status = STATUS_ICON.get(f.status, "⚪ nicht geprüft")
        lines.append(f"| {cell(f.category)} | {status} | {cell(f.finding)}{cite(f.sources, memo)} |")
    lines.append("")

    ic = memo.ic_simulation
    lines += ["## 7. IC-Simulation", ""]
    if ic.panel:
        for view in ic.panel:
            args = "; ".join(esc(a).rstrip(".;") for a in view.arguments)
            cond = f" **Bedingung:** {esc(view.condition)}" if view.condition else ""
            lines.append(f"- **{esc(view.role)}: {esc(view.decision)}.** {args}.{cond}")
        if ic.consensus:
            lines += ["", f"**Einig:** {esc(ic.consensus)}"]
        if ic.dissent:
            lines += ["", f"**Uneinig:** {esc(ic.dissent)}"]
    else:
        lines.append("- Keine IC-Simulation verfügbar.")
    lines.append("")

    lines += ["## 8. Fragen an Eigentümer und Management", ""]
    lines += [f"{i}. {esc(q)}" for i, q in enumerate(memo.open_questions, 1)] or ["1. (keine)"]
    lines.append("")

    lines += ["## 9. Mögliche Käufer und Co-Investoren", ""]
    if memo.acquirers:
        lines += [f"- **{esc(a.name)}**: {esc(a.reason)}{cite(a.sources, memo)}" for a in memo.acquirers]
    else:
        lines.append("- Unbekannt.")
    lines.append("")

    lines += ["## 10. Quellen", ""]
    lines += [source_line(src) for src in sorted(memo.sources, key=lambda x: x.id)]
    if not memo.sources:
        lines.append("Keine Quellen gesammelt. Memo gilt als unbelegt.")
    if memo.research_log:
        lines += ["", "<details><summary>Recherche-Protokoll "
                  f"({len(memo.research_log)} Schritte)</summary>", ""]
        lines += [f"- {esc(step)}" for step in memo.research_log]
        lines += ["", "</details>"]
    lines += ["", f"*{DISCLAIMER}*"]
    return "\n".join(lines).rstrip() + "\n"
