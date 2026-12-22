"""Triage with a fake SDK client: ranking, number check, rendering, CLI, evaluator."""

import json
import sys
from pathlib import Path

from claude_agent_sdk import ResultMessage

from conftest import FakeClient
from deal_screener.config import Settings
from deal_screener.documents import Document
from deal_screener.triage import TriageItem, find_unverified_numbers, rank_items, triage
from deal_screener.triage_render import render_triage_markdown, render_triage_pdf, render_triage_xlsx

SETTINGS = Settings(api_key="k", model="m", max_tool_calls=5, max_tokens=50_000)
ROOT = Path(__file__).resolve().parent.parent


def item(**kw) -> dict:
    base = {"project": "Projekt X", "deal_type": "Direktbeteiligung", "decision_reason": "Solide (S. 1)", "decision": "Prüfen", "score": 3,
            "key_figures": ["Umsatz 42,3 Mio. € (S. 1)"], "valuation": "6,0x EBITDA (S. 1)",
            "pro": "Breite Kundenbasis (S. 1)", "contra": "Preis hoch (S. 1)"}
    return base | kw


def reply(data: dict, turn: int = 1) -> list:
    text = "```json\n" + json.dumps(data, ensure_ascii=False) + "\n```"
    return [ResultMessage(subtype="success", duration_ms=1, duration_api_ms=1, is_error=False,
                          num_turns=1, session_id="s", total_cost_usd=0.02 * turn,   # the SDK reports a running total
                          result=text)]


def factory_for(replies: dict[str, dict]):
    """Answer based on which document is in the prompt."""
    class Client(FakeClient):
        async def query(self, prompt):
            await super().query(prompt)
            # Step 1 names the document; step 2 (verdict) reuses the same document.
            self.name = next((n for n in replies if n in prompt), getattr(self, "name", None))
            self.turns = [reply(replies[self.name], len(self.prompts))]
    return lambda options: Client(options, [])


def test_ranking_is_per_group_then_verdict_then_score():
    items = [TriageItem(**item(project="A", decision="Aussortieren", score=5)),
             TriageItem(**item(project="B", decision="Prüfen", score=4)),
             TriageItem(**item(project="C", decision="Starkes Interesse", score=4)),
             TriageItem(**item(project="S", deal_type="Seed/Venture", decision="Prüfen", score=5)),
             TriageItem(**item(project="W", deal_type="Wachstum", decision="Prüfen", score=2))]
    assert [(i.project, i.rank) for i in rank_items(items)] == [("C", 1), ("B", 2), ("W", 3), ("A", 4), ("S", 1)]


def test_filter_hides_rows_but_keeps_unknown_and_rank():
    from deal_screener.triage import filter_items

    items = rank_items([TriageItem(**item(project="US", country="USA", ticket=60, revenue=70)),
                        TriageItem(**item(project="DE", country="Deutschland", ticket=5, revenue=12)),
                        TriageItem(**item(project="?", country="Deutschland"))])
    before = [(i.project, i.rank, i.score) for i in items]
    assert {i.project for i in filter_items(items, max_ticket=10)} == {"DE", "?"}
    assert {i.project for i in filter_items(items, min_revenue=20)} == {"US", "?"}
    assert [i.project for i in filter_items(items, countries=["USA"])] == ["US"]
    assert filter_items(items) == items and before == [(i.project, i.rank, i.score) for i in items]


def test_english_decimals_are_recognised():
    doc = Document("a.txt", ["ARR is EUR 6.0m, EBITDA is EUR 1.1m. See chapter 7.3."])
    item = TriageItem(project="P", deal_type="Wachstum", decision="Prüfen", key_figures=["ARR 6,0 Mio. €", "EBITDA 1,1 Mio. €"], pro="7,3 Mio. €")
    assert find_unverified_numbers(item, doc) == ["7,3"]


def test_unverified_numbers_flags_invented_values_only():
    doc = Document("t.pdf", ["Umsatz 42,3 Mio. €, EBITDA 7,1 Mio. €, 1.150 Mitarbeiter"])
    good = TriageItem(**item(key_figures=["Umsatz 42,3 Mio. € (S. 1)", "1.150 Mitarbeiter (S. 1)"],
                             valuation="rund 18x berichtetes EBITDA (berechnet)"))
    assert find_unverified_numbers(good, doc) == []
    bad = TriageItem(**item(key_figures=["EBITDA 9,9 Mio. € (S. 1)"], valuation="nicht genannt"))
    assert find_unverified_numbers(bad, doc) == ["9,9"]
    target = TriageItem(**item(key_figures=[], valuation="nicht genannt",
                               return_view="Maßstab 12 % IRR kaum erreichbar"))
    assert find_unverified_numbers(target, doc, computed="Maßstab 12 % IRR") == []


