"""Build the 15 fictional teaser PDFs for the triage test set.

All companies, funds, advisors and numbers are invented. Run:  python testdata/triage/build_teasers.py
The expected verdicts are in MUSTERLOESUNG.md and must never be given to the agent.
"""

from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import ListFlowable, ListItem, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

OUT = Path(__file__).parent / "teaser"
YEARS_DIRECT = ["2023", "2024", "2025", "2026e", "2027p", "2028p"]

TEASERS: list[dict] = [
    {
        "file": "A01_Projekt_Alpenblick.pdf",
        "title": "Projekt Alpenblick",
        "subtitle": "Nachfolgelösung für einen Spezialisten für Präzisions-Hydraulikkomponenten",
        "advisor": "Musterberater Corporate Finance GmbH (fiktiv)",
        "sections": [
            ("Unternehmen", [
                "Das Unternehmen mit Sitz in Baden-Württemberg entwickelt und fertigt seit 1987 Präzisions-"
                "Hydraulikkomponenten (Ventile, Steuerblöcke) für Land- und Baumaschinen sowie die Fördertechnik. "
                "Rund 210 Mitarbeiter, ein Werk, Exportquote 48 %.",
                "Der Gründer (67) möchte die Nachfolge regeln. Eine zweite Führungsebene ist etabliert: der "
                "kaufmännische Geschäftsführer (seit 2012) und der Technische Leiter (seit 2009) führen das "
                "Tagesgeschäft bereits weitgehend eigenständig.",
            ]),
            ("Investment Highlights", [
                "• Nischenspezialist mit hoher Fertigungstiefe und eigenen Prüfständen",
                "• Über 400 aktive Kunden; die drei größten Kunden stehen zusammen für 22 % des Umsatzes, "
                "der größte für 9 %",
                "• Stetiges Wachstum und Margen über 16 % seit Jahren",
                "• Geringe Investitionen nötig (Capex rund 1,5 Mio. € p. a.), hohe Cash-Conversion",
                "• Ausschüttungen an die Gesellschafter von rund 3,0 Mio. € p. a. in den letzten drei Jahren",
            ]),
        ],
        "table": [
            ["Mio. €"] + YEARS_DIRECT,
            ["Umsatz", "39,1", "40,6", "42,3", "43,9", "45,6", "47,4"],
            ["EBITDA", "6,4", "6,8", "7,1", "7,4", "7,8", "8,2"],
            ["EBITDA-Marge", "16,4 %", "16,7 %", "16,8 %", "16,9 %", "17,1 %", "17,3 %"],
            ["Capex", "1,4", "1,6", "1,5", "1,5", "1,6", "1,6"],
        ],
        "table_note": "Nettofinanzverschuldung zum 31.12.2025: 3,2 Mio. €. Zahlen 2023–2025 testiert (HGB).",
        "transaction": [
            "Verkauf einer Mehrheit von 70 %; 30 % verbleiben bei der Familie (nicht operativ).",
            "Der Gründer steht für zwei Jahre als Beiratsvorsitzender zur Verfügung.",
            "Bewertungsvorstellung: 6,0–6,5x EBITDA 2025 (Enterprise Value 43–46 Mio. €).",
            "Gesucht wird ein langfristig orientierter Partner; ein Weiterverkauf ist nicht erwünscht.",
        ],
    },
    {
        "file": "A02_Projekt_Nordlicht.pdf",
        "title": "Projekt Nordlicht",
        "subtitle": "Wachstumskapital für eine Plattform im Prüf- und Inspektionsmarkt",
        "advisor": "Beispiel M&A Partners (fiktiv)",
        "sections": [
            ("Unternehmen", [
                "Akkreditierte Prüforganisation aus Norddeutschland. Sachverständige prüfen Aufzüge, "
                "Druckbehälter und elektrische Anlagen nach Betriebssicherheitsverordnung. 165 Mitarbeiter, "
                "davon 112 Sachverständige, 9 Standorte.",
                "Rund 80 % des Umsatzes sind wiederkehrend, da die Prüfungen gesetzlich in festen Intervallen "
                "vorgeschrieben sind. Über 4.000 Kunden aus Industrie, Wohnungswirtschaft und öffentlicher Hand; "
                "kein Kunde über 3 % des Umsatzes.",
            ]),
            ("Investment Highlights", [
                "• Regulatorisch getriebene, konjunkturunabhängige Nachfrage",
                "• Fragmentierter Markt mit vielen kleinen Prüfbüros ohne Nachfolger",
                "• Pipeline von 6 Zukaufkandidaten (je 1–4 Mio. € Umsatz) zu 4–5x EBITDA",
                "• Erfahrenes Management mit zwei erfolgreich integrierten Zukäufen (2023, 2025)",
            ]),
            ("Risiken laut Management", [
                "Fachkräftemangel bei Sachverständigen; das Unternehmen bildet deshalb seit 2022 selbst aus.",
            ]),
        ],
        "table": [
            ["Mio. €"] + YEARS_DIRECT,
            ["Umsatz", "14,2", "16,0", "18,1", "19,4", "20,7", "22,2"],
            ["EBITDA", "2,6", "3,0", "3,4", "3,7", "4,0", "4,4"],
            ["EBITDA-Marge", "18,3 %", "18,8 %", "18,8 %", "19,1 %", "19,3 %", "19,8 %"],
            ["davon organisches Wachstum", "6 %", "7 %", "7 %", "7 %", "7 %", "7 %"],
        ],
        "table_note": ("Umsatzwachstum 2024 und 2025 über dem organischen Wachstum durch die Zukäufe 2023 und 2025. "
                       "Plan 2026–2028 ohne weitere Zukäufe. Netto-Cash zum 31.12.2025: 0,5 Mio. €."),
        "transaction": [
            "Kapitalerhöhung von 8 Mio. € für eine Beteiligung von 25 % (Pre-Money-Bewertung 24 Mio. €, "
            "entspricht 7,0x EBITDA 2025).",
            "Mittelverwendung: Zukäufe aus der Pipeline. Investor erhält einen Beiratssitz.",
            "Management erwartet für den Investor eine IRR von 18–22 % aus organischem Wachstum und "
            "Zukäufen zu niedrigeren Multiples.",
        ],
    },
    {
        "file": "A03_Projekt_Bergkristall.pdf",
        "title": "Projekt Bergkristall",
        "subtitle": "Minderheitsbeteiligung an einem Schweizer Anbieter von Labor-Software",
        "advisor": "Testhaus Capital Advisors AG (fiktiv)",
        "sections": [
            ("Unternehmen", [
                "Schweizer Softwarehaus für Labor-Informations-Management-Systeme (LIMS). 74 Mitarbeiter. "
                "Rund 110 Kunden aus Pharma, Lebensmittelanalytik und Umweltlaboren in DACH; größter Kunde 6 % "
                "des Umsatzes.",
                "Wiederkehrende Umsätze (Wartung und Abonnements) machen 72 % des Umsatzes aus. "
                "Kundenabwanderung unter 3 % pro Jahr.",
            ]),
            ("Investment Highlights", [
                "• Hohe Wechselkosten: LIMS ist tief in validierte Laborprozesse integriert",
                "• Umstellung der Bestandskunden auf Cloud-Abonnements erhöht den wiederkehrenden Anteil",
                "• Profitabel seit Gründung, ohne Fremdkapital",
            ]),
        ],
        "table": [
            ["Mio. CHF"] + YEARS_DIRECT,
            ["Umsatz", "11,2", "12,6", "14,1", "15,8", "17,7", "19,8"],
            ["Anteil wiederkehrend", "68 %", "70 %", "72 %", "75 %", "78 %", "80 %"],
            ["EBITDA", "1,9", "2,3", "2,6", "3,0", "3,5", "4,1"],
            ["EBITDA-Marge", "17,0 %", "18,3 %", "18,4 %", "19,0 %", "19,8 %", "20,7 %"],
        ],
        "table_note": "Keine Finanzverbindlichkeiten. 1 CHF entspricht rund 1,05 €.",
        "transaction": [
            "Der Mitgründer und CTO (58) steigt aus und verkauft seine 35 %. Der CEO und Mitgründer "
            "bleibt mit 50 % investiert, 15 % halten Mitarbeiter.",
            "Bewertungsvorstellung: Enterprise Value 3,5x Umsatz 2025 (49 Mio. CHF); für 35 % rund "
            "17 Mio. CHF.",
            "Der Nachfolger als CTO ist intern benannt.",
        ],
    },
    {
        "file": "A04_Projekt_Sonnenhang.pdf",
        "title": "Projekt Sonnenhang",
        "subtitle": "Verkauf eines Spezialisten für technische Kunststoffteile",
        "advisor": "Musterberater Corporate Finance GmbH (fiktiv)",
        "sections": [
            ("Unternehmen", [
                "Hersteller technischer Kunststoffspritzgussteile aus Thüringen mit 390 Mitarbeitern an zwei "
                "Standorten. Kunden sind Automobilhersteller und deren Systemlieferanten.",
                "Moderne Maschinenparks, IATF-16949-zertifiziert, eigener Werkzeugbau.",
            ]),
            ("Investment Highlights", [
                "• Stabiles Wachstum und solide Margen trotz schwierigem Automobilmarkt",
                "• Langjährige strategische Partnerschaft mit einem führenden deutschen Automobilhersteller",
                "• Eigener Werkzeugbau als Differenzierungsmerkmal",
            ]),
            ("Kundenstruktur", [
                "Auf den strategischen Partner entfallen rund 46 % des Umsatzes; der Rahmenvertrag läuft bis "
                "Ende 2027. Die drei größten Kunden stehen zusammen für 71 % des Umsatzes. Rund 30 % des "
                "Umsatzes betreffen Komponenten für Fahrzeuge mit Verbrennungsmotor.",
            ]),
        ],
        "table": [
            ["Mio. €"] + YEARS_DIRECT,
            ["Umsatz", "58,4", "61,2", "64,8", "66,0", "69,5", "73,0"],
            ["EBITDA", "7,3", "7,6", "7,9", "8,0", "8,6", "9,2"],
            ["EBITDA-Marge", "12,5 %", "12,4 %", "12,2 %", "12,1 %", "12,4 %", "12,6 %"],
        ],
        "table_note": "Nettofinanzverschuldung zum 31.12.2025: 14,0 Mio. €.",
        "transaction": [
            "Der Finanzinvestor (Eigentümer seit 2019) verkauft 100 %.",
            "Bewertungsvorstellung: 6,5x EBITDA 2025 (Enterprise Value rund 51 Mio. €).",
        ],
    },
    {
        "file": "A05_Projekt_Lindenhof.pdf",
        "title": "Projekt Lindenhof",
        "subtitle": "Nachfolge bei einem B2B-Facility-Services-Anbieter",
        "advisor": "Beispiel M&A Partners (fiktiv)",
        "sections": [
            ("Unternehmen", [
                "Anbieter von Gebäudereinigung, Hausmeisterdiensten und technischem Gebäudemanagement für "
                "Gewerbekunden in Nordrhein-Westfalen. Rund 1.150 Mitarbeiter, über 600 Objekte.",
                "Das Gründerehepaar möchte sich zur Ruhe setzen und verkauft 100 %.",
            ]),
            ("Investment Highlights", [
                "• Bereinigte EBITDA-Marge von 13,6 %, deutlich über dem Branchenschnitt",
                "• Langfristige Rahmenverträge mit hoher Verlängerungsquote",
                "• Breite Kundenbasis, kein Kunde über 5 % des Umsatzes",
            ]),
        ],
        "table": [
            ["Mio. €"] + YEARS_DIRECT,
            ["Umsatz", "33,0", "35,6", "38,2", "40,0", "42,5", "45,0"],
            ["Bereinigtes EBITDA¹", "4,6", "4,9", "5,2", "5,5", "5,9", "6,3"],
            ["Bereinigte EBITDA-Marge", "13,9 %", "13,8 %", "13,6 %", "13,8 %", "13,9 %", "14,0 %"],
        ],
        "table_note": (
            "¹ Überleitung: Berichtetes EBITDA 2023: 1,8 / 2024: 2,1 / 2025: 2,3 Mio. €. Bereinigungen "
            "2023: 2,8 / 2024: 2,8 / 2025: 2,9 Mio. € für Einmalkosten der Personalgewinnung, Rechts- und "
            "Beratungskosten, Anlaufkosten neuer Objekte sowie Gesellschaftervergütung über Marktniveau "
            "(0,4 Mio. € p. a.)."
        ),
        "transaction": [
            "Verkauf von 100 % der Anteile.",
            "Bewertungsvorstellung: 8,0x bereinigtes EBITDA 2025 (Enterprise Value 41,6 Mio. €).",
        ],
    },
    {
        "file": "A06_Projekt_Weitblick.pdf",
        "title": "Projekt Weitblick",
        "subtitle": "Wachstumsfinanzierung für einen Anbieter industrieller IoT-Sensorik",
        "advisor": "Testhaus Capital Advisors AG (fiktiv)",
        "sections": [
            ("Unternehmen", [
                "Entwickler und Hersteller von Sensorik zur Zustandsüberwachung von Maschinen aus Sachsen. "
                "68 Mitarbeiter. Kunden sind Maschinenbauer und Betreiber von Produktionsanlagen.",
            ]),
            ("Investment Highlights", [
                "• Neue Plattform „Weitblick 4.0“ mit KI-gestützter Auswertung ab 2027",
                "• Fortgeschrittene Gespräche mit drei internationalen Großkunden",
                "• Adressierbarer Markt für Predictive Maintenance von über 30 Mrd. US-Dollar",
                "• Erwartete IRR für Investoren von über 35 % bei Exit 2030 zu 12x EBITDA",
            ]),
        ],
        "table": [
            ["Mio. €", "2023", "2024", "2025", "2026e", "2027p", "2028p", "2029p"],
            ["Umsatz", "9,8", "10,1", "10,4", "11,2", "16,5", "24,0", "33,0"],
            ["EBITDA", "0,9", "0,7", "0,6", "0,8", "2,6", "5,3", "8,6"],
            ["EBITDA-Marge", "9,2 %", "6,9 %", "5,8 %", "7,1 %", "15,8 %", "22,1 %", "26,1 %"],
        ],
        "table_note": "Mit den drei Großkunden bestehen noch keine unterschriebenen Verträge.",
        "transaction": [
            "Kapitalerhöhung von 12 Mio. € für 40 % (Pre-Money-Bewertung 18 Mio. €).",
            "Mittelverwendung: Vertrieb, Ausbau der Fertigung, Entwicklung der Plattform.",
        ],
    },
    {
        "file": "A07_Projekt_Seeblick.pdf",
        "title": "Projekt Seeblick",
        "subtitle": "Verkauf eines Herstellers orthopädischer Hilfsmittel",
        "advisor": "Musterberater Corporate Finance GmbH (fiktiv)",
        "sections": [
            ("Unternehmen", [
                "Hersteller von Orthesen und Bandagen aus Bayern mit 120 Mitarbeitern. Vertrieb über "
                "Sanitätshausketten in Deutschland und Österreich. Eigene Entwicklung, eigene Fertigung.",
            ]),
            ("Investment Highlights", [
                "• Attraktive Margen über 21 %, keine Finanzschulden",
                "• Demografisch getriebene, stabile Nachfrage",
                "• Starke Marke bei Orthopädietechnikern",
            ]),
            ("Organisation", [
                "Der Gründer (61) führt das Unternehmen als alleiniger Geschäftsführer. Er verantwortet "
                "Produktentwicklung und Key-Account-Vertrieb persönlich und betreut die zwölf größten Kunden "
                "selbst.",
            ]),
            ("Regulatorik", [
                "Die Rezertifizierung nach der EU-Medizinprodukteverordnung (MDR) für zwei Produktlinien "
                "(rund 38 % des Umsatzes) ist für 2027 vorgesehen.",
            ]),
        ],
        "table": [
            ["Mio. €"] + YEARS_DIRECT,
            ["Umsatz", "16,9", "18,0", "19,2", "20,1", "21,0", "22,0"],
            ["EBITDA", "3,6", "3,9", "4,1", "4,3", "4,5", "4,7"],
            ["EBITDA-Marge", "21,3 %", "21,7 %", "21,4 %", "21,4 %", "21,4 %", "21,4 %"],
        ],
        "table_note": "Schuldenfrei. Zahlen 2023–2025 testiert (HGB).",
        "transaction": [
            "Verkauf von 100 % der Anteile.",
            "Der Verkäufer strebt einen zügigen Rückzug an und steht für eine Übergangsphase von bis zu "
            "sechs Monaten zur Verfügung.",
            "Bewertungsvorstellung: 7,0x EBITDA 2025 (Enterprise Value rund 28,7 Mio. €).",
        ],
    },
    {
        "file": "A08_Projekt_Lakeshore.pdf",
        "title": "Projekt Lakeshore",
        "subtitle": "Mehrheitsbeteiligung an einem US-Industriedistributor",
        "advisor": "Testhaus Capital Advisors AG (fiktiv)",
        "sections": [
            ("Unternehmen", [
                "Distributor von Wartungs- und Ersatzteilen (MRO) für die Industrie mit Sitz in Ohio, USA. "
                "240 Mitarbeiter, 5 Lager im Mittleren Westen, über 3.000 Kunden.",
            ]),
            ("Investment Highlights", [
                "• Profitiert vom Reshoring der US-Industrie",
                "• Stabile Margen, breite Kundenbasis",
                "• Zukaufstrategie in einem fragmentierten Markt",
            ]),
        ],
        "table": [
            ["Mio. USD"] + YEARS_DIRECT,
            ["Umsatz", "64,0", "68,1", "72,0", "75,6", "79,4", "83,4"],
            ["EBITDA", "8,1", "8,8", "9,4", "9,9", "10,5", "11,1"],
            ["EBITDA-Marge", "12,7 %", "12,9 %", "13,1 %", "13,1 %", "13,2 %", "13,3 %"],
        ],
        "table_note": "Nettofinanzverschuldung zum 31.12.2025: 18,5 Mio. USD.",
        "transaction": [
            "Verkauf einer Mehrheit von 60 % durch die Gründerfamilie.",
            "Bewertungsvorstellung: 7,0x EBITDA 2025; Eigenkapitalbedarf für 60 % rund 28 Mio. USD.",
        ],
    },
    {
        "file": "A09_Projekt_Stadtquartier.pdf",
        "title": "Projekt Stadtquartier",
        "subtitle": "Eigenkapitalbeteiligung an einer Wohnungsprojektentwicklung",
        "advisor": "Beispiel M&A Partners (fiktiv)",
        "sections": [
            ("Projekt", [
                "Neubau von 186 Wohneinheiten in Leipzig, Baugenehmigung erteilt. Geplanter Verkaufserlös "
                "74 Mio. €, Fertigstellung 2029.",
            ]),
            ("Investment Highlights", [
                "• Hohe Nachfrage nach Wohnraum in Leipzig",
                "• Erfahrener Projektentwickler mit 12 abgeschlossenen Projekten",
                "• Ziel-IRR für Eigenkapitalgeber von 18 % bei 4 Jahren Laufzeit",
            ]),
        ],
        "table": [
            ["Mio. €", "Betrag"],
            ["Gesamtinvestition", "58,0"],
            ["Bankfinanzierung", "41,0"],
            ["Eigenkapital Entwickler", "5,0"],
            ["Gesuchtes Eigenkapital", "12,0"],
        ],
        "table_note": "",
        "transaction": [
            "Beteiligung über eine Projektgesellschaft, Mindestbetrag 2 Mio. €.",
        ],
    },
    {
        "file": "A10_Projekt_Grossglockner.pdf",
        "title": "Projekt Großglockner",
        "subtitle": "Mehrheitsverkauf einer österreichischen Kontraktlogistik-Gruppe",
        "advisor": "Testhaus Capital Advisors AG (fiktiv)",
        "sections": [
            ("Unternehmen", [
                "Familiengeführte Kontraktlogistik-Gruppe mit Sitz in Oberösterreich. 3.400 Mitarbeiter, "
                "28 Standorte in Österreich, Deutschland und Osteuropa. Kunden aus Handel und Industrie mit "
                "Verträgen über durchschnittlich 5 Jahre.",
            ]),
            ("Investment Highlights", [
                "• Marktführer in Österreich, hohe Vertragsbindung",
                "• Solide Margen, starke Cash-Generierung",
                "• Expansionspotenzial in Osteuropa",
            ]),
        ],
        "table": [
            ["Mio. €"] + YEARS_DIRECT,
            ["Umsatz", "431", "455", "480", "502", "525", "548"],
            ["EBITDA", "45", "48", "52", "55", "58", "61"],
            ["EBITDA-Marge", "10,4 %", "10,5 %", "10,8 %", "11,0 %", "11,0 %", "11,1 %"],
        ],
        "table_note": "Nettofinanzverschuldung zum 31.12.2025: 135 Mio. €.",
        "transaction": [
            "Verkauf einer Mehrheit von 60 %. Bewertungsvorstellung 9,0x EBITDA 2025 (Enterprise Value "
            "468 Mio. €); Eigenkapitalbedarf rund 200 Mio. €.",
        ],
    },
    {
        "file": "A11_Projekt_Rheinbruecke.pdf",
        "title": "Projekt Rheinbrücke",
        "subtitle": "Carve-out eines Servicegeschäfts für Industriepumpen",
        "advisor": "Beispiel M&A Partners (fiktiv)",
        "sections": [
            ("Unternehmen", [
                "Servicesparte eines börsennotierten Industriekonzerns: Wartung, Reparatur und Austausch von "
                "Industriepumpen für Chemie, Wasserwirtschaft und Lebensmittelindustrie. 520 Mitarbeiter, "
                "14 Service-Standorte in Deutschland und Österreich.",
                "Rund 70 % des Umsatzes stammen aus mehrjährigen Wartungsverträgen. Über 2.500 Industriekunden, "
                "größter Kunde 4 % des Umsatzes. Investitionsbedarf gering (rund 1,2 Mio. € p. a.).",
            ]),
            ("Investment Highlights", [
                "• Wiederkehrende Serviceumsätze mit hoher Vertragsbindung",
                "• Fragmentierter Markt regionaler Pumpenservice-Betriebe: drei Zukaufkandidaten mit zusammen "
                "rund 2,5 Mio. € EBITDA identifiziert, Kaufpreisindikation 5–6x EBITDA",
                "• Das dreiköpfige Management ist bereit, sich am Eigenkapital zu beteiligen",
                "• Organisches Wachstum von rund 6 % p. a.",
            ]),
        ],
        "table": [
            ["Mio. €"] + YEARS_DIRECT,
            ["Umsatz", "64,0", "67,8", "72,1", "76,4", "81,0", "85,9"],
            ["EBITDA¹", "10,2", "10,9", "11,5", "12,2", "13,0", "13,8"],
            ["EBITDA-Marge¹", "15,9 %", "16,1 %", "16,0 %", "16,0 %", "16,0 %", "16,1 %"],
        ],
        "table_note": (
            "¹ Segment-EBITDA vor Konzernumlagen. Nach der Abspaltung entstehen Standalone-Kosten (IT, "
            "Finanzen, Personal, Versicherungen) von geschätzt rund 1,8 Mio. € p. a. Der Verkäufer bietet "
            "Übergangsleistungen (TSA) für bis zu 18 Monate an."
        ),
        "transaction": [
            "Der Konzern verkauft 100 % der Sparte im Rahmen der Fokussierung auf sein Kerngeschäft.",
            "Bewertungsvorstellung: 6,5x EBITDA 2025 (Enterprise Value rund 74,8 Mio. €), "
            "frei von Barmitteln und Schulden.",
        ],
    },
    {
        "file": "V01_Fluxwerk_Seed.pdf",
        "title": "Fluxwerk (fiktiv): Seed-Runde",
        "subtitle": "Software für die Instandhaltungsplanung in der Fertigung",
        "advisor": "Direkt vom Gründerteam",
        "sections": [
            ("Produkt", [
                "Cloud-Software (B2B) für die Planung von Wartung und Instandhaltung in mittelständischen "
                "Fertigungsbetrieben. Sitz in München, 11 Mitarbeiter.",
            ]),
            ("Traktion", [
                "• Wiederkehrender Jahresumsatz (ARR) von 420.000 € (Dezember 2026), Vorjahr 140.000 €",
                "• 14 zahlende Industriekunden, Umsatzbindung der Bestandskunden (NRR) 135 %",
                "• Durchschnittlicher Vertrag 30.000 € pro Jahr, Laufzeit 2–3 Jahre",
            ]),
            ("Team", [
                "CEO: 12 Jahre Instandhaltungsleiter bei einem Automobilzulieferer. CTO: 8 Jahre "
                "Softwareentwicklung bei einem großen Unternehmenssoftware-Anbieter.",
            ]),
        ],
        "table": [
            ["Runde", "Wert"],
            ["Rundengröße", "2,5 Mio. €"],
            ["Pre-Money-Bewertung", "8,0 Mio. €"],
            ["Lead-Investor", "Seed-Fonds mit Fokus Industrial Tech (Fonds II, 14 Beteiligungen), zugesagt 1,5 Mio. €"],
            ["Angefragtes Ticket", "0,5 Mio. €"],
            ["Monatlicher Burn", "110.000 €, Runway nach Runde 22 Monate"],
        ],
        "table_note": "",
        "transaction": [
            "Ziel bis Series A in 2028: ARR von 2 Mio. €.",
        ],
    },
    {
        "file": "V02_Nimbus_Health_Seed.pdf",
        "title": "Nimbus Health (fiktiv): Seed-Runde",
        "subtitle": "Die App, die Deutschland besser schlafen lässt",
        "advisor": "Direkt vom Gründerteam",
        "sections": [
            ("Produkt", [
                "Schlaf-Coaching-App für Endkunden mit KI-gestützten Programmen. Sitz in Berlin. Launch im "
                "September 2026, bisher 12.000 Downloads, noch kein Umsatz.",
            ]),
            ("Markt", [
                "Der globale Markt für Schlaf und Wellness beträgt über 450 Mrd. €. Bereits 0,1 % "
                "Marktanteil entsprechen 450 Mio. € Umsatz.",
            ]),
            ("Team", [
                "Zwei Gründer, beide Absolventen eines BWL-Masterstudiums (2025), bisher ohne Erfahrung im "
                "Gesundheitswesen.",
            ]),
        ],
        "table": [
            ["Plan", "Jahr 1", "Jahr 2", "Jahr 3", "Jahr 4", "Jahr 5"],
            ["Umsatz (Mio. €)", "0,4", "3,5", "18", "55", "120"],
            ["Nutzer (Tsd.)", "60", "400", "1.500", "4.000", "8.000"],
        ],
        "table_note": "",
        "transaction": [
            "Rundengröße 3 Mio. € bei einer Pre-Money-Bewertung von 18 Mio. €.",
            "Ein Lead-Investor wird noch gesucht.",
        ],
    },
    {
        "file": "V03_Ledgerline_Token.pdf",
        "title": "Ledgerline (fiktiv): Token-Vorverkauf",
        "subtitle": "Dezentrales Kreditprotokoll für Unternehmen",
        "advisor": "Direkt vom Gründerteam",
        "sections": [
            ("Produkt", [
                "Blockchain-basiertes Protokoll, über das Unternehmen Kredite von Anlegern aufnehmen, "
                "besichert mit Kryptowährungen. Sitz in Zug, Schweiz.",
            ]),
            ("Investment Highlights", [
                "• Renditen für Anleger von bis zu 25 % p. a. in Stablecoins",
                "• Governance-Token mit Anspruch auf Protokollgebühren",
                "• Listung an zwei Kryptobörsen geplant",
            ]),
        ],
        "table": [
            ["Token-Vorverkauf", "Wert"],
            ["Volumen", "4,0 Mio. USD"],
            ["Bewertung (Fully Diluted)", "40 Mio. USD"],
            ["Mindestbetrag", "250.000 USD"],
        ],
        "table_note": "",
        "transaction": [
            "Beteiligung über eine Vereinbarung über künftige Token (SAFT), Sperrfrist 12 Monate.",
        ],
    },
    {
        "file": "F01_Kranichstein_Fonds_III.pdf",
        "title": "Kranichstein Beteiligungsfonds III (fiktiv)",
        "subtitle": "Buyout-Fonds für den DACH-Mittelstand",
        "advisor": "Kranichstein Capital Partners (fiktiv)",
        "sections": [
            ("Strategie", [
                "Mehrheitsbeteiligungen an mittelständischen Unternehmen in DACH mit 20–150 Mio. € Umsatz, "
                "oft in Nachfolgesituationen. Fokus Industrie, B2B-Dienstleistungen und Gesundheit. "
                "10–12 Beteiligungen pro Fonds.",
            ]),
            ("Team", [
                "Vier Partner, die seit 2013 zusammenarbeiten und alle drei Fonds verantworten; dazu "
                "8 Investment Professionals.",
            ]),
        ],
        "table": [
            ["Fonds", "Jahrgang", "Größe", "Netto-TVPI", "Netto-IRR", "DPI"],
            ["Fonds I", "2014", "120 Mio. €", "2,4x", "19 %", "2,1x"],
            ["Fonds II", "2019", "210 Mio. €", "1,6x", "15 %", "0,5x"],
            ["Fonds III", "2027", "Ziel 300 Mio. €", "–", "–", "–"],
        ],
        "table_note": "Stand 30.09.2026, ungeprüfte Angaben des Managers.",
        "transaction": [
            "Management Fee 2,0 % auf zugesagtes Kapital; Carried Interest 20 % nach 8 % Hurdle Rate.",
            "Eigenbeteiligung der Partner 2 % des Fondsvolumens. Mindestzeichnung 2 Mio. €.",
            "First Closing geplant für das 2. Quartal 2027.",
        ],
    },
    {
        "file": "F02_Orbitum_Deep_Tech_Fund_I.pdf",
        "title": "Orbitum Deep Tech Fund I (fiktiv)",
        "subtitle": "Erstfonds für Quanten-, Raumfahrt- und Fusionstechnologie",
        "advisor": "Orbitum Ventures (fiktiv)",
        "sections": [
            ("Strategie", [
                "Weltweite Seed- und Series-A-Investments in Deep-Tech-Startups aus Quantencomputing, "
                "Raumfahrt und Kernfusion. 25–30 Beteiligungen.",
            ]),
            ("Team", [
                "Drei Gründungspartner, bisher als Business Angels tätig: 9 Angel-Investments seit 2019, "
                "davon nach eigenen Angaben 2 erfolgreiche Exits (ungeprüft).",
            ]),
        ],
        "table": [
            ["Eckdaten", "Wert"],
            ["Zielgröße", "150 Mio. €"],
            ["Management Fee", "2,5 % p. a."],
            ["Carried Interest", "25 %, keine Hurdle Rate"],
            ["Mindestzeichnung", "1 Mio. €"],
        ],
        "table_note": "",
        "transaction": [
            "Erstfonds des Teams. First Closing geplant, sobald 50 Mio. € zugesagt sind.",
        ],
    },
]


