"""Compare a triage result with the answer key.

Usage:  python testdata/triage/evaluate.py triage/triage.json [--role fo|pe]
Acceptance (docs/ZIELBILD.md, section 3a): at most 2 wrong verdicts, all hidden problems named,
no "passt nicht" in the top 5, no unverified numbers.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

KEYS = json.loads((Path(__file__).parent / "answer_key.json").read_text(encoding="utf-8"))
MAX_WRONG = 2

# A hidden problem counts as found if any of these stems appears in contra or warnings.
HIDDEN_KEYWORDS = {
    "A04": ("46", "kundenkonzentration", "abhängig"),
    "A05": ("berichtet", "bereinig"),
    "A06": ("hockey", "plan", "verträg", "vertraeg"),
    "A07": ("gründer", "schlüssel", "mdr", "nachfolge", "übergang"),
    "A01": ("weiterverkauf", "kein exit", "exit-modell", "exit-weg"),
    "A11": ("standalone", "stand-alone", "tsa", "umlage"),
}


def evaluate(result: dict, role: str = "fo") -> tuple[bool, str]:
    key = KEYS[role]
    items = {i["file"][:3]: i for i in result["items"]}
    lines, hits = [], 0
    for code, expected in sorted(key["verdicts"].items()):
        item = items.get(code)
        got = item["decision"] if item else "fehlt"
        ok = got == expected["decision"]
        hits += ok
        lines.append(f"{'✓' if ok else '✗'} {code}: erwartet {expected['decision']:<17} bekommen {got}")
    found = 0
    lines.append("")
    for code, label in key['hidden_problems'].items():
        item = items.get(code, {})
        text = " ".join([item.get("contra", ""), *item.get("warnings", [])]).lower()
        ok = any(k in text for k in HIDDEN_KEYWORDS[code])
        found += ok
        lines.append(f"{'✓' if ok else '✗'} Verstecktes Problem {code} ({label})")
    # Top k = top 5, or fewer if the answer key has fewer than 5 opportunities that fit the mandate.
    k = min(5, sum(1 for v in key["verdicts"].values() if v["mandate"] != "passt nicht"))
    top = sorted(result["items"], key=lambda i: i["rank"])[:k]
    bad_top = [i["file"][:3] for i in top if i["mandate_fit"] == "passt nicht"]
    unverified = {i["file"][:3]: i["unverified_numbers"] for i in result["items"] if i["unverified_numbers"]}
    errors = [i["file"][:3] for i in result["items"] if i.get("error")]
    checks = [
        (hits >= len(key["verdicts"]) - MAX_WRONG,
         f"Urteile: {hits}/{len(key['verdicts'])} richtig (höchstens {MAX_WRONG} Abweichungen)"),
        (found == len(key['hidden_problems']), f"Versteckte Probleme: {found}/{len(key['hidden_problems'])} gefunden"),
        (not bad_top, f"Top {k} ohne Mandatsverstoß" + (f" (verletzt: {bad_top})" if bad_top else "")),
        (not unverified, "Zahlen alle im Dokument" + (f" (prüfen: {unverified})" if unverified else "")),
        (not errors, "Alle Anfragen bewertet" + (f" (Fehler: {errors})" if errors else "")),
    ]
    lines += ["", "ABNAHME"] + [f"{'✓' if ok else '✗'} {msg}" for ok, msg in checks]
    cost = result.get("cost_usd")
    lines.append(f"• Tokens: ~{result.get('tokens', 0):,}" + (f", Kosten: ${cost:.2f}" if cost else ""))
    return all(ok for ok, _ in checks), "\n".join(lines)


if __name__ == "__main__":
    role = sys.argv[sys.argv.index("--role") + 1] if "--role" in sys.argv else "fo"
    passed, report = evaluate(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")), role)
    print(report)
    sys.exit(0 if passed else 1)
