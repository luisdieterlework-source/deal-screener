"""Daily cost limit for the web app: what was spent today, and whether another run may still start.

The limit is loose on purpose: it is only looked at before a run starts. A run that has started always finishes, even if it
passes the limit; long documents or many files never cut a result short. The total lives in a small file, so it survives a
page reload and is shared by all visitors.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import threading
from dataclasses import dataclass
from pathlib import Path
from zoneinfo import ZoneInfo

FILE = Path.home() / ".deal-screener" / "spend.json"
ZONE = ZoneInfo("Europe/Berlin")

# A run that is cut off reports no price. It is charged by its tokens, a stopped one at least with the minimum.
ABORTED_USD_PER_TOKEN = 8 / 1_000_000
STOPPED_MIN_USD = 0.10

_lock = threading.Lock()
_memory: tuple[str, float] = ("", 0.0)      # keeps counting if the file cannot be written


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

    def reached(self) -> bool:
        return self.spent() >= self.limit_usd

    def message(self) -> str:
        return (f"Tageslimit erreicht: heute {self.spent():.2f} von {self.limit_usd:.2f} US-Dollar verbraucht. "
                "Neue Läufe starten wieder ab Mitternacht, laufende werden zu Ende geführt.").replace(".", ",", 2)
