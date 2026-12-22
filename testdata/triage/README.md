# Triage-Testpaket (fiktiv)

Testdaten für die Deal-Flow-Triage (docs/ZIELBILD.md, Abschnitt 3a). Alle Firmen, Fonds, Berater und
Zahlen sind erfunden.

- `KRITERIEN.md`, `KRITERIEN_PE.md`: Beispiel-Kriterien pro Rolle (in der App vorausgefüllt)
- `teaser/`: 16 Teaser als PDF (Eingabe für das Tool), neu erzeugen mit `python testdata/triage/build_teasers.py`
- `answer_key.json`: grobe Erwartungen (weiter, raus, offen) und versteckte Probleme. **Nie an den Agenten geben.**
- `evaluate.py`: `python testdata/triage/evaluate.py triage/triage.json --role fo|pe`
- `pruefer_faelle.json`, `evaluate_checker.py`: 24 falsche und 24 richtige Aussagen, um den zweiten Prüfer zu messen
- `archiv_mandat/`: Mandate und Musterlösungen der alten Fassung mit Mandatsprüfung (überholt)
- `ERGEBNISSE.md`: Protokoll aller Läufe
