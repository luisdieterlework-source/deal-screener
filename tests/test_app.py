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


def test_buyer_box_fills_the_criteria_and_failure_keeps_them(monkeypatch):
    from deal_screener import buyer_box
    from deal_screener.buyer_box import BoxEntry, BuyerBox

    async def fake(raw, role, settings, client_factory=None):
        if raw == "kaputt":
            raise ValueError("leer")
        return BuyerBox(entries=[BoxEntry(field="Region", value="Süddeutschland", quote=raw)], questions=["Welche Größe?"])

    monkeypatch.setattr(buyer_box, "generate_buyer_box", fake)
    at = _app(monkeypatch)
    assert "Kriterien Family Office" in at.text_area(key="criteria_fo").value      # example is prefilled
    for raw in ("nur Süddeutschland", "kaputt"):
        at.text_area(key="raw_fo").set_value(raw).run()
        at.button(key="make_box_fo").click().run()
        assert not at.exception
        assert "- Region: Süddeutschland" in at.text_area(key="criteria_fo").value
    assert any("bleiben stehen" in e.value for e in at.error)
    assert any("Eigenkapital pro Investment" in i.value for i in at.info)          # missing fields are named
    assert any("Welche Größe?" in w.value for w in at.warning)


def test_buyer_box_needs_the_access_code(monkeypatch):
    at = _app(monkeypatch, code="geheim")
    at.text_area(key="raw_fo").set_value("DACH").run()
    at.button(key="make_box_fo").click().run()
    assert any("Zugangscode" in e.value for e in at.error)
