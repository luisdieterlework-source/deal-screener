"""Streamlit web UI for Deal Screener. Run with: streamlit run app.py"""

from __future__ import annotations

import asyncio
import dataclasses
import os
from pathlib import Path

import streamlit as st

from deal_screener.agent import ProgressEvent, ScreenResult, screen
from deal_screener.cli import ICONS, slugify
from deal_screener.config import ConfigError, Settings
from deal_screener.documents import RECOMMENDED_DOCUMENTS, SUPPORTED_TYPES, Document, DocumentError, read_document
from deal_screener.envfile import load_dotenv
from deal_screener.models import Memo
from deal_screener.render_md import render_markdown
from deal_screener.render_pdf import render_pdf
from deal_screener.roles import ROLES
from deal_screener.triage import triage
from deal_screener.triage_render import render_triage_markdown, render_triage_pdf, render_triage_xlsx

EXAMPLES = Path(__file__).parent / "examples"
MODELS = {
    "Standard (Sonnet): Triage, günstiger": "claude-sonnet-5-5",
    "Gründlich (Opus): Deals vertiefen, teurer": "claude-opus-5-5",
}

st.set_page_config(page_title="Deal Screener", page_icon="📊", layout="wide")


def _load_secrets_into_env() -> None:
    """Streamlit Cloud stores the key in st.secrets; the agent reads it from the env."""
    load_dotenv()
    try:
        for key in ("ANTHROPIC_API_KEY", "DEAL_SCREENER_MODEL", "DEAL_SCREENER_MAX_TOOL_CALLS",
                    "DEAL_SCREENER_MAX_TOKENS", "DEAL_SCREENER_MAX_BUDGET_USD"):
            if key in st.secrets and key not in os.environ:
                os.environ[key] = str(st.secrets[key])
    except FileNotFoundError:  # no secrets.toml locally
        pass


def show_memo(memo: Memo, markdown: str) -> None:
    slug = slugify(memo.company_name)
    c1, c2, _ = st.columns([1, 1, 4])
    c1.download_button("⬇ PDF", render_pdf(memo), f"{slug}.pdf", "application/pdf", use_container_width=True)
    c2.download_button("⬇ Markdown", markdown, f"{slug}.md", "text/markdown", use_container_width=True)
    st.markdown(markdown)


_load_secrets_into_env()
st.title("📊 Deal Screener")
st.caption("KI-Research-Agent für Family Offices: quellengeprüfte Investment-Screening-Memos und Deal-Flow-Triage.")

with st.sidebar:
    st.subheader("Beispiel-Memos")
    st.caption("Kostenlos ansehen, ohne API-Key.")
    for path in sorted(EXAMPLES.glob("*.json")):
        if st.button(path.stem.replace("-", " ").title(), use_container_width=True):
            st.session_state["result"] = Memo.model_validate_json(path.read_text(encoding="utf-8"))
    st.divider()
    st.caption("Keine Anlageberatung. Nur öffentliche Quellen; Unbekanntes wird als unbekannt markiert.")

tab_memo, tab_triage = st.tabs(["Einzel-Memo", "Deal-Flow-Triage"])

