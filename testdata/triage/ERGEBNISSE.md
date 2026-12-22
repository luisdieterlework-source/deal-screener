# Ergebnisse der Triage-Läufe

> Kosten in dieser Datei und im Stresstest sind etwas zu hoch: Bis Dezember 2026 zählte das Tool den ersten Schritt jeder
> Bewertung doppelt. Die Urteile sind davon nicht betroffen.

Läufe 1–10 prüften gegen ein Mandat und eine Rolle (Dateien in `archiv_mandat/`). Seit Lauf 11 zählt jede
Opportunity für sich. Die Ergebnisse vorher und nachher sind nicht direkt vergleichbar.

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

## Renditerechner in Code (Lauf 5 und 6)

Ablauf jetzt: Modell liest Eingabewerte aus dem Teaser, Code rechnet (docs/METHODIK.md), Modell urteilt.

| Lauf | Rolle | Urteile richtig | Versteckte Probleme | Reihenfolge Mandat | Kosten |
|---|---|---|---|---|---|
| 5 | Family Office | 16/16 | 4/4 | ok | 0,87 $ |
| 5 | Private Equity | 15/16 | 5/5 | ok | 0,83 $ |
| 6 | Family Office | 15/16 | 4/4 | ok | 0,38 $ |
| 6 | Private Equity | 16/16 | 5/5 | ok | 0,36 $ |

- Lauf 5 zählt nicht voll: Bei A01 und A11 lehnte der Code die Eingabewerte ab (Modell schrieb `null`
  für fehlende Nettoschulden). Das Tool urteilte dort ohne Rechnung. Fehler behoben, Test ergänzt.
  Lehre: Die Abnahme muss prüfen, ob der Rechner wirklich lief, nicht nur das Urteil.
- Lauf 6: Rechner lief bei allen 10 Unternehmens-Deals; bei Fonds, Startups, Krypto und Immobilien
  korrekt "nicht anwendbar".
- PE A11 jetzt richtig "Starkes Interesse": Code rechnet 2,6x / 21 % IRR (Ticket 40,9 Mio. €),
  vorher hatte das Modell selbst falsch gerechnet.
- FO A11 "Prüfen" statt "Aussortieren" (wie Lauf 4): Ticket 74,8 Mio. € über Mandat, Tool schlägt
  Co-Investor vor. Grenzfall, Musterlösung bleibt.
- Zahlenprüfung meldet bei A05 "18" (18,1x vom Code berechnet, im Text nicht als "berechnet" markiert).
  Fehlalarm, kein erfundener Wert.

Bekannte Schwäche des Rechners: Exit zum Einstiegs-Multiple. Bei überteuerten Deals (A05: 18x
berichtetes EBITDA) ergibt das eine hohe IRR (16 %). Das Modell hat das in Lauf 6 selbst als
unrealistisch eingeordnet, der Code allein würde täuschen. Kandidat für die nächste Verbesserung:
Exit-Multiple auf eine Obergrenze deckeln (z. B. Mandatsband).

## Exit-Multiple gedeckelt auf 8x (Lauf 7)

| Lauf | Rolle | Urteile richtig | Versteckte Probleme | Reihenfolge Mandat | Kosten |
|---|---|---|---|---|---|
| 7 | Family Office | 15/16 | 4/4 | ok | 0,40 $ |
| 7 | Private Equity | 15/16 | 5/5 | ok | 0,78 $ |

- Deckel greift bei A03 (18,8x), A05 (18,1x), A06, A10 (9,0x). A05 jetzt 1,1x / 2 % IRR statt 2,1x / 16 %.
- FO A03 Bergkristall (Labor-Software, 72 % wiederkehrend) kippt von "Prüfen" auf "Aussortieren":
  Code rechnet 18,8x rein, 8x raus = 1,1x. Musterlösung sagt "Prüfen, zu 10–12x nachverhandeln".
  Der feste Deckel ist für Software zu hart: genau die erwartete Schwäche.
- PE A11 "Prüfen" statt "Starkes Interesse": nicht durch den Deckel (7,7x, greift nicht), sondern weil
  das Modell die EBITDA-Historie diesmal unbereinigt las (6 % statt 7 % Wachstum): 2,4x / 19,5 % statt
  2,6x / 21 %. A11 liegt genau an der PE-Schwelle (2,5x / 20 %); 1 Prozentpunkt Wachstum kippt das Urteil.