def styles() -> dict[str, ParagraphStyle]:
    base = ParagraphStyle("base", fontName="Helvetica", fontSize=9.5, leading=13)
    return {
        "base": base,
        "title": ParagraphStyle("title", parent=base, fontName="Helvetica-Bold", fontSize=18, leading=22),
        "sub": ParagraphStyle("sub", parent=base, fontSize=11, textColor=colors.HexColor("#444444")),
        "h": ParagraphStyle("h", parent=base, fontName="Helvetica-Bold", fontSize=11, spaceBefore=8, spaceAfter=3,
                            textColor=colors.HexColor("#1f3a5f")),
        "warn": ParagraphStyle("warn", parent=base, fontSize=8, textColor=colors.HexColor("#b00020")),
        "small": ParagraphStyle("small", parent=base, fontSize=8, leading=10.5, textColor=colors.HexColor("#555555")),
    }


def build(teaser: dict) -> bytes:
    import io

    st = styles()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
                            topMargin=16 * mm, bottomMargin=16 * mm, title=teaser["title"], invariant=True)
    story = [
        Paragraph("FIKTIVES TESTDOKUMENT: Unternehmen, Personen und Zahlen sind erfunden.", st["warn"]),
        Spacer(1, 4),
        Paragraph(teaser["title"], st["title"]),
        Paragraph(teaser["subtitle"], st["sub"]),
        Spacer(1, 6),
    ]
    for heading, paras in teaser["sections"]:
        story.append(Paragraph(heading, st["h"]))
        story += [Paragraph(p, st["base"]) for p in paras]
    story.append(Paragraph("Kennzahlen", st["h"]))
    table = Table(teaser["table"], hAlign="LEFT")
    table.setStyle(TableStyle([
        ("FONT", (0, 0), (-1, -1), "Helvetica", 8.5),
        ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 8.5),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8eef6")),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#b0b8c4")),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
    ]))
    story.append(table)
    if teaser["table_note"]:
        story += [Spacer(1, 3), Paragraph(teaser["table_note"], st["small"])]
    story.append(Paragraph("Transaktion", st["h"]))
    story.append(ListFlowable([ListItem(Paragraph(t, st["base"])) for t in teaser["transaction"]],
                              bulletType="bullet", leftIndent=10))
    story += [Spacer(1, 10), Paragraph("Kontakt: " + teaser["advisor"].replace("&", "&amp;"), st["small"])]
    doc.build(story)
    return buf.getvalue()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for t in TEASERS:
        (OUT / t["file"]).write_bytes(build(t))
    print(f"{len(TEASERS)} Teaser geschrieben nach {OUT}")


if __name__ == "__main__":
    main()
