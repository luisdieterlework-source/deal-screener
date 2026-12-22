"""Streamlit web UI for Deal Screener. Run with: streamlit run app.py"""

from __future__ import annotations

import asyncio
import dataclasses
import os
from pathlib import Path

import streamlit as st

from deal_screener.agent import ProgressEvent, ScreenResult, screen
from deal_screener.buyer_box import BuyerBox, generate_buyer_box
from deal_screener.cli import ICONS, slugify
from deal_screener.config import DEFAULT_MODEL, ConfigError, Settings, daily_limit_from_env
from deal_screener.documents import RECOMMENDED_DOCUMENTS, Document, DocumentError, read_document
from deal_screener.envfile import load_dotenv
from deal_screener.job import TriageJob
from deal_screener.models import Memo
from deal_screener.render_md import render_markdown
from deal_screener.render_pdf import render_pdf
from deal_screener.roles import ROLES, Role
from deal_screener.spend import BUYER_BOX_USD, MEMO_USD, OPPORTUNITY_USD
from deal_screener.triage import DEAL_TYPES, DECISIONS, TriageItem, TriageResult, filter_items
from deal_screener.triage_render import (RETURN_LEGEND, SCORE_LEGEND, by_group, check_findings, check_line,
                                         duplicate_note, facts_line, kept, number_note,
                                         reject_reason, render_triage_markdown, render_triage_pdf,
                                         render_triage_xlsx, returns_line, score_text, verdict_label)
from deal_screener.uploads import UPLOAD_TYPES, expand_uploads

EXAMPLES = Path(__file__).parent / "examples"

st.set_page_config(page_title="Deal Screener", page_icon="📊", layout="wide")


def _load_secrets_into_env() -> None:
    """Streamlit Cloud stores the key in st.secrets; the agent reads it from the env."""
    load_dotenv()
    try:
        for key in ("ANTHROPIC_API_KEY", "DEAL_SCREENER_MAX_TOOL_CALLS",
                    "DEAL_SCREENER_MAX_TOKENS", "DEAL_SCREENER_MAX_BUDGET_USD", "DEAL_SCREENER_ACCESS_CODE",
                    "DEAL_SCREENER_DAILY_LIMIT_USD"):
            if key in st.secrets and key not in os.environ:
                os.environ[key] = str(st.secrets[key])
    except FileNotFoundError:  # no secrets.toml locally
        pass


def _settings() -> Settings:
    """The app always uses the one tested model, whatever an old secret or .env still says, and the daily limit."""
    return dataclasses.replace(Settings.from_env(), model=DEFAULT_MODEL, daily_limit=daily_limit_from_env())


def show_memo(memo: Memo, markdown: str) -> None:
    slug = slugify(memo.company_name)
    c1, c2, _ = st.columns([1, 1, 4])
    c1.download_button("⬇ PDF", render_pdf(memo), f"{slug}.pdf", "application/pdf", width="stretch")
    c2.download_button("⬇ Markdown", markdown, f"{slug}.md", "text/markdown", width="stretch")
    st.markdown(markdown)


DATA_NOTICE = ("Hochgeladene Dokumente werden zur Auswertung an die Anthropic-API gesendet. Diese App "
               "speichert sie nicht. Für vertrauliche Unterlagen (z. B. unter NDA) bitte eine eigene "
               "Installation nutzen, nicht diese öffentliche Demo.")


def _access_ok() -> bool:
    """Optional access code for a public deployment: runs cost API credits, examples stay free."""
    code = os.environ.get("DEAL_SCREENER_ACCESS_CODE", "").strip()
    if not code:
        return True
    if st.session_state.get("access_code", "") == code:
        return True
    st.error("Für eigene Läufe ist ein Zugangscode nötig (Seitenleiste). Die Beispiele sind frei.")
    return False


def _limit_ok(settings: Settings, usd: float) -> bool:
    """False (with the reason on the page) if today's limit leaves no room for a run of this price."""
    if settings.daily_limit is None or settings.daily_limit.allows(usd):
        return True
    st.error(settings.daily_limit.message())
    return False


def _md(text: str) -> str:
    return str(text).replace("|", "/").replace("$", "\\$").replace("\n", " ")


def _load_box(role_key: str) -> None:
    """Callback: put a saved buyer box into the criteria field."""
    up = st.session_state.get(f"box_file_{role_key}")
    if up is not None:
        st.session_state[f"criteria_{role_key}"] = up.getvalue().decode("utf-8", errors="replace")
        st.session_state.pop(f"box_{role_key}", None)


