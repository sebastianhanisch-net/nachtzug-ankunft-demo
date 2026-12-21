"""Einheiten des Tabs „Wo im Zug?“ an Handrechnungen und Eigenschaften (Klippen, Aufholgrenze, Regeln)."""

from dataclasses import replace

import numpy as np
import pytest

import nza_constants as C
import nza_strecke as S


def _punkt(x, n=41):
    v = np.zeros((1, n))
    v[0, x] = 1.0
    return v


def test_reserve_schneidet_bei_null_ab():
    assert np.argmax(S.wende_reserve(_punkt(5), np.array([2]))[0]) == 3
    assert np.argmax(S.wende_reserve(_punkt(5), np.array([7]))[0]) == 0
    assert np.argmax(S.wende_reserve(_punkt(5), np.array([0]))[0]) == 5


def test_klippe_slot():
    assert np.argmax(S.klippe_slot(_punkt(4), 3, 10)[0]) == 14
    assert np.argmax(S.klippe_slot(_punkt(3), 3, 10)[0]) == 3      # Schwelle nicht überschritten
    assert np.argmax(S.klippe_slot(_punkt(35), 3, 10)[0]) == 40     # gekappt


def test_klippe_sperrpause():
    assert np.argmax(S.klippe_sperr(_punkt(4), 3, 20)[0]) == 23
    assert np.argmax(S.klippe_sperr(_punkt(3), 3, 20)[0]) == 3
    assert np.argmax(S.klippe_sperr(_punkt(30), 3, 20)[0]) == 30     # schon hinter der Sperre


def test_stoerung_mittelwert():
    d = S.stoerung(0.3, 10.0, 600)
    assert d.sum() == pytest.approx(1.0)
    assert float(np.arange(601) @ d) == pytest.approx(3.0, abs=1e-6)


def test_praxisregel_und_hinten_von_hand():
    a = S.proportional(60)
    assert sum(a) == 60 and a[4] == 7 and a[0] == 3
    assert S.aufholgrenzen(15) == [4, 9, 7, 6, 10, 7, 7, 9, 6, 9, 7, 6]
    assert S.hinten(40, S.aufholgrenzen(15)) == [0, 0, 0, 0, 0, 0, 3, 9, 6, 9, 7, 6]
    assert S.vorne(20, S.aufholgrenzen(15)) == [4, 9, 7, 0, 0, 0, 0, 0, 0, 0, 0, 0]


def test_vor_klippen_haelt_grenzen_und_budget():
    for cap in (10, 15, 40):
        for budget in (20, 40, 60):
            g = S.aufholgrenzen(cap)
            a = S.vor_klippen(budget, g)
            assert sum(a) == budget and all(x <= y for x, y in zip(a, g))


def test_zu_kleine_aufholgrenze_wird_abgelehnt():
    with pytest.raises(ValueError):
        S.hinten(70, S.aufholgrenzen(10))


def test_schwerpunkt():
    assert S.schwerpunkt([0] * 11 + [10]) == pytest.approx(1.0)
    assert S.schwerpunkt([10] + [0] * 11) == pytest.approx(30 / 600)
    assert S.schwerpunkt([0] * 12) == 0.0


def test_unerreichbare_klippe_und_hoehe_null_aendern_nichts():
    s = S.Strecke(slot=False, sperr=False)
    plan = S.proportional(40)
    ohne = S.verfehlen(plan, s)
    assert S.verfehlen(plan, replace(s, slot=True, slot_z=0)) == pytest.approx(ohne)
    assert S.verfehlen(plan, replace(s, slot=True, slot_h=C.DMAX_S - 1)) == pytest.approx(ohne)
    assert S.verfehlen(plan, replace(s, sperr=True, sperr_l=1)) == pytest.approx(ohne)


def test_jede_klippe_wirkt_einzeln():
    plan = S.proportional(40)
    ohne = S.verfehlen(plan, S.Strecke(slot=False, sperr=False))
    assert S.verfehlen(plan, S.Strecke(sperr=False)) > ohne + 0.05
    assert S.verfehlen(plan, S.Strecke(slot=False)) > ohne + 0.02


def test_tauschsuche_werte_gleich_vorwaerts_gerechnet():
    """Der schnelle Weg (Verteilung davor, Wertfunktion danach) stimmt mit dem vollen Vorwärtsrechnen jedes Tauschs überein."""
    for s in (S.Strecke(), S.Strecke(slot=False), S.Strecke(cap_pct=25, tol=5), S.Strecke(slot_h=0, sperr_m=0)):
        grenzen = S.aufholgrenzen(s.cap_pct)
        a = S.proportional(s.budget)
        for schritt in (5, 1):
            schnell = S.tausch_werte(a, grenzen, schritt, s)
            voll = S.verfehlen_batch(S.zuege(a, grenzen, schritt), s)
            assert [t[0] for t in schnell] == pytest.approx(voll.tolist(), abs=1e-12)


def test_ergebnisse_halten_budget_und_aufholgrenze():
    for s in (S.Strecke(), S.Strecke(cap_pct=10, budget=60), S.Strecke(cap_pct=40, budget=20)):
        grenzen = S.aufholgrenzen(s.cap_pct)
        for r in S.strategien(s):
            if r["name"] == "Keine Reserve":
                assert sum(r["plan"]) == 0
                continue
            assert sum(r["plan"]) == s.budget
            if r["name"] != "Praxisregel (proportional zur Fahrzeit)":
                assert all(x <= y for x, y in zip(r["plan"], grenzen))


def test_ohne_klippen_ist_die_beste_gefundene_gleich_hinten():
    for cap in (10, 15, 25, 40):
        r = {x["name"]: x for x in S.strategien(S.Strecke(cap_pct=cap, slot=False, sperr=False))}
        assert r["Beste gefundene Verteilung"]["plan"] == r["So weit hinten wie möglich"]["plan"]
