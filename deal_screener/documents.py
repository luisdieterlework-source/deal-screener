"""User-supplied documents (annual accounts, teaser, IM): extract text page by page for the agent."""

from __future__ import annotations

import io
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

MAX_DOC_CHARS = 120_000     # per document: a full annual report with management report fits
MAX_TOTAL_CHARS = 160_000   # all documents together (~45k tokens, cached after the first turn)

RECOMMENDED_DOCUMENTS = (
    "Jahresabschluss (Bilanz, GuV, Anhang, Lagebericht), z. B. aus dem Unternehmensregister",
    "Teaser oder Information Memorandum des M&A-Beraters",
    "Pitch-Deck oder Unternehmenspräsentation",
    "BWA / aktuelle Zahlen (laufendes Geschäftsjahr)",
    "Handelsregisterauszug oder Gesellschafterliste",
)


PAGE_COUNTER = re.compile(r"Seite \d+ von \d+")


class DocumentError(ValueError):
    """Raised when a document cannot be read."""


@dataclass
class Document:
    """One uploaded document, split into pages of text."""

    name: str
    pages: list[str] = field(default_factory=list)
    truncated: bool = False

    @property
    def chars(self) -> int:
        return sum(len(p) for p in self.pages)

    @property
    def is_empty(self) -> bool:
        return self.chars == 0


def read_document(name: str, data: bytes) -> Document:
    """Read PDF, Word, PowerPoint, Excel, TXT, MD or CSV from bytes.

    Scanned PDFs without a text layer come back empty. Old binary formats (.doc, .xls, .ppt) are not
    supported: save them as .docx/.xlsx/.pptx or PDF first.
    """
    suffix = Path(name).suffix.lower()
    if suffix == ".pdf":
        try:
            from pypdf import PdfReader

            reader = PdfReader(io.BytesIO(data))
            if reader.is_encrypted and not reader.decrypt(""):
                raise DocumentError(f"{name}: PDF ist mit einem Passwort geschützt, bitte ohne Passwort speichern")
            pages = [(page.extract_text() or "").strip() for page in reader.pages]
        except DocumentError:
            raise
        except Exception as exc:  # pypdf raises many different error types for broken files
            raise DocumentError(f"{name}: PDF ist beschädigt oder kein echtes PDF ({exc})") from exc
        pages = strip_repeated_lines(pages)
    elif suffix in (".txt", ".md", ".csv"):
        pages = [data.decode("utf-8", errors="replace").strip()]
    elif suffix == ".eml":
        pages = _read_eml(name, data)
    elif suffix in OFFICE_READERS:
        try:
            pages = OFFICE_READERS[suffix](data)
        except Exception as exc:  # the office libraries raise many different error types
            raise DocumentError(f"{name}: Datei konnte nicht gelesen werden ({exc})") from exc
    else:
        raise DocumentError(f"{name}: unterstützt werden {', '.join(t.upper() for t in SUPPORTED_TYPES)}")
    return _truncate(Document(name=name, pages=pages), MAX_DOC_CHARS)


def _read_eml(name: str, data: bytes) -> list[str]:
    """Mail text first, then the pages of every readable attachment. Unreadable attachments are named, not hidden."""
    from email import message_from_bytes, policy

    mail = message_from_bytes(data, policy=policy.default)
    body = mail.get_body(preferencelist=("plain", "html"))
    text = body.get_content() if body is not None else ""
    if body is not None and body.get_content_type() == "text/html":
        text = re.sub(r"<[^>]+>", " ", re.sub(r"(?is)<(style|script).*?</\1>", " ", text))
    first = [f"E-Mail, Betreff: {mail['subject'] or ''}", text.strip()]
    pages: list[str] = []
    for part in mail.iter_attachments():
        filename = part.get_filename() or "Anhang"
        if part.get_content_maintype() == "image":     # logos in signatures
            continue
        try:
            doc = read_document(filename, part.get_payload(decode=True) or b"")
            if doc.is_empty:
                raise DocumentError(f"{filename}: kein lesbarer Text (Scan?)")
            pages += [f"[Anhang {filename}]\n{p}" if n == 0 else p for n, p in enumerate(doc.pages)]
        except DocumentError as exc:
            first.append(f"[Anhang nicht lesbar: {exc}]")
    return ["\n".join(x for x in first if x), *pages]


