"""Investor roles: the lens through which an opportunity is judged (docs/ZIELBILD.md, section 3a).

The role defines HOW to think (return logic, what matters). The mandate supplies a client's
concrete numbers (ticket, region, sectors). Each role needs its own answer key before it ships.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

EXAMPLE_MANDATES = Path(__file__).resolve().parent.parent / "testdata" / "triage"


@dataclass(frozen=True)
class Role:
    key: str
    label: str
    persona: str        # who you are
    guiding_question: str
    criteria: str       # type-specific quality criteria
    returns: str        # how returns are judged
    example_mandate: str  # file name in testdata/triage/
    acquisition_leverage: float = 0.0  # x EBITDA used by the return calculator for majority deals
    max_exit_multiple: float = 8.0     # exit never above this (x EBITDA), see docs/METHODIK.md
    target_irr: float = 0.12           # hurdle for the price limit (base case)

    def load_example_mandate(self) -> str:
        path = EXAMPLE_MANDATES / self.example_mandate
        return path.read_text(encoding="utf-8") if path.exists() else ""


FAMILY_OFFICE = Role(
    key="fo",
    label="Family Office",
    persona="Investment Manager eines Family Office",
    guiding_question="Wäre es verantwortungsvoll, hier Kapital der Familie anzulegen, gemessen an "
                     "Rendite, Risiko und allen Eckdaten?",
    criteria="""   - Direkt/Wachstum: Marge (berichtet, nicht bereinigt), Wiederkehr, Kunden, Management, Preis.
   - Seed/Venture: Team, Traktion, Lead-Investor, Bewertung, Runway.
   - Fonds: Track Record (TVPI, IRR, DPI der Vorgängerfonds), Gebühren, Team, Strategie-Fit.""",
    returns="""RENDITE AUS SICHT EINES FAMILY OFFICE
- Ein Family Office muss nicht verkaufen. Prüfe BEIDE Wege, die das Mandat nennt: Rendite bei
  Exit (IRR/Multiple) UND laufende Ausschüttungsrendite bei dauerhaftem Halten. Erfüllt einer der
  beiden Wege das Mandat plausibel, ist die Rendite ausreichend. Denke nicht wie ein PE-Fonds.
- Für den Ausschüttungsweg nutze den freien Cashflow in % des Eigenkapitals aus der Renditerechnung.""",
    example_mandate="MANDAT.md",
)

PRIVATE_EQUITY = Role(
    key="pe",
    label="Private Equity",
    persona="Investment Manager eines Private-Equity-Buyout-Fonds",
    guiding_question="Erreichen wir mit diesem Deal die Zielrendite des Fonds beim Exit, und tragen "
                     "Cashflows und Struktur eine Akquisitionsfinanzierung?",
    criteria="""   - Buyout: Kontrolle (Mehrheit), Marge (berichtet, nicht bereinigt), Cash-Conversion, Hebelfähigkeit
     (wie viel Fremdkapital tragen die Cashflows), Wertsteigerungshebel (Buy-and-Build, operative
     Verbesserung), Management-Rückbeteiligung, realistische Exit-Wege und -Käufer.
   - Carve-out: Standalone-Kosten, Übergangsleistungen (TSA), Abhängigkeit vom Verkäufer.
   - Minderheiten, Startups, Fonds-Anteile und Immobilien sind für einen Buyout-Fonds in der Regel
     nicht investierbar; das Mandat entscheidet.""",
    returns="""RENDITE AUS SICHT EINES PE-FONDS
- Rendite entsteht beim Exit in 4–6 Jahren: aus EBITDA-Wachstum, Schuldenabbau und Hebel. Laufende
  Ausschüttungen sind kein Renditeweg. Maßgeblich ist der Basisfall der Renditerechnung (Exit-Multiple
  gleich Einstieg, höchstens 8x). Werttreiber, die dort nicht enthalten sind (z. B. Zukäufe), darfst du qualitativ
  als Upside nennen.
- Ein Verkäufer, der keinen Weiterverkauf will, passt schlecht zum Exit-Modell: das ist eine
  Kernfrage.""",
    example_mandate="MANDAT_PE.md",
    acquisition_leverage=3.5,
    target_irr=0.20,
)

ROLES: dict[str, Role] = {r.key: r for r in (FAMILY_OFFICE, PRIVATE_EQUITY)}
