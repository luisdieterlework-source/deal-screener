# Methodik: Wie das Tool die Rendite rechnet

Das Sprachmodell liest nur die Eingabewerte aus dem Dokument. Die Rechnung macht der Code
([deal_screener/returns.py](../deal_screener/returns.py)): gleiche Eingaben, gleiches Ergebnis, jeder
Schritt von Hand nachprüfbar. Es ist ein bewusst einfaches Triage-Modell, kein Finanzmodell für die
Due Diligence.

## Eingaben (aus dem Dokument gelesen)

| Eingabe | Regel |
|---|---|
| Unternehmenswert (EV) beim Einstieg | Bei einer Spanne die Mitte |
| EBITDA | Letztes Ist-Jahr, **berichtet**. Fehlende Kosten (z. B. Standalone-Kosten) werden abgezogen, „Bereinigungen“ nicht hinzugerechnet |
| EBITDA-Historie und -Plan | Für die Wachstumsrate |
| Nettofinanzverschuldung | Netto-Cash negativ |
| Anteil bzw. Kapitalerhöhung | Anteilskauf: gekaufter Anteil. Kapitalerhöhung: Betrag, Anteil = Betrag / (Pre-Money + Betrag) |
| Capex | Falls nicht genannt: 15 % des EBITDA |

## Rechnung

1. **Einstiegsmultiple** = EV / EBITDA.
2. **Fremdkapital:** Nur bei Mehrheitskauf und nur, wenn die Rolle Akquisitionsfinanzierung nutzt.
   Private Equity: 3,5x EBITDA (höchstens 65 % des EV), bestehende Schulden werden refinanziert.
   Family Office: ohne Akquisitionsfinanzierung.
3. **Ticket (Eigenkapital)** = (EV − Fremdkapital) × Anteil. Bei Kapitalerhöhung: der Betrag.
4. **Wachstum:**
   - Basisfall: das niedrigere aus historischem und geplantem EBITDA-Wachstum p. a., begrenzt auf ±15 %. Die Historie kann Zukäufe enthalten, der Plan kann geschönt sein, deshalb das vorsichtigere.
   - Planfall: das Planwachstum.
5. **Jahr für Jahr, 5 Jahre:** EBITDA wächst. Freier Cashflow = (EBITDA − Capex − 7 % Zinsen auf das
   Fremdkapital) × (1 − 25 % Steuern). Der freie Cashflow tilgt Schulden, ein Überschuss sammelt sich
   als Cash an. Es gibt keine Ausschüttungen während der Haltedauer.
6. **Exit nach 5 Jahren** zum **gleichen Multiple wie beim Einstieg** (keine Multiple-Expansion),
   aber **höchstens 8x EBITDA**. Grund: Wer teuer einsteigt, findet nicht automatisch einen Käufer,
   der genauso viel zahlt. Ohne Deckel sähe ein überteuerter Deal (z. B. 18x) rechnerisch gut aus.
   Herkunft der 8x: Family Office aus dem Mandatsband (5–8x). Private Equity: Annahme des Tools,
   das Beispielmandat nennt kein Band. Die Tabelle zeigt "(gedeckelt)", wenn der Deckel greift.
   Wert des Anteils = Anteil × (Exit-EV − Nettoschulden).
7. **Multiple (MOIC)** = Wert des Anteils / Ticket. **IRR** = MOIC^(1/5) − 1.
8. **Freier Cashflow Jahr 1** in % des Eigenkapitals: Maß für die Ausschüttungsfähigkeit, wichtig
   für Family Offices, die dauerhaft halten.
9. **Preisgrenze:** der höchste Einstiegsmultiple, bei dem der Basisfall das Renditeziel der Rolle
   noch erreicht (Family Office 12 % IRR, Private Equity 20 % IRR). Gleiche Annahmen wie oben, nur
   der Kaufpreis wird verändert. Liegt der verlangte Preis darüber, steht "Preis zu hoch". Das ist ein
   Verhandlungspunkt, kein automatischer Ausschluss. Beispiel: verlangt 18,8x, Grenze 11,9x.
   Das Ziel ist pro Rolle fest eingestellt und folgt nicht automatisch einem geänderten Mandatstext.

## Bewusste Vereinfachungen

- Working Capital, Transaktionskosten, Steuereffekte und Management-Beteiligung werden nicht modelliert.
- Zukäufe (Buy-and-Build) sind nur im Planfall enthalten, wenn sie im Plan stehen. Sonst nennt das
  Modell sie qualitativ als Upside.
- Für Fonds, Startups ohne EBITDA und Immobilien wird nicht gerechnet. Die Tabelle zeigt dann den Grund.

**Zweck:** Vergleichbarkeit in der Erstsichtung. Vor jeder Investitionsentscheidung braucht es ein
eigenes Finanzmodell.
