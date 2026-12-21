from deal_screener.models import RED_FLAG_CATEGORIES, Memo
from deal_screener.render_md import esc, render_markdown
from deal_screener.render_pdf import count_pages, render_pdf


def md(memo_dict):
    return render_markdown(Memo.model_validate(memo_dict))


def test_markdown_has_verdict_and_all_sections(memo_dict):
    out = md(memo_dict)
    assert "## Urteil: 🟡 Prüfen" in out
    for heading in [
        "## 1. Kennzahlen", "## 2. Geschäftsmodell", "## 3. Eigentümer", "## 4. Wettbewerb",
        "## 5. Investment-These", "## 6. Red Flags", "## 7. IC-Simulation", "## 8. Fragen",
        "## 9. Mögliche Käufer", "## 10. Quellen",
    ]:
        assert heading in out


def test_citations_link_to_source_urls(memo_dict):
    out = md(memo_dict)
    assert "[[2]](https://news.example/acme)" in out
    assert "1. [Acme Website](https://acme.example)" in out


def test_uncited_claims_flagged_unknown_facts_not(memo_dict):
    out = md(memo_dict)
    assert "Buy-and-Build in einem fragmentierten Markt. *(unbelegt)*" in out
    assert "| **Mitarbeiter** | unbekannt |" in out


def test_all_red_flag_categories_shown_with_status(memo_dict):
    out = md(memo_dict)
    for cat in RED_FLAG_CATEGORIES:
        assert cat in out
    assert "🔴 gefunden" in out and "🟢 gesucht, nichts gefunden" in out and "⚪ nicht geprüft" in out


def test_ic_simulation_and_scores_rendered(memo_dict):
    out = md(memo_dict)
    assert "**Langfrist-Family-Office: Nur unter Bedingungen.**" in out
    assert "**Bedingung:** Management bleibt 3 Jahre" in out
    assert "●●●●○ 4/5" in out


def test_research_log_rendered(memo_dict):
    memo_dict["research_log"] = ["Suche: acme umsatz", "Lese: https://acme.example"]
    assert "Recherche-Protokoll (2 Schritte)" in md(memo_dict)


def test_dollar_signs_escaped_for_markdown_math(memo_dict):
    assert r"\$2k" in md(memo_dict)
    assert esc(r"\$5") == r"\$5"  # idempotent


def test_table_cells_cannot_break_on_pipes(memo_dict):
    memo_dict["competitors"][0]["note"] = "SMB | Enterprise"
    assert "SMB / Enterprise" in md(memo_dict)


def test_pdf_renders_is_deterministic_and_short(memo_dict):
    memo = Memo.model_validate(memo_dict)
    pdf = render_pdf(memo)
    assert pdf.startswith(b"%PDF") and pdf == render_pdf(memo)
    assert count_pages(pdf) == 1


def test_pdf_escapes_markup(memo_dict):
    memo_dict["business"][0]["text"] = "Margen <b>& Co</b> unklar"
    assert render_pdf(Memo.model_validate(memo_dict)).startswith(b"%PDF")
