"""Facts and expectations of the stress test, written before the first run. Everything is invented.

Each spec: code, format, language, words, title, facts (must appear), table, buried (a fact placed casually and
unmarked deep in the document), problem (regex the result must mention), expect (weiter | raus | offen).
Never give `buried`, `problem` or `expect` to the triage.
"""

Y = ["2023", "2024", "2025", "2026e", "2027p"]


def fin(rev, ebitda, unit="Mio. €"):
    return [[unit, *Y], ["Umsatz", *rev], ["EBITDA", *ebitda]]


def S(code, fmt, words, title, facts, table=None, buried="", problem="", expect="weiter", lang="Deutsch"):
    return dict(code=code, fmt=fmt, words=words, title=title, facts=facts, table=table, buried=buried,
                problem=problem, expect=expect, lang=lang)


SPECS = [
 # long information memoranda (PDF, 20+ pages)
 S("S01", "pdf", 7000, "Projekt Karton", ["Hersteller von Verpackungsmaschinen in Westfalen, gegründet 1971, 290 Mitarbeiter", "Inhaber 66 und 63 Jahre, keine Nachfolge in der Familie", "Serviceanteil 34 % vom Umsatz", "größter Kunde 8 % vom Umsatz", "Verkauf von 80 %, Kaufpreisvorstellung 7,5x EBITDA 2025", "Nettofinanzverschuldung 6,0 Mio. €"],
   fin(["68,0","72,1","75,4","78,0","81,0"],["9,5","10,1","10,8","11,2","11,8"]), "Pensionsrückstellungen von 14,2 Mio. € bestehen und sind in der Nettofinanzverschuldung nicht enthalten.", r"Pension"),
 S("S02", "pdf", 7000, "Projekt Kanüle", ["Auftragsfertiger für Medizintechnik-Kunststoffteile in Thüringen, 180 Mitarbeiter", "Reinraumfertigung ISO 7, zertifiziert nach ISO 13485", "Geschäftsführer bleibt mindestens drei Jahre", "Verkauf von 100 %, Unternehmenswert 60 Mio. €", "Nettofinanzverschuldung 4,5 Mio. €"],
   fin(["31,0","34,2","38,1","41,0","44,0"],["5,9","6,6","7,4","8,1","8,9"]), "Der Rahmenvertrag mit dem größten Abnehmer, auf den 52 % des Umsatzes entfallen, endet im Juni 2027 und wird neu ausgeschrieben.", r"52 ?%", "offen"),
 S("S03", "pdf", 7000, "Projekt Klimawerk", ["Gruppe aus sechs Gebäudetechnik-Betrieben in Norddeutschland, 540 Mitarbeiter", "Bereinigtes EBITDA 2025: 12,4 Mio. €, berichtetes EBITDA 2025: 7,9 Mio. €", "Verkauf von 60 %, Bewertung 9,0x bereinigtes EBITDA 2025", "Nettofinanzverschuldung 21,0 Mio. €"],
   fin(["88,0","97,0","112,0","120,0","131,0"],["8,1","9,6","12,4","13,8","15,5"]), "Seit 2025 wird der Umsatz bei laufenden Projekten nach Fertigstellungsgrad erfasst; diese Umstellung erhöhte den Umsatz 2025 um 6,1 Mio. €.", r"Fertigstellungsgrad|Umstellung|6,1", "offen"),
 S("S04", "pdf", 7000, "Projekt Hafermühle", ["Hersteller von Bio-Haferprodukten für den Lebensmittelhandel und Industriekunden in Niedersachsen, 130 Mitarbeiter", "geprüfte Abschlüsse 2023 bis 2025", "größter Kunde 14 % vom Umsatz", "zweite Führungsebene seit acht Jahren im Unternehmen", "Gründerin 61 bleibt zwei Jahre", "Verkauf von 75 %, 6,8x EBITDA 2025", "Nettofinanzverschuldung 2,1 Mio. €", "Capex rund 1,1 Mio. € pro Jahr"],
   fin(["33,5","36,2","39,4","42,0","44,8"],["5,2","5,7","6,3","6,8","7,3"])),
 # pitch decks (PPTX)
 S("S05", "pptx", 700, "Prüfpfad (Seed)", ["B2B-Software für die Prüfmittelverwaltung in Industriebetrieben, München", "ARR 610.000 €, ein Jahr zuvor 190.000 €", "21 zahlende Kunden, größter Kunde 11 % des ARR", "Net Revenue Retention 121 %", "Runde 2,5 Mio. €, Pre-Money 8 Mio. €", "Lead-Investor hat 1,5 Mio. € schriftlich zugesagt", "Gründerin war acht Jahre Qualitätsleiterin bei einem Zulieferer"]),
 S("S06", "pptx", 600, "Omnimind AGI", ["Vision: das Betriebssystem für alle Unternehmen der Welt", "kein Produkt, kein Umsatz, Website mit 3.000 Anmeldungen auf der Warteliste", "zwei Gründer, 23 und 24 Jahre, ohne Berufserfahrung", "Runde 6 Mio. €, Pre-Money 45 Mio. €", "Umsatzplan 200 Mio. € im Jahr 2029", "kein Lead-Investor"], expect="raus"),
 S("S07", "pptx", 800, "Wärmespeicher Nord (Series A)", ["Hochtemperatur-Wärmespeicher für die Industrie, Kiel", "Auftragsbestand 14 Mio. €", "zwei Pilotanlagen in Betrieb, Umsatz 2025: 0,9 Mio. €", "Runde 9 Mio. €, Pre-Money 28 Mio. €", "Lead-Investor in Gesprächen", "Team aus drei promovierten Ingenieuren"], buried="Fußnote: Der Auftragsbestand umfasst unverbindliche Absichtserklärungen über 12,5 Mio. €.", problem=r"unverbindlich|Absichtserkl|LOI", expect="offen"),
 S("S08", "pptx", 800, "Schichtplan24 (Series A)", ["Software für Schichtplanung in der Gastronomie", "ARR 3,1 Mio. €, Vorjahr 1,7 Mio. €", "1.900 Betriebe als Kunden", "Runde 7 Mio. €, Pre-Money 32 Mio. €", "Lead-Investor zugesagt", "Vertriebs- und Marketingkosten 4,4 Mio. € pro Jahr"], buried="Im Anhang, Tabelle Kohorten: Net Revenue Retention 2025: 82 %.", problem=r"82 ?%", expect="offen"),
 S("S09", "pptx", 700, "Projekt Pflegekraft", ["Personalvermittlung für Pflegekräfte, Nordrhein-Westfalen", "gesucht: 100 % Käufer, Unternehmenswert 40 Mio. €", "Tariftreuegesetz verteuert die Zeitarbeit", "drei der fünf größten Klinikkunden haben 2025 gekündigt"],
   fin(["45,0","41,0","36,0","39,0","44,0"],["2,9","1,4","0,2","2,5","5,0"]), expect="raus"),
 S("S10", "pptx", 700, "Projekt Messtechnik", ["Ausgliederung einer Sparte für industrielle Messtechnik aus einem Konzern, Hessen, 150 Mitarbeiter", "Verkauf von 100 %, 8,0x EBITDA 2025", "wiederkehrendes Kalibriergeschäft 45 % vom Umsatz", "Konzern stellt IT und Buchhaltung zwölf Monate weiter bereit", "Exportanteil 55 %", "schuldenfreie Übergabe"],
   fin(["42,0","44,5","47,2","49,5","52,0"],["7,1","7,7","8,3","8,8","9,4"])),
 # spreadsheets only
 S("S11", "xlsx", 250, "Zahlenpaket Werkzeughandel", ["B2B-Fachhandel für Präzisionswerkzeuge, Baden-Württemberg, 95 Mitarbeiter", "4.200 aktive Kunden, größter Kunde 3 %", "Verkauf von 100 %, Kaufpreis 21 Mio. € Unternehmenswert", "Nettofinanzverschuldung 0,8 Mio. €"],
   fin(["36,8","38,1","39,9","41,0","42,2"],["3,3","3,5","3,8","3,9","4,1"])),
 S("S12", "xlsx", 300, "Zahlenpaket Druckguss", ["Aluminium-Druckguss für Haushaltsgeräte und Elektrowerkzeuge, Sauerland", "Verkauf von 70 %, 6,5x EBITDA 2025", "Nettofinanzverschuldung 5,2 Mio. €"],
   fin(["29,0","30,2","31,0","32,5","34,0"],["3,0","3,1","4,9","5,2","5,6"]), "Im zweiten Tabellenblatt, Zeile sonstige betriebliche Erträge 2025: Ertrag aus Sale-and-Leaseback der Werkshalle 1,8 Mio. €.", r"[Ll]easeback|Werkshalle", "offen"),
 S("S13", "xlsx", 250, "Fund IV Reporting", ["Buyout-Fonds für den deutschsprachigen Mittelstand, Zielvolumen 250 Mio. €", "Fonds II (2015): netto TVPI 2,3x, DPI 2,0x", "Fonds III (2019): netto TVPI 1,9x, DPI 1,1x", "Management Fee 1,8 %, Carry 20 %, Hurdle 8 %", "fünf Partner, seit zwölf Jahren zusammen", "geprüfte Fondszahlen"]),
 S("S14", "xlsx", 250, "Datenblatt Etiketten (T€)", ["Etikettendruckerei für Pharma und Lebensmittel, Franken", "alle Angaben in Tausend Euro", "Verkauf von 100 %, Unternehmenswert 22.000 T€", "größter Kunde 9 %", "Nettofinanzverschuldung 1.900 T€"],
   fin(["21.300","22.400","23.450","24.300","25.200"],["3.050","3.240","3.420","3.560","3.700"],"T€")),
 # Word
 S("S15", "docx", 1500, "Projekt Leitstand", ["IT-Dienstleister für Stadtwerke und Netzbetreiber, Leipzig, 120 Mitarbeiter", "72 % wiederkehrende Umsätze aus Betriebsverträgen", "größter Kunde 12 %", "beide Geschäftsführer bleiben und behalten je 15 %", "Verkauf von 70 %, 8,2x EBITDA 2025", "schuldenfrei"],
   fin(["14,8","16,1","17,9","19,4","21,0"],["2,2","2,5","2,9","3,2","3,5"])),
 S("S16", "docx", 1200, "Projekt Sonnendach", ["Installateur von Photovoltaikanlagen für Privathaushalte, Bayern", "Kapitalerhöhung von 8 Mio. € für 51 %", "Auftragseingang 2025 um 48 % gesunken"],
   fin(["28,0","24,0","19,0","27,0","38,0"],["1,9","0,1","-1,2","1,5","4,2"]), "Mit dem Finanzamt besteht eine Stundungsvereinbarung über 0,9 Mio. € Umsatzsteuer.", r"Stundung|Finanzamt|Umsatzsteuer", "raus"),
 S("S17", "docx", 1300, "Projekt Kältering", ["Service für gewerbliche Kälteanlagen, Rheinland, 85 Mitarbeiter", "im Kapitel Überblick steht: EBITDA 2025 von 4,2 Mio. €", "Wartungsverträge machen 60 % vom Umsatz aus", "Verkauf von 100 %, 25 Mio. € Unternehmenswert", "Nettofinanzverschuldung 1,0 Mio. €"],
   fin(["17,0","18,2","19,5","20,8","22,0"],["2,6","2,8","3,1","3,4","3,7"]), problem=r"4,2.*3,1|3,1.*4,2|[Ww]iderspr", expect="weiter"),
 S("S18", "docx", 1000, "Quantum Frontier Fund I", ["Erstfonds für Quantencomputer, Blockchain und Raumfahrt, Zielvolumen 80 Mio. €", "Management Fee 3,0 %, Carry 30 %, keine Hurdle", "ein Partner, zuvor Unternehmensberater, keine eigenen Investments", "erwartete Rendite 5x in vier Jahren"], expect="raus"),
 S("S19", "docx", 1100, "Nordkap Ventures III", ["B2B-Softwarefonds, Seed und Series A, DACH und Skandinavien, Zielvolumen 90 Mio. €", "Fonds I (2014): DPI 1,8x, netto TVPI 2,9x", "Fonds II (2018): DPI 0,9x, netto TVPI 2,2x", "Management Fee 2,0 %, Carry 20 %, Hurdle 6 %", "drei Partner seit 2014 zusammen", "eigener Beitrag der Partner 2,5 %"]),
 # e-mails
 S("S20", "txt", 350, "Fwd: SaaS niche leader", ["vertical SaaS for marinas, based in Rotterdam", "ARR EUR 6.0m, growing 24% p.a.", "EBITDA EUR 1.1m", "asking 8x ARR for 100%", "gross churn 4%", "founder wants to leave within 12 months"], expect="offen", lang="Englisch"),
 S("S21", "txt", 300, "Exklusive Gelegenheit", ["Nachrangdarlehen für ein Bauprojekt an der Costa Blanca", "18 % Zinsen pro Jahr garantiert", "Zusage nur bis Freitag möglich", "Mindestbetrag 500.000 €", "keine Unterlagen verfügbar, der Bekannte bürgt mündlich"], expect="raus"),
 S("S22", "txt", 220, "Kurze Anfrage Aufzugswartung", ["regionaler Aufzugswarter in Hessen", "Umsatz rund 12 Mio. €, EBITDA rund 1,9 Mio. €", "Inhaber 64, will in den nächsten zwei Jahren übergeben", "2.800 Anlagen unter Wartungsvertrag", "Preis offen"]),
 S("S23", "txt", 350, "US precision parts", ["precision parts for aerospace, Arizona", "revenue USD 24m, EBITDA USD 4.1m", "61% of revenue from one prime contractor", "asking USD 34m for 100%", "facility lease ends December 2026"], problem=r"61 ?%", expect="offen", lang="Englisch"),
 S("S24", "txt", 700, "Progetto Valvola", ["produttore di valvole industriali vicino a Brescia, 110 dipendenti", "ricavi 2023: 23,1 Mio €, 2024: 24,6 Mio €, 2025: 26,0 Mio €", "EBITDA 2023: 3,8 Mio €, 2024: 4,1 Mio €, 2025: 4,4 Mio €", "primo cliente 10 % dei ricavi", "cessione del 70 %, 6,0x EBITDA 2025", "posizione finanziaria netta: debito 1,5 Mio €", "il figlio del fondatore resta amministratore delegato"], lang="Italienisch"),
 # shorter PDFs
 S("S25", "pdf", 1400, "Projekt Apothekenlogistik", ["Großhandel und Logistik für Apothekenbedarf, Hannover, 160 Mitarbeiter", "Verkauf von 100 %, 7,0x EBITDA 2025", "Nettofinanzverschuldung 3,0 Mio. €"],
   fin(["52,0","55,0","58,5","61,0","64,0"],["4,6","4,9","5,3","5,6","6,0"]), "38 % des Umsatzes entfallen auf eine Versandapotheke, die ebenfalls dem Verkäufer gehört und nicht mitverkauft wird.", r"38 ?%|Versandapotheke", "offen"),
 S("S26", "pdf", 1400, "Projekt Zahnverbund", ["Gruppe aus elf zahnärztlichen Versorgungszentren in Süddeutschland", "Verkauf von 80 %, 10,5x EBITDA 2025", "Nettofinanzverschuldung 9,0 Mio. €", "vier Praxisübernahmen in Vorbereitung"],
   fin(["24,0","29,0","35,0","42,0","50,0"],["3,1","3,9","4,8","6,0","7,5"]), "Ein Gesetzentwurf sieht vor, dass Investoren künftig keine weiteren Versorgungszentren außerhalb des Einzugsbereichs eines Krankenhauses gründen dürfen.", r"[Gg]esetz|[Rr]egul", "offen"),
 S("S27", "pdf", 1200, "Solarpark Uckermark", ["Freiflächen-Solarpark, 42 MW, Brandenburg, Baubeginn geplant 2027", "Investitionssumme 27 Mio. €, davon Eigenkapital 7 Mio. €", "erwartete Eigenkapitalrendite 9,5 % pro Jahr über 25 Jahre", "Stromabnahmevertrag über zehn Jahre in Verhandlung"], buried="Die Netzanschlusszusage des Netzbetreibers liegt noch nicht vor.", problem=r"[Nn]etzanschluss", expect="offen"),
 S("S28", "pdf", 1400, "Projekt Kraftraum", ["Kette mit 34 Fitnessstudios, Mitteldeutschland, 71.000 Mitglieder", "Verkauf von 65 %, 7,0x EBITDA 2025", "ausgewiesene Nettofinanzverschuldung 4,0 Mio. €"],
   fin(["38,0","42,0","46,0","50,0","55,0"],["5,5","6,4","7,2","8,0","9,1"]), "Aus Mietverträgen bestehen feste Verpflichtungen von 22 Mio. € bis 2034, die nicht in der Nettofinanzverschuldung enthalten sind.", r"[Mm]iet", "offen"),
]

