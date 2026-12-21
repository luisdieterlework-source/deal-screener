import json

import pytest

from deal_screener.parsing import MemoParseError, audit_citations, extract_json, parse_memo
from deal_screener.models import RED_FLAG_CATEGORIES, Memo


def test_extracts_fenced_json(memo_json_text):
    data = extract_json(memo_json_text)
    assert data["company_name"] == "Acme Werkzeugbau"


def test_prefers_last_valid_fenced_block(memo_dict):
    text = '```json\n{"draft": true}\n```\nrevised:\n```json\n' + json.dumps(memo_dict) + "\n```"
    assert extract_json(text)["company_name"] == "Acme Werkzeugbau"


def test_extracts_unfenced_json_with_braces_in_strings(memo_dict):
    memo_dict["one_liner"] = "Uses {curly} braces in text"
    data = extract_json("Sure! " + json.dumps(memo_dict) + " Hope this helps.")
    assert data["one_liner"] == "Uses {curly} braces in text"


@pytest.mark.parametrize("text", ["no json here", "```json\n{not valid}\n```", "{ unbalanced"])
def test_raises_on_garbage(text):
    with pytest.raises(MemoParseError):
        extract_json(text)


def test_schema_errors_are_parse_errors(memo_dict):
    del memo_dict["verdict"]
    with pytest.raises(MemoParseError, match="schema"):
        parse_memo(json.dumps(memo_dict))


def test_rejects_non_http_source_urls(memo_dict):
    memo_dict["sources"][0]["url"] = "javascript:alert(1)"
    with pytest.raises(MemoParseError):
        parse_memo(json.dumps(memo_dict))


def test_audit_removes_dangling_citations(memo_dict):
    memo_dict["business"][0]["sources"] = [1, 99]
    memo, report = parse_memo(json.dumps(memo_dict))
    assert memo.business[0].sources == [1]
    assert any("99" in d for d in report.dangling)


def test_audit_flags_uncited_claims_but_not_unknowns(memo_dict):
    memo, report = parse_memo(json.dumps(memo_dict))
    assert "thesis" in report.uncited                     # factual claim, no source
    assert "key_facts.Mitarbeiter" not in report.uncited  # "unbekannt" is allowed without source


def test_audit_reports_unused_sources(memo_dict):
    memo_dict["sources"].append({"id": 3, "title": "Unused", "url": "https://x.example"})
    _, report = parse_memo(json.dumps(memo_dict))
    assert report.unused_sources == [3]


def test_duplicate_source_ids_rejected(memo_dict):
    memo_dict["sources"][1]["id"] = 1
    with pytest.raises(MemoParseError):
        parse_memo(json.dumps(memo_dict))


def test_red_flag_found_without_source_is_removed(memo_dict):
    memo_dict["red_flags"][1]["sources"] = []
    memo, report = parse_memo(json.dumps(memo_dict))
    flag = next(f for f in memo.red_flags if f.category == "Stellenabbau / Werksschließung")
    assert flag.status == "nicht geprüft" and flag.finding == ""
    assert report.removed_red_flags == ["Stellenabbau / Werksschließung"]


def test_red_flag_categories_normalised(memo_dict):
    memo, _ = parse_memo(json.dumps(memo_dict))
    assert [f.category for f in memo.red_flags] == list(RED_FLAG_CATEGORIES)
    assert memo.red_flags[1].status == "nicht geprüft"  # missing category filled in


def test_invalid_decision_rejected(memo_dict):
    memo_dict["verdict"]["decision"] = "Kaufen!"
    with pytest.raises(MemoParseError):
        parse_memo(json.dumps(memo_dict))


def test_example_memos_are_valid_and_fully_linked():
    from conftest import EXAMPLES

    for path in EXAMPLES.glob("*.json"):
        memo = Memo.model_validate_json(path.read_text())
        report = audit_citations(memo)
        assert not report.dangling, path
        assert not report.removed_red_flags, path


def test_unused_sources_dropped_and_ids_renumbered(memo_dict):
    memo_dict["sources"] = [
        {"id": 3, "title": "Website", "url": "https://acme.example"},
        {"id": 7, "title": "Presse", "url": "https://news.example/acme"},
        {"id": 9, "title": "Unbenutzt", "url": "https://x.example"},
    ]
    blob = json.dumps(memo_dict).replace('"sources": [1]', '"sources": [3]').replace('"sources": [2]', '"sources": [7]')
    memo, _ = parse_memo(blob)
    assert [s.id for s in memo.sources] == [1, 2]
    assert memo.business[0].sources == [1] and memo.competitors[0].sources == [2]