def buyer_box_input(role: Role) -> str:
    """Step 1: raw text -> buyer box. Returns the editable text the triage compares with."""
    key = f"criteria_{role.key}"
    if key not in st.session_state:
        st.session_state[key] = ""
    left, right = st.columns(2)
    with left:
        raw = st.text_area(f"Investmentprofil als Rohtext ({role.label}, optional)", height=260, key=f"raw_{role.key}",
                           placeholder="Website-Text, E-Mail oder Notizen hier hineinkopieren. Unordentlich ist in Ordnung.")
        if st.button("Generate Buyer Box", key=f"make_box_{role.key}", width="stretch"):
            if not raw.strip():
                st.info("Bitte zuerst einen Text hineinkopieren.")
            elif _access_ok():
                try:
                    settings = _settings()
                    if _limit_ok(settings, BUYER_BOX_USD):
                        with st.spinner("Ordne den Text …"):
                            box = asyncio.run(generate_buyer_box(raw, role, settings))
                        st.session_state[f"box_{role.key}"] = box
                        st.session_state[key] = box.to_markdown(role.label)
                except Exception as exc:  # the old criteria stay in place
                    st.error(f"Buyer Box nicht erstellt ({exc}). Die bisherigen Kriterien bleiben stehen.")
    with right:
        text = st.text_area(f"Buyer Box {role.label} (änderbar)", height=260, key=key,
                            placeholder="Beispiel:\n" + role.example_criteria(),
                            help="Damit wird abgeglichen. Eine fertige Liste kann direkt "
                                 "hierher kopiert werden. Leer lassen ist möglich.")
        st.download_button("⬇ Buyer Box speichern", text, f"buyer_box_{role.key}.md", "text/markdown", width="stretch",
                           disabled=not text.strip())
    box: BuyerBox | None = st.session_state.get(f"box_{role.key}")
    if box is not None:
        if box.missing:
            st.info("Nicht angegeben: " + ", ".join(box.missing) + ". Wird nicht abgeglichen, bei Bedarf oben ergänzen.")
        for q in box.questions:
            st.info(f"Bitte prüfen: {_md(q)}")
        if box.rejected:
            st.info("Ohne Beleg im Text, nicht übernommen: " + "; ".join(_md(f"{e.field}: {e.value}") for e in box.rejected))
        if box.truncated:
            st.info("Der Rohtext war zu lang, nur der Anfang wurde gelesen.")
        with st.expander(f"Woher kommt das? Belege aus Ihrem Text ({len(box.entries)})"):
            rows = ["| Gruppe | Kriterium | Wert | Stelle im Text |", "|---|---|---|---|"]
            rows += [f"| {e.group} | {_md(e.field)} | {_md(e.value)} | „{_md(e.quote)}“ |" for e in box.entries]
            st.markdown("\n".join(rows))
    with st.expander("Gespeicherte Buyer Box laden"):
        st.file_uploader("Datei", type=["md", "txt"], key=f"box_file_{role.key}", on_change=_load_box, args=(role.key,),
                         label_visibility="collapsed")
    st.caption("Reiner Abgleich: Jeder Deal wird zuerst für sich bewertet. Ein verfehltes Kriterium wird nur angezeigt und "
               "sortiert nichts aus.")
    return text


def show_opportunity(i: TriageItem) -> None:
    """One opportunity: the case in short, then all evidence in a single box with tabs."""
    st.caption(_md(" · ".join(x for x in (i.deal_type, facts_line(i)) if x)))
    if i.duplicate_of:
        st.info(_md(duplicate_note(i)))
    st.markdown(_md(i.investment_case or i.pro))
    for hint in i.hint_notes:
        st.markdown(f"**Ihr Hinweis:** {_md(hint)}")
    ret = returns_line(i)
    if ret:
        st.markdown(f"**Renditeindikation:** {ret}", help=RETURN_LEGEND)
    c1, c2 = st.columns(2)
    c1.markdown(f"**Wesentliches Risiko:** {_md(i.contra)}")
    c2.markdown(f"**Diligence-Frage:** {_md(i.next_question)}")

    details: list[tuple[str, str, str]] = []      # tab title, content, caption
    if i.scores is not None and i.scores.criteria():
        rows = ["| Kriterium | Wert | Quelle | Begründung |", "|---|---|---|---|"]
        rows += [f"| {label} | {c.value} | {c.source} | {_md(c.reason)} |" for label, c in i.scores.criteria()]
        details.append(("Score-Matrix", "\n".join(rows),
                        "Gesamt-Score = Mittelwert der Kriterien; ist Qualität oder Risiko 1, höchstens 2,0."))
    if i.criteria_checks:
        rows = ["| Kriterium | Ergebnis | Fakt |", "|---|---|---|"]
        rows += [f"| {_md(c.name)} | {c.status} | {_md(c.note)} |" for c in i.criteria_checks]
        details.append((f"Buyer Box ({sum(c.status == 'erfüllt' for c in i.criteria_checks)} von {len(i.criteria_checks)})",
                        "\n".join(rows), "Nur ein Abgleich. Ändert weder Urteil noch Score."))
    if i.warnings or number_note(i):
        details.append((f"Prüfhinweise ({len(i.warnings)})", "\n".join(f"- {_md(w)}" for w in i.warnings), number_note(i)))
    if check_line(i):
        details.append(("Zweite Prüfung", "\n".join(f"- {_md(x)}" for x in check_findings(i)) or "Keine Einwände.",
                        check_line(i) + ". Eine zweite, unabhängige KI vergleicht jede Aussage mit dem Dokument."))
    if details:
        with st.container(border=True):
            for tab, (_, content, note) in zip(st.tabs([d[0] for d in details]), details, strict=True):
                with tab:
                    st.markdown(content)
                    if note:
                        st.caption(_md(note))


