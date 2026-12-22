"""Measure the buyer box on four messy raw texts (costs a few cents).

Usage:  python testdata/buyer_box/evaluate.py [--model MODEL] [--repeat N]
"""

from __future__ import annotations

import asyncio
import dataclasses
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent.parent))

from deal_screener.buyer_box import BuyerBox, generate_buyer_box  # noqa: E402
from deal_screener.config import Settings  # noqa: E402
from deal_screener.roles import ROLES  # noqa: E402


def problems(box: BuyerBox, want: dict) -> list[str]:
    out = []
    for name, pattern in want["must"].items():
        values = [e.value for e in box.entries if e.field == name]
        if not any(re.search(pattern, v, re.I) for v in values):
            out.append(f"{name}: erwartet /{pattern}/, bekommen {values or 'nichts'}")
    out += [f"{name}: sollte fehlen, ist aber gefüllt" for name in want["missing"] if name not in box.missing]
    text = box.to_markdown("")
    out += [f"verboten, aber enthalten: /{p}/" for p in want["forbid"] if re.search(p, text, re.I)]
    return out


async def main() -> int:
    arg = lambda name, default: sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default
    settings = Settings.from_env()
    settings = dataclasses.replace(settings, model=arg("--model", settings.model))
    cases = json.loads((HERE / "erwartung.json").read_text(encoding="utf-8"))["cases"]
    jobs = [(f, w) for _ in range(int(arg("--repeat", "1"))) for f, w in cases.items()]
    boxes = await asyncio.gather(*(generate_buyer_box((HERE / f).read_text(encoding="utf-8"), ROLES[w["role"]], settings)
                                   for f, w in jobs))
    bad = checks = 0
    for (f, want), box in zip(jobs, boxes):
        found = problems(box, want)
        bad += len(found)
        checks += len(want["must"]) + len(want["missing"]) + len(want["forbid"])
        print(f"\n== {f}\n{box.to_markdown(want['role'])}fehlt: {box.missing}\nRückfragen: {box.questions}"
              f"\nohne Beleg: {[(e.field, e.value, e.quote) for e in box.rejected]}")
        print("\n".join(f"✗ {p}" for p in found) or "✓ alles wie erwartet")
    print(f"\nPrüfpunkte: {checks - bad}/{checks}, Kosten ${sum(b.cost_usd for b in boxes):.2f}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
