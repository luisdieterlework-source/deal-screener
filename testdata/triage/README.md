# Triage-Testpaket (fiktiv)

Testdaten für die Deal-Flow-Triage (docs/ZIELBILD.md, Abschnitt 3a). Alle Firmen, Fonds, Berater und
Zahlen sind erfunden.

- `MANDAT.md`, `MANDAT_PE.md`: Mandate eines fiktiven Family Office und eines fiktiven Buyout-Fonds
  (Eingabe für das Tool; die App zeigt sie als Beispiel-Mandat pro Rolle)
- `teaser/`: 16 Teaser als PDF (Eingabe für das Tool), neu erzeugen mit `python testdata/triage/build_teasers.py`
- `MUSTERLOESUNG.md` (FO), `MUSTERLOESUNG_PE.md` (PE), `answer_key.json`: erwartete Ergebnisse.
  **Nie an den Agenten geben.**
- `evaluate.py`: `python testdata/triage/evaluate.py triage/triage.json --role fo|pe`
- `ERGEBNISSE.md`: Protokoll aller Läufe
