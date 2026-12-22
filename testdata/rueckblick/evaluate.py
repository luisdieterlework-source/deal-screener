"""Look-back test: does the triage score separate bonds that later failed from those that did not?

    python testdata/rueckblick/evaluate.py [--repeat 3] [--ohne-zins]

The sheets hold scaled figures without names, so the model cannot recall the outcome. Web search is off for the same
reason. The measure is the share of pairs (failed, not failed) in which the failed one scores lower: 0.5 is guessing.
"""

from __future__ import annotations

import argparse
import asyncio
import dataclasses
import functools
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parents[1]))

from deal_screener import triage as triage_module
from deal_screener.config import Settings
from deal_screener.documents import Document


def separation(scores: dict[str, float], failed: set[str]) -> float:
    """Share of (failed, survivor) pairs with the failed one lower; a tie counts half."""
    pairs = [(scores[a] < scores[b]) + 0.5 * (scores[a] == scores[b])
             for a in scores if a in failed for b in scores if b not in failed]
    return sum(pairs) / len(pairs)


def load(without_coupon: bool) -> list[Document]:
    texts = {p.name: p.read_text(encoding="utf-8") for p in sorted((HERE / "blaetter").glob("*.txt"))}
    if without_coupon:
        texts = {n: re.sub(r"Kupon [\d.]+ %", "Kupon k. A.", t) for n, t in texts.items()}
    return [Document(name=n, pages=[t]) for n, t in texts.items()]


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--ohne-zins", action="store_true")
    parser.add_argument("--model", default="claude-sonnet-5-5")
    args = parser.parse_args()
    outcome = json.loads((HERE / "ausgang.json").read_text(encoding="utf-8"))
    failed = {c for c, o in outcome.items() if o == "Ausfall"}
    triage_module.build_options = functools.partial(triage_module.build_options, tools=False)
    settings = dataclasses.replace(Settings.from_env(), model=args.model)
    runs = await asyncio.gather(*(
        triage_module.triage(load(args.ohne_zins), settings, parallel=6, second_check=False) for _ in range(args.repeat)))
    for n, run in enumerate(runs, 1):
        items = {Path(i.file).stem: i for i in run.items}
        missing = sorted(set(outcome) - set(items))
        rejected = {c for c, i in items.items() if i.decision == "Aussortieren"}
        print(f"Lauf {n}: Trennschärfe {separation({c: i.score for c, i in items.items()}, failed):.2f} | "
              f"aussortiert: {len(rejected & failed)} von {len(failed)} Ausfällen, "
              f"{len(rejected - failed)} von {len(outcome) - len(failed)} anderen | "
              f"nicht bewertet: {missing or 'keine'} | {run.cost_usd or 0:.2f} USD")


if __name__ == "__main__":
    asyncio.run(main())
