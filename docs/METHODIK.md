# Methodik: Wie das Tool die Rendite rechnet

Das Sprachmodell liest nur die Eingabewerte aus dem Dokument. Die Rechnung macht der Code
([deal_screener/returns.py](../deal_screener/returns.py)): gleiche Eingaben, gleiches Ergebnis, jeder
Schritt von Hand nachprüfbar. Es ist ein bewusst einfaches Triage-Modell, kein Finanzmodell für die
Due Diligence.

## Eingaben (aus dem Dokument gelesen)

| Eingabe | Regel |
|---|---|
| Unternehmenswert (EV) beim Einstieg | Bei einer Spanne die Mitte |
| EBITDA | Letztes Ist-Jahr, **berichtet**. Fehlende Kosten (z. B. Standalone-Kosten) werden abgezogen, „Bereinigungen“ nicht hinzugerechnet, einmalige Erträge abgezogen |
| EBITDA-Historie und -Plan | Für die Wachstumsrate, ohne einmalige Erträge |
| Nettofinanzverschuldung | Netto-Cash negativ |
| Schuldähnliche Posten | Pensionen, Gesellschafterdarlehen, offene Kaufpreisraten, sofern sie laut Dokument **nicht** in der Nettofinanzverschuldung stecken |
| Feste Mieten | Zählen nur zum Preis, wenn das Dokument sagt, dass das EBITDA vor Miete gerechnet ist (IFRS 16). Nach HGB ist die Miete schon abgezogen |
| Anteil bzw. Kapitalerhöhung | Anteilskauf: gekaufter Anteil. Kapitalerhöhung: Betrag, Anteil = Betrag / (Pre-Money + Betrag) |
| Capex | Falls nicht genannt: 15 % des EBITDA |

## Rechnung

1. **Einstiegsmultiple** = (EV + schuldähnliche Posten) / EBITDA. Grund: Der Käufer übernimmt sie, also gehören sie zum Preis.
   Beispiel: 7,5x laut Dokument plus 14,2 Mio. Pensionen bei 10,8 Mio. EBITDA sind 8,8x. Ist die Mietfrage offen, nennt die Zeile
   den Multiple, der bei IFRS 16 gelten würde, rechnet aber ohne.
2. **Zwei Rechnungen, beide werden angezeigt:**
   - *Ohne Kredit:* kein zusätzliches Fremdkapital für den Kaufpreis, bestehende Schulden bleiben.
     Maßstab für Preisgrenze und Score beim Family Office.
   - *Mit Kredit:* nur beim Mehrheitskauf. 3,5x EBITDA (höchstens 65 % des EV), bestehende Schulden werden
     refinanziert, Pensionen bleiben zusätzlich bestehen. Maßstab bei Private Equity. Kredit hebt die Rendite, aber auch das Risiko.
3. **Ticket (Eigenkapital)** = (EV − Fremdkapital + 4 % Kaufnebenkosten) × Anteil. Die Nebenkosten (Prüfung, Berater, Notar, Steuern)
   sind eine Annahme und fließen beim Verkauf nicht zurück. Bei Kapitalerhöhung: der Betrag, ohne Nebenkosten.
4. **Wachstum:**
   - Basisfall: das niedrigere aus historischem und geplantem EBITDA-Wachstum p. a., begrenzt auf ±15 %. Die Historie kann Zukäufe enthalten, der Plan kann geschönt sein, deshalb das vorsichtigere.
   - Planfall: das Planwachstum.
   - Ohne Wachstum: gleicher Deal, Ergebnis bleibt auf heutigem Stand. Wird nur angezeigt, ändert den Score nicht.
5. **Jahr für Jahr, 5 Jahre:** EBITDA wächst. Freier Cashflow = (EBITDA − Capex − 7 % Zinsen auf das
   Fremdkapital) × (1 − 25 % Steuern). Der freie Cashflow tilgt Schulden, ein Überschuss sammelt sich
   als Cash an. Es gibt keine Ausschüttungen während der Haltedauer.
6. **Exit nach 5 Jahren** zum **gleichen Multiple wie beim Einstieg** (keine Multiple-Expansion),
   aber **höchstens 8x EBITDA**. Grund: Wer teuer einsteigt, findet nicht automatisch einen Käufer,
   der genauso viel zahlt. Ohne Deckel sähe ein überteuerter Deal (z. B. 18x) rechnerisch gut aus.
   Die 8x sind eine Annahme des Tools, kein Marktwert. Die Tabelle zeigt "(gedeckelt)", wenn der Deckel greift.
   Wert des Anteils = Anteil × (Exit-EV − Nettoschulden).
