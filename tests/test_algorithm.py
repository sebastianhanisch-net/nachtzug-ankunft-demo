"""Einheiten der Ankunftsfrage an Handrechnungen (DEMO-PLAYBOOK §1b)."""

from dataclasses import replace

import numpy as np
import pytest

import nza_algorithm as A
import nza_constants as C
from nza_scenario import pmf


def test_abfahrt_erste_erreichbare():
    assert A.abfahrt(375, 60, 15) == 435     # 6:15 + 10 min = 6:25, die Abfahrt 6:15 ist weg
    assert A.abfahrt(365, 60, 15) == 375     # 6:05 + 10 min = 6:15, gerade erreichbar
    assert A.abfahrt(366, 60, 15) == 435
    assert list(A.abfahrt(np.array([365, 366]), 60, 15)) == [375, 435]


def test_kosten_von_hand(mini):
    assert A.kosten(365, mini) == 10 + 0.5 * 55                  # 6:05: 10 min Warten, 55 min Schlaf fehlen
    assert A.kosten(350, mini) == 25 + 2 * 10 + 0.5 * 70         # 5:50: früh, Schlaf
    assert A.kosten(300, mini) == 15 + 2 * 60 + 0.5 * 120
    assert A.kosten(520, mini) == 35 + 3 * (555 + 45 - 540)      # 8:40: Anschluss 9:15, Ziel 10:00
    assert A.kosten(425, mini) == 10                             # 7:05: genau Mindestumsteigezeit vor 7:15
    assert list(A.kosten(np.array([365, 425]), mini)) == [37.5, 10.0]


def test_kosten_teile_addieren_sich(mini):
    t = A.kosten_teile(350, mini)
    assert (float(t["warten"]), float(t["frueh"]), float(t["schlaf"]), float(t["termin"])) == (25, 20, 35, 0)


def test_pmf_summe_und_punktmasse():
    p = pmf(10.0, 0.5)
    assert p.sum() == pytest.approx(1.0)
    assert p[0] == 0.5 and p[1] == pytest.approx(0.5 * 0.1)
    assert p[2] == pytest.approx(0.5 * 0.1 * 0.9)


def test_verschoben_von_hand():
    q = A.verschoben(1, np.array([0.5, 0.2, 0.3]))        # d in {0,1,2}, Reserve 1: X = 0 (0,7), 1 (0,3)
    assert list(q) == pytest.approx([0.7, 0.3, 0.0])
    assert list(A.verschoben(0, np.array([0.5, 0.2, 0.3]))) == pytest.approx([0.5, 0.2, 0.3])


def test_erwartung_ohne_verspaetung_gleich_kosten(mini):
    s = replace(mini, puenkt=1.0)
    for p in (350, 365, 425, 520):
        assert A.erwartung(p, 0, s) == pytest.approx(A.kosten(p, s))
        assert A.erwartung(p, 20, s) == pytest.approx(A.kosten(p, s) + 0.3 * 20)


def test_erwartung_zweipunktverteilung(mini):
    pm = np.zeros(C.DMAX + 1)
    pm[0], pm[10] = 0.5, 0.5
    # 7:05 ohne Reserve: pünktlich 10 (Wartezeit), sonst 7:15: nächste Abfahrt 8:15, 60 min Warten, Ziel 9:00 -> (10 + 60) / 2
    assert A.erwartung(425, 0, mini, pm) == pytest.approx(35.0)
    assert A.erwartung(425, 10, mini, pm) == pytest.approx(10 + 0.3 * 10)   # Reserve 10 fängt die 10 min ab


def test_teile_erwartung_summiert_zur_erwartung(mini):
    for p, rho in ((425, 0), (417, 0), (425, 21)):
        assert sum(A.teile_erwartung(p, rho, mini).values()) == pytest.approx(A.erwartung(p, rho, mini))


def test_tabelle_gleich_einzelwerte(mini):
    ps, rhos = np.arange(400, 440, 7), np.array([0, 5, 60])
    t = A.tabelle(mini, ps, rhos)
    for i, p in enumerate(ps):
        for j, r in enumerate(rhos):
            assert t[i, j] == pytest.approx(A.erwartung(int(p), int(r), mini), rel=1e-12)


def test_waehle_gleichstand_kleinste_reserve_dann_spaeteste_ankunft():
    werte = np.array([[2.0, 1.0], [1.0, 1.0], [1.0, 3.0]])   # Ankünfte 10, 11, 12; Reserven 0, 5
    p, rho, v, gleich = A.waehle(werte, np.array([10, 11, 12]), np.array([0, 5]))
    assert (p, rho, v, gleich) == (12, 0, 1.0, 3)


def test_praxisregel_erste_abfahrt_nach_dem_schlafende(mini):
    assert A.praxis_p(mini) == 425                                  # 7:05 vor der Abfahrt um 7:15
    assert A.praxis_p(replace(mini, schlafende=434)) == 425
    assert A.praxis_p(replace(mini, schlafende=435)) == 485          # Abfahrt genau am Schlafende zählt nicht


def test_zaehne(mini):
    assert A.anschluss_ankuenfte(mini) == [365, 425, 485]


def test_preis_null_hat_kein_inneres_optimum(mini):
    o = A.optimum(replace(mini, g=0.0))
    assert o.rand_rho and o.rho == C.RHO_MAX
