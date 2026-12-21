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
    """Read a PDF, TXT or MD file from bytes. Scanned PDFs without a text layer come back empty."""
    suffix = Path(name).suffix.lower()
    if suffix == ".pdf":
        try:
            from pypdf import PdfReader

            reader = PdfReader(io.BytesIO(data))
            pages = [(page.extract_text() or "").strip() for page in reader.pages]
        except Exception as exc:  # pypdf raises many different error types for broken files
            raise DocumentError(f"{name}: PDF konnte nicht gelesen werden ({exc})") from exc
        pages = strip_repeated_lines(pages)
    elif suffix in (".txt", ".md", ".csv"):
        pages = [data.decode("utf-8", errors="replace").strip()]
    else:
        raise DocumentError(f"{name}: nur PDF, TXT, MD oder CSV werden unterstützt")
    return _truncate(Document(name=name, pages=pages), MAX_DOC_CHARS)


def strip_repeated_lines(pages: list[str]) -> list[str]:
    """Drop header/footer lines that repeat on most pages (register stamps, page counters)."""
    if len(pages) < 3:
        return pages
    # Exact repeats only; page counters ("Seite 3 von 26") are matched with their numbers masked.
    norm = lambda line: PAGE_COUNTER.sub("Seite # von #", line.strip())
    counts = Counter(n for page in pages for n in {norm(l) for l in page.splitlines() if l.strip()})
    noise = {n for n, c in counts.items() if c >= 0.6 * len(pages)}
    return ["\n".join(l for l in page.splitlines() if norm(l) not in noise).strip() for page in pages]


def _truncate(doc: Document, limit: int) -> Document:
    kept, used = [], 0
    for page in doc.pages:
        if used + len(page) > limit:
            kept.append(page[: max(0, limit - used)])
            doc.truncated = True
            break
        kept.append(page)
        used += len(page)
    doc.pages = kept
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
        note = " (gekürzt)" if doc.truncated else ""
        blocks.append(f'<dokument id="D{n}" name="{doc.name}"{note}>\n{pages}\n</dokument>')
    return "\n\n".join(blocks)