def show_triage(result: TriageResult, seconds: float | None = None) -> None:
    items = result.items
    counts = {d: sum(1 for i in items if i.decision == d) for d in DECISIONS}
    m = st.columns(4)
    m[0].metric("Opportunitäten", len(items))
    m[1].metric("Starkes Interesse", counts["Starkes Interesse"])
    m[2].metric("Prüfen", counts["Prüfen"])
    m[3].metric("Nicht weiterverfolgen", counts["Aussortieren"])
    info = []
    if seconds:
        info.append(f"{seconds / 60:.1f} Min.".replace(".", ","))
    if result.cost_usd:
        info.append(f"${result.cost_usd:.2f}")
    if info:
        st.caption("Dauer und Kosten: " + " · ".join(info))

    if result.notes:
        st.info("Bitte beachten, nicht alles wurde bewertet:\n\n" + "\n".join(f"- {_md(n)}" for n in result.notes))
    if result.hints:
        st.caption(f"💬 Hinweise für diesen Lauf: {_md(result.hints)}")
    with st.expander("Ansicht filtern (ändert weder Urteil noch Score)"):
        f = st.columns(4)
        types = f[0].multiselect("Typ", [t for t in DEAL_TYPES if any(i.deal_type == t for i in items)],
                                 placeholder="alle", key="f_types")
        countries = f[1].multiselect("Land", sorted({i.country for i in items}), placeholder="alle", key="f_countries")
        max_ticket = f[2].number_input("Ticket bis (Mio., 0 = egal)", min_value=0.0, step=1.0, key="f_ticket")
        min_revenue = f[3].number_input("Umsatz ab (Mio., 0 = egal)", min_value=0.0, step=1.0, key="f_revenue")
        st.caption("Beträge in der Währung des Dokuments. Opportunitäten ohne Angabe bleiben sichtbar.")
    shown = filter_items(items, types, countries, max_ticket, min_revenue)
    if len(shown) < len(items):
        st.caption(f"Filter aktiv: {len(shown)} von {len(items)} Opportunitäten sichtbar. Die Downloads enthalten alle.")

    keep = kept(shown)
    out = [i for i in shown if i not in keep]
    head, switch = st.columns([4, 1], vertical_alignment="bottom")
    head.subheader(f"Weiterverfolgen ({len(keep)})")
    open_all = switch.toggle("Alle aufklappen", key="open_all")
    st.caption("Ersteinschätzung, keine Investitionsentscheidung. Jede Opportunität zählt für sich; der Rang gilt "
               "innerhalb der Gruppe.", help=SCORE_LEGEND)
    for group, sub in by_group(keep):
        st.markdown(f"**{group}**")
        for i in sub:
            with st.expander(f"{i.rank}. **{_md(i.project)}** · {i.decision} · Score {score_text(i)}", expanded=open_all):
                show_opportunity(i)
    st.subheader(f"Nicht weiterverfolgen ({len(out)})")
    for i in out:
        with st.expander(f"**{_md(i.project)}** · {i.deal_type} · Score {score_text(i)}", expanded=open_all):
            st.markdown(f"**Ausschlaggebend:** {_md(reject_reason(i))}")
            show_opportunity(i)
    c1, c2, _ = st.columns([1, 1, 4])
    c1.download_button("⬇ Excel", render_triage_xlsx(result), "triage.xlsx",
                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                       width="stretch")
    c2.download_button("⬇ PDF", render_triage_pdf(result), "triage.pdf", "application/pdf",
                       width="stretch")
    with st.expander("Alle Details (Tabelle mit allen Feldern)"):
        st.markdown(render_triage_markdown(result))


