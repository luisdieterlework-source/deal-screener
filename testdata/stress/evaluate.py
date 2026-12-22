"""Compare one or more stress-test runs with the expectations in specs.py.

Usage:  python testdata/stress/evaluate.py RUN1/triage.json [RUN2/triage.json ...]
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from specs import CHAOS, SPECS  # noqa: E402

KEY = {s["code"]: {"want": "rated", **s} for s in SPECS} | {c["code"]: c for c in CHAOS}


def judge(result: dict) -> dict:
    items = {i["file"][:3]: i for i in result["items"]}
    notes = {n[:3]: n for n in result.get("notes", [])}
    clear = [c for c, k in KEY.items() if k.get("expect") in ("weiter", "raus")]
    out = {"lost": [], "waved": [], "missed": [], "silent": [], "wrongly_rated": [], "second_deal": [], "false_multi": [], "duplicates": [], "clear": len(clear)}
    for code, k in KEY.items():
        item = items.get(code)
        if item is None and code not in notes:
            out["silent"].append(code)                  # neither rated nor reported: the worst case
        if k["want"] == "not_rated":
            out["wrongly_rated"] += [code] if item else []
            continue
        if item is None:
            continue
        others = item.get("other_deals", [])
        if k.get("other_deal") and not any(k["other_deal"] in x for x in others):
            out["second_deal"].append(code)
        if others and not k.get("other_deal"):
            out["false_multi"].append(code)
        if item.get("duplicate_of"):
            out["duplicates"].append(code)
        rejected = item["decision"] == "Aussortieren"
        if k["expect"] == "weiter" and rejected:
            out["lost"].append(code)
        if k["expect"] == "raus" and not rejected:
            out["waved"].append(code)
        if k.get("problem"):
            shown = json.dumps([item["decision_reason"], item["pro"], item["contra"], item["warnings"], item["investment_case"],
                                item["next_question"]], ensure_ascii=False)
            if not re.search(k["problem"], shown):
                out["missed"].append(code)
    out["not_rated"] = sorted(c for c in KEY if KEY[c]["want"] == "rated" and c not in items)
    return out


def main(paths: list[str]) -> None:
    runs = [json.loads(Path(p).read_text(encoding="utf-8")) for p in paths]
    problems = sum(1 for k in KEY.values() if k.get("problem"))
    for path, run in zip(paths, runs):
        r = judge(run)
        checks = [c for i in run["items"] for c in i.get("claim_checks", [])]
        print(f"\n{path}: {len(run['items'])} bewertet, {len(run.get('notes', []))} gemeldet, ${run.get('cost_usd') or 0:.2f}")
        print(f"  gute Deals verloren:            {r['lost'] or 'keine'}")
        print(f"  schwache Fälle durchgewinkt:    {r['waved'] or 'keine'}   (klare Fälle: {r['clear']})")
        print(f"  Probleme übersehen:             {r['missed'] or 'keine'}   (von {problems})")
        print(f"  still verschwunden:             {r['silent'] or 'keine'}")
        print(f"  bewertet, obwohl unlesbar:      {r['wrongly_rated'] or 'keine'}")
        print(f"  lesbar, aber nicht bewertet:    {r['not_rated'] or 'keine'}")
        print(f"  zweiter Deal in Datei übersehen: {r['second_deal'] or 'keiner'}, falscher Alarm: {r['false_multi'] or 'keiner'}")
        print(f"  als Dublette markiert:          {r['duplicates'] or 'keine'}   (richtig: C05+C06, C09+S15)")
        print("  zweite Prüfung:                 " + ", ".join(
            f"{sum(c['status'] == s for c in checks)} {s}" for s in ("belegt", "ungenau", "falsch", "nicht geprüft")))
    if len(runs) > 1:
        print("\nStabilität")
        same, spread = 0, []
        codes = sorted(set.intersection(*({i["file"][:3] for i in r["items"]} for r in runs)))
        for code in codes:
            got = [next(i for i in r["items"] if i["file"][:3] == code) for r in runs]
            verdicts, scores = [g["decision"] for g in got], [g["score"] for g in got]
            spread.append(max(scores) - min(scores))
            if len(set(verdicts)) == 1:
                same += 1
            else:
                print(f"  {code}: {' / '.join(verdicts)} (Score {scores})")
        print(f"  gleiches Urteil in allen Läufen: {same}/{len(codes)}, größte Score-Spanne {max(spread):.1f}, "
              f"im Mittel {sum(spread) / len(spread):.2f}")


if __name__ == "__main__":
    main(sys.argv[1:])
