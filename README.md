# Nachtzug: Wann soll er ankommen? – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-nachtzug-ankunft-demo.streamlit.app/)**

Fall-Demo für die Website „Sebastian Hanisch – Operations Research und Machine Learning“ (`demos.html`). Ein Nachtzug soll nicht zu früh ankommen (die Fahrgäste schlafen noch), nicht zu spät (Termin am Ziel) und am Knoten
einen Anschlusszug im Takt erreichen. Die Demo sucht die planmäßige Ankunft und die Fahrzeitreserve mit den kleinsten erwarteten Kosten und zeigt in einem zweiten Tab, wo auf der Strecke die Reserve liegen sollte.
Alle Preise, Zeiten, Verspätungen und Gewichte sind **Annahmen zum Ausprobieren, keine Messwerte**.

Schwester-Demo: [Nachtzug oder Flug: Was ist die Nacht wert?](https://github.com/sebastianhanisch-net/nachtzug-oder-flug-demo) Die Schlafgewichte dort (Euro) und hier (Warteminuten) sind nicht ineinander umgerechnet.

## Warum dieses Problem

Hier ist nicht nur „zu spät“ schlecht, sondern auch „zu früh“. Und die Kosten über der Ankunftszeit sind kein glatter Hügel, sondern ein **Sägezahn**: Kurz vor einem Anschluss ist die Wartezeit klein, eine Minute zu spät kostet eine ganze Taktperiode.

## Modell

Ein Nachtzug, ein Knoten, Anschlusszüge alle *T* Minuten (Abfahrten bei *c* + *T*·*k*), Mindestumsteigezeit 10 min. Die Verspätung *d* ist mit dem eingestellten Anteil null, sonst mindestens 1 Minute, geometrisch verteilt mit Mittel *μ*.
Eine Fahrzeitreserve *ρ* verlängert den Fahrplan (Abfahrt früher) und fängt Verspätung auf: tatsächliche Ankunft *A* = *P* + max(0, *d* − *ρ*). Kosten in **Warteminuten-Äquivalenten**: Wartezeit am Knoten, dazu Gewichte für Ankunft vor 6:00, für verlorenen
Schlaf bis „Schlaf endet“, für Verspätung zum Termin um 9:00 (45 min Weiterfahrt) und der Preis je Reserveminute. Formeln im 📐-Expander der App, Code in `nza_algorithm.py`. Der Schlafbedarf von 7,5 h ist eine gemeinsame Annahme mit der Schwester-Demo; in diese Rechnung geht er nicht ein.

## Methodik

1. **Praxisregel:** Planankunft die Mindestumsteigezeit vor der ersten Abfahrt **nach** dem Schlaf-Ende (im Standardfall 7:05), keine Reserve. Eine Abfahrt genau am Schlaf-Ende zählt nicht.
2. **Nur die Ankunft optimiert:** beste Planankunft im Fenster 5:30 bis 8:30, Reserve 0.
3. **Ankunft und Reserve gemeinsam:** Planankunft und Reserve 0 bis 180 min, beides in 1-min-Schritten, mit exakter Erwartung. Bei Gleichstand gewinnt die kleinste Reserve, dann die späteste Ankunft; der Gleichstand wird gezählt.
4. **Simulation** als Probe (100 000 gezogene Fahrten, SplitMix64).

Im Tab „Wo im Zug?“: keine Reserve, proportional zur Fahrzeit, am Anfang, vor den Grenzen, so weit hinten wie möglich und die beste durch Tauschsuche gefundene Verteilung.

## Befunde (gemessen, keine Behauptungen)

Standardfall, falls nichts anderes steht: Stundentakt, Abfahrt bei Minute 15, 50 % pünktlich, *μ* = 10, Reservepreis 0,3, Gewichte früh 2,0, Schlaf 0,5 bis 7:00, Termin 3,0. Jede Zahl wird in `tests/test_claims.py` nachgerechnet.

| Frage | Befund |
|---|---|
| Wie sehen die Kosten über der Ankunft ohne Reserve aus? | Sägezahn: 27,0 bei 6:55, 35,2 bei 7:05, 64,2 schon bei 7:06, danach wieder fallend bis 38,6 bei 7:41, dann steigend auf 125,2 bei 8:05 und 244,2 bei 8:06 (Termin). |
| Was bringt die Reserve im Standardfall? | Praxisregel (7:05) 35,2; beste Ankunft ohne Reserve (6:57) 26,8; Ankunft 7:05 mit **21 min Reserve** 19,1: 29,0 % weniger als die beste Ankunft ohne Reserve und 45,9 % weniger als die Praxisregel. |
| Bleibt die Ankunft, wenn die Verspätungen länger werden? | Ja für *μ* = 3, 5, 10, 20, 40, 60: immer 7:05, Reserve 9, 14, 21, 29, 51, 80 min. Die Ersparnis gegenüber der besten Ankunft ohne Reserve liegt bei diesen Werten zwischen 19,5 und 29,0 %. |
| Liegt die optimale Ankunft immer genau vor einem Anschluss? | Im Raster Takt 30/60/120, Abfahrtsminute 0 bis 55, *μ* 3/10/20/40/60, Reservepreis 0,1/0,3/0,6 (540 Fälle): in 532 Fällen 10 min vor einer Abfahrt. In den 8 anderen (Takt 30, Preis 0,6) lohnt keine Reserve, und die Ankunft liegt mit mehr Puffer davor. Beim Takt 30 wiederholen sich die Abfahrtsminuten ab 30: Verschieden sind 450 Fälle, darunter 4 dieser anderen. |
| Woran hängt die Uhrzeit? | Unter anderem an „Schlaf endet“: 6:00 → 6:05, 6:30 und 7:00 → 7:05, 7:30 und 8:00 → 8:05 (Standardfall). Die Uhrzeit ist ein Ergebnis dieser Annahme. |
| Wie eindeutig ist die Uhrzeit? | Ohne Schlafposten kosten 6:05 (19,04) und 7:05 (19,06) fast dasselbe; die App weist dann darauf hin. |
| Wo versagt die Praxisregel? | Bei Schlaf-Ende 7:30 ist sie 8:05 (Abfahrt 8:15, Ziel genau um 9:00, kein Puffer zum Termin): 125,2. |
| Wann lohnt die Reserve? | Standardfall, Preis 0,1 / 0,3 / 0,6 / 0,8 / 1,0: Reserve 31 / 21 / 14 / 5 / 0 min. Der größte Preis (Raster in 0,05-Schritten), bei dem noch Reserve lohnt, liegt für *μ* = 3 bis 40 zwischen 0,75 und 0,85, für *μ* = 60 bei 0,45. |
| Hängt der Nutzen an der Pünktlichkeit? | Ja. Bei *μ* = 20 spart die Reserve gegenüber der besten Ankunft ohne Reserve 26,8 % (20 % pünktlich), 24,6 % (50 %) und 5,7 % (80 %). |
| Zweistundentakt | Bei *T* = 120 liegt die Ankunft für jedes ganze *μ* von 5 bis 60 bei 8:05 (für *μ* = 5, 10, 20, 40, 60 mit Reserve 23, 42, 72, 117, 156 min); die Praxisregel (ohne Reserve) kostet dort 240 bis 257, weil jede Verspätung zum verpassten Termin führt. Ein Raster nur bis 60 min würde bei *μ* = 40 fälschlich 6:05 zeigen. |
| Lage des Anschlusses | Bei *μ* = 20 wandert die Ankunft mit der Abfahrtsminute (0 bis 50 → 6:50 bis 7:40) und die Kosten liegen zwischen 24,5 und 31,0. |
| Reserve ohne Preis | Im Standardfall gibt es kein Optimum: Die App zeigt das Ende des Rasters (180 min) und sagt das. In manchen Einstellungen ist auch umsonst keine Reserve am günstigsten. Dafür muss die Verspätung Ankünfte hinter das Planungsfenster (8:30) in günstigere Zeiten schieben; allein reicht das nicht immer. Beispiel ohne Reserve: Abfahrt zur Minute 0, 10 % pünktlich, *μ* = 3, Schlaf 2,0 bis 8:00, früh und Termin ohne Gewicht: 27,3 ohne Reserve, 30,0 mit 180 min. |

## Tab „Wo im Zug?“: am Anfang, an den Grenzen oder am Ende?

Ein eigenes Modell: 12 Abschnitte (600 min Fahrzeit), Störungen je Abschnitt und an zwei Grenzen, eine Baustelle, ein Budget an Reserve, eine **Aufholgrenze** je Abschnitt (Prozent der Fahrzeit) und zwei **angenommene Klippen**
(verlorene Trasse im Nachbarnetz, nächtliche Sperrpause). Ziel ist die Wahrscheinlichkeit, mehr als 15 min nach Plan anzukommen, exakt über die Verteilung gerechnet.

* **Ohne Klippen** gehört die Reserve so weit nach hinten wie möglich: Auf jedem Störungsverlauf ist keine andere Verteilung mit gleichem Budget und gleicher Aufholgrenze besser (Argument im 📐-Expander, an gezogenen Verläufen geprüft). Im Standardfall (40 min, Aufholgrenze 15 %) wird das Fenster in 3,3 % der Fahrten verfehlt, mit der Praxisregel in 7,8 %.
* **Mit beiden Klippen** (Schwelle 10 min und Zuschlag 30 min an den Grenzen; Puffer 15 min und 60 min bis zum Ende der Sperre): ohne Reserve 58,3 %, Praxisregel 27,6 %, „hinten“ 35,4 %, beste gefundene Verteilung **18,4 %**. Ein Teil der Reserve liegt dann vor den Klippen.
* **Wie allgemein ist das?** In 36 Einstellungen (Aufholgrenze 10/15/25/40 %, Budget 20/40/60 min, Grenzklippe, Sperrklippe oder beide, Klippenwerte wie oben) liegt die beste gefundene Verteilung in 33 weiter vorn als „hinten“ und ist besser. In den 3 übrigen (60 min bei 10 %) ist jeder Abschnitt voll und es gibt nichts zu wählen. Die Praxisregel schlägt „hinten“ in 29 der 36.
* **Die Größe des Effekts hängt an den angenommenen Klippenwerten.** Die beste Verteilung ist durch Tauschsuche gefunden, nicht als optimal bewiesen.

## Abgrenzung zu Nachbar-Demos

| Nachbar | Frage dort | Unterschied hier |
|---|---|---|
| [`taktfahrplan-demo`](https://github.com/sebastian-hanisch/taktfahrplan-demo) | Abfahrtsminuten in einem Liniennetz wählen | ein Knoten; hier sind die Ankunftszeit und die Reserve eines Zuges gesucht, mit Verspätungsverteilung |
| [`fahrzeitreserve-demo`](https://github.com/sebastian-hanisch/fahrzeitreserve-demo) | ein festes Reserve-Budget auf Abschnitte verteilen | hier ist die **Höhe** der Reserve und die Ankunftsphase gegen den Takt gesucht; Tab 2 greift die Verteilung für eine Nachtstrecke mit Klippen auf (ohne Klippen wie dort: Reserve ans Ende, wenn nur die Endankunft zählt) |
| [`anschluss-halten-demo`](https://github.com/sebastian-hanisch/anschluss-halten-demo) | am Betriebstag: auf den verspäteten Zubringer warten oder abfahren | hier wird **vorab** entschieden; die Anschlusszüge fahren pünktlich und warten nie |
| [`verspaetung-am-fahrplan-demo`](https://github.com/sebastianhanisch-net/verspaetung-am-fahrplan-demo) | Wartezeit an einem Knoten mit Bedienern, wenn Fahrzeuge verspätet kommen | dort eine Warteschlange und kein Planeingriff; hier ein Zug, ein Anschlusstakt und eine Planentscheidung |
| [`quellen-am-knoten-demo`](https://github.com/sebastianhanisch-net/quellen-am-knoten-demo) | wie die Ankunftsquelle (Zufall, Takt, Pulk) die Wartezeit ändert | dort Warteschlange und Quelle; hier Anschluss und Ankunftszeit |
| [`nachtzug-oder-flug-demo`](https://github.com/sebastianhanisch-net/nachtzug-oder-flug-demo) | ob sich der Nachtzug gegen Flug und Tagzug lohnt (in Euro) | hier der Fahrplan des Nachtzugs selbst |

## Ehrliche Grenzen

**Annahmen (keine Messwerte, keine Quelle für reale Nachtzüge)**

- **Verspätung:** null mit dem eingestellten Anteil, sonst mindestens 1 Minute, geometrisch verteilt mit dem eingestellten Mittel. Eine reale Verteilung ist nicht untersucht.
- **Anschluss:** Züge im festen Takt, pünktlich; Mindestumsteigezeit 10 min, Weiterfahrt 45 min, Termin 9:00. Wer den Anschluss verpasst, nimmt den nächsten.
- **Gewichte:** Frühankunft vor 6:00, verlorener Schlaf bis „Schlaf endet“, Verspätung zum Termin und der Preis einer Reserveminute sind frei gewählt und in Warteminuten ausgedrückt. Sie sind nicht in Euro und nicht mit dem Schlafwert der Demo „Nachtzug oder Flug“ abgestimmt.
- **Fahrzeitreserve (Tab 1):** verlängert den Fahrplan durch eine frühere Abfahrt und wirkt wie ein Stück am Ende. Die Abfahrtszeit selbst und ihre Folgen sind nur über den Preis je Reserveminute abgebildet.
- **Strecke (Tab „Wo im Zug?“):** 12 Abschnitte mit 600 min Fahrzeit, unabhängige Störungen, zwei Grenzen mit Wechselstörung, die Klippen (verlorene Trasse, Sperrpause) und die Aufholgrenze sind erfunden. Der Zug fährt nie vor Plan.
- **Werte des Streckenmodells (fest, nicht einstellbar, erfunden):** Fahrzeiten der Abschnitte A1 bis A12: 30, 60, 50, 40, 70, 50, 50, 60, 40, 60, 50, 40 min. Störung je Abschnitt mit Wahrscheinlichkeit 10 %, dann im Mittel 6 min; in der Baustelle (A5 bis A7) 30 % und 10 min; an den Grenzen nach A4 und A8 zusätzlich 25 % und 8 min (jeweils mindestens 1 Minute, geometrisch verteilt).

**Grenzen**

- Ein Knoten, ein Zug; keine verspäteten Anschlusszüge, kein Warten der Anschlusszüge, keine Wagen- oder Personalumläufe, keine Folgezüge.
- Der Tab „Wo im Zug?“ ist ein eigenes Modell; seine Verspätungen sind nicht dieselben wie in der Ankunftsfrage.
- Die Ergebnisse gelten für die eingestellten Werte. Sie sind keine Prognose und kein Fahrplanvorschlag.

**Bekannte Probleme und Unsicherheiten**

- Die optimale Ankunft ist ein Ergebnis der Annahmen: Schlaf-Ende, Takt, Abfahrtsminute und Gewichte können die Uhrzeit ändern.
- Bei Reservepreis 0 ist entweder die größte Reserve des Rasters am günstigsten (dann gibt es kein Optimum; die App zeigt das Ende des Rasters an und sagt das) oder gar keine Reserve. Das Zweite setzt voraus, dass die Verspätung Ankünfte hinter das Planungsfenster in günstigere Zeiten schiebt.
- Die beste Verteilung im Tab „Wo im Zug?“ ist durch Tauschsuche gefunden, nicht als optimal bewiesen (mit Klippen ist das Problem nicht konvex).
- Die Demo ist nur an erfundenen Beispielen geprüft.

## Befunde und Korrekturen gegenüber dem Plan

* Die Reserve wird in 1-min-Schritten bis 180 min gesucht (der Plan hatte 5-min-Schritte): bei *μ* = 3, 5, 10, 20, 40 sind es 9, 14, 21, 29, 51 min statt 10, 15, 20, 30, 50; das Sägezahn-Tal nach 7:15 liegt bei 7:41 statt 7:40.
* Die Praxisregel ist 7:05 (ohne Reserve), nicht 8:05.
* Der Plan nannte 22 bis 29 % Ersparnis: Über alle ganzen *μ* von 3 bis 40 sind es 22,7 bis 29,4 %, bei *μ* = 60 nur 19,5 %.
* Die Schwelle des Reservepreises (0,75 bis 0,85) gilt nur bis *μ* = 40; bei *μ* = 60 liegt sie bei 0,45.
* Eine Ankunft bei 6:05 und eine bei 7:05 sind ohne Schlafposten fast gleich teuer; die App weist auf solche Fast-Gleichstände hin.

## Tests

`pytest tests/` (165 Tests):

* **Einheiten von Hand:** Abfahrtsregel, Kostenposten (37,5 / 80 / 195 / 215), Verteilung, Erwartung, Gleichstandsregel, Praxisregel, Klippen und Reserve je Abschnitt.
* **Orakel:** (1) Summe über eine lange Verteilung mit Abfahrtsliste; (2) geschlossene Formel: eine Reserve wirkt wie ein höherer Anteil pünktlicher Fahrten, daraus das optimale *ρ* je Ankunft; so wird das ganze gemeinsame Optimum ohne Raster über *ρ* nachgerechnet; (3) Verteilung als Wörterbuch in reinem Python für die Strecke; (4) alle 4368 Verteilungen bei kleinem Budget gegen die Tauschsuche; (5) Simulation.
* **Eigenschaften und Zweige**, Presets, Layout, AppTest-Rauchtests, Randfälle, die Zahlen der Befunde dieser README.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App mit den beiden Tabs |
| `nza_algorithm.py` | Kosten einer Ankunft, Erwartung, Optimum, Regeln |
| `nza_scenario.py`, `nza_constants.py` | Szenario, Verspätungsverteilung, Annahmen, Regler-Grenzen, Presets |
| `nza_strecke.py` | Tab „Wo im Zug?“: Verteilung je Abschnitt, Klippen, Tauschsuche |
| `nza_sim.py`, `nza_rng.py` | Simulationsprobe und SplitMix64 |
| `nza_evaluation.py` | Sweeps und Verdikte |
| `nza_visualization.py`, `nza_layout.py`, `nza_presets.py`, `nza_pdf_export.py` | Abbildungen, fester Kopf, Presets und Permalink, PDF |
| `tests/` | Tests, Orakel, nachgerechnete README-Zahlen |
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |

## Bewusst nicht umgesetzt

Mehrere Halte mit je eigenem Fenster, verspätete oder wartende Anschlusszüge (Anschlusssicherung), abhängige Störungen, echte Fahrpläne und Verspätungsdaten, Modus „Zug darf vorauseilen“ im Tab „Wo im Zug?“, Umrechnung der Gewichte in Euro.

## Lokal ausführen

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

Gebaut mit Streamlit, Plotly, NumPy und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zum Thema: [Schienenverkehr optimieren](https://sebastianhanisch.net/schienenverkehr-optimierung.html).
