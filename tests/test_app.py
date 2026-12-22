"""Smoke tests for the Streamlit app: example triage renders, access code blocks paid runs."""

from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def _app(monkeypatch, code: str = "") -> AppTest:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test-dummy")
    if code:
        monkeypatch.setenv("DEAL_SCREENER_ACCESS_CODE", code)
    else:
        monkeypatch.delenv("DEAL_SCREENER_ACCESS_CODE", raising=False)
    return AppTest.from_file(APP, default_timeout=60).run()


def test_example_triage_renders(monkeypatch):
    at = _app(monkeypatch)
    [b for b in at.sidebar.button if b.label == "Beispiel-Triage ansehen"][0].click().run()
    assert not at.exception
    headers = [s.value for s in at.subheader]
    assert any(h.startswith("Lohnt die Vertiefung") for h in headers)
    assert any(h.startswith("Aussortiert") for h in headers)
    assert any("nicht im Dokument gefunden" in c.value for c in at.caption)


def test_access_code_blocks_runs_but_not_examples(monkeypatch):
    at = _app(monkeypatch, code="geheim")
    assert [t.label for t in at.sidebar.text_input] == ["Zugangscode für eigene Läufe"]
    at.checkbox[0].check().run()
    [b for b in at.button if b.label == "Triage starten"][0].click().run()
    assert any("Zugangscode" in e.value for e in at.error)
    [b for b in at.sidebar.button if b.label == "Beispiel-Triage ansehen"][0].click().run()
    assert not at.exception