async def test_triage_runs_each_document_and_ranks():
    docs = [Document("A.pdf", ["Teaser A Umsatz 42,3"]), Document("B.pdf", ["Teaser B Umsatz 42,3"]),
            Document("scan.pdf", [""])]
    replies = {"A.pdf": item(project="Alpha", decision="Aussortieren"),
               "B.pdf": item(project="Beta", decision="Starkes Interesse", score=5,
                             investment_case="Lohnt sich. Risiko X. Trotzdem gut.")}
    events = []
    res = await triage(docs, SETTINGS, on_event=events.append,
                       client_factory=factory_for(replies))
    assert [i.project for i in res.items] == ["Beta", "Alpha"]
    assert res.items[0].file == "B.pdf" and round(res.cost_usd, 2) == 0.12   # 2 turns plus the second check per document
    assert res.items[0].returns is not None and not res.items[0].returns.applicable
    assert any("scan.pdf" in e.message for e in events)
    md = render_triage_markdown(res)
    assert "| 1 | **Beta**" in md and "### Direktbeteiligungen" in md and "> Lohnt sich." in md
    assert render_triage_pdf(res).startswith(b"%PDF") and render_triage_xlsx(res)[:2] == b"PK"


async def test_broken_reply_is_listed_as_not_rated_never_as_rejected():
    class Broken(FakeClient):
        async def query(self, prompt):
            await super().query(prompt)
            self.turns = [reply({"oops": 1})]
    res = await triage([Document("X.pdf", ["text"])], SETTINGS,
                       client_factory=lambda o: Broken(o, []))
    assert res.items == [] and "X.pdf" in res.notes[0] and "fehlgeschlagen" in res.notes[0]


def test_evaluator_scores_answer_key_as_pass():
    sys.path.insert(0, str(ROOT / "testdata" / "triage"))
    from evaluate import KEY, evaluate

    files = {p.name[:3]: p.name for p in (ROOT / "testdata" / "triage" / "teaser").glob("*.pdf")}
    assert len(files) == 16 and set(files) == {*KEY["fo"]["keep"], *KEY["fo"]["reject"], *KEY["fo"]["open"]}
    hidden = {"A04": "Ein Kunde 46 %", "A05": "berichtet nur 6 %", "A06": "Hockey-Stick-Plan",
              "A07": "Gründer ist Schlüsselperson", "A11": "Standalone-Kosten fehlen"}
    items = [{"file": name, "decision": "Aussortieren" if code in KEY["fo"]["reject"] else "Prüfen", "rank": 1,
              "decision_reason": "Grund", "contra": hidden.get(code, ""), "warnings": [], "unverified_numbers": []}
             for code, name in files.items()]
    passed, report = evaluate({"items": items, "tokens": 1})
    assert passed, report
    items[0]["decision_reason"] = "Ticket zu groß"
    assert not evaluate({"items": items, "tokens": 1})[0]


def test_prompt_judges_without_an_investor():
    from deal_screener.triage import build_inputs_prompt, build_triage_system_prompt

    system = build_triage_system_prompt()
    assert "Es gibt kein Mandat" in system
    assert "mandat" not in build_inputs_prompt(Document("A.pdf", ["Text"])).lower()


def test_project_label_is_stripped():
    from deal_screener.triage import TriageItem

    item = TriageItem(project="Projektname: Lindenhof", deal_type="Direktbeteiligung", decision="Prüfen", score=3)
    assert item.project == "Lindenhof"
    keep = TriageItem(project="Projekt Alpenblick", deal_type="Direktbeteiligung", decision="Prüfen", score=3)
    assert keep.project == "Projekt Alpenblick"


def test_example_triage_pdf_has_at_most_two_pages():
    import io
    from pathlib import Path

    from pypdf import PdfReader

    from deal_screener.triage import result_from_json
    from deal_screener.triage_render import render_triage_pdf

    example = Path(__file__).resolve().parent.parent / "examples" / "triage" / "beispiel.json"
    pdf = PdfReader(io.BytesIO(render_triage_pdf(result_from_json(example.read_text(encoding="utf-8")))))
    assert len(pdf.pages) <= 2
    first, text = pdf.pages[0].extract_text(), " ".join(p.extract_text() for p in pdf.pages)
    assert text.index("Stadtquartier") < text.index("Nicht weiterverfolgen (")   # keepers first
    assert not first.rstrip().endswith("Sonstiges")   # no group title alone at the page end
    assert "Preisgrenze für 12 %" in first and "Nicht weiterverfolgen" in text and "Projektname:" not in text