@st.fragment(run_every=1.0)
def show_job(job: TriageJob) -> None:
    """Progress of the running triage with pause and stop; refreshes itself every second."""
    if not job.running:
        if job.error is not None:
            st.session_state["triage_error"] = f"Triage fehlgeschlagen. {type(job.error).__name__}: {job.error}"
        else:
            st.session_state["triage_result"], st.session_state["triage_seconds"] = job.result, job.seconds
        st.session_state.pop("triage_job", None)
        st.rerun()
    control = job.control
    state = "Wird beendet …" if control.stopped else "Pausiert" if control.paused else "Läuft"
    st.progress(min(len(job.done) / job.total, 1.0), text=f"{state}: {len(job.done)} von {job.total} Opportunitäten bewertet")
    c1, c2, _ = st.columns([1, 1, 3])
    c1.button("Fortsetzen" if control.paused else "Pausieren", key="job_pause", width="stretch", disabled=control.stopped,
              on_click=lambda: setattr(control, "paused", not control.paused))
    c2.button("Beenden", key="job_stop", width="stretch", disabled=control.stopped,
              on_click=lambda: setattr(control, "stopped", True))
    st.caption("Pausieren: Begonnene Prüfungen laufen noch zu Ende, neue starten nicht. "
               "Beenden: Stoppt in wenigen Sekunden, fertige Ergebnisse bleiben.")
    for file_name, verdict in list(job.done):
        st.markdown(f"- {_md(file_name)}: **{_md(verdict_label(verdict))}**")


_load_secrets_into_env()
st.title("📊 Deal Screener")
st.caption("Dealflow priorisieren, attraktive Opportunitäten vertiefen.")

with st.sidebar:
    st.subheader("Beispiel-Memos")
    st.caption("Kostenlos ansehen, ohne API-Key.")
    for path in sorted(EXAMPLES.glob("*.json")):
        if st.button(path.stem.replace("-", " ").title(), width="stretch"):
            st.session_state["result"] = Memo.model_validate_json(path.read_text(encoding="utf-8"))
    st.divider()
    if os.environ.get("DEAL_SCREENER_ACCESS_CODE", "").strip():
        st.text_input("Zugangscode für eigene Läufe", type="password", key="access_code")
    st.caption("Keine Anlageberatung. Ergebnisse sind eine Ersteinschätzung durch KI und können Fehler "
               "enthalten; jede Zahl nennt ihre Quelle. Unbekanntes wird als unbekannt markiert.")
    st.caption(DATA_NOTICE)

tab_memo, tab_triage = st.tabs(["Investment-Opportunität", "Dealflow-Triage"])

with tab_memo:
    st.markdown("Eine einzelne Opportunität vertiefen: Website und Unterlagen rein, Investment-Memo mit Quellen raus.")
    with st.form("screen"):
        col_url, col_name = st.columns([3, 2])
        url = col_url.text_input("Firmen-Website", placeholder="https://www.firma.de")
        name = col_name.text_input("Firmenname (optional)")
        uploads = st.file_uploader(
            "Zusätzliche Dokumente (optional, verbessert das Memo deutlich)",
            type=list(UPLOAD_TYPES), accept_multiple_files=True,
        )
        with st.expander("Welche Dokumente helfen?"):
            st.markdown("\n".join(f"- {d}" for d in RECOMMENDED_DOCUMENTS))
            st.caption(
                "Jahresabschlüsse gibt es kostenlos auf unternehmensregister.de (manuell herunterladen). "
                "Zahlen aus hochgeladenen Abschlüssen haben Vorrang vor Presseangaben. "
                "Keine vertraulichen Unterlagen in diese öffentliche Demo laden (Hinweis in der Seitenleiste)."
            )
        submitted = st.form_submit_button("Screen", type="primary")

    if submitted:
        try:
            if not _access_ok():
                st.stop()
            settings = _settings()
            if not _limit_ok(settings, MEMO_USD):
                st.stop()
        except ConfigError as exc:
            st.error(str(exc))
            st.stop()
        if not url.strip():
            st.info("Bitte eine Firmen-Website eingeben.")
            st.stop()
        documents: list[Document] = []
        files, problems = expand_uploads([(up.name, up.getvalue()) for up in uploads or []])
        for problem in problems:
            st.info(problem)
        for file_name, data in files:
            try:
                documents.append(read_document(file_name, data))
            except DocumentError as exc:
                st.info(str(exc))
        with st.status(f"Recherchiere {url} …", expanded=True) as status:
            def on_event(event: ProgressEvent) -> None:
                st.write(f"{ICONS.get(event.kind, '•')} {event.message}")

            try:
                result: ScreenResult = asyncio.run(screen(url, name or None, settings, on_event=on_event,
                                                        documents=documents))
            except Exception as exc:  # surface any failure in the UI instead of a stack trace
                status.update(label="Screening fehlgeschlagen", state="error")
                st.error(f"{type(exc).__name__}: {exc}")
                st.stop()
            cost = f", ${result.cost_usd:.2f}" if result.cost_usd else ""
            status.update(
                label=f"Fertig: {result.tool_calls} Recherche-Schritte, ~{result.tokens:,} Tokens{cost}",
                state="complete", expanded=False,
            )
        st.session_state["result"] = result.memo

    memo = st.session_state.get("result")
    if memo is not None:
        show_memo(memo, render_markdown(memo))

