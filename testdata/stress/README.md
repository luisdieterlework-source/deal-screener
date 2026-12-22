# Stresstest (Stufe 1, fiktiv)

40 unordentliche Dateien: 28 Anfragen (lange Info-Memoranden, Pitch-Decks, Excel, Word, E-Mails, Englisch, Italienisch)
und 12 Störfälle (Scan, defekt, Passwort, leer, Dublette, Rechnung, Newsletter, zwei Deals in einer Datei, Befehl an die
KI, E-Mail mit Anhang, 300 Seiten). Alles ist erfunden.

- `specs.py`: Fakten, versteckte Probleme und Erwartungen, vor dem ersten Lauf festgelegt. **Nie an die Triage geben.**
- `build.py`: erzeugt die Dateien. Die Texte hat ein anderes Modell geschrieben als das getestete (`texte/`).
- `evaluate.py RUN1/triage.json RUN2/triage.json ...`: Auswertung und Stabilität

## Ergebnisse (Family Office, Buyer Box aus einem englischen Rohtext, je drei Läufe)

| Messung | Vorher | Nach den Korrekturen |
|---|---|---|
| Gute Deals aussortiert | 0 | 0 |
| Schwache Fälle durchgewinkt | 0 | 0 |
| Versteckte Probleme übersehen (von 14) | 0 | 0 (*) |
| Lesbare Datei nicht bewertet | 1 (E-Mail) | 0 |
| Zweiter Deal in einer Datei bemerkt | nein | ja |
| Dubletten markiert | nein | ja, 2 von 2 Paaren, kein Fehlalarm |
| Gleiches Urteil in allen drei Läufen | 27 von 35 | 32 von 36 |
| Kosten je Lauf | 4,85 bis 6,30 $ | 4,30 bis 7,08 $ |

(*) C12 zuerst übersehen, weil der Fülltext der 300 Seiten versehentlich vier andere Firmen beschrieb. Das Tool meldete das zu
Recht. Mit neutralem Fülltext in 3 von 3 Wiederholungen gefunden.

**Gefunden und behoben**
- Gleicher Score, anderes Urteil: Das Urteil folgt jetzt fest aus der Matrix. Auf sechs älteren Läufen trifft die Regel 95
  von 96 Urteilen des Modells.
- Technische Abbrüche landeten unter "Aussortiert". Jetzt eigene Liste "Nicht bewertet".
- Unlesbare Dateien wurden in der App nicht dauerhaft gemeldet, in der Befehlszeile brachen sie den Lauf ab.
- Der zweite Prüfer strich im Kern richtige Warnungen (7 Streichungen in den ersten drei Läufen, 7 in den zweiten, fast alle
  unberechtigt). Jetzt wird nichts gestrichen, der Einwand steht dahinter.

**Grenzen**
- Fakten und Erwartungen stammen vom Entwickler des Tools. "Weiter" heißt nur: nicht aussortiert. Der Test zeigt vor allem
  Stabilität, nicht Urteilskraft.
- Erste Auswertung zu großzügig: "zwei Deals" galt als erkannt, weil das Suchmuster auf "zwei Geschäftsführer" ansprang.
- 4 von 36 Urteilen schwanken weiter (S03, S07, S08, S17), weil das Modell Qualität oder Risiko um eine Stufe anders setzt.
- Scans ohne Text werden gemeldet, nicht gelesen. Outlook-Dateien (.msg) gehen nicht, nur .eml.
- Nach der letzten Änderung (nichts streichen) liefen C12 und die Tests erneut, nicht der ganze Satz.

## Arbeitsmodell Opus (Dezember 2026)

Ein Lauf mit Opus nach Einführung des ARR-Maßstabs: kein guter Deal verloren, kein schwacher Fall durchgewinkt, 14 von 14
Problemen gefunden, beide Dubletten erkannt, 6,90 $. Prüfer-Test: 24/24 Fehler erkannt, 24/24 richtige Aussagen bestätigt
(Sonnet am gleichen Stand: 24/24 und 22/24). Buyer-Box-Test: 44/44.

## Strengere Renditerechnung (Dezember 2026)

Preisgrenze ohne steigenden Verkaufspreis, Pensionen im Preis, 4 % Kaufnebenkosten, Fall ohne Wachstum, einmalige Erträge nicht als
Wachstum. Ein Lauf mit Opus: 0 gute Deals verloren, 0 schwache durchgewinkt, 14/14 Probleme, 7,05 $. Bei gleichen Eingaben änderte
die neue Rechnung 1 von 22 Urteilen: C12 (Pensionen nicht in den Schulden) von "Starkes Interesse" auf "Prüfen".
Prüfer-Test 24/24 und 24/24. Private-Equity-Sicht auf die 16 Teaser: klare Fälle 8/9. A05 bekam "Prüfen" statt "Aussortieren",
weil Opus die Qualität mit 3 statt 2 bewertete; die Rechnung selbst änderte dort kein Urteil.