with tab_memo:
    with st.form("screen"):
        col_url, col_name = st.columns([3, 2])
        url = col_url.text_input("Firmen-Website", placeholder="https://www.firma.de")
        name = col_name.text_input("Firmenname (optional)")
        uploads = st.file_uploader(
            "Zusätzliche Dokumente (optional, verbessert das Memo deutlich)",
            type=list(SUPPORTED_TYPES), accept_multiple_files=True,
        )
        with st.expander("Welche Dokumente helfen?"):
            st.markdown("\n".join(f"- {d}" for d in RECOMMENDED_DOCUMENTS))
            st.caption(
                "Jahresabschlüsse gibt es kostenlos auf unternehmensregister.de (manuell herunterladen). "
                "Zahlen aus hochgeladenen Abschlüssen haben Vorrang vor Presseangaben. "
                "Bitte keine vertraulichen Unterlagen in diese öffentliche Demo laden."
            )
        model_label = st.radio("Modell", list(MODELS), horizontal=True)
        submitted = st.form_submit_button("Screen", type="primary")

    if submitted:
        try:
            settings = Settings.from_env()
        except ConfigError as exc:
            st.error(str(exc))
            st.stop()
        if not url.strip():
            st.warning("Bitte eine Firmen-Website eingeben.")
            st.stop()
        settings = dataclasses.replace(settings, model=MODELS[model_label])
        documents: list[Document] = []
        for up in uploads or []:
            try:
                documents.append(read_document(up.name, up.getvalue()))
            except DocumentError as exc:
                st.warning(str(exc))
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
        "Deal-Flow einer Woche hochladen (ein Dokument pro Anfrage: Teaser, Info-Memorandum, Pitch-Deck, "
        "Fonds-Unterlage). Das Tool prüft jede Anfrage gegen das Mandat und sortiert sie."
    )
    role_label = st.radio("Ihre Rolle", [r.label for r in ROLES.values()], horizontal=True,
                          help="Die Rolle legt fest, wie bewertet wird (z. B. Ausschüttung vs. Exit-Rendite).")
    role = next(r for r in ROLES.values() if r.label == role_label)
    with st.form("triage"):
        mandate = st.text_area(f"Mandat ({role.label}): Beispiel, bitte an Ihre Kriterien anpassen",
                               value=role.load_example_mandate(), height=260, key=f"mandate_{role.key}")
        triage_uploads = st.file_uploader("Anfragen (je eine Datei: PDF, Word, PowerPoint, Excel)", type=list(SUPPORTED_TYPES),
                                          accept_multiple_files=True, key="triage_uploads")
        st.caption("Fiktive Testdaten zum Ausprobieren liegen im Repo unter testdata/triage/teaser/. "
                   "Bitte keine vertraulichen Unterlagen in diese öffentliche Demo laden.")
        triage_model = st.radio("Modell", list(MODELS), horizontal=True, key="triage_model")
        run_triage = st.form_submit_button("Triage starten", type="primary")

    if run_triage:
        try:
            t_settings = dataclasses.replace(Settings.from_env(), model=MODELS[triage_model])
        except ConfigError as exc:
            st.error(str(exc))
            st.stop()
        t_docs: list[Document] = []
        for up in triage_uploads or []:
            try:
                t_docs.append(read_document(up.name, up.getvalue()))
            except DocumentError as exc:
                st.warning(str(exc))
        if not t_docs:
            st.warning("Bitte mindestens ein Dokument hochladen.")
            st.stop()
        with st.status(f"Triage von {len(t_docs)} Anfragen …", expanded=True) as t_status:
            try:
                t_result = asyncio.run(triage(t_docs, mandate, t_settings, role=role,
                                              on_event=lambda e: st.write(f"{ICONS.get(e.kind, '•')} {e.message}")))
            except Exception as exc:  # surface any failure in the UI instead of a stack trace
                t_status.update(label="Triage fehlgeschlagen", state="error")
                st.error(f"{type(exc).__name__}: {exc}")
                st.stop()
            t_cost = f", ${t_result.cost_usd:.2f}" if t_result.cost_usd else ""
            t_status.update(label=f"Fertig: {len(t_result.items)} Anfragen, ~{t_result.tokens:,} Tokens{t_cost}",
                            state="complete", expanded=False)
        st.session_state["triage"] = t_result

    methodik = Path(__file__).parent / "docs" / "METHODIK.md"
    if methodik.exists():
        with st.expander("Wie rechnet das Tool die Rendite?"):
            st.markdown(methodik.read_text(encoding="utf-8").replace("$", "\\$"))

    t_result = st.session_state.get("triage")
    if t_result is not None:
        c1, c2, _ = st.columns([1, 1, 4])
        c1.download_button("⬇ Excel", render_triage_xlsx(t_result), "triage.xlsx",
                           "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                           use_container_width=True)
        c2.download_button("⬇ PDF", render_triage_pdf(t_result), "triage.pdf", "application/pdf",
                           use_container_width=True)
        st.markdown(render_triage_markdown(t_result))
