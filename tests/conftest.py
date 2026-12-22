"""Shared fixtures: a valid memo payload and a fake Agent SDK client."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"

MINIMAL_MEMO: dict[str, Any] = {
    "company_name": "Acme Werkzeugbau",
    "website": "https://acme.example",
    "as_of": "2026-11-04",
    "one_liner": "Präzisionswerkzeuge für die Autoindustrie, Umsatz $2k pro Kunde.",
    "verdict": {
        "decision": "Prüfen",
        "reasons": [
            {"text": "Nischenführer bei Stanzwerkzeugen.", "sources": [1]},
            {"text": "Nachfolge ungelöst.", "sources": [2]},
            {"text": "Hohe Abhängigkeit von der Autoindustrie.", "sources": [2]},
        ],
        "scores": [{"dimension": "Geschäftsmodell", "score": 4, "rationale": "Nische, wiederkehrend"}],
    },
    "key_facts": [
        {"label": "Umsatz", "value": "ca. 80 Mio. €", "year": "2024", "sources": [2]},
        {"label": "Mitarbeiter", "value": "unbekannt", "year": "", "sources": []},
        {"label": "Sitz", "value": "Stuttgart", "year": "", "sources": [1]},
    ],
    "business": [{"text": "Stellt Stanzwerkzeuge her.", "sources": [1]}],
    "ownership": [{"text": "Familienbesitz in zweiter Generation.", "sources": [2]}],
    "competitors": [{"name": "Beta Tools", "size": "120 Mio. €", "owner": "PE", "note": "Größer, breiter.", "sources": [2]}],
    "thesis": [{"text": "Buy-and-Build in einem fragmentierten Markt.", "sources": []}],
    "red_flags": [
        {"category": "Rechtsstreit / Klagen", "status": "gesucht, nichts gefunden", "finding": "", "sources": []},
        {"category": "Stellenabbau / Werksschließung", "status": "gefunden", "finding": "Abbau von 50 Stellen (Mai 2025).", "sources": [2]},
    ],
    "ic_simulation": {
        "panel": [
            {"role": "Langfrist-Family-Office", "decision": "Nur unter Bedingungen",
             "arguments": ["Stabile Nische", "Nachfolge offen", "Zyklik"], "condition": "Management bleibt 3 Jahre"},
        ],
        "consensus": "Nische ist attraktiv.", "dissent": "Zyklik wird unterschiedlich gewichtet.",
    },
    "open_questions": ["Wie hoch ist der Umsatzanteil der Top-3-Kunden?"],
    "acquirers": [{"name": "Gamma Holding", "reason": "Ergänzt das Werkzeugportfolio.", "sources": []}],
    "sources": [
        {"id": 1, "title": "Acme Website", "url": "https://acme.example"},
        {"id": 2, "title": "Acme in der Regionalpresse", "url": "https://news.example/acme"},
    ],
}


@pytest.fixture(autouse=True)
def fresh_daily_limit(tmp_path, monkeypatch):
    """Every test starts at 0 USD and never touches the real counter in the home folder."""
    from deal_screener import spend

    monkeypatch.setattr(spend, "FILE", tmp_path / "spend.json")
    monkeypatch.setattr(spend, "_memory", ("", 0.0))
    monkeypatch.setattr(spend, "_reserved", 0.0)
    monkeypatch.delenv("DEAL_SCREENER_DAILY_LIMIT_USD", raising=False)


@pytest.fixture
def memo_dict() -> dict[str, Any]:
    return copy.deepcopy(MINIMAL_MEMO)


@pytest.fixture
def memo_json_text(memo_dict: dict[str, Any]) -> str:
    return "Here is the memo:\n```json\n" + json.dumps(memo_dict) + "\n```"


class FakeClient:
    """Stands in for claude_agent_sdk.ClaudeSDKClient. Replays scripted turns.

    Each turn is a list of SDK message objects. Tool-use blocks are passed through the
    options' PreToolUse hook, like the real CLI would, so guardrails are exercised.
    """

    def __init__(self, options: Any, turns: list[list[Any]]):
        self.options = options
        self.turns = list(turns)
        self.prompts: list[str] = []
        self.hook_results: list[dict[str, Any]] = []
        self.interrupted = False

    async def __aenter__(self) -> FakeClient:
        return self

    async def __aexit__(self, *exc: Any) -> None:
        return None

    async def query(self, prompt: str) -> None:
        self.prompts.append(prompt)

    async def interrupt(self) -> None:
        self.interrupted = True

    async def receive_response(self):
        from claude_agent_sdk import AssistantMessage, ToolUseBlock

        hook = self.options.hooks["PreToolUse"][0].hooks[0]
        for msg in self.turns.pop(0):
            if isinstance(msg, AssistantMessage):
                for block in msg.content:
                    if isinstance(block, ToolUseBlock):
                        self.hook_results.append(await hook({"tool_name": block.name}, block.id, {}))
            yield msg