## Preisgrenze (Lauf 8)

Neu: Code sucht den höchsten Einstiegsmultiple, bei dem der Basisfall das Ziel der Rolle erreicht
(FO 12 % IRR, PE 20 % IRR), und vergleicht ihn mit dem verlangten Preis.

| Lauf | Rolle | Urteile richtig | Versteckte Probleme | Reihenfolge Mandat | Kosten |
|---|---|---|---|---|---|
| 8 | Family Office | 16/16 | 4/4 | ok | 0,94 $ |
| 8 | Private Equity | 14/16 | 5/5 | ok | 0,81 $ |

- FO A03 wieder richtig "Prüfen": verlangt 18,8x, Grenze 11,9x. Nächste Frage des Tools: "Ist der
  Verkäufer bereit, den Preis auf rund 12x EBITDA zu senken?" Deckt sich mit der Musterlösung (10–12x).
- PE A11 "Prüfen": verlangt 7,7x, Grenze 7,5x. Grenzfall an der Schwelle (siehe Lauf 7), Tool fragt
  nach Preis 7,5x. Inhaltlich vertretbar, Musterlösung bleibt.
- PE A01 "Starkes Interesse" statt "Prüfen": Preis passt (6,3x, Grenze 6,6x). Das versteckte Problem
  (Verkäufer will keinen Weiterverkauf) steht als nächste Frage, wurde aber nicht als Bremse gewertet.
- Fehler nach dem Lauf gefunden und behoben: Bei Nettoschulden über 1x EBITDA meldete die Suche
  fälschlich "nicht erreichbar" (FO A04, A08, A10; alle aus Mandatsgründen aussortiert, Urteile
  unverändert). Grenzen aus den gespeicherten Eingaben nachgerechnet, Test ergänzt.

## Stabilitätstest (Family Office, 3 Läufe mit identischem Code)

Alle 16 Urteile in allen 3 Läufen gleich und richtig (16/16, versteckte Probleme 4/4), je 0,37 $.
Einzige Abweichung: Lauf 1 meldet bei A03 eine Zahl "13" als nicht im Dokument (Zahlenprüfung,
kein Urteilsfehler). Die Schwankung bei PE A11 (Lauf 7/8) liegt also am Grenzfall, nicht an
allgemeiner Unruhe des Modells. Lauf 2 ist das Beispiel in der App (examples/triage/family_office.json).

## Score-Matrix (Lauf 9)

Score jetzt aus 5 Teilwerten: Mandat und Preis vom Code, Qualität, Risiko und Datenlage vom Modell
nach festen Stufen je Deal-Typ; K.o.-Regel: bei Mandatsverstoß höchstens 2,0 (docs/METHODIK.md).

| Lauf | Rolle | Urteile richtig | Versteckte Probleme | Reihenfolge Mandat | Kosten |
|---|---|---|---|---|---|
| 9 | Family Office | 16/16 | 4/4 | ok | 0,90 $ |
| 9 | Private Equity | 15/16 | 5/5 | ok | 0,88 $ |

- Score und Urteil widersprechen sich nicht mehr: FO alle "Aussortieren" 1,0–2,6, alle "Prüfen"
  3,0–3,6, "Starkes Interesse" 4,4–4,6.
- PE A11 wieder "Prüfen" (Grenzfall an der 20-%-Schwelle, siehe Lauf 7/8).
- Zahlenprüfung meldet bei A05 erneut "18" (18,1x vom Code, nicht als "berechnet" markiert); Fehlalarm.
- Lauf 9 FO ist das neue Beispiel in der App.

## Test mit echten öffentlichen Dokumenten (Lauf 10)

9 öffentliche Unterlagen von 2026: 6 Anleihe-Prospekte (57–158 Seiten) und 3 Informationsblätter
von Crowd-Plattformen. Mandat: MANDAT.md (Family Office), unverändert. Firmennamen stehen bewusst
nicht hier.