def test_fund_gets_self_reported_note():
    from deal_screener.triage import TriageItem
    from deal_screener.triage_render import returns_line

    fund = TriageItem(project="Fonds III", deal_type="Fonds", decision="Prüfen", score=3)
    assert "Selbstauskunft" in returns_line(fund)


def _scored_item(**kw):
    from deal_screener.triage import CriterionScore, ScoreCard, TriageItem

    base = dict(project="X", deal_type="Direktbeteiligung", decision="Prüfen", scores=ScoreCard(quality=CriterionScore(value=4, reason="q"),
                                                    risk=CriterionScore(value=3, reason="r"),
                                                    data=CriterionScore(value=5, reason="d")))
    base.update(kw)
    return TriageItem(**base)


def test_scorecard_uses_code_for_price():
    from deal_screener.returns import DealInputs, compute_returns
    from deal_screener.triage import apply_scorecard

    item = _scored_item()
    item.returns = compute_returns(DealInputs(enterprise_value=49, ebitda=2.6, ebitda_history=[1.9, 2.3, 2.6],
                                              stake=0.35), 0, target_irr=0.12)   # 18.8x asked, limit ~11.9x
    apply_scorecard(item)
    assert item.scores.price.value == 1 and item.scores.price.source == "Code"   # 37 % above the limit
    assert item.score == round((4 + 1 + 3 + 5) / 4, 1)


def test_weak_quality_or_risk_caps_total():
    from deal_screener.triage import CriterionScore, apply_scorecard

    item = _scored_item()
    item.scores.risk = CriterionScore(value=1, reason="r")
    apply_scorecard(item)
    assert item.score == 2.0          # mean would be (4+1+5)/3 = 3.3


def test_price_bands():
    from deal_screener.returns import ReturnCase, ReturnResult
    from deal_screener.triage import price_score

    def res(limit, asked=8.0):
        return ReturnResult(applicable=True, entry_multiple=asked, target_irr=0.12, max_entry_multiple=limit,
                            base=ReturnCase(growth=0.0, moic=1.5, irr=0.1))

    assert [price_score(res(x)).value for x in (10.0, 9.0, 8.0, 6.5, 5.0)] == [5, 4, 3, 2, 1]
    assert price_score(res(None)).value == 1
    assert price_score(ReturnResult(applicable=False)) is None


def test_model_score_kept_without_model_criteria():
    from deal_screener.triage import TriageItem, apply_scorecard

    item = TriageItem(project="X", deal_type="Fonds", decision="Prüfen",
                      score=3)
    apply_scorecard(item)
    assert item.score == 3


def test_unverified_numbers_accept_teur_to_millions():
    from deal_screener.documents import Document
    from deal_screener.triage import TriageItem, find_unverified_numbers

    doc = Document(name="p.pdf", pages=["Umsatzerlöse TEUR 160.242, EBITDA TEUR 12.517"])
    item = TriageItem(project="X", deal_type="Direktbeteiligung", decision="Prüfen", key_figures=["Umsatz 160,2 Mio. € (S. 1)", "EBITDA 12,5 Mio. € (S. 1)",
                                                      "Marge 99,9 % (S. 1)"])
    assert find_unverified_numbers(item, doc) == ["99,9"]


def _prose_item(**kw):
    return TriageItem(project="X", deal_type="Direktbeteiligung", decision="Prüfen", **kw)


def test_unverified_numbers_cover_pro_contra_warnings_and_case():
    from deal_screener.documents import Document

    doc = Document(name="p.pdf", pages=["Marge 16 %, Umsatz 20 Mio. €, fällig am 30.06.2028"])
    item = _prose_item(pro="Marge 16 % (S. 1, 14)", contra="Kunde mit 46 % Anteil (S. 1)",
                       warnings=["Fällig 2028 (S. 54–55), Schulden 77,7 Mio. €"], investment_case="Umsatz 21,5 Mio. €.")
    assert find_unverified_numbers(item, doc) == ["46", "77,7", "21,5"]


def test_calculated_excuses_only_its_own_clause():
    from deal_screener.documents import Document

    doc = Document(name="p.pdf", pages=["Umsatz 20 Mio. €"])
    item = _prose_item(contra="Multiple 7,7x bei 9,7 Mio. € (berechnet), Schulden 88,8 Mio. €",
                       warnings=["Quote hoch (rund 71 %, berechnet)"])
    assert find_unverified_numbers(item, doc) == ["88,8"]


