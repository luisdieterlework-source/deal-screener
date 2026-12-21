# Zielbild: Deal Screener für Family Offices (DACH-Mittelstand)

Stand: 2026-12-21. Dieses Dokument legt fest, woraufhin wir bauen und woran wir ein gutes Ergebnis messen.

## 1. Ziel in einem Satz

Ein Investment-Team gibt eine oder viele Opportunities ein (URL, Teaser, Jahresabschluss) und bekommt
in Minuten ein belastbares, quellengeprüftes Screening, mit dem es entscheiden kann: tiefer prüfen
oder aussortieren.

## 2. Nutzer und Use Cases

**Hauptnutzer:** Investment-Team eines Family Office (CEO, Investment Manager, Analyst).
Daneben: Business Angels, Privatinvestoren, M&A-Boutiquen.

| Use Case | Eingabe | Ergebnis |
|---|---|---|
| **A. Einzel-Memo** | 1 URL, optional Dokumente | Memo, max. 2 Seiten |
| **B. Deal-Flow-Triage** (Hauptnutzen) | 10–30 Opportunities, gemischt (Direktbeteiligung, Seed, Wachstum, Fonds) | Rangliste mit Urteil, Fit-Score, Kernzahlen, Red Flags; Top-Kandidaten mit Einzel-Memo |
| **C. Dokument + Web** | Teaser, Info-Memorandum oder Jahresabschluss als PDF plus URL | Memo, das Dokument und Web-Recherche abgleicht; Widersprüche werden als Red Flag markiert |

## 3. Aufbau des Memos (max. 2 Seiten inkl. Quellen)

0. **Kopf:** Urteil (Aussortieren / Prüfen / Starkes Interesse), 3 Gründe, Scores 1–5
   (Geschäftsmodell, Marktposition, Finanzen, Management/Nachfolge, Burggraben)
1. **Kennzahlen-Box:** Umsatz, EBITDA/Ergebnis, Mitarbeiter, Gründung, Sitz, Rechtsform, Eigentümer,
   letzter verfügbarer Abschluss. Jeder Wert mit Jahr und Quelle oder "unbekannt"
2. **Geschäftsmodell und Marktposition:** was, für wen, Umsatzlogik, Nische, Marktanteil
3. **Eigentümer, Management, Nachfolge:** Familie/Gesellschafter, Geschäftsführung, Nachfolgesituation
4. **Wettbewerb:** Tabelle mit 4–6 Wettbewerbern (Größe, Eigentümer, Unterschied)
5. **Investment-These und Werttreiber:** was ein Investor beitragen kann (Buy-and-Build,
   Internationalisierung, Digitalisierung, Professionalisierung)
6. **Red Flags:** feste Kategorien, jede mit Ergebnis "gefunden (Quelle)" oder "gesucht, nichts gefunden"
   - Rechtsstreit/Klagen · Insolvenz/Finanzprobleme · Stellenabbau/Werksschließung ·
     Managementwechsel · Regulierung/ESG/Reputation · Kunden- oder Lieferantenverlust
7. **IC-Simulation:** 3 zum Fall passende Investoren-Sichten (siehe 5.)
8. **Fragen an Eigentümer/Management:** firmenspezifisch, keine Standardfragen
9. **Mögliche Käufer und Co-Investoren:** je mit einer Zeile Begründung
10. **Quellen und Recherche-Protokoll:** nummerierte Quellen, dazu die tatsächlich gestellten
    Suchanfragen (Beleg, dass gesucht wurde)

## 3a. Deal-Flow-Triage (Use Case B)

**Ziel:** Ein Family Office lädt den Deal-Flow einer Woche (10–30 Anfragen) hoch und bekommt in
wenigen Minuten eine Rangliste: welche 2–3 sich lohnen und **warum**. Leitfrage bei jeder Anfrage:
*Wäre es verantwortungsvoll, hier Kapital der Familie bzw. der Mandanten zu allokieren, gemessen an
Rendite, Risiko und allen verfügbaren Eckdaten?* Die Rangliste soll so sortieren wie ein
erfahrenes Investment Committee.

