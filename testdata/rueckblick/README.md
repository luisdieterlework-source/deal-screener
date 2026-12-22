# Rückblick-Test (Stresstest Stufe 2)

**Frage:** Gibt die Triage Firmen, die später ausgefallen sind, schlechtere Noten als Firmen, die durchgehalten haben?

**Material:** 15 echte Anleiheprospekte aus 2011 bis 2014 (Deutschland, Österreich). 8 fielen in der Laufzeit aus
(Insolvenz oder Restrukturierung), 7 nicht. Auswahl, Ausgang und Messregel standen vor dem ersten Lauf fest.
Firmennamen stehen bewusst nicht im Repo.

**Maß:** Trennschärfe = Anteil der Paare (Ausfall, kein Ausfall), in denen der Ausfall die niedrigere Note hat.
0,5 ist Raten, 1,0 perfekt. Vorab festgelegt: ab 0,75 gilt es als Signal.

## Ergebnis

| Variante | Trennschärfe | Aussagekraft |
|---|---|---|
| Ganzer Prospekt, Namen geschwärzt (2 Läufe) | 0,74 / 0,78 | **keine**: das Modell nannte in 14 von 15 Fällen den richtigen Ausgang |
| Anonymes Zahlenblatt (3 Läufe) | 0,86 / 0,87 / 0,88 | brauchbar: das Modell erkannte keine Firma |
| Zahlenblatt ohne Zinssatz (3 Läufe) | 0,78 / 0,81 / 0,83 | brauchbar, strengster Test |
| Zum Vergleich: nur der Zinssatz | 0,85 | |
| Zum Vergleich: nur Branche, Land und Jahr | 0,60 | |

- Aussortiert wurden mit Zinssatz 5 bis 6 der 8 Ausfälle und 0 bis 1 der 7 anderen, ohne Zinssatz 6 von 8 und 1 bis 2 von 7.
- Zwei Ausfälle (R03, R08) landeten in jedem Lauf mit Zahlenblatt bei "Prüfen".
- Zufallswahrscheinlichkeit: 0,6 % mit, 2,1 % ohne Zinssatz (Permutationstest über den Mittelwert der Läufe).

## Was das heißt und was nicht

- Das Tool erkennt schwache Zahlen und sortiert danach. Das ist belegt, auch ohne Erinnerung und ohne Zinssatz.
- Es ist **nicht** besser als der Zinssatz allein. Ein Mehrwert gegenüber dem Marktpreis ist damit nicht gezeigt.
- 15 Fälle sind wenig, die Auswahl ist nicht zufällig, und es sind Anleihen, keine Beteiligungen.
- Das Zahlenblatt war die zweite Variante. Sie entstand, nachdem die erste sich als unbrauchbar erwiesen hatte.
- Das Zahlenblatt prüft nur das Urteil über Zahlen, nicht das Lesen langer Texte. 285 von 292 geprüften Zahlen stehen
  so im Prospekt; ob jede dem richtigen Jahr zugeordnet ist, wurde nicht geprüft.
- **Lehre:** Tests mit bekannten, alten Firmen messen bei KI vor allem das Gedächtnis. Der saubere Beweis sind Deals,
  die nie öffentlich waren (Stufe 3).

## Wiederholen

    python testdata/rueckblick/evaluate.py --repeat 3
    python testdata/rueckblick/evaluate.py --repeat 3 --ohne-zins

In den Blättern sind alle Beträge je Firma mit einem Zufallsfaktor skaliert, die Verhältnisse bleiben gleich. Die
Web-Suche ist im Test aus, sonst wäre der Ausgang nachlesbar.
