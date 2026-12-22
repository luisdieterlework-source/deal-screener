"""The research agent loop built on the Claude Agent SDK."""

from __future__ import annotations

import asyncio
import datetime as dt
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from deal_screener.config import Settings
from deal_screener.guardrails import Budget, BudgetExceededError
from deal_screener.documents import Document, format_documents, limit_total
from deal_screener.models import Memo
from deal_screener.parsing import CitationReport, MemoParseError, parse_memo, verify_red_flag_searches
from deal_screener.prompts import SYSTEM_PROMPT, build_repair_prompt, build_user_prompt
from deal_screener.render_md import render_markdown
from deal_screener.render_pdf import count_pages, render_pdf
from deal_screener.spend import MEMO_USD, reserved
from deal_screener.tools import build_research_server, normalize_url

FETCH_TOOL = "mcp__research__fetch_page"
SEARCH_TOOL = "WebSearch"


class AgentRunError(RuntimeError):
    """Raised when the agent run fails (API error, no usable memo)."""


@dataclass(frozen=True)
class ProgressEvent:
    """Something the UI/CLI can show while the agent works."""

    kind: str  # "start" | "search" | "fetch" | "note" | "blocked" | "parse" | "done"
    message: str


@dataclass
class ScreenResult:
    memo: Memo
    markdown: str
    citations: CitationReport
    tool_calls: int
    tokens: int
    cost_usd: float | None


ProgressCallback = Callable[[ProgressEvent], None]


def describe_tool_use(name: str, tool_input: dict[str, Any]) -> ProgressEvent:
    """Human-readable progress line for a tool call."""
    if name == SEARCH_TOOL:
        return ProgressEvent("search", f"Suche: {tool_input.get('query', '')}")
    if name == FETCH_TOOL:
        return ProgressEvent("fetch", f"Lese: {tool_input.get('url', '')}")
    return ProgressEvent("note", f"Werkzeug: {name}")


def build_options(
    settings: Settings, budget: Budget, emit: ProgressCallback, system_prompt: str = SYSTEM_PROMPT,
    tools: bool = True,
) -> Any:
    """Agent options: only search + fetch (or no tools at all), budget hook, no local settings or file access."""
    from claude_agent_sdk import ClaudeAgentOptions, HookMatcher

    budget.daily_limit = settings.daily_limit      # every paid run passes here

    async def guard(input_data: dict[str, Any], tool_use_id: str | None, context: Any) -> dict[str, Any]:
        allowed, reason = budget.request_tool()
        if allowed:
            return {}
        emit(ProgressEvent("blocked", "Recherche-Budget erreicht, der Agent schreibt jetzt das Memo."))
        return {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": reason,
            }
        }

    return ClaudeAgentOptions(
        model=settings.model,
        system_prompt=system_prompt,
        tools=[SEARCH_TOOL] if tools else [],     # built-in tools exposed to the model
        allowed_tools=[SEARCH_TOOL, FETCH_TOOL] if tools else [],  # auto-approved; everything else is denied
        mcp_servers={"research": build_research_server()} if tools else {},
        hooks={"PreToolUse": [HookMatcher(matcher=None, hooks=[guard])]},
        permission_mode="dontAsk",
        max_turns=settings.max_tool_calls + 10,   # backstop in case hooks are bypassed
        max_budget_usd=settings.max_budget_usd,
        setting_sources=[],                        # ignore any local Claude Code config
        env={"ANTHROPIC_API_KEY": settings.api_key},
    )


async def _run_turn(
    client: Any, prompt: str, budget: Budget, emit: ProgressCallback, log: list[str] | None = None
) -> tuple[str, float | None]:
    """Send one prompt and stream the response. Returns (final_text, cost_usd)."""
    from claude_agent_sdk import AssistantMessage, ResultMessage, TextBlock, ToolUseBlock

    await client.query(prompt)
    texts: list[str] = []
    final: str | None = None
    cost: float | None = None
    tokens_before = budget.tokens
    stopped = False
    try:
        async for msg in client.receive_response():
            if isinstance(msg, AssistantMessage):
                if msg.error:
                    raise AgentRunError(f"Model API error: {msg.error}")
                budget.add_usage(msg.usage, msg.message_id)
                for block in msg.content:
                    if isinstance(block, ToolUseBlock):
                        event = describe_tool_use(block.name, block.input)
                        if log is not None and event.kind in ("search", "fetch"):
                            log.append(event.message)
                        emit(event)
                    elif isinstance(block, TextBlock) and block.text.strip():
                        texts.append(block.text)
                try:
                    budget.check_tokens()
                except BudgetExceededError:
                    await client.interrupt()
                    raise
            elif isinstance(msg, ResultMessage):
                if msg.total_cost_usd is not None:   # running total of the conversation, not the price of this turn
                    cost = max(msg.total_cost_usd - budget.cost_seen, 0.0)
                    budget.cost_seen = msg.total_cost_usd
                    budget.charge(cost)
                if msg.is_error:
                    detail = "; ".join(msg.errors or []) or msg.subtype
                    raise AgentRunError(f"Agent run failed: {detail}")
                final = msg.result
    except (asyncio.CancelledError, BudgetExceededError):
        stopped = True
        raise
    finally:
        if cost is None:
            budget.charge_unfinished(budget.tokens - tokens_before, stopped)
    return (final or (texts[-1] if texts else "")), cost


