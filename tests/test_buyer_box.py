"""Buyer box: evidence rule, missing fields, rendering, repair turn, CLI robustness."""

import json

import pytest
from claude_agent_sdk import ResultMessage

from conftest import FakeClient
from deal_screener import cli
from deal_screener.buyer_box import generate_buyer_box, parse_box
from deal_screener.config import Settings
from deal_screener.parsing import MemoParseError
from deal_screener.roles import FAMILY_OFFICE
from deal_screener.triage import TriageResult

SETTINGS = Settings(api_key="k", model="m", max_tool_calls=5, max_tokens=50_000)
RAW = "Wir suchen Maschinenbauer in\nSüddeutschland. Keine Immobilien, kein Krypto."


def reply(*entries, questions=()) -> str:
    keys = ("group", "field", "value", "quote")
    return "```json\n" + json.dumps({"entries": [dict(zip(keys, e)) for e in entries], "questions": list(questions)}) + "\n```"


GOOD = reply(("Allgemein", "Region", "Süddeutschland", "Maschinenbauer in Süddeutschland"),
             ("Allgemein", "Größe", "Umsatz 10–50 Mio. €", "Umsatz 10 bis 50 Mio"),       # invented
             ("Allgemein", "Haltedauer", "nicht angegeben", "Wir suchen"),
             ("Nicht gewünscht", "Tabus", "Immobilien, Krypto", "Keine Immobilien, kein Krypto"))


def test_entries_without_evidence_are_not_taken_over():
    box = parse_box(GOOD, RAW)
    assert [e.field for e in box.entries] == ["Region", "Ausschlüsse"]
    assert [e.field for e in box.rejected] == ["Größe"]
    assert "Größe" in box.missing and "Haltedauer" in box.missing and "Region" not in box.missing
    text = box.to_markdown("Family Office")
    assert "- Region: Süddeutschland" in text and "## Nicht gewünscht\n- Immobilien, Krypto" in text
    assert "10–50" not in text and "nicht angegeben" not in text


async def test_run_repairs_once_and_uses_no_tools():
    seen = []

    def factory(options, answers=("kein JSON", GOOD)):
        client = FakeClient(options, [[ResultMessage(subtype="success", duration_ms=1, duration_api_ms=1, is_error=False,
                                                     num_turns=1, session_id="s", total_cost_usd=0.01 * n, result=a)]
                                      for n, a in enumerate(answers, 1)])
        seen.append(client)
        return client

    box = await generate_buyer_box(RAW, FAMILY_OFFICE, SETTINGS, factory)
    assert len(box.entries) == 2 and round(box.cost_usd, 2) == 0.02
    assert seen[0].options.tools == [] and len(seen[0].prompts) == 2
    with pytest.raises(MemoParseError):
        await generate_buyer_box("  ", FAMILY_OFFICE, SETTINGS, factory)


def test_one_broken_file_does_not_stop_the_triage(monkeypatch, tmp_path, capsys):
    (tmp_path / "gut.txt").write_text("Umsatz 5 Mio.")
    (tmp_path / "kaputt.pdf").write_bytes(b"kein PDF")
    got = []

    async def fake(docs, settings, **kw):
        got.extend(d.name for d in docs)
        return TriageResult(items=[])

    monkeypatch.setenv("ANTHROPIC_API_KEY", "k")
    monkeypatch.setattr("deal_screener.triage.triage", fake)
    out = tmp_path / "out"
    assert cli.main(["triage", str(tmp_path / "gut.txt"), str(tmp_path / "kaputt.pdf"), "--out", str(out)]) == 0
    assert got == ["gut.txt"] and "kaputt.pdf" in (out / "triage.json").read_text() and "kaputt.pdf" in capsys.readouterr().err