**Grundsatz: Ersteinschätzung, keine Investitionsentscheidung**
- Die Triage beantwortet nur: *Lohnt sich die vertiefte Prüfung?* Ob investiert wird, entscheidet
  die nächste Ebene (Memo, eigenes Modell, Gespräche). Die Leitfrage oben ist der Maßstab, nicht
  die Entscheidung.
- Ein fälschlich aussortierter guter Deal ist verloren, ein fälschlich geprüfter kostet eine
  Stunde. Darum im Zweifel "Prüfen".
- "Aussortieren" nur mit klarem Grund: harter Mandatsverstoß (Region, Ticket, Ausschluss) oder
  klar schwache Qualität (z. B. schrumpfendes Geschäft, unplausibler Plan). Der Grund steht in der
  Zeile, damit man dem Absender schnell und begründet absagen kann.
- Ein zu hoher Preis ist ein Verhandlungspunkt: Urteil "Prüfen", nächste Frage nach der
  Preisgrenze. Nur wenn Preis und Qualität beide nicht passen, wird aussortiert.
- Gegenrisiko: Steht fast alles auf "Prüfen", filtert die Triage nicht mehr. Anteil der
  "Prüfen"-Urteile bei echtem Deal-Flow beobachten (Testsatz FO: 4 von 16, dazu 2 "Starkes Interesse").

**Eingabe**
- Pro Anfrage ein Dokument (Teaser, Info-Memorandum, Pitch-Deck, Fonds-Factsheet), optional eine URL.
- Einmalig das Mandat des Family Office: Ticketgröße, Region, Branchen, Ausschlüsse,
  Quote pro Typ (Direkt, Venture, Fonds). In der App anpassbar.

**Ablauf in zwei Stufen**
1. **Triage pro Anfrage:** günstiges Modell (Sonnet), Dokument ist die Hauptquelle, kurze
   Web-Prüfung (Existenz, offensichtliche Red Flags).
2. **Vertiefung:** Top-Kandidaten per Klick als volles Memo (Opus plus Jahresabschluss).

**Ergebnis pro Anfrage (eine Zeile)**

| Feld | Inhalt |
|---|---|
| Rang, Projekt, Typ | Direktbeteiligung, Wachstum, Seed/Venture oder Fonds |
| Mandat | passt / teilweise / passt nicht, mit Grund (z. B. "Ticket zu groß") |
| Urteil, Score | Aussortieren / Prüfen / Starkes Interesse, Score 1–5 |
| Kernzahlen | 3 Zahlen je nach Typ (z. B. Umsatz, EBITDA-Marge, Wachstum) |
| Bewertung | Kaufpreis, Multiple oder Pre-Money, falls genannt, sonst "nicht genannt" |
| Wachstumsstory | in einem Satz: woher soll das Wachstum kommen |
| Rendite | IRR/Multiple laut Dokument, falls genannt, plus Plausibilität: passt sie zur Historie? |
| Stärkstes Pro, stärkstes Contra | je ein Satz mit Seitenangabe |
| Nächste Frage | die eine Frage, die als Nächstes geklärt werden muss |

Für die Top-Kandidaten zusätzlich ein **Investment Case in 3 Sätzen:** warum sich das lohnt,
was schiefgehen kann, warum das Chance-Risiko-Verhältnis trotzdem stimmt.

**Regeln**
- Reihenfolge: erst Mandat (Ausschluss), dann Qualität. Man sieht sofort, warum etwas rausfliegt.
- Pro Typ eigene Kriterien. Fonds (einfach in v1): Track Record, Gebühren, Team, Strategie-Fit.
- Jede Zahl mit Seitenangabe. Aussagen aus dem Teaser heißen "laut Teaser": Verkaufsmaterial,
  kein geprüfter Fakt.