with tab_triage:
    st.markdown(
        "Dealflow hochladen (ein Dokument pro Opportunität: Teaser, Info-Memorandum, Pitch-Deck, "
        "Fonds-Unterlage). Das Tool bewertet jede Opportunität für sich und sortiert sie: Welche lohnen die "
        "vertiefte Prüfung, und warum?"
    )
    role_label = st.radio("Ihre Rolle", [r.label for r in ROLES.values()], horizontal=True,
                          help="Der Blickwinkel: Family Office denkt an Kapitalerhalt und 12 % ohne Kredit, "
                               "Private Equity an den Verkauf und 20 % mit Kredit.")
    role = next(r for r in ROLES.values() if r.label == role_label)
    st.markdown("**1. Buyer Box**")
    criteria = buyer_box_input(role)
    st.markdown("**2. Dealflow**")
    triage_uploads = st.file_uploader("Unterlagen (PDF, Word, PowerPoint, Excel, E-Mail als .eml, oder alles zusammen als ZIP)",
                                      type=list(UPLOAD_TYPES), accept_multiple_files=True, key="triage_uploads")
    files, problems = expand_uploads([(up.name, up.getvalue()) for up in triage_uploads or []])
    if any(up.name.lower().endswith(".zip") for up in triage_uploads or []):
        chosen = st.multiselect("Diese Dateien bewerten (alles, was keine Opportunität ist, hier entfernen)",
                                [n for n, _ in files], default=[n for n, _ in files], key="triage_files")
        files = [f for f in files if f[0] in chosen]
    st.caption("Keine vertraulichen Unterlagen in diese öffentliche Demo laden (Hinweis in der Seitenleiste).")
    hints = st.text_area("Zusätzliche Hinweise (optional)", key="triage_hints", height=100, placeholder=(
        "Worauf soll das Tool achten? Zum Beispiel: Bei Filialketten prüfen, ob das EBITDA vor oder nach Miete ist."),
        help="Das Tool sieht sich diese Punkte bei jeder Opportunität gezielt an und antwortet darauf. Wünsche zu Region oder "
             "Größe gehören in die Buyer Box und ändern das Urteil nicht.")
    job: TriageJob | None = st.session_state.get("triage_job")
    run_triage = st.button("Triage starten", type="primary", disabled=job is not None)

    if run_triage:
        try:
            if not _access_ok():
                st.stop()
            t_settings = _settings()
            if not _limit_ok(t_settings, OPPORTUNITY_USD):
                st.stop()
        except ConfigError as exc:
            st.error(str(exc))
            st.stop()
        t_docs: list[Document] = []
        unreadable = list(problems)
        for file_name, data in files:
            try:
                t_docs.append(read_document(file_name, data))
            except DocumentError as exc:
                unreadable.append(str(exc))
        if not t_docs:
            st.info("\n\n".join(["Bitte mindestens ein lesbares Dokument hochladen.", *unreadable]))
            st.stop()
        st.session_state.pop("triage_result", None)
        st.session_state["triage_job"] = TriageJob(t_docs, notes=unreadable, settings=t_settings, role=role,
                                                   criteria=criteria, hints=hints).start()
        st.rerun()

    if job is not None:
        show_job(job)
    if st.session_state.get("triage_error"):
        st.error(st.session_state.pop("triage_error"))

    t_result = st.session_state.get("triage_result")
    if t_result is not None:
        show_triage(t_result, st.session_state.get("triage_seconds"))

    methodik = Path(__file__).parent / "docs" / "METHODIK.md"
    if methodik.exists():
        with st.expander("Wie rechnet das Tool die Rendite?"):
            st.markdown(methodik.read_text(encoding="utf-8").replace("$", "\\$"))
