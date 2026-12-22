"""Uploaded documents, document sources and the red-flag search check."""

import datetime as dt
import json

import pytest
from reportlab.pdfgen import canvas

from conftest import FakeClient
from deal_screener.agent import screen
from deal_screener.config import Settings
from deal_screener.documents import (Document, DocumentError, format_documents, limit_total,
                                     read_document)
from deal_screener.models import NOT_CHECKED, NOTHING_FOUND, Memo, Source
from deal_screener.parsing import parse_memo, verify_red_flag_searches
from deal_screener.render_md import render_markdown
from deal_screener.render_pdf import render_pdf

SETTINGS = Settings(api_key="k", model="m", max_tool_calls=5, max_tokens=50_000)


def make_pdf(pages: list[str]) -> bytes:
    import io
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    for text in pages:
        c.drawString(72, 720, text)
        c.showPage()
    c.save()
    return buf.getvalue()


def test_read_pdf_page_by_page():
    doc = read_document("abschluss.pdf", make_pdf(["Umsatz 2024: 80 Mio", "EBIT 2024: 6 Mio"]))
    assert len(doc.pages) == 2 and "EBIT" in doc.pages[1] and not doc.truncated


def test_read_text_and_reject_unknown_types():
    assert read_document("notes.md", "Teaser".encode()).pages == ["Teaser"]
    with pytest.raises(DocumentError):
        read_document("deck.pptx", b"x")
    with pytest.raises(DocumentError):
        read_document("broken.pdf", b"not a pdf")


def test_size_limits_truncate():
    doc = read_document("big.txt", ("x" * 150_000).encode())
    assert doc.chars == 120_000 and doc.truncated
    docs = limit_total([Document("a", ["y" * 60]), Document("b", ["z" * 60])], limit=100)
    assert docs[1].chars == 40 and docs[1].truncated


def test_repeated_header_lines_are_stripped():
    from deal_screener.documents import strip_repeated_lines
    pages = [f"– Seite {i} von 4 –\nAuszug aus dem Unternehmensregister\nInhalt {i}" for i in range(1, 5)]
    assert strip_repeated_lines(pages) == ["Inhalt 1", "Inhalt 2", "Inhalt 3", "Inhalt 4"]


def test_format_documents_labels_ids_and_pages():
    text = format_documents([Document("JA 2024.pdf", ["Bilanz", "GuV"])])
    assert '<dokument id="D1" name="JA 2024.pdf">' in text and "--- D1, Seite 2 ---\nGuV" in text


def test_source_needs_url_or_document():
    with pytest.raises(ValueError):
        Source(id=1, title="nichts")
    assert Source(id=1, title="JA", document="D1", page="4").is_document


def with_doc_source(memo_dict, doc_id="D1"):
    memo_dict["sources"].append({"id": 3, "title": "Jahresabschluss 2024", "document": doc_id, "page": "4"})
    memo_dict["key_facts"][0]["sources"] = [3]
    return memo_dict


def test_unknown_document_sources_are_dropped(memo_dict):
    text = json.dumps(with_doc_source(memo_dict, "D7"))
    memo, _ = parse_memo(text, allowed_documents={"D1"})
    assert not any(s.is_document for s in memo.sources)
    memo, _ = parse_memo(text)  # no uploads: no document may be cited
    assert not any(s.is_document for s in memo.sources)


def test_document_sources_render_without_link(memo_dict):
    memo, _ = parse_memo(json.dumps(with_doc_source(memo_dict)), allowed_documents={"D1"})
    md = render_markdown(memo)
    assert "Jahresabschluss 2024 (D1, S. 4, hochgeladenes Dokument)" in md
    assert render_pdf(memo).startswith(b"%PDF")


