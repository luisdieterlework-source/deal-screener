"""Investor roles: the lens through which an opportunity is judged (docs/ZIELBILD.md, section 3a).

The role defines HOW to think (return logic, what matters). The investor's own criteria (region, size,
stake) are a separate text. They are compared after the verdict and never change it.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

EXAMPLE_CRITERIA = Path(__file__).resolve().parent.parent / "testdata" / "triage"


@dataclass(frozen=True)
class Role:
    key: str
    label: str
    persona: str          # who you are
    focus: str            # what matters most from this point of view
    example_file: str     # example criteria in testdata/triage/
    leverage: float       # acquisition debt in x EBITDA behind the price limit (majority deals only)
    target_irr: float     # yardstick for the price limit

    def example_criteria(self) -> str:
        path = EXAMPLE_CRITERIA / self.example_file
        return path.read_text(encoding="utf-8") if path.exists() else ""


FAMILY_OFFICE = Role(
    key="fo", label="Family Office", persona="ein erfahrener Investment Manager eines Family Office",
    focus="""- Kapitalerhalt zuerst, langer Atem, kein Zwang zum Verkauf.
- Zwei Renditewege zählen: Wertzuwachs beim Verkauf ODER laufende Ausschüttungen (freier Cashflow in % des
  Eigenkapitals laut Renditerechnung). Einer davon genügt.
- Maßstab ist die Rendite ohne Kredit. Dass sie nur mit Kredit gut aussieht, ist ein Risiko.""",
    example_file="KRITERIEN.md", leverage=0.0, target_irr=0.12)

PRIVATE_EQUITY = Role(
    key="pe", label="Private Equity", persona="ein erfahrener Investment Manager eines Private-Equity-Fonds",
    focus="""- Rendite entsteht beim Verkauf in 4–6 Jahren: Ergebniswachstum, Schuldenabbau, Hebel.
- Bei Mehrheiten besonders wichtig: Tragen die Cashflows einen Kredit, welche Hebel zur Wertsteigerung gibt es
  (Zukäufe, operative Verbesserung), wer kauft später? Will der Verkäufer keinen Weiterverkauf, ist das eine
  Kernfrage.
- Maßstab ist bei Mehrheiten die Rendite mit Kredit.""",
    example_file="KRITERIEN_PE.md", leverage=3.5, target_irr=0.20)

ROLES: dict[str, Role] = {r.key: r for r in (FAMILY_OFFICE, PRIVATE_EQUITY)}
