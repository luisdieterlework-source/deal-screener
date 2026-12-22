"""Run the triage in a background thread so the web page can pause or stop it."""

from __future__ import annotations

import asyncio
import threading
import time
from typing import Any

from deal_screener.agent import ProgressEvent
from deal_screener.documents import Document
from deal_screener.triage import RunControl, TriageResult, triage


class TriageJob:
    """One triage run. Finished opportunities are kept when the run is stopped."""

    def __init__(self, documents: list[Document], notes: list[str] | None = None, **options: Any) -> None:
        self.names = {d.name for d in documents}
        self.total = len(documents)
        self.done: list[tuple[str, str]] = []      # (file, verdict)
        self.control = RunControl()
        self.result: TriageResult | None = None
        self.error: Exception | None = None
        self.started = time.monotonic()
        self.seconds = 0.0
        self._documents, self._notes, self._options = documents, notes or [], options
        self._thread = threading.Thread(target=self._run, daemon=True, name="triage")

    def start(self) -> TriageJob:
        self._thread.start()
        return self

    @property
    def running(self) -> bool:
        return self._thread.is_alive()

    def join(self, timeout: float | None = None) -> None:
        self._thread.join(timeout)

    def _on_event(self, e: ProgressEvent) -> None:
        name, _, verdict = e.message.partition(": ")
        if e.kind == "note" and name in self.names:      # one line per finished document
            self.done.append((name, verdict))

    def _run(self) -> None:
        try:
            result = asyncio.run(triage(self._documents, on_event=self._on_event, control=self.control, **self._options))
            result.notes = self._notes + result.notes
            self.result = result
        except Exception as exc:      # shown in the page instead of a stack trace
            self.error = exc
        self.seconds = time.monotonic() - self.started
