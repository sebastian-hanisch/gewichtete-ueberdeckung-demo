# Set Partitioning: was eine gute Schranke wert ist – Streamlit-Demo

<!-- TODO nach dem Deploy: direkt hierher den Live-Link setzen (Leerzeile davor und danach):
**[→ Demo live ausprobieren](https://sebastianhanisch-gewichtete-ueberdeckung-demo.streamlit.app/)** -->

Konzept-Demo der Reihe „Exakte Überdeckung und Dancing Links“ für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Die Grundlage ist [algorithmus-x-demo](https://github.com/sebastian-hanisch/algorithmus-x-demo) (Algorithmus X, Wahlregel „kürzeste Liste“), davor steht [item-wahl-demo](https://github.com/sebastian-hanisch/item-wahl-demo) (welches Item zuerst?). Hier fällt eine Annahme: Nicht mehr jede Lösung ist gleich viel wert. **Jede Option hat Kosten, gesucht ist die billigste exakte Überdeckung**, und ein Zweig endet zusätzlich, sobald eine **untere Schranke** zeigt, dass er nichts Billigeres mehr enthält. Die Wahlregel des Items bleibt die Standardregel (kürzeste Liste, Gleichstand kleinste Nummer).

Die Menge der Optionen ist **gegeben und vollständig**; es werden keine neuen Spalten erzeugt. Die Instanzen sind **ausgedacht** (Touren zwischen zufällig gezogenen Kundenpunkten, dazu Intervall- und Zufallsinstanzen).

## Warum dieses Problem

Crew- und Tourenplanung werden in der Literatur als Set Partitioning geschrieben: Jeder Flugabschnitt bzw. Kunde muss in genau einer gewählten Spalte liegen (Barnhart u. a., Branch-and-Price, Operations Research 46, 1998; gelesen in der Autorenfassung). Wer die billigste Auswahl durch Verzweigen exakt sucht, will Zweige früh abschneiden; dazu braucht es eine untere Schranke.

**Kernfrage:** Was ist eine gute Schranke wert, und was kostet sie?

**Kurz gesagt:** Alle Schranken dieser Demo sind zulässige **Dualpreise** desselben linearen Programms. Auf 10 ausgedachten Tourinstanzen mit 15 Kunden (575 Optionen) sinkt der Median der Knoten von 24 228,5 (Anteilsschranke) über 3 017 (Dualpreise der Wurzel, eine LP) auf 574,5 (LP an jedem Zustand, 566 LPs). Wer erst die billige Schranke fragt und die LP nur löst, wenn die nicht kürzt (**faule** Fassung), bekommt beweisbar denselben Baum und löste auf den 40 Instanzen mit 9 bis 18 Kunden je Instanz 76,0 bis 96,8 % weniger LPs. Das gilt für dieses Modell, Optionen nach Kosten je Item und ohne Startlösung; die Knotenzahlen mit Wurzelpreisen hängen davon ab, welche der optimalen Dualpreise der Löser liefert.

## Modell

* **Gewichtete exakte Überdeckung (Set Partitioning):** Items 1 bis n, alle primär; Optionen mit nichtnegativen, ganzzahligen Kosten; gesucht ist eine Auswahl mit kleinsten Kosten, die jedes Item genau einmal enthält. So nennt es Knuth; OR-Texte führen Items als Zeilen und Optionen als Spalten (LP: min cᵀx, Ax = 1, x ≥ 0). Knuth beschreibt Algorithmus X mit Kosten im TAOCP-Vorabheft zu Dancing Links (2019; nicht am Druck geprüft).
* **Touren (ausgedacht):** n Kunden zufällig im Quadrat 100 × 100, Depot in der Mitte; Option = Tour mit höchstens 3 (Familie „Zweiertouren“: 2) Kunden, Kosten = kürzeste Rundreise, ganzzahlig gerundet. n = 9, 12, 15, 18, 21 sind 129, 298, 575, 987 und 1 561 Optionen. Nummerierung: erst die Einzeltouren, dann Zweier, dann Dreier.
* **Intervalle:** 24 Items, jede Option ein zusammenhängender Abschnitt der Länge 1 bis 4, Kosten gleichverteilt in [20, 20 + 20 · Länge]; dazu umnummeriert und mit 1 bis 32 zusätzlichen Paaren nicht benachbarter Items (Kosten 20 bis 60).
* **Zufallskosten:** 24 Einzeloptionen zu Kosten 100 und 120 zufällige Optionen mit 2 bis 4 Items, Kosten 40 · Größe + 0 bis 40.
* **Zähleinheiten:** **Knoten** = gesetzte Optionen ohne die Wurzel. **LPs** = Aufrufe von HiGHS (auch die an der Wurzel; sie wird je Lauf höchstens einmal gelöst). Eine leere Liste (Sackgasse) wird vor jeder Schranke erkannt, ohne LP. **Ryan-Foster** zählt eigene Verzweigungsknoten (samt Wurzel); sie sind nicht mit Knoten vergleichbar. Zufall nur über SplitMix64 mit Zufalls-Seed.

Formeln und Beweise stehen im Expander „📐 Mathematische Formulierung“ der App.

## Methodik

**Dualpreise** sind ein Preis je Item. Sie sind zulässig, wenn keine wählbare Option billiger ist als die Preise ihrer Items zusammen; dann kostet jede Vervollständigung mindestens die Summe der Preise der offenen Items (schwache Dualität). Die **reduzierten Kosten** einer Option sind ihre Kosten minus die Preise ihrer Items, bei zulässigen Preisen also nie negativ. Gekürzt wird, wenn ⌈bisherige Kosten + Schranke⌉ mindestens so groß ist wie die beste bekannte Lösung (die Kosten sind ganzzahlig).

| Stufe | Dualpreise | Aufwand je Zustand |
|---|---|---|
| ohne Kürzen | keine Schranke | nichts |
| Teilkosten | 0: gekürzt wird nur mit den bisherigen Kosten | nichts |
| Anteilsschranke | je offenem Item das kleinste „Kosten je Item“ unter seinen wählbaren Optionen | Listen ansehen |
| Wurzel-Dualpreise | optimale Preise der LP an der Wurzel, dann fest | eine LP einmal |
| Maximum aus beiden | die größere von Anteil und Wurzelpreisen | wie oben |
| LP an jedem Zustand | optimale Preise der LP am Zustand | eine LP |
| LP faul | erst das Maximum aus beiden, die LP nur, wenn das nicht kürzt | meist nichts |
| Ganzzahl-Stopp (Zusatz) | ist die LP-Lösung am Zustand ganzzahlig, ist der Zweig erledigt | - |

Zwei Sätze (Beweise im 📐-Expander): (1) Die Anteilsschranke ist dual zulässig, und die Wurzelpreise bleiben an jedem Zustand zulässig, weil dort nur Optionen wegfallen. Beide sind deshalb höchstens so groß wie der LP-Wert am Zustand, und die faule Fassung hat denselben Baum wie die LP an jedem Zustand. Ohne Ganzzahl-Stopp hängt das nur am LP-Wert, der eindeutig ist; mit Ganzzahl-Stopp auch an der gefundenen Ecke, deshalb löst jede Fassung an einem Zustand dieselbe LP mit denselben Spalten in derselben Reihenfolge. (2) Mit den Wurzelpreisen ist bisherige Kosten + Schranke = LP-Wert der Wurzel + Summe der reduzierten Kosten der gesetzten Optionen.

**Reihenfolge der Optionen:** In dieser Demo „Kosten je Item“ (Gleichstand kleinste Nummer) statt der Nummernfolge der anderen Demos der Reihe: Mit der Nummernfolge braucht die Suche hier im Median ein Mehrfaches an Knoten (Tabelle unten). Nummernfolge und reduzierte Kosten bleiben wählbar.

**Ryan-Foster** wählt zwei Items, deren gemeinsam deckende Optionen in der LP-Basislösung zusammen echt zwischen 0 und 1 liegen (Barnhart u. a.): ein Zweig „zusammen“, einer „getrennt“. Gewählt wird hier das Paar mit dem Wert am nächsten an 1/2, bei Gleichstand das kleinste.

Die LP-Werte und Dualpreise kommen aus `scipy.optimize.linprog` (HiGHS, dualer Simplex). **Vorgerechnet** (`gwu_tables.json`, Erzeuger `tools/gwu_make_tables.py` mit `--check`): die Leiter für 9, 12, 15 und 18 Kunden, die Tiefenreihe, Startlösung, Reihenfolge, Ryan-Foster-Reihen, Ganzzahligkeit (je 100 Instanzen), der Vergleich zweier Dualpreise und die Grenzen bei 21 Kunden. Die optimalen Dualpreise der Wurzel sind dort mit eingefroren. Die App rechnet bis 15 Kunden live; bei 15 Kunden dauert eine neue Instanz einige Sekunden.

## Befunde (gemessen, keine Behauptungen)

Wo nichts anderes steht: Touren bis 3 Kunden, Zufalls-Seeds 1 bis 10, Optionen nach Kosten je Item, ohne Startlösung. Jede fertige Suche stimmt mit dem Optimum von HiGHS (MILP) überein.

### Der Fünferring von Hand

Items 1 bis 5; o1 bis o5 einzeln (Kosten 6, 6, 6, 7, 6), o6 bis o10 die Paare {1,2}, {2,3}, {3,4}, {4,5}, {1,5} (Kosten 7, 8, 9, 8, 8). 11 exakte Überdeckungen, billigste 21 mit {1,2}, {4,5}, {3}. LP-Wert 20 (jedes Paar zur Hälfte), Dualpreise (4, 3, 5, 4, 4), Anteilsschranke an der Wurzel 19. Reduzierte Kosten 2, 3, 1, 3, 2 für die Einzeloptionen, 0 für die Paare: Billiger als 21 ginge nur mit Paaren, und fünf Items lassen sich nicht in Paare teilen.

| Schranke (Knoten / LPs) | Nummernfolge | Kosten je Item |
|---|---|---|
| ohne Kürzen | 26 / 0 | 26 / 0 |
| Teilkosten | 26 / 0 | 23 / 0 |
| Anteilsschranke | 16 / 0 | 8 / 0 |
| Wurzel-Dualpreise | 22 / 1 | 11 / 1 |
| LP an jedem Zustand | 16 / 13 | 8 / 7 |
| LP mit Ganzzahl-Stopp | 3 / 4 | 3 / 4 |
| LP faul | 16 / 8 | 8 / 4 |
| LP faul mit Ganzzahl-Stopp | 3 / 3 | 3 / 2 |

Hier ist die **Anteilsschranke besser als die Wurzelpreise** (8 gegen 11 Knoten): ein Gegenbeispiel zum Eindruck aus der Leiter. Ryan-Foster braucht 3 Verzweigungsknoten und 3 LPs.

Ein Dreieck (drei Items, drei Paare zu je 4) zeigt den Randfall: x = 1/2 ist LP-zulässig mit Wert 6, eine exakte Überdeckung gibt es nicht.

### Die Schrankenleiter (Median der Knoten, in Klammern Median der LPs)

| Kunden | Optionen | Teilkosten | Anteil | Wurzelpreise | Maximum | LP je Zustand | LP faul | LP je Zustand + Stopp | faul + Stopp |
|---|---|---|---|---|---|---|---|---|---|
| 9 | 129 | 8 916,5 | 291 | 86,5 (1) | 76 (1) | 74 (72) | 74 (6,5) | 0 (1) | 0 (1) |
| 12 | 298 | 452 835,5 | 1 431 | 1 184,5 (1) | 738 (1) | 250,5 (246,5) | 250,5 (26,5) | 33,5 (34,5) | 33,5 (4) |
| 15 | 575 | nicht gerechnet | 24 228,5 | 3 017 (1) | 2 126,5 (1) | 574,5 (566) | 574,5 (51,5) | 255,5 (256,5) | 255,5 (23) |
| 18 | 987 | nicht gerechnet | 51 654, 1 abgebrochen | 14 211,5 (1) | 5 276,5 (1) | 1 055 (1 045,5) | 1 055 (88,5) | 77 (78) | 77 (3) |

* **Ohne jedes Kürzen** hätte der Baum bei 9 Kunden 25 935 Knoten in jeder Instanz (nachgerechnet), bei 12, 15 und 18 Kunden 3 447 300, 699 802 059 und 200 219 931 639 (Formel f(k) = Σ_{g=1..3} C(k−1, g−1) · (1 + f(k−g))); er hängt nur an den Optionen, nicht an den Kosten. Die Variante **Teilkosten** kürzt schon mit den bisherigen Kosten und ist keine Suche „ohne Schranke“.
* **Wurzelpreise gegen Anteil:** weniger Knoten in 8 von 10 Instanzen bei 9 Kunden (2 gleich), in 10 von 10 bei 12 und 15 Kunden, in 9 von 10 bei 18 Kunden (einmal braucht der Anteil weniger). Das Maximum aus beiden brauchte in allen 40 Instanzen höchstens so viele Knoten wie jede der beiden. Der Anteil brach bei 18 Kunden in einer Instanz nach 3 000 000 Knoten ab.
* **Faul:** in allen 40 Instanzen dieselbe Knotenzahl wie die LP an jedem Zustand; je Instanz 76,0 bis 96,8 % weniger LPs.
* **Ganzzahl-Stopp:** je Instanz 5,1 bis 99,9 % weniger LPs als die LP an jedem Zustand ohne Stopp. Die Mediane schwanken stark: Mit Stopp liegt der Median bei 18 Kunden unter dem bei 15 Kunden.

### Die LP nur oben im Baum (15 Kunden, Median, ohne Ganzzahl-Stopp)

| Strategie | Knoten | LPs |
|---|---|---|
| nur Anteilsschranke | 24 228,5 | 0 |
| LP an Zuständen mit Tiefe unter 1 | 24 228,5 | 1 |
| LP an Zuständen mit Tiefe unter 2 | 4 899,5 | 107 |
| LP an Zuständen mit Tiefe unter 3 | 1 729,5 | 253,5 |
| LP an Zuständen mit Tiefe unter 4 | 630,5 | 426,5 |
| LP an Zuständen mit Tiefe unter 5 | 575,5 | 525,5 |
| LP an jedem Zustand | 574,5 | 566 |
| LP faul | 574,5 | 51,5 |

Die faule Fassung bekommt den vollen LP-Baum (Median 574,5 Knoten) mit im Median 51,5 LPs; schon die Tiefengrenze 2 braucht 107 LPs und im Median 4 899,5 Knoten. Das gilt für diese Regeln und diese Instanzen.

### Was eine gute erste Lösung wert ist (15 Kunden, Median der Knoten)

| Schranke | ohne Startlösung | gierige Startlösung | Optimum bekannt |
|---|---|---|---|
| Anteil | 24 228,5 | 24 055 | 18 937 |
| Wurzelpreise | 3 017 | 3 008 | 341 |
| LP an jedem Zustand | 574,5 | 542,5 | 53 |
| LP mit Ganzzahl-Stopp | 255,5 | 255,5 | 53 |
| LP faul mit Ganzzahl-Stopp | 255,5 | 255,5 | 53 |

Die gierige Lösung (immer die verträgliche Option mit den kleinsten Kosten je Item) lag im Median 9,5 % über dem Optimum (5,7 bis 27,8 %) und war es in 0 von 10 Instanzen. Sie spart fast nichts: Faktor „Knoten ohne durch Knoten mit“ je Instanz im Median 1,00 (Anteil), 1,00 (Wurzelpreise) und 1,02 (LP), höchstens 1,02, 1,19 und 1,26. Wäre das Optimum von Anfang an bekannt, bliebe nur der Beweis: Faktor je Instanz im Median 1,24 (Anteil), 143,8 (Wurzelpreise) und 129,7 (LP). Eine bessere Startschranke gibt nie mehr Knoten (der Baum ist ein Teil des anderen; getestet). Gemessen ist nur diese eine Startheuristik.

### Reihenfolge der Optionen (15 Kunden, Median der Knoten, ohne Startlösung)

| Schranke | Nummernfolge | Kosten je Item | reduzierte Kosten (Wurzel) |
|---|---|---|---|
| Anteil | 129 030 | 24 228,5 | 25 392 |
| Wurzelpreise | 38 389 | 3 017 | 2 606 |
| LP an jedem Zustand | 3 534,5 | 574,5 | 419,5 |

„Kosten je Item“ brauchte gegen die Nummernfolge in 30 von 30 Paaren weniger Knoten (je Instanz 1,6- bis 137-mal weniger). Die Nummernfolge setzt hier die Einzeltouren zuerst, weil die Optionen nach Tourgröße nummeriert sind; das ist eine Eigenschaft dieser Nummerierung. Reduzierte Kosten (dafür eine LP) schlagen „Kosten je Item“ in 8 (Anteil), 9 (Wurzelpreise) und 7 (LP) von 10 Instanzen; im schlechtesten Fall brauchten sie 4,4-mal so viele Knoten.

### Wann ist die LP an der Wurzel ganzzahlig? (je 100 Instanzen, Zufalls-Seeds 1 bis 100)

| Familie | ganzzahlig | gebrochen: Lücke Median / Maximum |
|---|---|---|
| Touren bis 3 Kunden, 9 Kunden | 65 von 100 | 1,99 % / 6,56 % |
| Touren bis 3 Kunden, 12 Kunden | 40 von 100 | 1,43 % / 6,33 % |
| Touren bis 3 Kunden, 15 Kunden | 31 von 100 | 1,71 % / 6,80 % |
| Touren bis 3 Kunden, 18 Kunden | 27 von 100 | 1,45 % / 5,39 % |
| Touren bis 2 Kunden, 15 Kunden | 12 von 100 | 1,52 % / 7,52 % |
| Zufallskosten, 24 Items | 3 von 100 | 2,05 % / 4,87 % |
| Intervalle, 24 Items | 100 von 100 | - |
| Intervalle, Items umnummeriert | 100 von 100 | - |
| Intervalle + 1 Option mit Lücke | 96 von 100 | 2,50 % / 3,95 % |
| Intervalle + 2 Optionen mit Lücke | 95 von 100 | 2,36 % / 3,95 % |
| Intervalle + 4 Optionen mit Lücke | 95 von 100 | 2,36 % / 3,95 % |
| Intervalle + 8 Optionen mit Lücke | 89 von 100 | 0,92 % / 4,17 % |
| Intervalle + 16 Optionen mit Lücke | 82 von 100 | 1,98 % / 4,76 % |
| Intervalle + 32 Optionen mit Lücke | 74 von 100 | 1,36 % / 6,43 % |

* **Naheliegender Fehlschluss:** Aus „Set Partitioning“ folgt nicht, dass die LP-Relaxation ganzzahlig ist. Bei den Touren bis 3 Kunden sinkt der Anteil von 65 (9 Kunden) auf 27 von 100 (18 Kunden), bei den Zufallskosten war die Ecke nur in 3 von 100 ganzzahlig.
* **100 von 100 bei Intervallen ist ein Satz:** Liegen in jeder Option die Items in einer gemeinsamen Reihenfolge nebeneinander, ist die Matrix (Intervallmatrix) total unimodular und jede Ecke bei ganzzahliger rechter Seite ganzzahlig (Eklavya Sharma, Notizen „Integer Programming: Total Unimodularity“, Lemma 7 und Theorem 2; die Anwendung auf Optionen ist eine Folgerung). Umnummerieren ändert daran nichts. Eine einzige Lückenoption hebt die Garantie auf, brach die Ganzzahligkeit hier aber nur in 4 von 100 Instanzen.
* Bei den 69 gebrochenen Tourinstanzen mit 15 Kunden erreichte die **aufgerundete** LP-Schranke das Optimum nur in 3. Bei den Zweiertouren kam als gebrochener Wert nur 1/2 vor.
* Das Urteil gilt für die Ecke, die der duale Simplex findet. Das Innere-Punkte-Verfahren urteilte bei den Zweiertouren in 3 von 100 Instanzen anders, bei Touren bis 3 Kunden (15 Kunden), Zufallskosten und Intervallen in keiner.

### Welche Dualpreise der Löser liefert (15 Kunden, Wurzelpreise)

Die optimalen Dualpreise der Wurzel sind hier nicht eindeutig. Mit den Preisen aus dem Innere-Punkte-Verfahren statt aus dem dualen Simplex ändert sich die Knotenzahl je Instanz zum Teil stark (Seed 3: 4 380 gegen 1 947, mehr als doppelt so viele; Seed 7: 2 315 gegen 4 497, fast doppelt so viele; Mediane 3 017 gegen 3 869,5). Die Schranke an der Wurzel ist beide Male der LP-Wert. Löserabhängig sind damit alle Zahlen mit Wurzelpreisen (auch das Maximum, die Reihenfolge nach reduzierten Kosten und die LP-Zahlen der faulen Fassung). Dazu kommt alles, was an der gefundenen LP-Ecke hängt: Ganzzahl-Stopp, Ryan-Foster und die Ganzzahligkeitszählung (außer bei Intervallen).

### Ryan-Foster gegen die Item-Verzweigung (beide mit LP und Ganzzahl-Stopp, je 10 Instanzen)

| Familie | Item, LP je Zustand: LPs Median / Max | Item faul: LPs Median / Max | Ryan-Foster: LPs Median / Max | RF gegen faul: weniger / gleich / mehr | RF weniger als je Zustand |
|---|---|---|---|---|---|
| Touren, 12 Kunden | 34,5 / 253 | 4 / 37 | 3 / 25 | 5 / 5 / 0 | 5 von 10 |
| Touren, 15 Kunden | 256,5 / 852 | 23 / 202 | 8 / 43 | 6 / 4 / 0 | 6 von 10 |
| Touren, 18 Kunden | 78 / 8 777 | 3 / 683 | 3 / 123 | 3 / 7 / 0 | 5 von 10 |
| Zufallskosten, 24 Items | 158 / 444 | 106,5 / 293 | 119 / 329 | 4 / 0 / 6 | 6 von 10 |
| Intervalle, 24 Items | 1 / 1 | 1 / 1 | 1 / 1 | 0 / 10 / 0 | 0 von 10 |

Auf den 30 Tourinstanzen mit 12, 15 und 18 Kunden löste Ryan-Foster nie mehr LPs als die faule Item-Verzweigung: weniger in 5, 6 und 3 von 10 (12, 15 und 18 Kunden), sonst gleich viele. Das gilt nicht allgemein: bei 21 Kunden (nächster Abschnitt) löste es in 1 von 10 Instanzen mehr (373 gegen 158). Bei den Zufallskosten waren es in 4 Instanzen weniger und in 6 mehr. Die LPs beider Regeln sind verschieden groß; Zeiten werden nicht verglichen.

### Grenzen bei 21 Kunden (vorgerechnet, 1 561 Optionen)

Mit Wurzelpreisen (Reihenfolge nach reduzierten Kosten) brach die Suche in 2 von 10 Instanzen nach 1 000 000 Knoten ab. Das hängt an der Reihenfolge: Mit „Kosten je Item“ wurden alle 10 fertig, mit höchstens 372 654 Knoten (einzeln nachgerechnet, nicht in der vorgerechneten Datei). Die faule Fassung mit Ganzzahl-Stopp (höchstens 453 LPs) und Ryan-Foster (höchstens 373 LPs) wurden in allen 10 fertig.

### Zahl und Test

| Zahlen | Test |
|---|---|
| Handtabelle, Fünferring, Dreieck | `test_hand.py`, `test_einheiten.py`, `test_edge_cases.py` |
| Leiter, Tiefenreihe, Startlösung, Reihenfolge, Ganzzahligkeit, Ryan-Foster, Dualpreise, 21 Kunden: Tabellen gleich den vorgerechneten Zählungen | `test_claims.py` |
| Leiter bei 9, 12 und 15 Kunden mit eingefrorenen Wurzelpreisen neu gerechnet (exakt, außer löserabhängigen Werten als Band) | `test_claims.py` |
| 18 und 21 Kunden, Tiefenreihe, Startlösung, Reihenfolge, Ryan-Foster- und Ganzzahligkeitsreihen vollständig | `python tools/gwu_make_tables.py --check` (im Test nur Stichproben) |
| Optimum jeder Variante | `test_oracle_gewichtete_ueberdeckung.py` |

## Ehrliche Grenzen

* Alle Instanzen sind ausgedacht. Es gibt keine Zeitfenster, Kapazitäten oder Festkosten; Touren mit mehr als 3 Kunden sind nicht gemessen.
* **Für dieses Tourenmodell löst auch die Überdeckungsfassung** („jeder Kunde mindestens einmal“) dasselbe Problem, weil jede Teiltour zulässig und nie teurer ist (Dreiecksungleichung; getestet auf 12 Instanzen mit 10 Kunden). Barnhart u. a. weisen darauf hin, dass man dann die Überdeckungsfassung vorzieht. Die Demo rechnet Partitionierung, weil es um die exakte Überdeckung geht.
* Keine Spaltengenerierung: Die Optionen liegen vollständig vor.
* Keine Laufzeitvergleiche: Python, und SciPy löst jede LP neu ohne Warmstart. Gezählt werden Knoten und LPs; wie viel eine LP gegenüber einem Blick in die Listen kostet, hängt an Löser und Umsetzung.
* Nur Tiefensuche, nur eine gierige Startheuristik, nur eine Paarregel bei Ryan-Foster.
* Die Messreihen haben je 10 Instanzen (Ganzzahligkeit je 100). Die Knotenzahlen streuen stark; die App zeigt deshalb die Werte je Zufalls-Seed.
* LP-Ecke und Dualpreise können je nach HiGHS-Version und Plattform verschieden sein; die Tests prüfen davon abhängige Zahlen mit Bändern.

## Befunde und Korrekturen gegenüber früheren Rechnungen

Die früheren Rechnungen und Zwischenfassungen liegen nicht in diesem Repo: Was sie rechneten und welche Werte sie lieferten, lässt sich hier nicht nachprüfen.

* **„Ohne Schranke“ war „Teilkosten“.** Eine frühere Rechnung nannte so die Suche, die schon mit den bisherigen Kosten kürzt (bei 12 Kunden im Median 452 835,5 Knoten); ganz ohne Kürzen sind es 3 447 300.
* **Die Wurzel-LP der faulen Fassung war doppelt gezählt.** Eine frühere Rechnung löste sie einmal für die Dualpreise und am Wurzelzustand noch einmal. Hier wird sie einmal gelöst; die LP-Zahlen der faulen Fassung sind je Instanz um 1 kleiner (15 Kunden: Median 51,5 statt 52,5; Handbeispiel 4 statt 5, mit Stopp 2 statt 3).
* **Daraus folgt eine andere Aussage zu Ryan-Foster.** Die frühere Rechnung fand Ryan-Foster mit weniger LPs als die faule Fassung in 9, 10 und 10 von 10 Tourinstanzen (12, 15, 18 Kunden). Ein Teil dieser Siege waren Gleichstände, die durch die doppelt gezählte LP zu Siegen wurden: richtig sind 5, 6 und 3 weniger, der Rest gleich.
* **Die Ryan-Foster-Zahlen hängen an der Gleichstandsregel.** Die frühere Rechnung entschied Gleichstände bei 1/2 nach Rundungsrauschen, diese Demo nimmt das kleinste Paar. Gegenüber der früheren Rechnung unterscheiden sich einzelne LP-Zahlen deutlich (15 Kunden, Maximum 43 statt 83; Zufallskosten, Seed 1: 211 statt 107).
* **Die Reihenfolge der Spalten gehört zur LP.** Eine Zwischenfassung dieser Demo übergab die Spalten der faulen und der vollen Suche verschieden sortiert an HiGHS. Der Löser lieferte dann auf einer Aufgabe verschiedene optimale Ecken, und mit Ganzzahl-Stopp waren die Bäume verschieden. Jetzt bekommt jede LP die Spalten in Originalnummern (Regressionstest in `test_eigenschaften_gewichtete_ueberdeckung.py`).
* **Mit Ganzzahl-Stopp** sinken die Mediane der LP an jedem Zustand deutlich (15 Kunden: 574,5 auf 255,5 Knoten, 18 Kunden: 1 055 auf 77).

## Tests

298 Tests, Laufzeit seriell auf dem Entwicklungsrechner rund drei Minuten:

* **Handrechnung je Einheit** am Fünferring (`test_einheiten.py`) und die Handtabelle aller Schranken (`test_hand.py`).
* **Orakel** (`test_oracle_gewichtete_ueberdeckung.py`): jede Variante und Ryan-Foster gegen die Aufzählung aller Teilmengen auf 100 kleinen Zufallsaufgaben (auch unzulässigen), gegen eine Teilmengen-DP und HiGHS-MILP auf 24 größeren; die LP gegen eine exakte Rechnung mit Brüchen über alle Ecken; der Baum ohne Kürzen gegen die Formel und gegen eine direkte Aufzählung; Intervalle ganzzahlig, auch umnummeriert.
* **Eigenschaften** (`test_eigenschaften_gewichtete_ueberdeckung.py`): Anteil und Wurzelschranke nie über dem LP-Wert; faul derselbe Baum; bessere Startschranke nie mehr Knoten; Kosten mal Faktor, Umnummerieren, zusätzliche Option; gleiche Instanz in zwei Prozessen.
* **Randfälle, Verdikte an den Schwellen, Presets, Layout, ausblendbare Regler, AppTest** je Experiment, Familie und Regler.
* **Claims** (`test_claims.py`) und **Kopier-Test** (`test_kopie.py`, übersprungen, wenn die Quelle nicht neben diesem Repo liegt).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App mit sechs Experimenten |
| `gwu_core.py` | Kern: Algorithmus X auf Bitmasken (Kopie aus [algorithmus-x-demo](https://github.com/sebastian-hanisch/algorithmus-x-demo)) |
| `gwu_rng.py` | SplitMix64 (Kopie aus derselben Demo) |
| `gwu_instanzen.py` | Instanzfamilien mit Kosten |
| `gwu_schranken.py` | Dualpreise, Anteilsschranke, reduzierte Kosten, Kürzungsregel |
| `gwu_lp.py` | LP-Relaxation mit HiGHS |
| `gwu_suche.py` | Branch-and-Bound über Algorithmus X, Reihenfolgen, gierige Startlösung |
| `gwu_ryanfoster.py` | Ryan-Foster-Verzweigung |
| `gwu_aufgaben.py` | Aufgaben und Läufe der App |
| `gwu_evaluation.py` | Verdikte als reine Funktionen, Zahlformate, Kennzahlen |
| `gwu_visualization.py` | Plotly-Abbildungen (Karten, Matrix, Suchbäume, Reihen) |
| `gwu_pdf_export.py` | PDF der billigsten Auswahl |
| `gwu_constants.py` | Familien, Grenzen, Farben, Presets |
| `gwu_presets.py` | Permalink, Presets, ausblendbare Regler, Zufalls-Seed |
| `gwu_layout.py` | fester Kopf |
| `gwu_tables.json` | vorgerechnete Zählungen |
| `tools/gwu_make_tables.py` | Erzeuger der Tabellen mit `--check` |
| `requirements.txt`, `requirements-dev.txt` | Laufzeit; dazu pytest |
| `tests/` | siehe oben |

## Bewusst nicht umgesetzt

* Optionen vorab über ihre reduzierten Kosten streichen (verwandt: [kantenstreichung-pricing-demo](https://github.com/sebastian-hanisch/kantenstreichung-pricing-demo)).
* Spaltengenerierung: wie Dualpreise neue Spalten erzeugen, zeigt [pricing-dualpreise-demo](https://github.com/sebastian-hanisch/pricing-dualpreise-demo); Ryan-Foster mit Spaltengenerierung beim Cutting-Stock-Problem steht in [branch-and-price-demo](https://github.com/sebastian-hanisch/branch-and-price-demo). Eine Besatzungsplanung mit Überdeckungs-Master ist [crew-pairing-demo](https://github.com/sebastian-hanisch/crew-pairing-demo).
* Lagrange-Relaxation mit Subgradienten als Stufe zwischen Anteil und LP, Bestensuche, andere Paarregeln.
* Dancing Links: Die Suche rechnet auf Bitmasken; gezählt werden Knoten, nicht Speicherzugriffe.
* Heuristiken zum Finden guter Lösungen: [primalheuristiken-demo](https://github.com/sebastian-hanisch/primalheuristiken-demo). Schätzer für die Baumgröße: [knuth-schaetzer-demo](https://github.com/sebastian-hanisch/knuth-schaetzer-demo).

## Lokal ausführen

Entwickelt und getestet mit Python 3.14; die CI läuft mit Python 3.12.

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, NumPy, SciPy, Plotly und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zur Reihe: [Exakte Überdeckung: von der Suche zu den Kosten](https://sebastianhanisch.net/konzepte-exakte-ueberdeckung.html).
