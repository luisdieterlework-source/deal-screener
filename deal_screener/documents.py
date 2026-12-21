"""User-supplied documents (annual accounts, teaser, IM): extract text page by page for the agent."""

from __future__ import annotations

import io
from dataclasses import dataclass, field
from pathlib import Path

MAX_DOC_CHARS = 40_000      # per document
MAX_TOTAL_CHARS = 90_000    # all documents together (~25k tokens)

RECOMMENDED_DOCUMENTS = (
    "Jahresabschluss (Bilanz, GuV, Anhang, Lagebericht), z. B. aus dem Unternehmensregister",
    "Teaser oder Information Memorandum des M&A-Beraters",
    "Pitch-Deck oder Unternehmenspräsentation",
    "BWA / aktuelle Zahlen (laufendes Geschäftsjahr)",
    "Handelsregisterauszug oder Gesellschafterliste",
)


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
    elif suffix in (".txt", ".md", ".csv"):
        pages = [data.decode("utf-8", errors="replace").strip()]
    else:
        raise DocumentError(f"{name}: nur PDF, TXT, MD oder CSV werden unterstützt")
    return _truncate(Document(name=name, pages=pages), MAX_DOC_CHARS)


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
