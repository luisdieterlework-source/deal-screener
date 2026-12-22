"""Smoke tests for the Streamlit app: triage renders, pause and stop work, access code blocks paid runs."""

from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

EXAMPLE = Path(__file__).resolve().parent.parent / "examples" / "triage" / "beispiel.json"
APP = str(Path(__file__).resolve().parent.parent / "app.py")


def _app(monkeypatch, code: str = "") -> AppTest:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test-dummy")
    if code:
        monkeypatch.setenv("DEAL_SCREENER_ACCESS_CODE", code)
    else:
        monkeypatch.delenv("DEAL_SCREENER_ACCESS_CODE", raising=False)
    return AppTest.from_file(APP, default_timeout=60).run()


def test_triage_result_renders_without_test_data_or_traffic_lights(monkeypatch):
    from deal_screener.triage import result_from_json

    at = _app(monkeypatch)
    assert not at.checkbox and not any("Triage" in b.label for b in at.sidebar.button)    # no test data in the product
    at.session_state["triage_result"] = result_from_json(EXAMPLE.read_text(encoding="utf-8"))
    at.run()
    assert not at.exception
    headers = [s.value for s in at.subheader]
    assert any(h.startswith("Weiterverfolgen") for h in headers)
    assert any(h.startswith("Nicht weiterverfolgen") for h in headers)
    assert any("nicht im Dokument gefunden" in c.value for c in at.caption)
    shown = " ".join([m.value for m in at.markdown] + [m.label for m in at.metric])
    assert [r.label for r in at.radio] == ["Ihre Rolle"]                        # the role is the only choice
    cards = [e.label for e in at.expander if "· Score" in e.label]
    assert len(cards) == len(at.session_state["triage_result"].items)      # every opportunity folds on its own
    assert {"Score-Matrix", "Investment-Opportunität", "Dealflow-Triage"} <= {t.label for t in at.tabs}
    assert not set("🟢🟡🔴✅⛔") & set(shown)


def _upload(at: AppTest, *files) -> AppTest:
    return at.file_uploader(key="triage_uploads").set_value([(n, d, "application/octet-stream") for n, d in files]).run()


def _start(at: AppTest) -> AppTest:
    return [b for b in at.button if b.label == "Triage starten"][0].click().run()


def test_access_code_blocks_runs(monkeypatch):
    at = _app(monkeypatch, code="geheim")
    assert [t.label for t in at.sidebar.text_input] == ["Zugangscode für eigene Läufe"]
    _start(_upload(at, ("A.txt", b"Projekt A")))
    assert any("Zugangscode" in e.value for e in at.error)
    assert "triage_job" not in at.session_state


def test_zip_upload_pause_and_stop_keep_finished_results(monkeypatch):
    """ZIP in, one opportunity finishes, the run is stopped, the finished one is shown."""
    import asyncio
    import io
    import time
    import zipfile

    from deal_screener import triage as t

    from deal_screener.config import DEFAULT_MODEL

    monkeypatch.setenv("DEAL_SCREENER_MODEL", "old-model")
    started, models = [], set()

    async def fake_one(doc, settings, emit, *args):
        started.append((doc.name, args[-1]))
        models.add(settings.model)
        if doc.name != "A.txt":
            await asyncio.sleep(60)
        emit(t.ProgressEvent("note", f"{doc.name}: Prüfen"))
        return t.TriageItem(project="Projekt A", file=doc.name, deal_type="Fonds", decision="Prüfen"), t.Budget(1, 1), 0.1

    monkeypatch.setattr(t, "triage_one", fake_one)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for n in "ABCDEFG":
            z.writestr(f"ordner/{n}.txt", f"Projekt {n}")
    at = _upload(_app(monkeypatch), ("paket.zip", buf.getvalue()))
    assert len(at.multiselect(key="triage_files").value) == 7
    at.text_area(key="triage_hints").set_value("Miete prüfen").run()
    _start(at)
    job = at.session_state["triage_job"]
    deadline = time.monotonic() + 5
    while not started and time.monotonic() < deadline:     # the run starts in the background
        time.sleep(0.02)
    assert models == {DEFAULT_MODEL}                       # an old model setting does not change the app
    at.button(key="job_pause").click().run()
    assert job.control.paused and at.button(key="job_pause").label == "Fortsetzen"
    time.sleep(0.5)
    assert len(started) <= 4 and started[0] == ("A.txt", "Miete prüfen")      # paused: no new opportunity starts
    at.button(key="job_stop").click().run()
    job.join(5)
    at.run()
    result = at.session_state["triage_result"]
    assert not at.exception and "triage_job" not in at.session_state
    assert [i.file for i in result.items] == ["A.txt"] and result.hints == "Miete prüfen"
    assert "6 von 7 Opportunitäten nicht bewertet" in result.notes[0]


