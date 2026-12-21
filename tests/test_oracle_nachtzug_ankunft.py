"""Orakel: unabhängige Rechenwege für die Ankunftsfrage und die Strecke.

Ankunft: (1) Summe über eine lange, ungekappte Verteilung mit einer Abfahrtsliste statt Division und eigener Kostenformel; (2) die
geschlossene Formel „Reserve wirkt wie ein höherer Anteil pünktlicher Fahrten“ und das daraus folgende optimale ρ, womit das ganze
gemeinsame Optimum ohne Raster über ρ gefunden wird. Strecke: (1) Verteilungen als Wörterbuch in reinem Python, (2) Aufzählung aller
Verteilungen bei kleinem Budget, (3) Simulation mit SplitMix64 (auch pfadweise: ohne Klippen schlägt nichts „so weit hinten“)."""

import itertools
import math

import numpy as np
import pytest

import nza_algorithm as A
import nza_constants as C
import nza_strecke as S
from nza_rng import SplitMix64
from nza_scenario import Scenario
from nza_sim import simuliere

LANG = 4000   # weit hinter dem Tail bei mu <= 60


def _abfahrten(s):
    return [s.c + s.takt * k for k in range(-2, 4000 // s.takt + 30)]


def _kosten_liste(s, n):
    """Kosten je Ankunftsminute, mit Abfahrtsliste und ohne die Funktionen der Demo."""
    deps = np.array(_abfahrten(s))
    a = np.arange(n)
    d = deps[np.searchsorted(deps, a + 10, side="left")]
    out = (d - a).astype(float)
    out += s.frueh * np.clip(360 - a, 0, None) + s.schlaf * np.clip(s.schlafende - a, 0, None)
    out += s.termingew * np.clip(d + 45 - 540, 0, None)
    return out


def _geometrisch(mu):
    g = 1.0 - 1.0 / mu
    return g, (1.0 - g) * g ** np.arange(LANG)          # P(Y = 1 + i)


def _zufallsszenarien(n, seed):
    rng = SplitMix64(seed)
    out = []
    for _ in range(n):
        out.append(Scenario(
            takt=C.TAKT_OPTIONEN[rng.next() % 3], c=5 * (rng.next() % 12), mu=float(3 + rng.next() % 58), puenkt=0.1 * (1 + rng.next() % 9),
            g=0.05 * (1 + rng.next() % 20), frueh=0.5 * (rng.next() % 9), schlaf=0.25 * (rng.next() % 9), termingew=0.5 * (rng.next() % 13),
            schlafende=360 + 15 * (rng.next() % 9),
        ))
    return out


def test_handbeispiel_des_orakels():
    s = Scenario(takt=60, c=15)
    k = _kosten_liste(s, 600)
    assert (k[365], k[350], k[300], k[520]) == (37.5, 80.0, 195.0, 215.0)


def test_erwartung_gegen_lange_summe():
    for i, s in enumerate(_zufallsszenarien(30, 11)):
        g, tail = _geometrisch(s.mu)
        k = _kosten_liste(s, 600 + LANG + 200)
        for p, rho in ((330 + 7 * i % 180, 0), (425, 17), (510, 120)):
            x = np.maximum(0, 1 + np.arange(LANG) - rho)
            erwartet = s.puenkt * k[p] + (1 - s.puenkt) * float(tail @ k[p + x]) + s.g * rho
            # die Demo kappt bei 900 min; der Rest ist bei mu <= 60 unter 2e-7 der Masse
            assert A.erwartung(p, rho, s) == pytest.approx(erwartet, rel=1e-4), (s, p, rho)


def _optimum_geschlossen(s):
    """Gemeinsames Optimum ohne ρ-Raster: je P die Formel k + (1-π) g^ρ (h - k) + γρ und ihr ganzzahliges Minimum."""
    g, tail = _geometrisch(s.mu)
    k = _kosten_liste(s, 600 + LANG)
    best = None
    for p in range(C.P_MIN, C.P_MAX + 1):
        h = float(tail @ k[p + 1: p + 1 + LANG])
        delta = h - k[p]
        rho = 0
        if delta > 0:
            schwelle = s.g / ((1 - s.puenkt) * delta * (1 - g))
            if schwelle < 1:
                rho = min(C.RHO_MAX, math.ceil(math.log(schwelle) / math.log(g) - 1e-9))
        f = k[p] + (1 - s.puenkt) * g ** rho * delta + s.g * rho
        if best is None or f < best[0] - 1e-9 or (abs(f - best[0]) <= 1e-9 and (rho, -p) < (best[2], -best[1])):
            best = (f, p, rho)
    return best


def test_optimum_gegen_geschlossene_formel():
    szenarien = _zufallsszenarien(25, 5) + [Scenario(), Scenario(takt=120, mu=40.0), Scenario(g=1.0, mu=20.0), Scenario(schlafende=450)]
    for s in szenarien:
        f, p, rho = _optimum_geschlossen(s)
        o = A.optimum(s)
        assert o.kosten == pytest.approx(f, rel=1e-4), s
        assert (o.p, o.rho) == (p, rho), s


def test_gegen_die_vormessung():
    """Vormessung e2, Tabelle f (eigener Code): Ankunft 6:05, Reserve 10, mittlere Verspätung 20 min, exakt 50,647."""
    assert A.erwartung(365, 10, Scenario(mu=20.0)) == pytest.approx(50.647, abs=2e-3)


def test_simulation_trifft_die_erwartung():
    for s in (Scenario(), Scenario(takt=120, mu=40.0, puenkt=0.3), Scenario(mu=60.0, g=0.6)):
        o = A.optimum(s)
        r = simuliere(o.p, o.rho, s, 99)
        assert abs(r["mittel"] - o.kosten) <= 4 * r["se"], (s, r, o)
        assert len(r["bloecke"]) == 4


# --- Strecke --------------------------------------------------------------------------------------------------------------------------

def _stoerung_dict(p, mu, cap=C.DMAX_S):
    q = 1.0 / mu
    d = {0: 1.0 - p}
    rest = p
    for j in range(1, cap):
        d[j] = p * q * (1 - q) ** (j - 1)
        rest -= d[j]
    d[cap] = max(rest, 0.0)
    return d


def _verfehlen_dict(plan, s):
    zustand = {0: 1.0}
    for k in range(12):
        d = _stoerung_dict(0.30, 10.0) if k in (4, 5, 6) else _stoerung_dict(0.10, 6.0)
        if k in (3, 7):
            w = _stoerung_dict(0.25, 8.0)
            summe = {}
            for a, pa in d.items():
                for b, pb in w.items():
                    summe[min(a + b, C.DMAX_S)] = summe.get(min(a + b, C.DMAX_S), 0.0) + pa * pb
            d = summe
        neu = {}
        for x, px in zustand.items():
            for y, py in d.items():
                v = max(0, min(x + y, C.DMAX_S) - plan[k])
                if s.slot and k in (3, 7) and s.slot_z > 0 and v > s.slot_h:
                    v = min(v + s.slot_z, C.DMAX_S)
                if s.sperr and k == 5 and s.sperr_m < v < s.sperr_m + s.sperr_l:
                    v = s.sperr_m + s.sperr_l
                neu[v] = neu.get(v, 0.0) + px * py
        zustand = neu
    return sum(p for x, p in zustand.items() if x > s.tol)


def test_strecke_gegen_woerterbuch_rechnung():
    faelle = [(S.proportional(40), S.Strecke()), (S.hinten(40, S.aufholgrenzen(15)), S.Strecke(slot=False, sperr=False)),
              ([0, 0, 3, 6, 5, 7, 7, 9, 0, 0, 0, 3], S.Strecke(slot_h=0, sperr_m=30, sperr_l=20, tol=30))]
    for plan, s in faelle:
        assert S.verfehlen(plan, s) == pytest.approx(_verfehlen_dict(plan, s), abs=1e-6)


def test_tauschsuche_gegen_vollstaendige_aufzaehlung_bei_kleinem_budget():
    """Budget 5: alle 4368 Verteilungen auf 12 Abschnitte (Aufholgrenze groß genug) gegen die Tauschsuche."""
    s = S.Strecke(budget=5, cap_pct=40)
    alle = []
    for orte in itertools.combinations_with_replacement(range(12), 5):
        plan = [0] * 12
        for o in orte:
            plan[o] += 1
        alle.append(plan)
    assert len(alle) == math.comb(16, 5) == 4368
    grenzen = S.aufholgrenzen(40)
    assert all(x <= y for plan in alle for x, y in zip(plan, grenzen))
    best = float(S.verfehlen_batch(np.array(alle), s).min())
    _, wert = S.bestes(s)
    assert wert == pytest.approx(best, abs=1e-9)


def test_tauschsuche_nicht_schlechter_als_das_raster_ueber_fuenf_orte():
    orte, schritt = (0, 3, 5, 7, 11), 5
    s = S.Strecke(cap_pct=100)
    plaene = []
    for teile in itertools.product(range(9), repeat=4):
        if sum(teile) <= 8:
            plan = [0] * 12
            for o, t in zip(orte, list(teile) + [8 - sum(teile)]):
                plan[o] = t * schritt
            plaene.append(plan)
    assert len(plaene) == 495
    raster = float(S.verfehlen_batch(np.array(plaene), s).min())
    assert raster == pytest.approx(0.1558, abs=5e-4)          # Vormessung e4, unabhängig gerechnet
    assert S.bestes(s)[1] <= raster + 1e-9


def _szenarien_strecke(n, seed):
    rng = SplitMix64(seed)

    def ziehe(p, mu):
        if rng.uniform() >= p:
            return 0
        d = 1
        while d < C.DMAX_S and rng.uniform() >= 1.0 / mu:
            d += 1
        return d

    e = np.zeros((n, 12), dtype=np.int64)
    for i in range(n):
        for k in range(12):
            e[i, k] = ziehe(0.30, 10.0) if k in (4, 5, 6) else ziehe(0.10, 6.0)
            if k in (3, 7):
                e[i, k] += ziehe(0.25, 8.0)
    return e


def _laufe(plan, e, s):
    a = np.zeros(len(e), dtype=np.int64)
    for k in range(12):
        a = np.maximum(a + e[:, k] - plan[k], 0)
        if s.slot and k in (3, 7):
            a = np.where(a > s.slot_h, a + s.slot_z, a)
        if s.sperr and k == 5:
            a = np.where((a > s.sperr_m) & (a < s.sperr_m + s.sperr_l), s.sperr_m + s.sperr_l, a)
    return a


def test_simulation_trifft_die_strecke():
    e = _szenarien_strecke(8000, 2024)
    for s in (S.Strecke(), S.Strecke(slot=False, sperr=False)):
        plan = S.proportional(40)
        exakt = S.verfehlen(plan, s)
        anteil = float((_laufe(plan, e, s) > s.tol).mean())
        assert abs(anteil - exakt) <= 4 * math.sqrt(exakt * (1 - exakt) / len(e))


def test_ohne_klippen_ist_hinten_auf_jedem_verlauf_mindestens_so_gut():
    e = _szenarien_strecke(2000, 7)
    s = S.Strecke(slot=False, sperr=False)
    rng = SplitMix64(1)
    for cap in (10, 25):
        grenzen = S.aufholgrenzen(cap)
        hinten = _laufe(S.hinten(40, grenzen), e, s)
        for _ in range(60):
            plan = [0] * 12
            for _u in range(40):
                frei = [k for k in range(12) if plan[k] < grenzen[k]]
                plan[frei[rng.next() % len(frei)]] += 1
            assert np.all(_laufe(plan, e, s) >= hinten)