7. **Multiple (MOIC)** = Wert des Anteils / Ticket. **IRR** = MOIC^(1/5) − 1.
8. **Freier Cashflow Jahr 1** in % des Eigenkapitals: Maß für die Ausschüttungsfähigkeit.
9. **Preisgrenze:** der höchste Einstiegsmultiple, bei dem der Basisfall den
   Maßstab der Rolle erreicht: Family Office 12 % pro Jahr ohne Kredit, Private Equity 20 % mit Kredit
   (Minderheiten ohne Kredit). Beide Werte sind Annahmen des Tools und folgen nicht dem Kriterientext. Gleiche Annahmen wie oben, nur
   der Kaufpreis wird verändert. Der Verkauf bleibt dabei höchstens beim verlangten Multiple: Wer mehr zahlt, verkauft nicht
   automatisch teurer. Liegt der verlangte Preis darüber, steht "Preis zu hoch". Das ist ein
   Verhandlungspunkt, kein automatischer Ausschluss. Beispiel: verlangt 18,8x, Grenze 11,5x.

## Software mit Abonnements (SaaS)

Nennt das Dokument ARR und ARR-Wachstum und ist das EBITDA positiv, misst der Code den Preis am **ARR** (jährlich
wiederkehrender Umsatz), nicht am EBITDA. Alles andere (5 Jahre, Steuern, Zinsen, Maßstab der Rolle) bleibt gleich.

