"""Daily cost limit for the web app: what was spent today, and whether another run may still start.

The total lives in a small file, so it survives a page reload and is shared by all visitors. A run reserves its usual price
before it starts, so several runs at once cannot overshoot together; what it really cost is added turn by turn.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import threading
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager, contextmanager
from dataclasses import dataclass
from pathlib import Path
from zoneinfo import ZoneInfo

FILE = Path.home() / ".deal-screener" / "spend.json"
ZONE = ZoneInfo("Europe/Berlin")

# Usual price of one run in USD, rounded up. Reserved while it runs.
MEMO_USD = 1.50
OPPORTUNITY_USD = 0.30
BUYER_BOX_USD = 0.10

# A run that is cut off reports no price. It is charged by its tokens, a stopped one at least with the minimum.
ABORTED_USD_PER_TOKEN = 8 / 1_000_000
STOPPED_MIN_USD = 0.10

_lock = threading.Lock()
_memory: tuple[str, float] = ("", 0.0)      # keeps counting if the file cannot be written
_reserved = 0.0


class DailyLimitError(RuntimeError):
    """Raised when today's limit leaves no room for another run."""


def _today() -> str:
    return dt.datetime.now(ZONE).date().isoformat()


def _read() -> float:
    day, spent = _memory
    total = spent if day == _today() else 0.0
    try:
        data = json.loads(FILE.read_text(encoding="utf-8"))
        if data["day"] == _today():
            total = max(total, float(data["usd"]))
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return total


@dataclass(frozen=True)
class DailyLimit:
    limit_usd: float

    def spent(self) -> float:
        with _lock:
            return _read()

    def add(self, usd: float) -> None:
        global _memory
        if usd <= 0:
            return
        with _lock:
            total = _read() + usd
            _memory = (_today(), total)
            try:
                FILE.parent.mkdir(parents=True, exist_ok=True)
                tmp = FILE.with_suffix(".tmp")
                tmp.write_text(json.dumps({"day": _today(), "usd": round(total, 6)}), encoding="utf-8")
                os.replace(tmp, FILE)
            except OSError:
                pass

    def allows(self, usd: float) -> bool:
        with _lock:
            return self._fits(usd)

    def _fits(self, usd: float) -> bool:
        used = _read() + _reserved
        return used + usd <= self.limit_usd or used == 0      # the first run of the day always fits, even under a tiny limit

    def may_fit_later(self, usd: float) -> bool:
        """True if only the reservations of running checks are in the way; they usually end up cheaper."""
        with _lock:
            return _reserved > 0 and _read() + usd <= self.limit_usd

    def message(self) -> str:
        return (f"Tageslimit erreicht: heute {self.spent():.2f} von {self.limit_usd:.2f} US-Dollar verbraucht, für einen weiteren "
                "Lauf reicht der Rest nicht. Ab Mitternacht geht es weiter.").replace(".", ",", 2)

    @contextmanager
    def reserve(self, usd: float) -> Iterator[None]:
        """Hold the usual price while a run is active. Raises DailyLimitError if it no longer fits."""
        global _reserved
        with _lock:
            fits = self._fits(usd)
            if fits:
                _reserved += usd
        if not fits:
            raise DailyLimitError(self.message())
        try:
            yield
        finally:
            with _lock:
                _reserved = max(_reserved - usd, 0.0)


@asynccontextmanager
async def reserved(limit: DailyLimit | None, usd: float) -> AsyncIterator[None]:
    """`limit.reserve(usd)`, or nothing if there is no limit (command line)."""
    if limit is None:
        yield
    else:
        with limit.reserve(usd):
            yield
