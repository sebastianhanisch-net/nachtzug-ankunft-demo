"""Konstanten: feste Annahmen, Regler-Grenzen, Farben und Presets.

ALLE Werte sind Annahmen zum Probieren, keine Messwerte. Es gibt keine Quelle für reale Ankunftsfenster, Verspätungen, Wechselzeiten
oder Sperrpausen von Nachtzügen in dieser Demo. Zeiten sind Minuten nach Mitternacht."""

# --- Gemeinsame Annahmen mit der Demo „Nachtzug oder Flug“ (Stück 1) -----------------------------------------------------------------
TERMIN = 540               # Termin am Zielort 9:00
SCHLAFBEDARF_H = 7.5       # Schlafbedarf in Stunden; in diese Rechnung geht er nicht ein (nur Teil der gemeinsamen Annahmen)
SCHLAFENDE_DEFAULT = 420   # Schlafende 7:00: bis dahin zählt ein früheres Ankommen als verlorener Schlaf

# --- Ankunft am Knoten (Tab 1) --------------------------------------------------------------------------------------------------------
P_MIN, P_MAX = 330, 510    # Planungsfenster der Ankunft 5:30 bis 8:30
MT = 10                    # Mindestumsteigezeit
FAHRT_WEITER = 45          # Weiterfahrt vom Knoten bis zum Termin
FRUEH_GRENZE = 360         # vor 6:00 gilt eine Ankunft als früh (geweckt, ausgesetzt)
DMAX = 900                 # Verspätung in Minuten, oberhalb zusammengefasst (Anteil bei mu = 60 rund 1e-7)
RHO_MAX = 180              # Ende des Rasters der Fahrzeitreserve (min)
TIE_TOL = 1e-9             # Gleichstand der erwarteten Kosten
NAH_TOL = 0.25             # so viele Warteminuten Abstand gelten als „fast gleich gut“ (Hinweis in der App)

TAKT_OPTIONEN = (30, 60, 120)
C_MIN, C_MAX, C_STEP = 0, 55, 5
MU_MIN, MU_MAX = 3, 60
PUENKT_MIN, PUENKT_MAX, PUENKT_STEP = 10, 90, 10        # Anteil pünktlicher Fahrten in Prozent
G_OPTIONEN = tuple(round(i * 0.05, 2) for i in range(41))  # Preis einer Reserveminute in Warteminuten, 0 bis 2
FRUEH_MIN, FRUEH_MAX, FRUEH_STEP = 0.0, 4.0, 0.5
SCHLAF_MIN, SCHLAF_MAX, SCHLAF_STEP = 0.0, 2.0, 0.25
TERMINGEW_MIN, TERMINGEW_MAX, TERMINGEW_STEP = 0.0, 6.0, 0.5
SCHLAFENDE_OPTIONEN = tuple(range(360, 481, 15))           # 6:00 bis 8:00
RHO_VIEW_STEP = 5
SEED_MAX = 999999
DEFAULT_SEED = 58

DEFAULT_TAKT, DEFAULT_C, DEFAULT_MU, DEFAULT_PUENKT, DEFAULT_G = 60, 15, 10, 50, 0.3
DEFAULT_FRUEH, DEFAULT_SCHLAF, DEFAULT_TERMINGEW = 2.0, 0.5, 3.0

# Sweeps im Abschnitt „Woran hängt das?“
MU_SWEEP = (3, 5, 10, 20, 40, 60)
SCHLAFENDE_SWEEP = (360, 390, 420, 450, 480)
G_SWEEP = (0.1, 0.3, 0.6, 0.8, 1.0)

SIM_BLOCKS, SIM_PRO_BLOCK = 4, 25000

