"""Verdikte an von Hand gesetzten Werten: jede Zahl im Text und jeder Zweig (DEMO-PLAYBOOK §12)."""

import pytest

import nza_algorithm as A
import nza_constants as C
import nza_evaluation as ev

NUR = A.Loesung(417, 0, 25.0)
PRAXIS = A.Loesung(425, 0, 40.0)


def _opt(p=425, rho=20, kosten=20.0, rand=False):
    return A.Optimum(p, rho, kosten, rand, False, 0)


def test_reserve_success_nennt_alle_zahlen():
    kind, text = ev.verdict_reserve(0.3, NUR, _opt(), PRAXIS)
    assert kind == "success"
    for teil in ("20 min Reserve", "**7:05**", "20,0 Warteminuten", "(6:57) 25,0", "**20,0 %** weniger", "Ankunft 7:05, keine Reserve, 40,0", "50,0 % weniger"):
        assert teil in text, teil


def test_reserve_kleine_ersparnis_ist_info():
    assert ev.verdict_reserve(0.3, NUR, _opt(kosten=24.9), PRAXIS)[0] == "info"      # 0,4 %
    assert ev.verdict_reserve(0.3, NUR, _opt(kosten=24.75), PRAXIS)[0] == "success"  # genau 1 %


def test_reserve_ohne_reserve():
    kind, text = ev.verdict_reserve(1.0, NUR, _opt(p=417, rho=0, kosten=25.0), PRAXIS)
    assert kind == "info" and "lohnt keine Reserve" in text and "**6:57**" in text and "37,5 % weniger" in text


def test_reserve_preis_null_und_rand_sind_warnungen():
    kind, text = ev.verdict_reserve(0.0, NUR, _opt(rho=C.RHO_MAX, rand=True), PRAXIS)
    assert kind == "warning" and "kein Optimum" in text
    kind, text = ev.verdict_reserve(0.05, NUR, _opt(rho=C.RHO_MAX, rand=True), PRAXIS)
    assert kind == "warning" and "Ende des Rasters" in text


def test_zahn():
    assert "genau die Mindestumsteigezeit (10 min) vor der Abfahrt um 7:15" in ev.verdict_zahn(_opt(), 60, 15)
    assert "17 min vor der Abfahrt um 7:15" in ev.verdict_zahn(_opt(p=418), 60, 15)


def test_nah():
    text = ev.verdict_nah(_opt(kosten=19.04), A.Loesung(425, 21, 19.06))
    assert "7:05" in text and "21 min Reserve" in text and "19,06 statt 19,04" in text


def _zeile(wert, p, rho=0):
    return {"wert": wert, "p": p, "rho": rho}


def test_lage():
    kind, text = ev.verdict_lage([_zeile(360, 365), _zeile(420, 425)], 0.3)
    assert kind == "warning" and "6:00 → 6:05, 7:00 → 7:05" in text
    kind, text = ev.verdict_lage([_zeile(360, 425), _zeile(420, 425)], 0.3)
    assert kind == "info" and "bleibt" in text and "**7:05**" in text


def test_mu():
    kind, text = ev.verdict_mu([_zeile(3, 425, 9), _zeile(60, 425, 80)], 0.3)
    assert kind == "success" and "**7:05**" in text and "von 9 min (mittlere Verspätung 3 min) auf 80 min (60 min)" in text
    kind, text = ev.verdict_mu([_zeile(3, 425, 9), _zeile(60, 365, 80)], 0.3)
    assert kind == "info" and "6:05, 7:05" in text
    kind, text = ev.verdict_mu([_zeile(3, 419), _zeile(60, 365)], 0.3)
    assert kind == "info" and "in keinem geprüften Fall" in text and "**6:05**" in text and "**6:59**" in text


def _strecke(opt, hinten, praxis):
    return [{"name": n, "verfehlen": v} for n, v in (("Beste gefundene Verteilung", opt), ("So weit hinten wie möglich", hinten),
                                                      ("Praxisregel (proportional zur Fahrzeit)", praxis))]


def test_strecke_ohne_klippen():
    kind, text = ev.verdict_strecke(_strecke(0.033, 0.033, 0.078), False, 40)
    assert kind == "success" and "3,3 %" in text and "7,8 %" in text and "keine andere Verteilung" in text


def test_strecke_mit_klippen():
    kind, text = ev.verdict_strecke(_strecke(0.18, 0.35, 0.28), True, 40)
    assert kind == "info" and "weiter nach vorn" in text and "18,0 %" in text and "35,0 %" in text and "28,0 %" in text
    assert "schlägt hier sogar" in text and "angenommenen" in text
    kind, text = ev.verdict_strecke(_strecke(0.18, 0.25, 0.28), True, 40)
    assert "schlägt hier sogar" not in text
    kind, text = ev.verdict_strecke(_strecke(0.20, 0.20, 0.28), True, 40)
    assert kind == "info" and "bringt das Vorziehen praktisch nichts" in text


def test_hilfsfunktionen():
    assert ev.uhr(425) == "7:05" and ev.uhr(360) == "6:00"
    assert ev.zahl(3.14159, 2) == "3,14"
    assert ev.prozent_weniger(75, 100) == pytest.approx(25.0) and ev.prozent_weniger(5, 0) == 0.0
