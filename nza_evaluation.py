"""Auswertung: Einstellungen, die drei Regeln, Sweeps und die Verdikte (reine Funktionen: (Art, Text), die App ruft st.<Art>(Text))."""

from dataclasses import dataclass, replace

import numpy as np

import nza_algorithm as A
import nza_constants as C
from nza_scenario import Scenario


@dataclass(frozen=True)
class Settings:
    takt: int = C.DEFAULT_TAKT
    c: int = C.DEFAULT_C
    mu: int = C.DEFAULT_MU
    puenkt: int = C.DEFAULT_PUENKT      # Prozent
    g: float = C.DEFAULT_G
    frueh: float = C.DEFAULT_FRUEH
    schlaf: float = C.DEFAULT_SCHLAF
    termingew: float = C.DEFAULT_TERMINGEW
    schlafende: int = C.SCHLAFENDE_DEFAULT
    rho: int = 0                        # eigene Reserve für die Vergleichskurve
    seed: int = C.DEFAULT_SEED

    def szenario(self) -> Scenario:
        return Scenario(takt=self.takt, c=self.c, mu=float(self.mu), puenkt=self.puenkt / 100, g=float(self.g), frueh=float(self.frueh),
                        schlaf=float(self.schlaf), termingew=float(self.termingew), schlafende=self.schlafende)


@dataclass(frozen=True)
class Analyse:
    praxis: A.Loesung
    nur: A.Loesung
    gemeinsam: A.Optimum
    nah: A.Loesung | None = None     # eine deutlich andere Ankunft, die fast dasselbe kostet


def uhr(minuten: int) -> str:
    return f"{int(minuten) // 60}:{int(minuten) % 60:02d}"


def zahl(x: float, stellen: int = 1) -> str:
    """Zahl mit deutschem Dezimalkomma; eine auf null gerundete negative Zahl wird ohne Minus geschrieben."""
    text = f"{x:.{stellen}f}"
    if text.startswith("-") and float(text) == 0:
        text = text[1:]
    return text.replace(".", ",")


def prozent_weniger(wert: float, bezug: float) -> float:
    """Wie viel Prozent der Wert unter dem Bezug liegt (Basis: Bezug)."""
    return 0.0 if bezug <= 0 else 100.0 * (bezug - wert) / bezug


def analysiere(s: Settings) -> Analyse:
    sc = s.szenario()
    gem = A.optimum(sc)
    return Analyse(A.praxis(sc), A.nur_ankunft(sc), gem, A.fast_gleich_gut(sc, gem))


def kurve(s: Settings, rho: int, hi: int = C.P_MAX) -> tuple[np.ndarray, np.ndarray]:
    """Erwartete Kosten über der Planankunft für eine feste Reserve; hi reicht bis zur Praxisregel, falls diese außerhalb liegt."""
    ps = np.arange(C.P_MIN, max(C.P_MAX, hi) + 1)
    return ps, A.tabelle(s.szenario(), ps, np.array([rho]))[:, 0]


