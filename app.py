"""Streamlit web UI for Deal Screener. Run with: streamlit run app.py"""

from __future__ import annotations

import asyncio
import os
from pathlib import Path

import streamlit as st

from deal_screener.agent import ProgressEvent, ScreenResult, screen
from deal_screener.cli import ICONS, slugify
from deal_screener.config import ConfigError, Settings
from deal_screener.envfile import load_dotenv
from deal_screener.models import Memo
from deal_screener.render_md import render_markdown
from deal_screener.render_pdf import render_pdf

EXAMPLES = Path(__file__).parent / "examples"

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
st.caption("KI-Research-Agent für Family Offices: aus einer Firmen-URL wird ein quellengeprüftes Screening-Memo (max. 2 Seiten).")

with st.sidebar:
    st.subheader("Beispiel-Memos")
    st.caption("Kostenlos ansehen, ohne API-Key.")
    for path in sorted(EXAMPLES.glob("*.json")):
        if st.button(path.stem.replace("-", " ").title(), use_container_width=True):
            st.session_state["result"] = Memo.model_validate_json(path.read_text(encoding="utf-8"))
    st.divider()
    st.caption("Keine Anlageberatung. Nur öffentliche Quellen; Unbekanntes wird als unbekannt markiert.")

with st.form("screen"):
    col_url, col_name = st.columns([3, 2])
    url = col_url.text_input("Firmen-Website", placeholder="https://www.firma.de")
    name = col_name.text_input("Firmenname (optional)")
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
    with st.status(f"Recherchiere {url} …", expanded=True) as status:
        def on_event(event: ProgressEvent) -> None:
            st.write(f"{ICONS.get(event.kind, '•')} {event.message}")

        try:
            result: ScreenResult = asyncio.run(screen(url, name or None, settings, on_event=on_event))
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