def test_nothing_found_requires_a_matching_search(memo_dict):
    memo = Memo.model_validate(memo_dict)
    memo.research_log = ["Suche: Acme Werkzeugbau Umsatz", "Lese: https://acme.example"]
    assert verify_red_flag_searches(memo) == ["Rechtsstreit / Klagen"]
    assert memo.red_flags[0].status == NOT_CHECKED

    memo = Memo.model_validate(memo_dict)
    memo.research_log = ["Suche: Acme Werkzeugbau Klage Gericht"]
    assert verify_red_flag_searches(memo) == [] and memo.red_flags[0].status == NOTHING_FOUND


async def test_screen_passes_documents_into_prompt(memo_dict):
    from claude_agent_sdk import ResultMessage
    text = json.dumps(with_doc_source(memo_dict))
    turns = [[ResultMessage(subtype="success", duration_ms=1, duration_api_ms=1, is_error=False,
                            num_turns=1, session_id="s", result=text)]]
    holder, events = {}, []

    def factory(options):
        holder["c"] = FakeClient(options, turns)
        return holder["c"]

    docs = [Document("scan.pdf", [""]), Document("JA 2024.pdf", ["Umsatz 80 Mio"])]
    res = await screen("acme.example", settings=SETTINGS, on_event=events.append,
                       client_factory=factory, today=dt.date(2026, 11, 4), documents=docs)
    prompt = holder["c"].prompts[0]
    assert 'id="D1" name="JA 2024.pdf"' in prompt and "scan.pdf" not in prompt
    assert any("scan.pdf" in e.message for e in events)
    assert any(s.is_document for s in res.memo.sources)


def test_office_formats_are_read():
    import io

    import docx
    from openpyxl import Workbook
    from pptx import Presentation
    from pptx.util import Inches

    wb = Workbook()
    wb.active.title = "GuV"
    wb.active.append(["Kennzahl", 2024, 2025])
    wb.active.append(["Umsatz", 40.6, 42.3])
    buf = io.BytesIO(); wb.save(buf)
    xlsx = read_document("bwa.xlsx", buf.getvalue())
    assert xlsx.pages[0].startswith("Tabellenblatt: GuV") and "Umsatz | 40.6 | 42.3" in xlsx.pages[0]

    d = docx.Document()
    d.add_paragraph("Information Memorandum Projekt X")
    t = d.add_table(rows=1, cols=2)
    t.rows[0].cells[0].text, t.rows[0].cells[1].text = "EBITDA", "7,1 Mio. €"
    buf = io.BytesIO(); d.save(buf)
    word = read_document("im.docx", buf.getvalue())
    assert "Information Memorandum" in word.pages[0] and "EBITDA | 7,1 Mio. €" in word.pages[0]

    prs = Presentation()
    for title in ("Projekt X", "Kennzahlen"):
        slide = prs.slides.add_slide(prs.slide_layouts[5])
        slide.shapes.title.text = title
    slide.shapes.add_textbox(Inches(1), Inches(2), Inches(4), Inches(1)).text_frame.text = "Marge 16,8 %"
    buf = io.BytesIO(); prs.save(buf)
    deck = read_document("deck.pptx", buf.getvalue())
    assert len(deck.pages) == 2 and "Marge 16,8 %" in deck.pages[1]

    with pytest.raises(DocumentError):
        read_document("alt.doc", b"x")


def test_truncate_keeps_financial_pages_at_the_end():
    from deal_screener.documents import Document, _truncate

    filler = ["Risikofaktor " + "x" * 990 for _ in range(30)]
    guv = "Gewinn- und Verlustrechnung Umsatzerlöse 12.345 EBITDA 2.100 Jahresüberschuss 900 " + "1 234 " * 50
    doc = _truncate(Document(name="p.pdf", pages=filler + [guv]), 10_000)
    assert doc.truncated and doc.chars <= 10_000
    assert doc.pages[-1] == guv                 # statement at page 31 kept, page number unchanged
    assert len(doc.pages) == 31 and doc.pages[0] == filler[0]


def test_truncate_single_huge_page():
    from deal_screener.documents import Document, _truncate

    doc = _truncate(Document(name="a.txt", pages=["y" * 500]), 100)
    assert doc.chars == 100 and doc.truncated