def test_buyer_box_fills_the_criteria_and_failure_keeps_them(monkeypatch):
    from deal_screener import buyer_box
    from deal_screener.buyer_box import BoxEntry, BuyerBox

    async def fake(raw, role, settings, client_factory=None):
        if raw == "kaputt":
            raise ValueError("leer")
        return BuyerBox(entries=[BoxEntry(field="Region", value="Süddeutschland", quote=raw)], questions=["Welche Größe?"])

    monkeypatch.setattr(buyer_box, "generate_buyer_box", fake)
    at = _app(monkeypatch)
    assert at.text_area(key="criteria_fo").value == ""      # no invented criteria unless the user enters some
    for raw in ("nur Süddeutschland", "kaputt"):
        at.text_area(key="raw_fo").set_value(raw).run()
        at.button(key="make_box_fo").click().run()
        assert not at.exception
        assert "- Region: Süddeutschland" in at.text_area(key="criteria_fo").value
    assert any("bleiben stehen" in e.value for e in at.error)
    assert any("Eigenkapital pro Investment" in i.value for i in at.info)          # missing fields are named
    assert any("Welche Größe?" in w.value for w in at.info)


def test_buyer_box_needs_the_access_code(monkeypatch):
    at = _app(monkeypatch, code="geheim")
    at.text_area(key="raw_fo").set_value("DACH").run()
    at.button(key="make_box_fo").click().run()
    assert any("Zugangscode" in e.value for e in at.error)


def test_daily_limit_blocks_every_paid_button(monkeypatch):
    from deal_screener.spend import DailyLimit

    DailyLimit(3).add(3.02)
    monkeypatch.setenv("DEAL_SCREENER_DAILY_LIMIT_USD", "3")
    at = _app(monkeypatch)
    _start(_upload(at, ("A.txt", b"Projekt A")))
    assert "triage_job" not in at.session_state
    assert [e.value for e in at.error] == [DailyLimit(3).message()]
    at.text_area(key="raw_fo").set_value("DACH, Maschinenbau")
    [b for b in at.button if b.label == "Generate Buyer Box"][0].click().run()
    assert [e.value for e in at.error] == [DailyLimit(3).message()]
    [t for t in at.text_input if t.label == "Firmen-Website"][0].set_value("https://example.com")
    [b for b in at.button if b.label == "Screen"][0].click().run()
    assert any("Tageslimit erreicht: heute 3,02 von 3,00" in e.value for e in at.error)


def test_page_is_reduced_to_what_the_user_needs(monkeypatch):
    from deal_screener.spend import DailyLimit

    monkeypatch.setenv("DEAL_SCREENER_DAILY_LIMIT_USD", "3")
    monkeypatch.setenv("DEAL_SCREENER_MAX_BUDGET_USD", "0.01")     # an old cap per run must not cut off long documents
    DailyLimit(3).add(2.99)                                        # below the limit: a run may start
    at = _app(monkeypatch)
    hints = at.text_area(key="triage_hints")
    assert hints.label == "Zusätzliche Hinweise" and not hints.placeholder and not hints.help
    assert not at.sidebar.button and not any("Rendite" in e.label for e in at.expander)
    budgets = []

    async def fake_box(raw, role, settings):
        budgets.append(settings.max_budget_usd)
        raise RuntimeError("Test")

    monkeypatch.setattr("deal_screener.buyer_box.generate_buyer_box", fake_box)
    at.text_area(key="raw_fo").set_value("DACH")
    [b for b in at.button if b.label == "Generate Buyer Box"][0].click().run()
    assert budgets == [None] and not any("Tageslimit" in e.value for e in at.error)
