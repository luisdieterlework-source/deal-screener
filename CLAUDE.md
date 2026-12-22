# Arbeitsanweisungen für Claude

## Kommunikation mit dem Nutzer
- Antworte auf Deutsch.
- Der Nutzer hat Grunderfahrung mit Technik und Coding, ist aber kein Entwickler.
  Erkläre deshalb jeden Schritt einfach: kurze Sätze, einfache Wörter, kein Fachjargon.
- Bevor du etwas Technisches tust, sag in 1–2 einfachen Sätzen, WAS wir tun und WARUM.
- Fachbegriffe (z. B. PR, Branch, Deploy, API-Key) beim ersten Auftauchen in einem Halbsatz erklären.
- So kurz wie möglich, so ausführlich wie nötig.

## Strategie und Entscheidungen (vom Nutzer festgelegt)
- **Was das Tool ist:** ein Effizienztool, das eine breite Masse an Opportunities qualitativ bewertet und
  einsortiert, damit ein Mensch schneller und besser entscheidet.
- **Was es nicht ist:** keine Mandatsprüfung, keine Asset Allocation, keine Anlageberatung. Jede Opportunity
  wird geschlossen und losgelöst betrachtet; Region, Größe und Ticket sind nur Filter.
- **Rollen und Kriterien bleiben:** Rolle (Family Office, Private Equity) = Blickwinkel. Der Nutzer kopiert seine
  Kriterien ins Feld, lädt alles hoch, startet. Ein verfehltes Kriterium wird nur angezeigt, es sortiert nie aus.
- **Buyer Box:** Rohtext reinkopieren, "Generate Buyer Box", prüfen, Triage starten. Sie ordnet nur die Kriterien, erfindet
  nichts und ist kein Mandat. Bei Änderungen `testdata/buyer_box/evaluate.py` laufen lassen.
- **Fokus:** DACH-Mittelstand für Family Offices (nicht allgemeine Firmenprofile, nicht VC-Startups:
  dort sind PitchBook & Co. die vertrauenswürdigere Quelle).
- **Hebel:** Spezialisierung + IC-Simulation (3 zum Fall passende Investoren-Sichten, nur auf Fakten
  aus dem Memo gestützt). Das unterscheidet das Tool von einer einfachen Deep-Research-Abfrage.
- **Red Flags:** aktiv suchen, aber nur mit Quelle. Nichts gefunden = "gesucht, nichts gefunden".
  Keine Halluzinationen.
- **Zweite Prüfung:** Eine unabhängige KI prüft jede Aussage der Triage gegen das Dokument. Bei Änderungen am
  Prompt immer `testdata/triage/evaluate_checker.py` laufen lassen.
- **Stresstest:** 40 unordentliche Dateien in `testdata/stress/`. Nach größeren Änderungen an der Triage laufen lassen.
- **Rückblick-Test:** 15 echte Fälle mit bekanntem Ausgang in `testdata/rueckblick/`, anonym und ohne Web-Suche. Nie mit
  Klarnamen testen: Das Modell kennt den Ausgang alter Fälle, das Ergebnis wäre wertlos.
- **Oberfläche:** keine Ampelfarben, keine Testdaten in der App (Tests bleiben im Repo). ZIP-Upload, Pausieren, Beenden und
  ein Feld für zusätzliche Hinweise. Hinweise lenken den Blick, ändern aber nie den Maßstab.
- **Aufgeräumt:** Buyer Box, Dealflow, "Zusätzliche Hinweise" (leeres Feld ohne Erklärung), Start. Keine Beispiel-Memos und keine
  Erklärung der Renditerechnung in der App.
- **Wenige Entscheidungen:** Der Nutzer soll vor dem Start möglichst wenig wählen und klicken. Keine neuen Optionen ohne klaren
  Nutzen. Ein Arbeitsmodell für alles: Opus. Keine Modellauswahl in der App (Sonnet und Fable wurden getestet).
- **Vokabular:** auf PE-/FO-Niveau, ohne Buzzwords. "Opportunität" statt "Anfrage" oder "Unternehmen", "Weiterverfolgen",
  "Wesentliches Risiko", "Diligence-Frage". Reiter: "Investment-Opportunität" und "Dealflow-Triage".
- **Software (SaaS):** nie am EBITDA messen, sondern an ARR, Wachstum, NRR, GRR, Rule of 40.
- **Umfang:** maximal 2 Seiten inklusive Quellen. Jede Information nur einmal, kein Füllstoff.
- **Kosten:** Qualität darf kosten, Wiederholung und unnötige Infos nicht. Mehr Kosten sind ok, wenn die
  Einschätzung dadurch besser wird.
- **Tageslimit:** Locker (Standard 50 US-Dollar pro Tag, alle Nutzer zusammen). Es wird nur vor dem Start geprüft. Ein gestarteter
  Lauf wird **nie** abgebrochen oder gekürzt, auch nicht bei langen Dokumenten, vielen Dateien oder Hinweisen. Jeder neue kostenpflichtige Schritt muss über `build_options` und `_run_turn` laufen, sonst zählt er nicht mit.
- **Daten:** Bundesanzeiger/Handelsregister blockieren automatische Abfragen (Captcha). Keine Captchas
  umgehen. Stattdessen: Upload von Dokumenten (Jahresabschluss, Teaser) oder lizenzierte Datenanbieter.

## Launch-Checkliste (offen)
Der Nutzer möchte daran erinnert werden. Sobald es darum geht, den App-Link zu teilen, zu posten oder ein Demo-Video zu
veröffentlichen: **zuerst** auf diese Punkte hinweisen und fragen, ob sie erledigt sind. Erledigtes hier abhaken.
- [ ] Zugangscode in Streamlit setzen (Secrets: `DEAL_SCREENER_ACCESS_CODE`). Sonst startet jeder mit dem Link Läufe auf Kosten
      des Nutzers. Den Code nie in den Chat oder ins Repo schreiben.
- [ ] Ausgabenlimit in der Anthropic Console setzen (Bereich "Limits"). Der Zähler der App kann nach einem Neustart bei null beginnen.

## Distribution und Use Cases
- Stärkster Einstieg bei potenziellen Kunden: ein fertiges Memo zu einer Firma aus deren Portfolio
  oder Branche mitschicken. Das zeigt den Nutzen sofort.
- Kern-Use-Case: Deal-Flow-Triage für Family Offices. Viele gemischte Anfragen (Direktbeteiligung,
  Seed, Fonds) rein, Rangliste je Typ raus; nur die interessanten werden vertieft. Details: docs/ZIELBILD.md.
- Lizenzierte Registerdaten (z. B. North Data) lohnen sich auch für Target- und Lead-Listen im
  M&A-Kontext des Nutzers.
- Repo ist öffentlich: keine Namen von Kunden, Kontakten oder vertrauliche Infos in Dateien schreiben.
- Zielkunden: Family Offices (Auftragsarbeit: maßgeschneiderte Tools gegen Gebühr), daneben
  Business Angels und Privatinvestoren. VC-Associates eher für Feedback als Käufer.