def karte(s: Settings) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Raster Planankunft × Reserve für die Karte (Schrittweite 1 min)."""
    ps, rhos = A.fenster(), np.arange(C.RHO_MAX + 1)
    return ps, rhos, A.tabelle(s.szenario(), ps, rhos)


def sweep(s: Settings, feld: str, werte) -> list[dict]:
    """Gemeinsames Optimum, wenn ein Feld der Einstellungen variiert und alle anderen bleiben."""
    out = []
    for w in werte:
        sc = replace(s, **{feld: w}).szenario()
        o = A.optimum(sc)
        p = A.praxis(sc)
        out.append({"wert": w, "p": o.p, "rho": o.rho, "kosten": o.kosten, "rand": o.rand_rho,
                    "praxis_p": p.p, "praxis_kosten": p.kosten, "gleich": o.gleichstaende})
    return out


# --- Verdikte -------------------------------------------------------------------------------------------------------------------------

GLEICH = 0.05       # Unterschiede unter so vielen Warteminuten zeigt die App als „gleich viel“ (eine Nachkommastelle)
PREIS_NULL = "Bei Preis 0 haben diese Tabellen keine Aussage: Die Reserve steht am Rasterende."
GLEICHSTAND_HINWEIS = (" Bei einzelnen Werten kosten mehrere Kombinationen genau gleich viel; dann entscheidet die Regel "
                       "(kleinste Reserve, dann späteste Ankunft).")


def delta_text(x: float) -> tuple[str, str]:
    """Text und Farbmodus für den Unterschied gegen die Praxisregel; ohne „-0,0“."""
    if abs(x) < GLEICH:
        return "0,0 gegen Praxisregel", "off"
    return f"{zahl(x)} gegen Praxisregel", "inverse"


def praxis_hinweis(s: Scenario, praxis: A.Loesung, gem: A.Optimum) -> str:
    """Leer, wenn die Praxisregel Puffer zum Termin lässt; sonst der Hinweis, dass der Vergleich daran hängt."""
    ziel = A.abfahrt(praxis.p, s.takt, s.c) + C.FAHRT_WEITER
    if ziel < C.TERMIN:
        return ""
    text = (f"Diese Praxisregel lässt keinen Puffer zum Termin: Schon ohne Verspätung ist man erst um {uhr(ziel)} am Ziel "
            f"(Termin {uhr(C.TERMIN)}).")
    abstand = praxis.kosten - gem.kosten
    termin = A.teile_erwartung(praxis.p, 0, s)["termin"] - A.teile_erwartung(gem.p, gem.rho, s)["termin"]
    if abstand >= GLEICH and termin > 0.5 * abstand:
        text += " Der Abstand zum Optimum kommt vor allem von Verspätungen, die hier den Termin treffen."
        # Das Optimum kann planmäßig genauso spät ankommen; dann liegt der Unterschied allein in der Reserve.
        anschluss = A.abfahrt(gem.p, s.takt, s.c)
        if anschluss != A.abfahrt(praxis.p, s.takt, s.c):
            reserve = f"{gem.rho} min" if gem.rho else "keine"
            text += f" Das Optimum nimmt den Anschluss um {uhr(anschluss)} und hat {reserve} Reserve."
        elif gem.rho:
            text += f" Das Optimum nimmt denselben Anschluss, hat aber {gem.rho} min Reserve gegen die Verspätung."
        else:       # die Praxisankunft ist die späteste für diesen Anschluss, das Optimum liegt also davor
            text += f" Das Optimum nimmt denselben Anschluss, kommt aber schon um {uhr(gem.p)} an und hat so mehr Puffer gegen die Verspätung."
    return text


def _praxis_satz(gem: A.Optimum, praxis: A.Loesung) -> str:
    """Vergleich mit der Praxisregel: günstiger, gleich oder teurer."""
    regel = f"Ankunft {uhr(praxis.p)}, keine Reserve, {zahl(praxis.kosten)}"
    diff = praxis.kosten - gem.kosten
    if abs(diff) < GLEICH or (diff > 0 and zahl(prozent_weniger(gem.kosten, praxis.kosten)) == "0,0"):
        return f" Die Praxisregel ({regel}) kostet hier praktisch gleich viel."
    if diff > 0:
        return f" Gegenüber der Praxisregel ({regel}) sind es {zahl(prozent_weniger(gem.kosten, praxis.kosten))} % weniger."
    if not C.P_MIN <= praxis.p <= C.P_MAX:
        return (f" Die Praxisregel ({regel}) liegt außerhalb des Planungsfensters 5:30 bis 8:30 und ist hier günstiger; "
                "das Optimum gilt nur innerhalb des Fensters.")
    return f" Die Praxisregel ({regel}) ist hier günstiger."


def verdict_reserve(g: float, nur: A.Loesung, gem: A.Optimum, praxis: A.Loesung, hinweis: str = "") -> tuple[str, str]:
    """Kernfrage: Reserve oder frühere Ankunft? hinweis: Text aus praxis_hinweis."""
    if g <= 0 and gem.rho == C.RHO_MAX:
        text = (f"Kostet die Reserve nichts, ist hier die größte Reserve des Rasters ({C.RHO_MAX} min) am günstigsten, bei Planankunft "
                f"{uhr(gem.p)}. Das ist kein Optimum, sondern die Grenze des Suchbereichs. Erst mit einem Preis je Reserveminute wird die Frage sinnvoll.")
        if gem.gleichstaende:
            text += " Mehrere Ankünfte kosten dabei genau gleich viel; angezeigt ist die späteste."
        return "warning", text
    if gem.rand_rho:
        return "warning", (f"Die optimale Reserve liegt am Ende des Rasters ({C.RHO_MAX} min); der wahre Wert kann größer sein. "
                           f"Angezeigt: Planankunft {uhr(gem.p)}, {zahl(gem.kosten)} Warteminuten je Fahrgast.")
    praxis_satz = _praxis_satz(gem, praxis) + (f" {hinweis}" if hinweis else "")
    praxis_guenstiger = praxis.kosten - gem.kosten <= -GLEICH
    if gem.rho == 0:
        warum = (" Selbst umsonst hilft Reserve hier nicht: Verspätungen schieben Ankünfte hinter das Planungsfenster, "
                 "und dort ist es zum Teil günstiger." if g <= 0 else "")
        return "info", (f"Bei diesem Preis lohnt keine Reserve: Das Optimum ist eine Planankunft um **{uhr(gem.p)}** ohne Reserve "
                        f"({zahl(gem.kosten)} Warteminuten je Fahrgast)." + warum + praxis_satz)
    kopf = "Reserve statt früherer Ankunft" if nur.p < gem.p else "Reserve und Ankunft gemeinsam"
    ersparnis = prozent_weniger(gem.kosten, nur.kosten)
    if nur.kosten - gem.kosten < GLEICH:
        vergleich = f"die beste Ankunft ohne Reserve ({uhr(nur.p)}) kostet mit {zahl(nur.kosten)} praktisch gleich viel."
    else:
        vergleich = f"die beste Ankunft ohne Reserve ({uhr(nur.p)}) {zahl(nur.kosten)}: **{zahl(ersparnis)} %** weniger."
    text = (f"**{kopf}:** {gem.rho} min Reserve bei Planankunft **{uhr(gem.p)}** kosten {zahl(gem.kosten)} Warteminuten je Fahrgast, "
            + vergleich + praxis_satz)
    return ("success" if ersparnis >= 1.0 and not praxis_guenstiger else "info"), text


def verdict_nah(gem: A.Optimum, nah: A.Loesung) -> str:
    """Hinweis, wenn die Lage nicht eindeutig ist."""
    anfang = f"Die Uhrzeit ist hier **nicht eindeutig**: Eine Ankunft um {uhr(nah.p)} mit {nah.rho} min Reserve "
    if abs(nah.kosten - gem.kosten) < C.TIE_TOL:
        return anfang + "kostet genau gleich viel; angezeigt wird nach der Regel: kleinste Reserve, dann späteste Ankunft."
    if zahl(nah.kosten, 2) == zahl(gem.kosten, 2):
        unterschied = "(Unterschied unter 0,01 Warteminuten)"
    else:
        unterschied = f"({zahl(nah.kosten, 2)} statt {zahl(gem.kosten, 2)} Warteminuten)"
    return anfang + f"kostet fast dasselbe {unterschied}. Welche Ankunft vorn liegt, entscheidet eine sehr kleine Differenz."


def verdict_zahn(gem: A.Optimum, takt: int, c: int) -> str:
    """Liegt die optimale Ankunft genau die Mindestumsteigezeit vor einer Abfahrt?"""
    abfahrt = A.abfahrt(gem.p, takt, c)
    abstand = abfahrt - gem.p
    if abstand == C.MT:
        return f"Die optimale Ankunft liegt genau die Mindestumsteigezeit ({C.MT} min) vor der Abfahrt um {uhr(abfahrt)}."
    return f"Die optimale Ankunft liegt {abstand} min vor der Abfahrt um {uhr(abfahrt)}, also mit Puffer über die Mindestumsteigezeit ({C.MT} min) hinaus."


def _preis_null(rows: list[dict]) -> str:
    """Hinweis zu den Sweep-Tabellen bei Preis 0: Zeilen am Rasterende (kein Optimum) oder ohne Reserve."""
    am_rand = sum(bool(r.get("rand")) for r in rows)
    if am_rand == len(rows):
        return PREIS_NULL
    text = f"Bei Preis 0: In {len(rows) - am_rand} von {len(rows)} Zeilen ist eine Planankunft ohne Reserve am günstigsten"
    if not am_rand:
        return text + "."
    uebrige = "der übrigen Zeile" if am_rand == 1 else f"den übrigen {am_rand}"
    return text + f", in {uebrige} steht die Reserve am Rasterende (kein Optimum)."


def verdict_lage(rows: list[dict], g: float) -> tuple[str, str]:
    """Sweep über das Schlafende: verschiebt sich die Lage des Optimums? g: eingestellter Reservepreis."""
    if g <= 0:
        return "warning", _preis_null(rows)
    lagen = sorted({r["p"] for r in rows})
    paare = ", ".join(f"{uhr(r['wert'])} → {uhr(r['p'])}" for r in rows)
    if len(lagen) == 1:
        return "info", f"Bei den geprüften Werten bleibt die optimale Ankunft bei **{uhr(lagen[0])}** ({paare})."
    text = (f"Die Lage des Optimums hängt an der Annahme „Schlaf endet“: Ankunft je Schlaf-Ende {paare}. "
            "Je nach Schlaf-Ende ergibt sich eine andere Ankunft (nicht bei jeder Änderung); die Zahl ist kein Naturgesetz.")
    if any(r.get("gleich", 0) for r in rows):
        text += GLEICHSTAND_HINWEIS
    return "warning", text


def verdict_mu(rows: list[dict], g: float) -> tuple[str, str]:
    """Sweep über die Länge der Verspätungen: bleibt die Ankunft, wächst die Reserve? g: eingestellter Reservepreis."""
    if g <= 0:
        return "warning", _preis_null(rows)
    lagen = sorted({r["p"] for r in rows})
    erste, letzte = rows[0], rows[-1]
    zusatz = GLEICHSTAND_HINWEIS if len(lagen) > 1 and any(r.get("gleich", 0) for r in rows) else ""
    if any(r.get("rand", False) for r in rows):
        zusatz += f" Wo {C.RHO_MAX} min stehen, ist das das Ende des Rasters, kein Optimum."
    if all(r["rho"] == 0 for r in rows):
        wo = (f"liegt jeweils bei **{uhr(lagen[0])}**" if len(lagen) == 1
              else f"liegt je nach Länge der Verspätungen zwischen **{uhr(lagen[0])}** und **{uhr(lagen[-1])}**")
        return "info", f"Bei diesem Preis lohnt in keinem geprüften Fall eine Reserve; die Ankunft {wo}." + zusatz
    reserve = f"die Reserve geht von {erste['rho']} min (mittlere Verspätung {erste['wert']} min) auf {letzte['rho']} min ({letzte['wert']} min)"
    if len(lagen) == 1:
        return "success", f"Die Ankunft bleibt bei **{uhr(lagen[0])}** für alle geprüften Werte; {reserve}." + zusatz
    return "info", f"Hier bleibt die Ankunft nicht gleich ({', '.join(uhr(p) for p in lagen)}); {reserve}." + zusatz


def verdict_strecke(rows: list[dict], klippen: bool, budget: int) -> tuple[str, str]:
    """Wo gehört die Reserve hin? rows aus nza_strecke.strategien."""
    by = {r["name"]: r for r in rows}
    opt = by["Beste gefundene Verteilung"]
    hinten = by["So weit hinten wie möglich"]
    praxis = by["Praxisregel (proportional zur Fahrzeit)"]

    def pz(x):
        return f"{zahl(100 * x)} %"

    def besser(a, b):
        """a verfehlt sichtbar seltener als b (mindestens 0,05 Punkte und auch gerundet verschieden)."""
        return a < b - 5e-4 and pz(a) != pz(b)

    if not klippen:
        return "success", (f"Ohne Klippen gehört die Reserve **so weit nach hinten wie möglich**: Das Fenster wird in {pz(hinten['verfehlen'])} der Fahrten verfehlt, "
                           f"mit der Praxisregel in {pz(praxis['verfehlen'])}. Mit gleichem Budget und gleicher Aufholgrenze ist keine andere Verteilung auf "
                           "irgendeinem Störungsverlauf besser.")
    if not besser(opt["verfehlen"], hinten["verfehlen"]):
        return "info", (f"Hier bringt das Vorziehen praktisch nichts: Die beste gefundene Verteilung verfehlt das Fenster in {pz(opt['verfehlen'])}, "
                        f"„so weit hinten wie möglich“ in {pz(hinten['verfehlen'])}.")
    text = (f"Mit den angenommenen Klippen gehört ein Teil der {budget} min **weiter nach vorn**: Die beste gefundene Verteilung verfehlt das Fenster in "
            f"{pz(opt['verfehlen'])} der Fahrten, „so weit hinten wie möglich“ in {pz(hinten['verfehlen'])}, die Praxisregel in {pz(praxis['verfehlen'])}.")
    if besser(praxis["verfehlen"], hinten["verfehlen"]):
        text += " Die schlichte Praxisregel schlägt hier sogar „alles hinten“."
    return "info", text + " Wie groß der Unterschied ist, hängt an den angenommenen Klippen und Störungen."
