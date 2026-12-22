"""Daily cost limit: counts every paid turn, survives a restart, stops new runs, keeps finished results."""

import asyncio
import dataclasses

import pytest
from claude_agent_sdk import ResultMessage

from conftest import FakeClient
from deal_screener import spend
from deal_screener.agent import _run_turn, build_options
from deal_screener.config import ConfigError, Settings, daily_limit_from_env
from deal_screener.documents import Document
from deal_screener.guardrails import Budget
from deal_screener.spend import DailyLimit, DailyLimitError
from deal_screener.triage import triage
from test_triage import item, reply

SETTINGS = Settings(api_key="k", model="m", max_tool_calls=5, max_tokens=50_000)


def test_total_survives_a_restart_and_ends_at_midnight(monkeypatch):
    DailyLimit(10).add(3.5)
    monkeypatch.setattr(spend, "_memory", ("", 0.0))          # a new process knows only the file
    assert DailyLimit(10).spent() == pytest.approx(3.5)
    monkeypatch.setattr(spend, "_today", lambda: "2099-01-01")
    assert DailyLimit(10).spent() == 0


def test_counts_even_if_the_file_is_broken_or_not_writable(monkeypatch, tmp_path):
    spend.FILE.write_text("kaputt")
    DailyLimit(10).add(1)
    assert DailyLimit(10).spent() == pytest.approx(1)
    blocker = tmp_path / "datei"
    blocker.write_text("x")
    monkeypatch.setattr(spend, "FILE", blocker / "spend.json")
    DailyLimit(10).add(1)
    assert DailyLimit(10).spent() == pytest.approx(2)


def test_runs_at_once_cannot_overshoot_together():
    limit = DailyLimit(1.0)
    with limit.reserve(0.4), limit.reserve(0.4):
        assert not limit.allows(0.4)
        with pytest.raises(DailyLimitError, match="Tageslimit erreicht: heute 0,00 von 1,00"), limit.reserve(0.4):
            pass
    assert limit.allows(0.4)                                   # released after the runs


def test_limit_setting():
    assert daily_limit_from_env({}).limit_usd == 10 and daily_limit_from_env({"DEAL_SCREENER_DAILY_LIMIT_USD": "3"}).limit_usd == 3
    with pytest.raises(ConfigError):
        daily_limit_from_env({"DEAL_SCREENER_DAILY_LIMIT_USD": "0"})
    assert SETTINGS.daily_limit is None                        # the command line has no limit


def _triage(limit: float, n: int, parallel: int = 1):
    def factory(options):
        data = item()
        return FakeClient(options, [reply({"applicable": False, "reason": "x"}, 1), reply(data, 2), reply({"checks": []}, 3),
                                    reply({"checks": []}, 4)])

    docs = [Document(name=f"{k}.txt", pages=["Projekt"]) for k in range(n)]
    settings = dataclasses.replace(SETTINGS, daily_limit=DailyLimit(limit))
    return asyncio.run(triage(docs, settings, client_factory=factory, parallel=parallel))


def test_triage_counts_all_turns_including_the_second_check():
    result = _triage(10, 2)
    assert len(result.items) == 2 and result.cost_usd > 0.08
    assert DailyLimit(10).spent() == pytest.approx(result.cost_usd)


def test_triage_stops_at_the_limit_and_keeps_finished_results():
    result = _triage(0.35, 4)
    assert 1 <= len(result.items) < 4
    note = next(n for n in result.notes if "Tageslimit" in n)
    assert f"{4 - len(result.items)} von 4 Opportunitäten nicht bewertet" in note and "3.txt" in note


def test_documents_wait_for_running_checks_instead_of_being_refused():
    result = _triage(0.75, 4, parallel=4)                      # room for two reservations, but all four are cheap
    assert len(result.items) == 4 and not any("Tageslimit" in n for n in result.notes)


def test_a_stopped_turn_is_not_free():
    class Hanging(FakeClient):
        async def receive_response(self):
            await asyncio.sleep(60)
            yield

    async def stopped():
        budget = Budget(1, 1000)
        client = Hanging(build_options(dataclasses.replace(SETTINGS, daily_limit=DailyLimit(10)), budget, print), [])
        task = asyncio.create_task(_run_turn(client, "x", budget, print))
        await asyncio.sleep(0.05)
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)

    asyncio.run(stopped())
    assert DailyLimit(10).spent() == pytest.approx(spend.STOPPED_MIN_USD)


def test_failed_turn_with_a_price_is_counted_once():
    failed = ResultMessage(subtype="error", duration_ms=1, duration_api_ms=1, is_error=True, num_turns=1, session_id="s",
                           total_cost_usd=0.5, result=None)
    budget = Budget(1, 1000)
    client = FakeClient(build_options(dataclasses.replace(SETTINGS, daily_limit=DailyLimit(10)), budget, print), [[failed]])
    with pytest.raises(RuntimeError):
        asyncio.run(_run_turn(client, "x", budget, print))
    assert DailyLimit(10).spent() == pytest.approx(0.5)