def test_bare_integer_does_not_back_a_decimal_amount():
    from deal_screener.documents import Document

    item = _prose_item(warnings=["Umtausch alter Anleihen (22,0 Mio. €)"])
    assert find_unverified_numbers(item, Document(name="p", pages=["2.2 Risiken, am 22. Mai 2026"])) == ["22,0"]
    assert find_unverified_numbers(item, Document(name="p", pages=["Anleihen von 22 Mio. €"])) == []
    assert find_unverified_numbers(item, Document(name="p", pages=["Anleihen TEUR 22.004"])) == []


def test_number_flags_are_visible_in_pdf():
    import io

    from pypdf import PdfReader

    from deal_screener.triage import TriageResult
    from deal_screener.triage_render import render_triage_pdf

    item = _prose_item(rank=1, unverified_numbers=["22,0"])
    text = PdfReader(io.BytesIO(render_triage_pdf(TriageResult(items=[item])))).pages[0].extract_text()
    assert "nicht im Dokument gefunden" in text and "X 22,0" in text


async def test_criteria_are_compared_after_the_verdict_and_change_nothing():
    prompts = []

    class Client(FakeClient):
        async def query(self, prompt):
            await super().query(prompt)
            prompts.append(prompt)
            done = "<kriterien>" in prompt
            self.turns = [reply({"criteria": [
                {"name": "Region", "status": "nicht erfüllt", "note": "Sitz in Ohio (S. 1)"},
                {"name": "Größe", "status": "erfüllt", "note": "Umsatz 42,3 Mio. (S. 1)"}]} if done else item())]

    docs = [Document("A.pdf", ["Teaser Umsatz 42,3 Mio. Kaufpreis 6,0x"])]
    make = lambda o: Client(o, [])   # noqa: E731
    with_c = await triage(docs, SETTINGS, client_factory=make, criteria="Region: nur DACH")
    assert ["DACH" in p for p in prompts] == [False, False, True, False]   # unseen until the verdict is fixed
    without = await triage(docs, SETTINGS, client_factory=make)
    a, b = with_c.items[0], without.items[0]
    assert (a.decision, a.score, a.rank) == (b.decision, b.score, b.rank) and not b.criteria_checks
    assert "1 von 2 erfüllt; nicht erfüllt: Region" in render_triage_markdown(with_c)


async def test_failed_criteria_step_keeps_the_verdict():
    class Client(FakeClient):
        async def query(self, prompt):
            await super().query(prompt)
            self.turns = [reply({"oops": 1} if "<kriterien>" in prompt else item())]
    res = await triage([Document("A.pdf", ["x"])], SETTINGS, client_factory=lambda o: Client(o, []), criteria="Region: DACH")
    assert res.items[0].decision == "Prüfen" and not res.items[0].error and not res.items[0].criteria_checks


def test_roles_change_the_view_not_the_deal_types():
    from deal_screener.roles import ROLES
    from deal_screener.triage import build_triage_system_prompt

    fo, pe = (build_triage_system_prompt(ROLES[k]) for k in ("fo", "pe"))
    assert "Kapitalerhalt" in fo and "12 % pro Jahr" in fo and "20 % pro Jahr" in pe
    assert all("schließt keinen Deal-Typ aus" in x for x in (fo, pe))
    assert all(r.example_criteria() for r in ROLES.values())


async def test_hints_reach_the_verdict_turn_and_are_answered():
    from deal_screener.triage import build_hints_block

    clients = []

    class Client(FakeClient):
        async def query(self, prompt):
            await super().query(prompt)
            self.turns = [reply(item(hint_notes=["Miete steht nicht im Dokument"]))]

    def make(options):
        clients.append(Client(options, []))
        return clients[-1]

    res = await triage([Document("A.pdf", ["x"])], SETTINGS, client_factory=make, hints="Miete prüfen", second_check=False)
    assert "Miete prüfen" not in clients[0].prompts[0] and "Miete prüfen" in clients[0].prompts[1]
    assert res.items[0].hint_notes == ["Miete steht nicht im Dokument"]
    assert "Ihr Hinweis" in render_triage_markdown(res) and "Miete prüfen" in render_triage_markdown(res)
    assert render_triage_pdf(res).startswith(b"%PDF") and build_hints_block("  ") == ""


async def test_one_crash_does_not_lose_the_finished_opportunities(monkeypatch):
    from deal_screener import triage as t

    async def one(doc, *args):
        if doc.name == "B":
            raise RuntimeError("kaputt")
        return TriageItem(**item(file=doc.name)), t.Budget(1, 1), 0.1

    monkeypatch.setattr(t, "triage_one", one)
    res = await triage([Document("A", ["x"]), Document("B", ["x"])], SETTINGS, client_factory=object)
    assert [i.file for i in res.items] == ["A"] and "kaputt" in res.notes[0]