- **Kritischer Blick:** aktiv nach Schönfärberei suchen: Plan steil, Historie flach; "bereinigtes"
  EBITDA mit vielen Sonderposten; Kundenkonzentration; Gründer will sofort raus; Rendite-
  versprechen ohne Herleitung.
- **Anonyme Teaser:** Bewertung nur aus dem Dokument. Eine Vermutung, um welche Firma es sich
  handelt, darf als separater Hinweis stehen ("vermutlich X, unbestätigt", nur bei mindestens zwei
  unabhängigen Übereinstimmungen). Sie fließt nie in Urteil oder Score ein, und es wird nie
  Kontakt zur Firma aufgenommen.

**Ausgabe:** Tabelle in der App, Excel-Export, Übersicht auf 1 Seite als PDF.

**Abnahme mit dem Testpaket** (fiktive Mandate für FO und PE, 16 fiktive Teaser, Musterlösung pro Rolle vorab)
- Höchstens 2 Urteile weichen von der Musterlösung ab (pro Rolle).
- Alle eingebauten versteckten Probleme werden gefunden.
- Keine Anfrage außerhalb des Mandats in den Top 5.
- Keine erfundene Zahl: jede Zahl im Dokument auffindbar.
- Kosten pro Anfrage als Richtwert höchstens ein Fünftel eines Einzel-Memos, in der App angezeigt.

**Rollen (Brille) und Mandat (Zahlen):** Die Rolle legt fest, wie gedacht wird. Das Mandat liefert
die konkreten Werte eines Kunden.
- Family Office: jetzt (Kapitalerhalt, Ausschüttung oder Exit, kein Exit-Zwang).
- Private Equity: als Nächstes (Exit-Rendite in 4–6 Jahren, Hebel, Buy-and-Build). Eigene Musterlösung.
- Nicht geplant: VC (nicht unser Fokus, Seed-Quote im FO-Mandat deckt das ab) und M&A-Berater
  (nutzt die Rolle seines Mandanten; Sell-Side mit Käuferliste wäre ein eigenes Produkt).
- Die IC-Simulation im Einzel-Memo bleibt für jede Rolle: Sie liefert die Gegenstimmen zur eigenen Brille.

**Nicht in v1:** E-Mail-Postfach, Datenbank früherer Deals, Login.

**Später: unabhängige Tests** (Testpaket und Musterlösung stammen vom selben Autor, das ist eine Schwäche)
1. Rückblick-Test: letzter Jahresabschluss vor einer bekannten Krise (Insolvenz, Sanierung) plus
   Gegenproben mit guter Entwicklung. Die Wirklichkeit liefert die Musterlösung.
2. Blind-Bewertung: ein M&A-Praktiker bewertet die 15 Teaser ohne Musterlösung.
3. Echte, fremd geschriebene Inserate (z. B. nexxt-change.org), vom Nutzer kurz bewertet.
4. Eigene Teaser des Nutzers mit Problemen aus echter Praxis (fiktiv).

## 4. Investmentkriterien eines typischen Family Office (Standard, anpassbar)

| Kriterium | Standardwert |
|---|---|
| Größe | Umsatz 10–250 Mio. €, EBITDA 2–25 Mio. € |
| Profitabilität | EBITDA-Marge > 10 %, stabile Cashflows, moderater Investitionsbedarf |
| Geschäftsmodell | Nischen- oder Marktführer, wiederkehrende Umsätze, Preissetzungsmacht |
| Anlass | ungelöste Nachfolge, Gesellschafterwechsel, Wachstumsfinanzierung, Carve-out |
| Horizont | langfristig, kein Exit-Zwang (Unterschied zu PE) |
| Ausschluss | hohe Zyklik ohne Puffer, starke Abhängigkeit von 1–3 Kunden, Reputationsrisiken |

Bei gemischtem Deal-Flow gelten pro Typ eigene Kriterien (Direktbeteiligung, Venture/Seed, Fonds).

## 5. IC-Simulation