async def screen(
    url: str,
    company_name: str | None = None,
    settings: Settings | None = None,
    on_event: ProgressCallback | None = None,
    client_factory: Callable[[Any], Any] | None = None,
    today: dt.date | None = None,
    documents: list[Document] | None = None,
) -> ScreenResult:
    """Research a company and return a validated, rendered memo.

    `documents` are user uploads (annual accounts, teaser, ...). They are labelled D1, D2, ... in
    the prompt; sources that cite a document id that was not uploaded are removed.

    `client_factory` exists for tests: it receives the options and returns an object that
    behaves like `claude_agent_sdk.ClaudeSDKClient` (async context manager with
    `query`, `receive_response`, `interrupt`).
    """
    settings = settings or Settings.from_env()
    url = normalize_url(url)
    emit: ProgressCallback = on_event or (lambda _e: None)
    budget = Budget(max_tool_calls=settings.max_tool_calls, max_tokens=settings.max_tokens)
    options = build_options(settings, budget, emit)
    if client_factory is None:
        from claude_agent_sdk import ClaudeSDKClient

        client_factory = ClaudeSDKClient
    today_str = (today or dt.date.today()).isoformat()

    docs = limit_total([d for d in (documents or []) if not d.is_empty])
    doc_ids = {f"D{n}" for n, d in enumerate(docs, 1) if not d.is_empty}
    for skipped in (d for d in (documents or []) if d.is_empty):
        emit(ProgressEvent("note", f"{skipped.name}: kein lesbarer Text (Scan?), wird ignoriert."))

    emit(ProgressEvent("start", f"Screening {url} mit {settings.model}"
                                + (f", {len(doc_ids)} Dokument(e)" if doc_ids else "")))
    total_cost = 0.0
    research_log: list[str] = []
    prompt = build_user_prompt(url, company_name, today_str, format_documents(docs))
    async with reserved(settings.daily_limit, MEMO_USD), client_factory(options) as client:
        text, cost = await _run_turn(client, prompt, budget, emit, research_log)
        total_cost += cost or 0.0
        try:
            memo, report = parse_memo(text, allowed_documents=doc_ids)
        except MemoParseError as exc:
            emit(ProgressEvent("parse", "Memo-JSON ungültig, der Agent korrigiert es."))
            text, cost = await _run_turn(client, build_repair_prompt(str(exc)), budget, emit)
            total_cost += cost or 0.0
            try:
                memo, report = parse_memo(text, allowed_documents=doc_ids)
            except MemoParseError as exc2:
                raise AgentRunError(f"Agent did not return a valid memo: {exc2}") from exc2

    memo.research_log = research_log  # from real tool calls, never from the model
    for category in verify_red_flag_searches(memo):
        emit(ProgressEvent("note", f"Red Flag '{category}': keine passende Suche im Protokoll, "
                                   "daher 'nicht geprüft'."))
    for warning in report.warnings:
        emit(ProgressEvent("note", warning))
    pages = count_pages(render_pdf(memo))
    if pages > 2:
        emit(ProgressEvent("note", f"PDF hat {pages} Seiten (Ziel: max. 2)."))
    emit(ProgressEvent("done", f"Fertig: {budget.tool_calls} Recherche-Schritte, ~{budget.tokens:,} Tokens"))
    return ScreenResult(
        memo=memo,
        markdown=render_markdown(memo),
        citations=report,
        tool_calls=budget.tool_calls,
        tokens=budget.tokens,
        cost_usd=total_cost or None,
    )
