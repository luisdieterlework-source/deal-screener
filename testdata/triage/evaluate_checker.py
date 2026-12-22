"""Measure the second checker on planted errors (costs API credits, about one short call per teaser).

Usage:  python testdata/triage/evaluate_checker.py [--model MODEL]
A planted error counts as caught if the status is "falsch" or "ungenau". A true claim marked "falsch" is a false alarm.
"""

from __future__ import annotations

import asyncio
import dataclasses
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent.parent))

from deal_screener.config import Settings  # noqa: E402
from deal_screener.documents import read_document  # noqa: E402
from deal_screener.verify import check_claims  # noqa: E402


async def main() -> int:
    from claude_agent_sdk import ClaudeSDKClient

    settings = Settings.from_env()
    if "--model" in sys.argv:
        settings = dataclasses.replace(settings, model=sys.argv[sys.argv.index("--model") + 1])
    cases = json.loads((HERE / "pruefer_faelle.json").read_text(encoding="utf-8"))["cases"]
    random.Random(1).shuffle(cases)          # do not list all errors first
    docs = {p.name[:3]: read_document(p.name, p.read_bytes()) for p in (HERE / "teaser").glob("*.pdf")}
    sem = asyncio.Semaphore(8)

    async def run(code: str):
        mine = [c for c in cases if c["file"] == code]
        async with sem:
            checks, _b, cost, error = await check_claims(docs[code], [("Warnung", c["claim"]) for c in mine],
                                                         settings, ClaudeSDKClient)
        if error:
            print(f"! {code}: {error}")
        return list(zip(mine, checks)), cost

    results = await asyncio.gather(*(run(code) for code in sorted(docs)))
    pairs = [p for r, _ in results for p in r]
    planted = [(c, k) for c, k in pairs if c["expected"] != "belegt"]
    true = [(c, k) for c, k in pairs if c["expected"] == "belegt"]
    caught = sum(k.status in ("falsch", "ungenau") for _, k in planted)
    dropped = sum(k.status == "falsch" for _, k in true)
    doubted = sum(k.status == "ungenau" for _, k in true)
    for c, k in pairs:
        good = (k.status != "belegt" and k.status != "nicht geprüft") if c["expected"] != "belegt" else k.status == "belegt"
        if not good or k.status != c["expected"]:
            print(f"{'~' if good else '✗'} {c['file']} erwartet {c['expected']}, bekommen {k.status}: {c['claim']} | {k.note}")
    print(f"Eingebaute Fehler erkannt: {caught}/{len(planted)}")
    print(f"Richtige Aussagen: {len(true) - dropped - doubted}/{len(true)} bestätigt, {dropped} zu Unrecht gestrichen, "
          f"{doubted} zu Unrecht korrigiert")
    print(f"Kosten: ${sum(c for _, c in results):.2f}")
    return 0 if len(pairs) == len(cases) and caught >= 0.9 * len(planted) and dropped <= 1 else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
