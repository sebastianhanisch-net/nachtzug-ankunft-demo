"""Kern der Ankunftsfrage (nur numpy/Standardbibliothek): Kosten einer Ankunft, Erwartung über die Verspätung, Optimum, Regeln.

Jede Regel ist eine eigene Funktion mit expliziten Ein- und Ausgaben. Die Reserve rho verlängert den Fahrplan (Abfahrt früher);
die tatsächliche Ankunft ist A = P + max(0, d - rho)."""

from dataclasses import dataclass

import numpy as np

import nza_constants as C
from nza_scenario import Scenario, pmf


def abfahrt(a, takt: int, c: int, mt: int = C.MT):
    """Erste Anschlussabfahrt c + takt * k, die ein Fahrgast mit Ankunft a erreicht (a + mt <= Abfahrt); a auch als Feld."""
    x = np.asarray(a) + mt - c
    d = c + takt * (-((-x) // takt))
    return d if np.ndim(a) else int(d)


def kosten_teile(a, s: Scenario) -> dict:
    """Die vier Kostenposten einer Ankunft a in Warteminuten: Warten am Knoten, früh, Schlaf, Termin. a auch als Feld."""
    a = np.asarray(a, dtype=float)
    d = abfahrt(a.astype(np.int64), s.takt, s.c) if a.ndim else abfahrt(int(a), s.takt, s.c)
    return {
        "warten": d - a,
        "frueh": s.frueh * np.maximum(0.0, C.FRUEH_GRENZE - a),
        "schlaf": s.schlaf * np.maximum(0.0, s.schlafende - a),
        "termin": s.termingew * np.maximum(0.0, d + C.FAHRT_WEITER - C.TERMIN),
    }


def kosten(a, s: Scenario):
    """Fahrgastkosten einer Ankunft a in Warteminuten (ohne Reservepreis)."""
    t = kosten_teile(a, s)
    k = t["warten"] + t["frueh"] + t["schlaf"] + t["termin"]
    return k if np.ndim(a) else float(k)


def verschoben(rho: int, pm: np.ndarray) -> np.ndarray:
    """Verteilung der Ankunftsverschiebung X = max(0, d - rho)."""
    q = np.zeros(len(pm))
    q[0] = pm[: rho + 1].sum()
    q[1: len(pm) - rho] = pm[rho + 1:]
    return q


def erwartung(p: int, rho: int, s: Scenario, pm: np.ndarray | None = None) -> float:
    """Erwartete Kosten bei Planankunft p und Reserve rho, einschließlich Reservepreis g * rho."""
    pm = pmf(s.mu, s.puenkt) if pm is None else pm
    q = verschoben(rho, pm)
    return float(q @ kosten(p + np.arange(len(pm)), s)) + s.g * rho


def teile_erwartung(p: int, rho: int, s: Scenario) -> dict:
    """Erwartete Kosten je Posten (einschließlich Reserve); die Summe ist `erwartung`."""
    pm = pmf(s.mu, s.puenkt)
    q = verschoben(rho, pm)
    out = {name: float(q @ v) for name, v in kosten_teile(p + np.arange(len(pm)), s).items()}
    out["reserve"] = s.g * rho
    return out


def tabelle(s: Scenario, ps: np.ndarray, rhos: np.ndarray) -> np.ndarray:
    """E[Kosten] für alle Planankünfte ps (Zeilen) und Reserven rhos (Spalten): eine Matrixmultiplikation."""
    pm = pmf(s.mu, s.puenkt)
    n = len(pm)
    werte = kosten(np.arange(int(ps.max()) + n), s)
    m = werte[ps[:, None] + np.arange(n)[None, :]]
    q = np.stack([verschoben(int(r), pm) for r in rhos], axis=1)
    return m @ q + s.g * rhos[None, :]


@dataclass(frozen=True)
class Loesung:
    p: int
    rho: int
    kosten: float


@dataclass(frozen=True)
class Optimum:
    p: int
    rho: int
    kosten: float
    rand_rho: bool      # die Reserve liegt am Ende des Rasters
    rand_p: bool        # die Ankunft liegt am Rand des Planungsfensters
    gleichstaende: int  # weitere (P, rho) mit denselben Kosten innerhalb der Toleranz


def fenster() -> np.ndarray:
    return np.arange(C.P_MIN, C.P_MAX + 1)


def waehle(werte: np.ndarray, ps: np.ndarray, rhos: np.ndarray) -> tuple[int, int, float, int]:
    """Kleinster Wert der Tabelle; bei Gleichstand die kleinste Reserve, dann die späteste Ankunft."""
    best = werte.min()
    i, j = np.nonzero(werte <= best + C.TIE_TOL)
    order = np.lexsort((-ps[i], rhos[j]))
    a, b = i[order[0]], j[order[0]]
    return int(ps[a]), int(rhos[b]), float(werte[a, b]), len(i) - 1


def optimum(s: Scenario, rho_max: int = C.RHO_MAX, werte: np.ndarray | None = None) -> Optimum:
    """Gemeinsames Optimum über Planankunft (Fenster) und Reserve (0..rho_max), Schrittweite 1 min.

    Ist bei Reservepreis 0 die größte Reserve des Rasters am günstigsten, gibt es kein inneres Optimum; sie wird mit
    Randkennzeichen gemeldet (kein Tie-Break). Sonst schiebt die Verspätung Ankünfte hinter das Planungsfenster in günstigere
    Zeiten; dann gilt wie bei jedem Preis das Minimum der Tabelle."""
    ps, rhos = fenster(), np.arange(rho_max + 1)
    werte = tabelle(s, ps, rhos) if werte is None else werte
    if s.g <= 0 and werte[:, rho_max].min() <= werte.min() + C.TIE_TOL:
        spalte = werte[:, rho_max]
        best = spalte.min()
        gleiche = np.nonzero(spalte <= best + C.TIE_TOL)[0]
        p = int(ps[gleiche[-1]])
        return Optimum(p, rho_max, float(best), True, p in (C.P_MIN, C.P_MAX), len(gleiche) - 1)
    p, rho, v, gleich = waehle(werte, ps, rhos)
    return Optimum(p, rho, v, rho == rho_max, p in (C.P_MIN, C.P_MAX), gleich)


def fast_gleich_gut(s: Scenario, opt: Optimum) -> Loesung | None:
    """Beste Ankunft, die mindestens einen Viertel Takt von der optimalen entfernt ist, falls sie höchstens NAH_TOL mehr kostet."""
    if s.g <= 0:
        return None
    ps, rhos = fenster(), np.arange(C.RHO_MAX + 1)
    werte = tabelle(s, ps, rhos)
    weit = np.abs(ps - opt.p) >= max(1, s.takt // 4)
    zeilen = werte[weit]
    if zeilen.size == 0 or zeilen.min() > opt.kosten + C.NAH_TOL:
        return None
    p, rho, v, _ = waehle(zeilen, ps[weit], rhos)
    return Loesung(p, rho, v)


def nur_ankunft(s: Scenario) -> Loesung:
    """Regel 2: beste Planankunft im Fenster ohne Reserve."""
    ps, rhos = fenster(), np.array([0])
    p, rho, v, _ = waehle(tabelle(s, ps, rhos), ps, rhos)
    return Loesung(p, rho, v)


def praxis_p(s: Scenario) -> int:
    """Regel 1: Mindestumsteigezeit vor der ersten Abfahrt NACH dem Schlafende (eine Abfahrt genau am Schlafende zählt nicht)."""
    d = abfahrt(s.schlafende - C.MT + 1, s.takt, s.c)
    return d - C.MT


def praxis(s: Scenario) -> Loesung:
    p = praxis_p(s)
    return Loesung(p, 0, erwartung(p, 0, s))


def anschluss_ankuenfte(s: Scenario, lo: int = C.P_MIN, hi: int = C.P_MAX) -> list[int]:
    """Ankünfte im Bereich, die genau die Mindestumsteigezeit vor einer Abfahrt liegen (die Zähne des Sägezahns)."""
    d = abfahrt(lo, s.takt, s.c)
    out = []
    while d - C.MT <= hi:
        out.append(d - C.MT)
        d += s.takt
    return out