| Prüfpunkt | Ergebnis |
|---|---|
| Mandat | 9/9 "passt nicht" (8 Anleihen, 1 kleiner Streubesitz-Anteil statt Beteiligung mit Mitsprache) |
| Lange Dokumente | Vor der Reparatur las das Tool nur die ersten 120.000 Zeichen. In drei geprüften Prospekten beginnt die GuV erst nach 230.000–340.000 Zeichen. Jetzt liest es Anfang plus Finanzseiten; ausgelassene Seiten bleiben ungelesen. |
| Warnsignale (Stichprobe am Original) | Die meisten geprüften Aussagen stimmen, z. B. Zinsdeckung 0,86, "normalisiertes" EBITDA 57 % über berichtetem, zwei verschiedene Jahresergebnisse im selben Prospekt, Emissionskosten 12 %. |
| Fehler des Tools | (1) Ausstehende Alt-Anleihen mit 22,0 statt 16,0 Mio. € angegeben. (2) Widerspruch bei Tranchen gemeldet, den der Prospekt auf derselben Seite auflöst. (3) Kundenabhängigkeit richtig, aber eine der zwei Seitenangaben falsch. |
| Zahlenprüfung | 25 Markierungen, davon 4 Datumsangaben, viele durch TEUR/Mio. Nach der Korrektur bleibt 1 (im PDF zusammenklebende Spalten, Zahl richtig). Preis dafür: Bei Prospekten rutschen 4–8 % zufällig erfundener Zahlen durch (vorher 2–5 %), bei den Teasern unverändert 1 %. |
| Kosten | 3,78 $, im Schnitt 0,42 $ je Dokument (erfundene Teaser: rund 0,06 $) |

Fehler (1) blieb unbemerkt, weil die Zahlenprüfung Pro, Contra und Warnungen nicht abdeckte.

**Nachtrag, Zahlenprüfung erweitert** (nachgerechnet auf den gespeicherten Läufen 9 und 10, kein neuer Lauf):
Sie prüft jetzt auch Pro, Contra, Warnungen und Investment Case und markiert die falschen 22,0 Mio. €.
Die übrigen 5 Markierungen in 41 Bewertungen sind Fehlalarme (gerundet oder selbst gerechnet ohne
"(berechnet)", einmal zusammenklebende PDF-Spalten). Zufällig erfundene Zahlen rutschen bei Prospekten
zu 2–6 % durch, bei drei geprüften Teasern zu 1 %. Glatte Beträge wie "22,0" sind schwächer geprüft:
9–27 % bei Prospekten. Falsche Aussagen ohne falsche Zahl (Fehler 2) und falsche Seiten (Fehler 3) erkennt sie nicht.

Grenze dieses Tests: Anleihen sind kein Beteiligungs-Deal-Flow. "Aussortieren" ist richtig, sagt
aber nichts über die Urteilskraft bei passenden Deals. Dafür braucht es echte Beteiligungsunterlagen.

## Ohne Mandat: jede Opportunity für sich (Läufe 11 und 12)

Mandat und Rollen sind entfernt. Score aus Qualität, Preis, Risiko und Datenlage; Rang je Vergleichsgruppe.
Die Erwartungen (`answer_key.json`) wurden vor Lauf 11 festgelegt. Sie sind gröber als die alte
Musterlösung: 13 klare Fälle (weiter oder raus), 3 offene.

| Lauf | Klare Fälle | Versteckte Probleme | Verteilung | Kosten |
|---|---|---|---|---|
| 11 | 13/13 | 5/5 | 4 Starkes Interesse, 7 Prüfen, 5 Aussortieren | 0,89 $ |
| 12 (gleicher Code) | 13/13 | 5/5 | gleich, alle 16 Urteile identisch | 0,40 $ |

- A08 (USA) und A11 (großes Ticket) flogen früher wegen des Mandats raus, jetzt "Starkes Interesse".
- Kein Urteil wird mit Region, Größe oder Ticket begründet (Wortsuche in den Begründungen).
- Der Score schwankt zwischen den Läufen um höchstens 0,5 Punkte. Bei den Unternehmen tauschen Rang 6 und 7.
- Schwäche: 11 von 16 bleiben im Rennen, vorher 6. Das Urteil filtert weniger, die Rangfolge zählt mehr.
- Schwäche: Die Zahlenprüfung markiert 5 (Lauf 11) und 7 (Lauf 12) Bewertungen. Die Markierungen sind nicht
  einzeln am Dokument geprüft.
- Die Erwartungen stammen vom Autor des Tools. Das ist eine Plausibilitätsprüfung, kein unabhängiger Beweis.

