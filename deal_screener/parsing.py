"""Turn the agent's final text into a validated Memo and audit its citations."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any

from pydantic import ValidationError

from deal_screener.models import FOUND, NOT_CHECKED, NOTHING_FOUND, Claim, KeyFact, Memo

_FENCE_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)


class MemoParseError(ValueError):
    """Raised when the agent output cannot be turned into a Memo."""


def extract_json(text: str) -> dict[str, Any]:
    """Return the JSON object in `text`, preferring the last ```json fenced block.

    Falls back to the outermost balanced {...} span so that unfenced output still parses.
    """
    candidates = _FENCE_RE.findall(text)
    if not candidates:
        span = _outermost_object(text)
        if span is None:
            raise MemoParseError("no JSON object found in agent output")
        candidates = [span]
    last_error: Exception | None = None
    for raw in reversed(candidates):
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            last_error = exc
            continue
        if isinstance(data, dict):
            return data
    raise MemoParseError(f"agent output contained invalid JSON: {last_error}")


def _outermost_object(text: str) -> str | None:
    """Find the first balanced {...} span, ignoring braces inside JSON strings."""
    start = text.find("{")
    if start == -1:
        return None
    depth, in_str, escape = 0, False, False
    for i in range(start, len(text)):
        ch = text[i]
        if in_str:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_str = False
        elif ch == '"':
            in_str = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start : i + 1]
    return None


@dataclass
class CitationReport:
    """Result of checking that every claim points at a real source."""

    dangling: list[str] = field(default_factory=list)   # cited ids that do not exist (removed)
    uncited: list[str] = field(default_factory=list)    # factual claims without any source
    removed_red_flags: list[str] = field(default_factory=list)  # "found" without a source
    unused_sources: list[int] = field(default_factory=list)

    @property
    def warnings(self) -> list[str]:
        out = [f"Removed citation to non-existent source {d}" for d in self.dangling]
        out += [f"Claim without source in {u}" for u in self.uncited]
        out += [f"Removed red flag without source: {r}" for r in self.removed_red_flags]
        out += [f"Source [{i}] is listed but never cited" for i in self.unused_sources]
        return out


def audit_citations(memo: Memo) -> CitationReport:
    """Enforce the evidence rules in place and report what was changed.

    - citations to unknown source ids are removed
    - factual claims without a source are reported (renderers mark them as unverified)
    - a red flag marked "found" without any source is dropped: no unsourced red flags, ever
    """
    report = CitationReport()
    valid = {s.id for s in memo.sources}

    def clean(label: str, ids: list[int]) -> list[int]:
        report.dangling += [f"[{i}] in {label}" for i in ids if i not in valid]
        return [i for i in ids if i in valid]

    for claim in memo.verdict.reasons + memo.business + memo.ownership + memo.thesis:
        claim.sources = clean("claim", claim.sources)
    for fact in memo.key_facts:
        fact.sources = clean(f"key_facts.{fact.label}", fact.sources)
    for comp in memo.competitors:
        comp.sources = clean(f"competitors.{comp.name}", comp.sources)
        if not comp.sources:
            report.uncited.append(f"competitors.{comp.name}")
    for acq in memo.acquirers:
        acq.sources = clean(f"acquirers.{acq.name}", acq.sources)
    for flag in memo.red_flags:
        flag.sources = clean(f"red_flags.{flag.category}", flag.sources)
        if flag.status == FOUND and not flag.sources:
            report.removed_red_flags.append(flag.category)
            flag.status, flag.finding = NOT_CHECKED, ""
    for label, claim in memo.all_claims():
        if not claim.sources and not claim.is_unknown:
            report.uncited.append(label)
    report.unused_sources = sorted(valid - memo.referenced_source_ids())
    return report


# Words that show a search really targeted a red-flag category (German and English, lowercase stems).
RED_FLAG_KEYWORDS: dict[str, tuple[str, ...]] = {
    "Rechtsstreit / Klagen": ("klage", "rechtsstreit", "gericht", "prozess", "kartell", "patent", "lawsuit", "litigation", "court"),
    "Insolvenz / Finanzprobleme": ("insolvenz", "verlust", "schulden", "sanierung", "finanz", "insolven", "loss", "debt"),
    "Stellenabbau / Werksschließung": ("stellenabbau", "abbau", "schließ", "schliess", "entlass", "kündig", "layoff", "restructur", "closure"),
    "Managementwechsel": ("geschäftsführ", "geschaeftsfuehr", "ceo", "vorstand", "management", "aufsichtsrat", "nachfolge", "wechsel"),
    "Regulierung / ESG / Reputation": ("esg", "umwelt", "regulier", "reputation", "skandal", "nachhaltig", "compliance", "bußgeld", "sanktion", "rückruf", "recall"),
    "Kunden- oder Lieferantenverlust": ("kunde", "lieferant", "auftrag", "customer", "supplier", "contract"),
}


def verify_red_flag_searches(memo: Memo) -> list[str]:
    """Downgrade "searched, nothing found" to "not checked" when the research log shows no such search.

    Returns the affected categories. Skipped when there is no research log (e.g. re-rendering old memos).
    """
    searches = [s.lower() for s in memo.research_log if s.startswith("Suche")]
    if not searches:
        return []
    downgraded = []
    for flag in memo.red_flags:
        keywords = RED_FLAG_KEYWORDS.get(flag.category)
        if flag.status != NOTHING_FOUND or not keywords:
            continue
        if not any(k in q for q in searches for k in keywords):
            flag.status = NOT_CHECKED
            downgraded.append(flag.category)
    return downgraded


def renumber_sources(memo: Memo) -> None:
    """Drop sources nobody cites and renumber the rest 1..N (in place), updating every citation."""
    used = memo.referenced_source_ids()
    kept = sorted((s for s in memo.sources if s.id in used), key=lambda s: s.id)
    mapping = {s.id: n for n, s in enumerate(kept, 1)}
    for s in kept:
        s.id = mapping[s.id]
    memo.sources = kept
    holders = [*memo.verdict.reasons, *memo.business, *memo.ownership, *memo.thesis,
               *memo.key_facts, *memo.competitors, *memo.red_flags, *memo.acquirers]
    for h in holders:
        h.sources = [mapping[i] for i in h.sources if i in mapping]


def parse_memo(
    text: str, allowed_documents: set[str] | None = None
) -> tuple[Memo, CitationReport]:
    """Parse and validate agent output. Raises MemoParseError with a readable message.

    allowed_documents: ids of uploaded documents (e.g. {"D1"}). Document sources
    pointing to any other id are dropped, so the agent cannot invent documents.
    """
    data = extract_json(text)
    try:
        memo = Memo.model_validate(data)
    except ValidationError as exc:
        raise MemoParseError(f"memo JSON does not match the schema: {exc}") from exc
    allowed = allowed_documents or set()
    memo.sources = [s for s in memo.sources if not s.is_document or s.document in allowed]
    report = audit_citations(memo)
    renumber_sources(memo)
    return memo, report


def is_uncited(item: Claim | KeyFact) -> bool:
    """True for a factual claim or key fact that has no supporting source."""
    return not item.sources and not item.is_unknown