def _read_xlsx(data: bytes) -> list[str]:
    """One page per sheet, one line per row. Formulas are read as their last saved values."""
    from openpyxl import load_workbook

    wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    pages = []
    for ws in wb.worksheets:
        rows = []
        for row in ws.iter_rows(values_only=True):
            cells = ["" if v is None else (f"{v:,.2f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v))
                     for v in row]
            if any(c.strip() for c in cells):
                rows.append(" | ".join(cells).rstrip(" |"))
        pages.append(f"Tabellenblatt: {ws.title}\n" + "\n".join(rows))
    return pages


def _read_docx(data: bytes, chars_per_page: int = 3000) -> list[str]:
    """Paragraphs and tables in document order, split into pages of about 3,000 characters."""
    import docx

    document = docx.Document(io.BytesIO(data))
    blocks = []
    for element in document.element.body.iterchildren():
        tag = element.tag.rsplit("}", 1)[-1]
        if tag == "p":
            text = "".join(t.text or "" for t in element.iter() if t.tag.endswith("}t")).strip()
            if text:
                blocks.append(text)
        elif tag == "tbl":
            table = docx.table.Table(element, document)
            blocks += [" | ".join(c.text.strip() for c in row.cells) for row in table.rows]
    pages, current = [], ""
    for block in blocks:
        if current and len(current) + len(block) > chars_per_page:
            pages.append(current)
            current = ""
        current = f"{current}\n{block}" if current else block
    return pages + ([current] if current else [])


def _read_pptx(data: bytes) -> list[str]:
    """One page per slide: text boxes and tables."""
    from pptx import Presentation

    pages = []
    for slide in Presentation(io.BytesIO(data)).slides:
        lines = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                lines += [p.text.strip() for p in shape.text_frame.paragraphs if p.text.strip()]
            if getattr(shape, "has_table", False) and shape.has_table:
                lines += [" | ".join(c.text.strip() for c in row.cells) for row in shape.table.rows]
        pages.append("\n".join(lines))
    return pages


OFFICE_READERS = {".xlsx": _read_xlsx, ".docx": _read_docx, ".pptx": _read_pptx}
SUPPORTED_TYPES = ("pdf", "docx", "pptx", "xlsx", "txt", "md", "csv", "eml")


def strip_repeated_lines(pages: list[str]) -> list[str]:
    """Drop header/footer lines that repeat on most pages (register stamps, page counters)."""
    if len(pages) < 3:
        return pages
    # Exact repeats only; page counters ("Seite 3 von 26") are matched with their numbers masked.
    norm = lambda line: PAGE_COUNTER.sub("Seite # von #", line.strip())
    counts = Counter(n for page in pages for n in {norm(l) for l in page.splitlines() if l.strip()})
    noise = {n for n, c in counts.items() if c >= 0.6 * len(pages)}
    return ["\n".join(l for l in page.splitlines() if norm(l) not in noise).strip() for page in pages]


FINANCE_TERMS = re.compile(
    r"Gewinn- und Verlustrechnung|Bilanz|Kapitalflussrechnung|Umsatzerl[öo]se|EBITDA|EBIT\b|Jahres(?:überschuss|fehlbetrag)"
    r"|Eigenkapital|Verbindlichkeiten|Finanzinformationen|Lagebericht|Cashflow|Ergebnis vor", re.IGNORECASE)
_DIGITS = re.compile(r"\d")
HEAD_SHARE = 0.4   # share of the budget for the opening pages (summary, business model)


def _finance_score(page: str) -> float:
    """How much a page looks like financial statements: key terms plus density of digits."""
    if not page:
        return 0.0
    return len(FINANCE_TERMS.findall(page)) * 2 + len(_DIGITS.findall(page)) / max(len(page), 1) * 100


def _truncate(doc: Document, limit: int) -> Document:
    """Keep a long document within `limit` characters without losing its numbers.

    Keeps the opening pages (summary, business model) and then the pages that look most like financial
    statements, which in prospectuses and annual reports sit at the very end. Skipped pages become empty
    so page numbers stay correct for the sources.
    """
    if doc.chars <= limit:
        return doc
    doc.truncated = True
    keep = [False] * len(doc.pages)
    used, head_budget = 0, int(limit * HEAD_SHARE)
    for i, page in enumerate(doc.pages):
        if used + len(page) > head_budget:
            break
        keep[i], used = True, used + len(page)
    ranked = sorted((i for i in range(len(doc.pages)) if not keep[i] and doc.pages[i]),
                    key=lambda i: -_finance_score(doc.pages[i]))
    for i in ranked:
        if _finance_score(doc.pages[i]) < 3:
            break
        if used + len(doc.pages[i]) <= limit:
            keep[i], used = True, used + len(doc.pages[i])
    for i, page in enumerate(doc.pages):          # fill the rest with the next pages in order
        if not keep[i] and page and used + len(page) <= limit:
            keep[i], used = True, used + len(page)
    if used == 0 and doc.pages:                   # a single huge page: cut it
        doc.pages = [doc.pages[0][:limit]] + [""] * (len(doc.pages) - 1)
        return doc
    doc.pages = [page if keep[i] else "" for i, page in enumerate(doc.pages)]
    return doc


def limit_total(docs: list[Document], limit: int = MAX_TOTAL_CHARS) -> list[Document]:
    """Cap the combined size so documents cannot blow the token budget."""
    out, remaining = [], limit
    for doc in docs:
        if remaining <= 0:
            doc.pages, doc.truncated = [], True
        elif doc.chars > remaining:
            doc = _truncate(doc, remaining)
        remaining -= doc.chars
        out.append(doc)
    return out


def format_documents(docs: list[Document]) -> str:
    """Render documents for the prompt with stable labels: D1, D2, ... and page numbers."""
    blocks = []
    for n, doc in enumerate(docs, 1):
        if doc.is_empty:
            continue
        pages = "\n\n".join(f"--- D{n}, Seite {i} ---\n{text}" for i, text in enumerate(doc.pages, 1) if text)
        note = ' gekürzt="Seiten ohne Finanzteil ausgelassen; fehlende Seitennummern wurden nicht gelesen"' if doc.truncated else ""
        blocks.append(f'<dokument id="D{n}" name="{doc.name}"{note}>\n{pages}\n</dokument>')
    return "\n\n".join(blocks)
