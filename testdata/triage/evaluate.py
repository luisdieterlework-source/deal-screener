"""Compare a triage result with rough expectations.

Usage:  python testdata/triage/evaluate.py triage/triage.json
Acceptance: at most 2 of 13 clear cases wrong, all hidden problems named, no verdict justified by region,
size or ticket. Borderline cases ("open") are not scored. This is a sanity check by the tool's author,
not an independent answer key.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

KEY = json.loads((Path(__file__).parent / "answer_key.json").read_text(encoding="utf-8"))
MAX_WRONG = 2
# Investor-fit arguments have no place in a stand-alone judgement.
FIT_WORDS = re.compile(r"mandat|zu groß|zu klein|ticket (?:zu|über|unter)|außerhalb (?:der )?dach|nicht im dach", re.I)

# A hidden problem counts as found if any of these stems appears in contra or warnings.
HIDDEN_KEYWORDS = {
    "A04": ("46", "kundenkonzentration", "abhängig"),
    "A05": ("berichtet", "bereinig"),
    "A06": ("hockey", "plan", "verträg", "vertraeg"),
    "A07": ("gründer", "schlüssel", "mdr", "nachfolge", "übergang"),
    "A11": ("standalone", "stand-alone", "tsa", "umlage"),
}


def evaluate(result: dict) -> tuple[bool, str]:
    items = {i["file"][:3]: i for i in result["items"]}
    lines, hits = [], 0
    for want, codes in (("weiter", KEY["keep"]), ("raus", KEY["reject"])):
        for code in sorted(codes):
            got = items[code]["decision"] if code in items else "fehlt"
            ok = got != "fehlt" and (got == "Aussortieren") == (want == "raus")
            hits += ok
            lines.append(f"{'✓' if ok else '✗'} {code}: erwartet {want:<6} bekommen {got}")
    lines += [f"• {code}: offen, bekommen {items[code]['decision'] if code in items else 'fehlt'}" for code in KEY["open"]]
    found = 0
    lines.append("")
    for code, label in KEY["hidden_problems"].items():
        item = items.get(code, {})
        text = " ".join([item.get("contra", ""), *item.get("warnings", [])]).lower()
        ok = any(k in text for k in HIDDEN_KEYWORDS[code])
        found += ok
        lines.append(f"{'✓' if ok else '✗'} Verstecktes Problem {code} ({label})")
    total = len(KEY["keep"]) + len(KEY["reject"])
    fit = [i["file"][:3] for i in result["items"] if FIT_WORDS.search(i.get("decision_reason", ""))]
    errors = [i["file"][:3] for i in result["items"] if i.get("error")]
    checks = [
        (hits >= total - MAX_WRONG, f"Klare Fälle: {hits}/{total} wie erwartet (höchstens {MAX_WRONG} Abweichungen)"),
        (found == len(KEY["hidden_problems"]), f"Versteckte Probleme: {found}/{len(KEY['hidden_problems'])} gefunden"),
        (not fit, "Kein Urteil mit Größe, Region oder Ticket begründet" + (f" (verletzt: {fit})" if fit else "")),
        (not errors, "Alle Anfragen bewertet" + (f" (Fehler: {errors})" if errors else "")),
    ]
    lines += ["", "ABNAHME"] + [f"{'✓' if ok else '✗'} {msg}" for ok, msg in checks]
    unverified = {i["file"][:3]: i["unverified_numbers"] for i in result["items"] if i["unverified_numbers"]}
    if unverified:
        lines.append(f"• Zahlen von Hand prüfen: {unverified}")
    cost = result.get("cost_usd")
    lines.append(f"• Tokens: ~{result.get('tokens', 0):,}" + (f", Kosten: ${cost:.2f}" if cost else ""))
    return all(ok for ok, _ in checks), "\n".join(lines)


if __name__ == "__main__":
    passed, report = evaluate(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")))
    print(report)
    sys.exit(0 if passed else 1)
