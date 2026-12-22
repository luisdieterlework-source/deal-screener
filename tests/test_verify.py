"""Second checker: quote lookup, status rules, effect on the item."""

import json

from claude_agent_sdk import ResultMessage

from conftest import FakeClient
from deal_screener.config import Settings
from deal_screener.documents import Document
from deal_screener.triage import TriageItem, apply_claim_checks, claims_of, verdict_doubt
from deal_screener.triage_render import check_findings, check_line, render_triage_pdf
from deal_screener.verify import CHECK_SYSTEM, check_claims, cited_pages, find_quote, parse_checks

DOC = Document("t.pdf", ["Umsatz\n42,3\nMio. €. Der Rahmenvertrag läuft bis\nEnde 2027.",
                         "EBITDA-Marge\n12,7 %\n12,9 %\n13,1 %"])
SETTINGS = Settings(api_key="k", model="m", max_tool_calls=5, max_tokens=50_000)


def answer(*checks) -> str:
    return "```json\n" + json.dumps({"checks": list(checks)}, ensure_ascii=False) + "\n```"


def test_quotes_are_found_across_line_breaks_and_table_gaps():
    assert find_quote("Rahmenvertrag läuft bis Ende 2027", DOC) == [1]
    assert find_quote("EBITDA-Marge 12,7 % 13,1 %", DOC) == [2]
    assert find_quote("Rahmenvertrag läuft bis Ende 2029", DOC) == []
    assert find_quote("EBITDA-Marge 13,1 % 12,7 %", DOC) == []      # wrong order
    assert cited_pages("x (S. 3, 5-7) und S. 9") == {3, 5, 6, 7, 9}


def test_status_rules():
    claims = [("Warnung", "Vertrag endet 2026 (S. 1)."), ("Warnung", "Marge steigt (S. 1)."),
              ("Warnung", "Klage läuft (S. 1)."), ("Warnung", "vergessen")]
    out = parse_checks(answer(
        {"id": 1, "status": "falsch", "note": "Ende 2027", "quotes": ["läuft bis Ende 2027"]},
        {"id": 2, "status": "belegt", "note": "", "quotes": ["12,7 % 12,9 % 13,1 %"]},
        {"id": 3, "status": "falsch", "note": "Klage gewonnen", "quotes": ["Die Klage wurde gewonnen"]}), claims, DOC)
    assert out[0].status == "falsch" and out[0].pages == [1]
    assert out[1].status == "ungenau" and "S. 2" in out[1].note            # right fact, wrong page
    assert out[2].status == "ungenau" and "Gegenbeleg nicht gefunden" in out[2].note   # invented quote drops nothing
    assert out[3].status == "nicht geprüft"


def test_refuted_warning_stays_with_the_objection_and_verdict_is_flagged():
    item = TriageItem(project="X", deal_type="Wachstum", decision="Prüfen", score=3, contra="Marge fällt.",
                      warnings=["Vertrag endet 2026.", "Kein Beirat."])
    checks = parse_checks(answer({"id": 1, "status": "falsch", "note": "Marge steigt", "quotes": []},
                                 {"id": 2, "status": "falsch", "note": "Ende 2027", "quotes": []},
                                 {"id": 3, "status": "belegt", "quotes": []}), claims_of(item), DOC)
    apply_claim_checks(item, checks)
    assert item.warnings == ["Kein Beirat.", "Vertrag endet 2026. [Prüfer widerspricht: Ende 2027]"]
    assert item.contra == "Marge fällt. [Prüfer widerspricht: Marge steigt]"
    assert (item.decision, item.score) == ("Prüfen", 3) and len(verdict_doubt(item)) == 1
    assert "1 Warnung(en) bestritten" in check_line(item) and "selbst prüfen" in check_line(item)
    assert any("Vertrag endet 2026" in x and "bestritten" in x for x in check_findings(item))

    from deal_screener.triage import TriageResult
    assert render_triage_pdf(TriageResult(items=[item])).startswith(b"%PDF")


async def test_checker_runs_fresh_without_tools_and_survives_garbage():
    seen = []

    class Client(FakeClient):
        async def query(self, prompt):
            await super().query(prompt)
            self.turns = [[ResultMessage(subtype="success", duration_ms=1, duration_api_ms=1, is_error=False,
                                         num_turns=1, session_id="s", total_cost_usd=0.01 * len(self.prompts), result="kein JSON")]]

    def factory(options):
        seen.append(options)
        return Client(options, [])

    checks, _b, cost, error = await check_claims(DOC, [("Warnung", "x")], SETTINGS, factory)
    assert checks == [] and error == "MemoParseError" and round(cost, 2) == 0.02
    assert seen[0].tools == [] and seen[0].allowed_tools == [] and seen[0].system_prompt == CHECK_SYSTEM