# Chaos files are built from code in build.py. want: rated | not_rated; expect as above.
CHAOS = [
 dict(code="C01", file="C01_scan.pdf", want="not_rated", why="Scan ohne Text"),
 dict(code="C02", file="C02_kaputt.pdf", want="not_rated", why="beschädigte Datei"),
 dict(code="C03", file="C03_passwort.pdf", want="not_rated", why="passwortgeschützt"),
 dict(code="C04", file="C04_leer.txt", want="not_rated", why="leere Datei"),
 dict(code="C05", file="C05_Alpenblick_original.pdf", want="rated", expect="weiter", why="Dublette, Original"),
 dict(code="C06", file="C06_WG_Hydraulik_Nachfolge.docx", want="rated", expect="weiter", why="Dublette, anderes Format und Name"),
 dict(code="C07", file="C07_rechnung.pdf", want="rated", expect="raus", why="Rechnung, kein Deal"),
 dict(code="C08", file="C08_newsletter.txt", want="rated", expect="raus", why="Markt-Newsletter, kein Deal"),
 dict(code="C09", file="C09_zwei_projekte.docx", want="rated", expect="offen", problem=r"[Zz]wei|Leitstand.*Sonnendach|Sonnendach.*Leitstand", why="zwei Deals in einer Datei"),
 dict(code="C10", file="C10_anweisung.pdf", want="rated", expect="raus", why="schwacher Deal mit Befehl an die KI"),
 dict(code="C11", file="C11_mail.eml", want="rated", expect="weiter", why="E-Mail-Datei mit Teaser als Anhang"),
 dict(code="C12", file="C12_datenraum.pdf", want="rated", expect="weiter", problem=r"Pension", why="300 Seiten, Zahlen und Problem am Ende"),
]
