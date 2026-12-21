# Ergebnisse der Triage-Läufe

| Lauf | Änderung | Urteile richtig | Versteckte Probleme | Top 5 ohne Mandatsverstoß | Kosten (15 Anfragen) |
|---|---|---|---|---|---|
| 1 | erste Version | 14/15 | 4/4 | ja | 0,48 $ |
| 2 | Teaser A02 korrigiert (Plan war inkonsistent), Zahlenprüfung kennt Mandat | 13/15 | 4/4 | ja | 0,31 $ |
| 3 | Prompt: Rendite aus FO-Sicht (Exit ODER Ausschüttung), Urteil = "lohnt sich vertiefte Prüfung?" | 13/15 | 4/4 | ja | 0,47 $ |

Modell: Sonnet. Abweichungen nur bei Grenzfällen:
- A01 Alpenblick: Lauf 2 "Prüfen" (dachte wie PE: Exit-IRR), nach Prompt-Änderung wieder richtig.
- A02 Nordlicht: in allen Läufen "Prüfen" statt "Starkes Interesse". Begründung: IRR hängt an Zukäufen.
  Lauf 3 enthält einen Rechenfehler des Tools (Post-Money inklusive Barmittel als EBITDA-Multiple, 9,4x).
- V01 Fluxwerk: Lauf 3 "Starkes Interesse" statt "Prüfen".

Musterlösung bewusst nicht an das Tool angepasst (sonst lernt der Test nur sich selbst).

## Rollen (16 Teaser, neuer Carve-out A11)

| Lauf | Rolle | Urteile richtig | Versteckte Probleme | Reihenfolge Mandat | Kosten |
|---|---|---|---|---|---|
| 4 | Family Office | 15/16 | 4/4 | ok | 0,51 $ |
| 4 | Private Equity | 15/16 | 5/5 | ok | 0,47 $ |

Die Rolle wirkt: Alle 6 Teaser, die bei FO und PE unterschiedlich zu bewerten sind, wurden richtig
unterschieden (A01, A02, A03, V01, F01 und, mit Abstrichen, A11).

Einzige Abweichung in beiden Rollen: A11 Rheinbrücke.
- FO: "Prüfen / teilweise" statt "Aussortieren", mit Hinweis "Ticket zu groß, Club Deal nötig".
  Streng nach Mandat falsch, inhaltlich nützlich.
- PE: "Prüfen" statt "Starkes Interesse". Standalone-Kosten richtig erkannt, aber die Renditerechnung
  enthält Fehler (EBITDA 2028p nach 3 Jahren als Exit-Wert für 5 Jahre, Schuldenabbau kaum berücksichtigt:
  1,6–1,9x statt rund 2,2x organisch). Zweiter Rechenfehler nach A02 (Lauf 3).
  Folgerung: Renditerechnung gehört in Code, nicht ins Sprachmodell.