# --- Strecke (Tab „Wo im Zug?“) -------------------------------------------------------------------------------------------------------
FAHRZEIT = (30, 60, 50, 40, 70, 50, 50, 60, 40, 60, 50, 40)   # 12 Abschnitte, zusammen 600 min
P_STOER, MU_STOER = 0.10, 6.0                                  # Störung je Abschnitt: Wahrscheinlichkeit, mittlere Dauer
BAUSTELLE = (4, 5, 6)                                          # Abschnitte 5 bis 7: nächtliche Baustelle
P_BAU, MU_BAU = 0.30, 10.0
WECHSEL = {3: (0.25, 8.0), 7: (0.25, 8.0)}                    # Ende Abschnitt 4 und 8: Grenze (Lok und Personal)
SLOT_NACH = (3, 7)                                             # Klippe „Trasse im Nachbarnetz verloren“
SPERR_NACH = 5                                                 # Klippe „nächtliche Sperrpause“ nach Abschnitt 6
DMAX_S = 160               # Verspätungszustand, oberhalb zusammengefasst: dort ist das Fenster in jedem Fall verfehlt
BUDGET_MIN, BUDGET_MAX, BUDGET_STEP, DEFAULT_BUDGET = 20, 60, 5, 40
CAP_MIN, CAP_MAX, CAP_STEP, DEFAULT_CAP = 10, 40, 5, 15       # Aufholgrenze je Abschnitt in Prozent der Fahrzeit
SLOT_H_MIN, SLOT_H_MAX, DEFAULT_SLOT_H = 0, 45, 10
SLOT_Z_MIN, SLOT_Z_MAX, DEFAULT_SLOT_Z = 0, 60, 30
SPERR_M_MIN, SPERR_M_MAX, DEFAULT_SPERR_M = 0, 60, 15
SPERR_L_MIN, SPERR_L_MAX, DEFAULT_SPERR_L = 0, 90, 60
TOL_MIN, TOL_MAX, DEFAULT_TOL = 5, 60, 15                     # Fenster: höchstens TOL min nach Plan

COLOR_OHNE = "rgba(130,130,130,0.9)"
COLOR_OPT = "#2F6B65"
COLOR_VIEW = "#4c78a8"
COLOR_PRAXIS = "#c0392b"

_STANDARD = {
    "takt": DEFAULT_TAKT, "c": DEFAULT_C, "mu": DEFAULT_MU, "puenkt": DEFAULT_PUENKT, "g": DEFAULT_G, "frueh": DEFAULT_FRUEH,
    "schlaf": DEFAULT_SCHLAF, "termingew": DEFAULT_TERMINGEW, "schlafende": SCHLAFENDE_DEFAULT, "rho": 0, "seed": DEFAULT_SEED,
}

PRESETS = {
    "Stundentakt, kurze Verspätungen (Standard)": dict(_STANDARD),
    "Zweistundentakt, lange Verspätungen": dict(_STANDARD, takt=120, mu=40),
    "Reserve ist teuer": dict(_STANDARD, g=1.0, mu=20),
    "Schlaf endet erst 7:30": dict(_STANDARD, schlafende=450),
}
PRESET_HELP = {
    "Stundentakt, kurze Verspätungen (Standard)": "Anschluss jede Stunde, mittlere Verspätung der verspäteten Fahrten 10 min, eine Reserveminute kostet 0,3 Warteminuten.",
    "Zweistundentakt, lange Verspätungen": "Anschluss alle zwei Stunden und lange Verspätungen: Die Reserve wird viel größer.",
    "Reserve ist teuer": "Eine Reserveminute kostet so viel wie eine Warteminute, und die mittlere Verspätung ist auf 20 min gesetzt: Die Reserve lohnt nicht mehr, die Ankunft rückt auf 6:58.",
    "Schlaf endet erst 7:30": "Schlaf bis 7:30 statt 7:00: Die optimale Ankunft rückt von 7:05 auf 8:05, eine Taktperiode später.",
}

# Derselbe Text steht in der README (tests/test_claims.py vergleicht beide).
ANNAHMEN_MARKDOWN = """\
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
"""