| Annahme | Wert | Herkunft |
|---|---|---|
| Exit | Einstiegsmultiple, höchstens 4,5x ARR | Median 2015–2025 aus 274 Käufen privater SaaS-Firmen, EV/Umsatz ([Aventis Advisors](https://aventis-advisors.com/?p=2197)). Unter 50 Mio. $ Kaufpreis lag er bei 3,3x, die Spanne der mittleren Hälfte bei 2,6x bis 7,2x |
| Wachstum | jedes Jahr 75 % der Rate des Vorjahres, Start höchstens 50 % | Annahme. 80 % gelten bereits als Spitzenwert ([Growth Unhinged](https://www.growthunhinged.com/p/saas-growth-benchmarks-2026)) |
| EBITDA-Marge | bleibt auf dem heutigen Stand | Annahme, eher vorsichtig |

Angezeigt werden Rule of 40 (ARR-Wachstum + EBITDA auf ARR), NRR, GRR, Bruttomarge und CAC-Payback. Was fehlt, steht als "nicht
genannt" da. Richtwerte für die Qualität: NRR 103 %, GRR 91 %, Wachstum 15 % (Median, eigenfinanzierte Anbieter mit 3–20 Mio. $
ARR, [SaaS Capital 2026](https://www.saas-capital.com/blog-posts/benchmarking-metrics-for-bootstrapped-saas-companies/)).
Ohne ARR, ohne ARR-Wachstum oder bei Verlusten gilt der Weg nicht. Verlustreiche Startups bewertet weiter das Modell.

## Bewusste Vereinfachungen

- Working Capital, Verkaufskosten, Steuereffekte und Management-Beteiligung werden nicht modelliert.
- Zukäufe (Buy-and-Build) sind nur im Planfall enthalten, wenn sie im Plan stehen. Sonst nennt das
  Modell sie qualitativ als Upside.
- Für Fonds, Startups ohne EBITDA und Immobilien wird nicht gerechnet. Die Tabelle zeigt dann den Grund.
- Pensionen werden wie Bankschulden mit 7 % verzinst. Das ist eher vorsichtig.

**Zweck:** Vergleichbarkeit in der Erstsichtung. Vor jeder Investitionsentscheidung braucht es ein
eigenes Finanzmodell.

## Score-Matrix (Triage)

Jede Anfrage bekommt bis zu vier Teilwerte von 1 bis 5. Jeder Wert hat eine Begründung und eine Quelle
(Code oder Modell). Sie stehen in der App unter "Score-Matrix" und im Excel.

| Kriterium | Quelle | Wie |
|---|---|---|
| Preis | Code | Preisgrenze geteilt durch verlangten Preis: ab 1,25 = 5, ab 1,10 = 4, ab 0,95 = 3, ab 0,75 = 2, darunter 1. Bei Fonds, Startups und Sonstigem (keine Rendite berechnet) bewertet das Modell Bewertung, Gebühren bzw. Ertrag im Verhältnis zum Risiko. Ohne genannten Kaufpreis entfällt der Wert. |
| Qualität | Modell | feste Stufen je Typ (Direkt/Wachstum: Marge, wiederkehrende Umsätze, Kundenstreuung, belegtes Wachstum; Seed: Kunden, Wachstum, Team, Lead-Investor; Fonds: realisierter Track Record, Team, Strategie) |
| Risiko und Absicherung | Modell | Kapitalerhalt: Schlüsselpersonen, Klumpen, Bilanz, Kontroll- und Schutzrechte |
| Datenlage | Modell | Ist-Zahlen über mind. 3 Jahre (5) bis nur Behauptungen (1) |

**Gesamt-Score** = Mittelwert der Teilwerte. **K.o.-Regel:** Ist Qualität oder Risiko 1, ist der
Gesamt-Score höchstens 2,0, damit ein Mittelwert einen schweren Mangel nicht überdeckt.

**Urteil:** folgt fest aus der Matrix, damit gleiche Werte immer das gleiche Urteil ergeben.

| Urteil | Regel |
|---|---|
| Aussortieren | Qualität 1 oder Risiko 1, oder Qualität 2 und Preis höchstens 2. Ein hoher Preis allein genügt nie |
| Starkes Interesse | Qualität ab 4, Risiko ab 3, Preis ab 3 und Score ab 3,5 |
| Prüfen | alles andere, auch wenn kein Preis genannt ist |

**Rang:** innerhalb der Vergleichsgruppe (Direktbeteiligungen, Venture Capital, Fondsbeteiligungen, Sonstige Opportunitäten), zuerst nach Urteil,
dann nach Score. Ein Startup und ein Fonds sind nicht direkt vergleichbar.

**Nicht im Score:** Region, Größe, Ticket und Branche. Sie stehen als Fakten dabei und lassen sich in App
und Excel filtern. Es gibt kein Mandat und keine Asset Allocation.

**Buyer Box:** Eine KI ordnet den Rohtext des Investors zu einer änderbaren Kriterienliste. Jeder Eintrag braucht ein
wörtliches Zitat, das der Code im Rohtext sucht; ohne Zitat wird er nicht übernommen. Fehlende Angaben stehen als
"nicht angegeben" daneben und werden nicht abgeglichen.

**Eigene Kriterien:** Erst wenn das Urteil feststeht, bekommt das Modell die Kriterien und gleicht sie ab
(erfüllt, nicht erfüllt, unklar). Das Ergebnis ändert weder Urteil noch Score noch Rang.

**Zusätzliche Hinweise:** Freitext für einen Lauf ("Worauf soll das Tool achten?"). Das Modell sieht sich die Punkte vor dem
Urteil gezielt an und beantwortet sie je Anfrage. Wünsche zu Region, Größe oder zu einem bestimmten Urteil ändern nichts.

## Zweite Prüfung (Triage)

Eine zweite, unabhängige KI bekommt nur das Dokument, die Renditerechnung und die nackten Aussagen (Grund,
Pro, Contra, Warnungen), nicht die Überlegungen der ersten. Sie hat keinen Internetzugang.

| Ergebnis | Folge |
|---|---|
| belegt | nichts |
| ungenau | Aussage bleibt, dahinter steht "[Prüfer: richtige Angabe]" |
| falsch | Aussage bleibt mit "[Prüfer widerspricht: …]" stehen, Warnungen rücken ans Ende. Bei Grund, Pro oder Contra: Hinweis "Urteil bitte selbst prüfen" |

Zitate des Prüfers sucht der Code im Dokument. Ein erfundenes Gegenzitat streicht nichts. Urteil und Score
ändern sich nicht automatisch. Beide KIs sind dasselbe Modell und können denselben Fehler machen.

Grenzen der Score-Matrix: Qualität, Risiko und Datenlage sind begründete Einschätzungen, keine Messwerte. Die
Matrix macht sie nachprüfbar, nicht objektiv.