Das Tool wählt pro Fall die 3 passendsten aus diesen Rollen:

| Rolle | Denkt vor allem an |
|---|---|
| Langfrist-Family-Office | Kapitalerhalt, Ausschüttungen, Fit zur Familie, 10+ Jahre |
| Private-Equity-Investor | Rendite in 4–6 Jahren, Hebel, Buy-and-Build, Exit |
| Strategischer Käufer / Branchenexperte | Synergien, Technologie, Marktzugang |
| Kreditgeber / Skeptiker | Downside, Schuldendienst, was in der Rezession passiert |
| Venture-Investor (nur bei Startups) | Marktgröße, Wachstum, Team |

Jede Rolle: Urteil, 3 stärkste Argumente, Bedingung für ein Ja. Danach: Wo sind sie sich einig, wo nicht?
**Regel:** Die Rollen argumentieren nur mit Fakten aus dem Memo, ohne neue Behauptungen.

## 6. Typische Fragen eines Investment Committee (Prüfliste für den Agenten)

1. Warum verkauft oder öffnet sich der Eigentümer gerade jetzt?
2. Wie stark hängt das Geschäft am Eigentümer? Gibt es eine zweite Führungsebene?
3. Wie gut sind die Erträge: wiederkehrend oder Projektgeschäft, normalisiertes EBITDA?
4. Wie konzentriert sind Kunden und Lieferanten, wie lang laufen die Verträge?
5. Wie viel Cash bleibt nach Investitionen und Working Capital (Cash-Conversion)?
6. Kann die Firma Preissteigerungen weitergeben?
7. Wie sicher ist die Marktposition, gibt es Substitutionsrisiken?
8. Ist die Bewertung im Vergleich zu ähnlichen Transaktionen plausibel?
9. Was kann der Investor konkret beitragen (Wertsteigerungsplan)?
10. Was passiert im schlechten Szenario?

## 7. Qualitätsregeln

1. **Keine Halluzinationen:** jede Faktenaussage mit Quelle, sonst "unbekannt".
2. **Red Flags nur mit Quelle.** Nichts gefunden heißt "gesucht, nichts gefunden".
3. **Seriöse Quellen zuerst:** Firmenseite, Pressemitteilungen, Register, Fachpresse,
   große Medien. Aggregator- und Werbeseiten nicht als einzige Quelle.
4. **Jede Information nur einmal.** Kein Füllstoff, keine Wiederholungen.
5. **Maximal 2 Seiten inklusive Quellen.**
6. **Kosten:** Qualität darf kosten, Wiederholung nicht. Richtwert unter 1,50 $ pro Einzel-Memo.

## 8. Datenstrategie

| Stufe | Quelle | Status |
|---|---|---|
| 1 | Live-Webrecherche (Firmenseite, Presse, News) | vorhanden, wird vertieft |
| 2 | Upload: Teaser, Info-Memorandum, Jahresabschluss (PDF) | vorhanden (Einzel-Memo) |
| 3 | Lizenzierte Registerdaten per Schnittstelle (z. B. North Data) | später, sobald Kunden zahlen |

Keine Captcha-Umgehung bei Bundesanzeiger oder Handelsregister.
Vertrauliche Dokumente nur in einer privaten, beim Kunden betriebenen Instanz, nicht auf der
öffentlichen Demo.

## 9. Testfälle

| Firma | Rolle im Test |
|---|---|
| Wanzl (Leipheim) | Hauptfall: Wir verbessern das Memo, bis es alle Kriterien erfüllt |
| Hailo (Haiger) | Schwerer Fall: wenig öffentlich, prüft Ehrlichkeit bei Lücken |
| Stripe | Gegenprobe: bekannte Firma mit viel Material |

**Abnahme pro Memo:** Alle Abschnitte aus 3. vorhanden, 5 Stichproben aus den Quellen korrekt,
keine unbelegte Red Flag, max. 2 Seiten, Kosten und Dauer werden angezeigt.