## Rollen und eigene Kriterien zurück, nur als Abgleich (Lauf 13)

Die Rolle ist der Blickwinkel. Die Kriterien bekommt das Modell erst, wenn das Urteil feststeht.
Erwartungen wieder vor dem Lauf festgelegt (PE: 9 klare, 7 offene Fälle).

| Rolle | Klare Fälle | Versteckte Probleme | Verfehlte Kriterien erkannt | Verteilung | Kosten |
|---|---|---|---|---|---|
| Family Office | 13/13 | 5/5 | 8/8 | 4 Starkes Interesse, 7 Prüfen, 5 Aussortieren | 1,72 $ |
| Private Equity | 9/9 | 5/5 | 8/8 | 2 Starkes Interesse, 9 Prüfen, 5 Aussortieren | 1,75 $ |

- Family Office: alle 16 Urteile wie in Lauf 11 und 12.
- Private Equity ist strenger beim Preis: A02 und A11 "Prüfen" statt "Starkes Interesse" (20 % nicht erreicht).
- A08 (USA) bleibt "Starkes Interesse", daneben steht "nicht erfüllt: Region".
- Die Zahlenprüfung markiert 4 (FO) und 7 (PE) Bewertungen, nicht einzeln am Dokument geprüft.
- Je Rolle nur ein Lauf in dieser Fassung. Die Erwartungen stammen vom Autor des Tools.
- Der Family-Office-Lauf ist das Beispiel in der App.

## Zweiter Prüfer (Lauf 14)

Eine zweite, unabhängige KI vergleicht Grund, Pro, Contra und Warnungen mit dem Dokument.

| Test | Ergebnis |
|---|---|
| 24 eingebaute Fehler (vor dem ersten Lauf festgelegt) | 24 erkannt, in beiden Messungen |
| 24 richtige Aussagen | 0 zu Unrecht gestrichen, 0 bzw. 1 zu Unrecht korrigiert |
| Bekannte Fehler aus Lauf 10 (echte Prospekte) | Erste Fassung 1 von 2. Nach einer Regel für mehrteilige Aussagen 2 von 2: 22,0 auf 16,0 Mio. € berichtigt, Tranchen-Widerspruch aufgelöst |
| Voller Lauf, beide Rollen | 248 Aussagen, 11 Einwände. Von Hand: 7 berechtigt, 4 Haarspalterei. Nichts gestrichen |

- Der Tranchen-Fall diente zum Nachbessern und ist deshalb kein unabhängiger Beleg mehr.
- Korrektur zu Lauf 10, Fehler (3): Die Aussage "wenige Großkunden, u. a. Volkswagen (S. 10, 128)" ist belegt. S. 10
  nennt die Abhängigkeit von Großkunden, S. 128 die Verträge. Das war kein Fehler des Tools.
- Verworfen: eine Zusatzregel gegen Haarspalterei. Sie brachte 12 statt 11 Einwände, strich eine richtige
  Warnung (A03) und übersah zwei berechtigte Einwände.
- Die eingebauten Fehler sind eindeutig und die Teaser kurz. Bei langen Dokumenten und feinen Fehlern ist die
  Trefferquote vermutlich niedriger.
- Urteile: klare Fälle 13/13 (Family Office) und 9/9 (Private Equity). Kosten je Lauf 1,32 $ und 1,37 $
  (mit zweiter Prüfung; die Kosten schwanken je nach Zwischenspeicher).
- Lauf 14 Family Office ist das Beispiel in der App.

## Lauf 15: Urteil aus der Matrix, Buyer Box

Family Office mit einer Buyer Box aus Fließtext (`testdata/buyer_box/R5_fo_fliesstext.txt`), Private Equity mit der fertigen
Liste: klare Fälle 13/13 und 9/9, versteckte Probleme je 5/5, verfehlte Kriterien je 8/8. Kosten 1,79 $ und 1,75 $.

Zweiter Prüfer, alter und neuer Prompt je dreimal: 24/24 Fehler erkannt, 0 richtige Aussagen gestrichen, 2 bis 3 von 24
unnötig korrigiert, kein Unterschied zwischen den Prompts. In einem weiteren Lauf waren es 4. Der frühere Wert (0 bis 1) war zu
günstig. Seit dem Stresstest streicht der Prüfer nichts mehr, siehe `testdata/stress/README.md`.
