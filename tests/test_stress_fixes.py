"""Fixes that came out of the stress test (testdata/stress)."""

from email.message import EmailMessage

import pytest

from deal_screener.documents import DocumentError, read_document
from deal_screener.returns import DealInputs
from deal_screener.triage import CriterionScore, ScoreCard, TriageItem, TriageResult, mark_duplicates, verdict_of
from deal_screener.triage_render import render_triage_markdown, render_triage_pdf, render_triage_xlsx


def card(quality, price, risk, data=3) -> ScoreCard:
    make = lambda v: None if v is None else CriterionScore(value=v)
    return ScoreCard(quality=make(quality), price=make(price), risk=make(risk), data=make(data))


@pytest.mark.parametrize("q,p,r,want", [
    (4, 4, 3, "Starkes Interesse"), (4, 3, 3, "Prüfen"),        # 3.5 against 3.2
    (5, 1, 4, "Prüfen"),                                        # a high price alone never rejects
    (2, 2, 3, "Aussortieren"), (2, 4, 3, "Prüfen"), (1, 5, 5, "Aussortieren"), (5, 5, 1, "Aussortieren"),
    (4, None, 4, "Prüfen"),                                     # no price: not yet strong
])
def test_equal_scores_get_equal_verdicts(q, p, r, want):
    c = card(q, p, r)
    assert verdict_of(c, c.total()) == want
    assert verdict_of(card(None, 3, 3), 3.0) is None


def item(file, revenue, history) -> TriageItem:
    return TriageItem(file=file, project=file, deal_type="Direktbeteiligung", decision="Prüfen", revenue=revenue,
                      deal_inputs=DealInputs(ebitda_history=history))


def test_duplicates_are_marked_and_shown():
    items = [item("a.pdf", 42.3, [6.4, 6.8]), item("b.docx", 42.3, [6.4, 6.8]), item("c.pdf", 42.3, [6.4, 6.9]),
             item("d.pdf", None, []), item("e.pdf", None, [])]
    mark_duplicates(items)
    assert [i.duplicate_of for i in items] == [["b.docx"], ["a.pdf"], [], [], []]
    res = TriageResult(items=items, notes=["x.pdf: beschädigt"])
    assert "dieselbe Opportunity wie b.docx" in render_triage_markdown(res) and "x.pdf: beschädigt" in render_triage_markdown(res)
    assert render_triage_pdf(res).startswith(b"%PDF") and render_triage_xlsx(res)[:2] == b"PK"


def test_eml_reads_body_and_attachments_and_names_unreadable_ones():
    m = EmailMessage()
    m["Subject"] = "Projekt X"
    m.set_content("Teaser anbei.")
    m.add_attachment(b"Umsatz 12 Mio.", maintype="text", subtype="plain", filename="teaser.txt")
    m.add_attachment(b"kaputt", maintype="application", subtype="pdf", filename="defekt.pdf")
    m.add_attachment(b"logo", maintype="image", subtype="png", filename="logo.png")
    doc = read_document("mail.eml", bytes(m))
    assert len(doc.pages) == 2 and "Teaser anbei" in doc.pages[0] and "Umsatz 12 Mio." in doc.pages[1]
    assert "defekt.pdf" in doc.pages[0] and "logo" not in doc.pages[0]


def test_password_pdf_says_so():
    import io

    from pypdf import PdfWriter
    w = PdfWriter()
    w.add_blank_page(100, 100)
    w.encrypt("geheim", algorithm="RC4-128")
    buf = io.BytesIO()
    w.write(buf)
    with pytest.raises(DocumentError, match="Passwort"):
        read_document("p.pdf", buf.getvalue())
