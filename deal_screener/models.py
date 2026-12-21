"""Memo data model. The agent returns JSON in this shape; renderers turn it into Markdown/PDF."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

UNKNOWN_MARKERS = ("unknown", "unbekannt", "nicht öffentlich", "not publicly disclosed", "not disclosed", "n/a", "k. a.")

DECISIONS = ("Aussortieren", "Prüfen", "Starkes Interesse")
Decision = Literal["Aussortieren", "Prüfen", "Starkes Interesse"]

KEY_FACT_LABELS = (
    "Umsatz", "EBITDA / Ergebnis", "Mitarbeiter", "Gründung", "Sitz",
    "Rechtsform", "Eigentümer", "Letzter Abschluss",
)
SCORE_DIMENSIONS = ("Geschäftsmodell", "Marktposition", "Finanzen", "Management / Nachfolge", "Burggraben")
RED_FLAG_CATEGORIES = (
    "Rechtsstreit / Klagen",
    "Insolvenz / Finanzprobleme",
    "Stellenabbau / Werksschließung",
    "Managementwechsel",
    "Regulierung / ESG / Reputation",
    "Kunden- oder Lieferantenverlust",
)
FOUND = "gefunden"
NOTHING_FOUND = "gesucht, nichts gefunden"
NOT_CHECKED = "nicht geprüft"


def _is_unknown(text: str) -> bool:
    return text.strip().lower().startswith(UNKNOWN_MARKERS)


class Claim(BaseModel):
    """A single statement plus the ids of the sources that support it."""

    text: str
    sources: list[int] = Field(default_factory=list)

    @property
    def is_unknown(self) -> bool:
        """True if the claim explicitly states that the information is unknown."""
        return _is_unknown(self.text)


class KeyFact(BaseModel):
    """One line of the key-facts box, e.g. Umsatz: 'ca. 800 Mio. €' (2023)."""

    label: str
    value: str
    year: str = ""
    sources: list[int] = Field(default_factory=list)

    @property
    def is_unknown(self) -> bool:
        return _is_unknown(self.value)


class Score(BaseModel):
    dimension: str
    score: int = Field(ge=1, le=5)
    rationale: str = ""


class Verdict(BaseModel):
    """Top of the memo: the decision a screener needs first."""

    decision: Decision
    reasons: list[Claim] = Field(default_factory=list)
    scores: list[Score] = Field(default_factory=list)


class Competitor(BaseModel):
    name: str
    size: str = ""
    owner: str = ""
    note: str
    sources: list[int] = Field(default_factory=list)


class RedFlag(BaseModel):
    """One red-flag category with the outcome of an actual search."""

    category: str
    status: Literal["gefunden", "gesucht, nichts gefunden", "nicht geprüft"]
    finding: str = ""
    sources: list[int] = Field(default_factory=list)


class ICView(BaseModel):
    """One simulated investment-committee member."""

    role: str
    decision: str
    arguments: list[str] = Field(default_factory=list)
    condition: str = ""


class ICSimulation(BaseModel):
    panel: list[ICView] = Field(default_factory=list)
    consensus: str = ""
    dissent: str = ""


class Acquirer(BaseModel):
    name: str
    reason: str
    sources: list[int] = Field(default_factory=list)


class Source(BaseModel):
    """A web page (url) or an uploaded document (document id like "D1" plus page)."""

    id: int
    title: str
    url: str = ""
    document: str = ""   # e.g. "D1" for the first uploaded document
    page: str = ""       # e.g. "4" or "4-5"

    @field_validator("url")
    @classmethod
    def _http_only(cls, v: str) -> str:
        if v and not v.startswith(("http://", "https://")):
            raise ValueError(f"source url must be http(s): {v!r}")
        return v

    @model_validator(mode="after")
    def _web_or_document(self) -> Source:
        if not self.url and not self.document:
            raise ValueError(f"source {self.id} needs a url or a document id")
        return self

    @property
    def is_document(self) -> bool:
        return bool(self.document) and not self.url


class Memo(BaseModel):
    """The full screening memo for a family-office investment team."""

    company_name: str
    website: str
    as_of: str
    one_liner: str = ""
    verdict: Verdict
    key_facts: list[KeyFact] = Field(default_factory=list)
    business: list[Claim] = Field(default_factory=list)
    ownership: list[Claim] = Field(default_factory=list)
    competitors: list[Competitor] = Field(default_factory=list)
    thesis: list[Claim] = Field(default_factory=list)
    red_flags: list[RedFlag] = Field(default_factory=list)
    ic_simulation: ICSimulation = Field(default_factory=ICSimulation)
    open_questions: list[str] = Field(default_factory=list)
    acquirers: list[Acquirer] = Field(default_factory=list)
    sources: list[Source] = Field(default_factory=list)
    research_log: list[str] = Field(default_factory=list)  # filled by code from real tool calls

    @model_validator(mode="after")
    def _normalise(self) -> Memo:
        ids = [s.id for s in self.sources]
        if len(ids) != len(set(ids)):
            raise ValueError("source ids must be unique")
        # every red-flag category appears exactly once, in a fixed order
        by_cat = {f.category: f for f in self.red_flags}
        extra = [f for f in self.red_flags if f.category not in RED_FLAG_CATEGORIES]
        self.red_flags = [
            by_cat.get(c, RedFlag(category=c, status=NOT_CHECKED)) for c in RED_FLAG_CATEGORIES
        ] + extra
        return self

    def all_claims(self) -> list[tuple[str, Claim]]:
        """Every factual claim in the memo, labelled with its section, for citation checks."""
        out: list[tuple[str, Claim]] = []
        out += [(f"verdict.reasons", c) for c in self.verdict.reasons]
        out += [(f"key_facts.{k.label}", Claim(text=k.value, sources=k.sources)) for k in self.key_facts]
        out += [("business", c) for c in self.business]
        out += [("ownership", c) for c in self.ownership]
        out += [("thesis", c) for c in self.thesis]
        return out

    def referenced_source_ids(self) -> set[int]:
        ids = {i for _, c in self.all_claims() for i in c.sources}
        ids |= {i for x in self.competitors for i in x.sources}
        ids |= {i for x in self.red_flags for i in x.sources}
        ids |= {i for x in self.acquirers for i in x.sources}
        return ids
