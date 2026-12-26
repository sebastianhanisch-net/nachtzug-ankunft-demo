"""Verdikt-Fälle aus der unabhängigen Aussagenprüfung: an handgesetzten Werten und an den gefundenen Gegenbeispielen.

Günstiger / gleich / teurer als die Praxisregel, kein „-0,0“, Überschrift nur bei früherer Ankunft, Gleichstände, Reservepreis 0."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import nza_algorithm as A
import nza_constants as C
import nza_evaluation as ev
from nza_scenario import Scenario

APP = str(Path(__file__).resolve().parent.parent / "app.py")

NUR = A.Loesung(417, 0, 25.0)


def _opt(p=425, rho=20, kosten=20.0, gleich=0):
    return A.Optimum(p, rho, kosten, False, False, gleich)


def _lauf(**kw):
    s = ev.Settings(**kw)
    a = ev.analysiere(s)
    hinweis = ev.praxis_hinweis(s.szenario(), a.praxis, a.gemeinsam)
    return s, a, ev.verdict_reserve(s.g, a.nur, a.gemeinsam, a.praxis, hinweis)


# --- günstiger / gleich / teurer ------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("praxis_kosten", [20.0, 19.97, 20.04, 19.999999])
def test_praxis_praktisch_gleich(praxis_kosten):
    for rho in (20, 0):
        _, text = ev.verdict_reserve(0.3, NUR, _opt(rho=rho), A.Loesung(425, 0, praxis_kosten))
        assert "kostet hier praktisch gleich viel" in text and "-0,0" not in text and "% weniger. Die Praxis" not in text


def test_praxis_teurer_und_guenstiger():
    _, text = ev.verdict_reserve(0.3, NUR, _opt(), A.Loesung(425, 0, 40.0))
    assert "sind es 50,0 % weniger" in text
    kind, text = ev.verdict_reserve(0.3, NUR, _opt(kosten=20.0), A.Loesung(525, 0, 18.0))     # 8:45, außerhalb des Fensters
    assert kind == "info" and "außerhalb des Planungsfensters 5:30 bis 8:30 und ist hier günstiger" in text
    assert "sind es" not in text


def test_gegenbeispiel_praxis_guenstiger_als_das_fenster():
    _, a, (kind, text) = _lauf(takt=120, c=55, mu=37, puenkt=70, g=1.95, frueh=1.5, schlaf=0.75, termingew=0.0, schlafende=450)
    assert ev.uhr(a.praxis.p) == "8:45" and a.praxis.kosten < a.gemeinsam.kosten - 2
    assert kind == "info" and "ist hier günstiger" in text and "sind es -" not in text


def test_gegenbeispiel_minus_null():
    _, a, (_, text) = _lauf(takt=30, c=40, mu=15, puenkt=60, g=1.8, frueh=1.0, schlaf=1.0, termingew=2.5, schlafende=375)
    assert abs(a.gemeinsam.kosten - a.praxis.kosten) < 0.05 and "-0,0" not in text and "praktisch gleich viel" in text


def test_kein_minus_null_in_zahlen_und_deltas():
    assert ev.zahl(-0.04) == "0,0" and ev.zahl(-0.004, 2) == "0,00" and ev.zahl(-0.06) == "-0,1" and ev.zahl(-12.0) == "-12,0"
    assert ev.delta_text(-0.04) == ("0,0 gegen Praxisregel", "off")
    assert ev.delta_text(-8.4) == ("-8,4 gegen Praxisregel", "inverse")
    assert ev.delta_text(2.4) == ("2,4 gegen Praxisregel", "inverse")


# --- Überschrift ----------------------------------------------------------------------------------------------------------------------

def test_ueberschrift_nur_bei_frueherer_ankunft():
    praxis = A.Loesung(425, 0, 40.0)
    assert "**Reserve statt früherer Ankunft:**" in ev.verdict_reserve(0.3, A.Loesung(417, 0, 25.0), _opt(p=425), praxis)[1]
    for nur_p in (425, 431):
        _, text = ev.verdict_reserve(0.3, A.Loesung(nur_p, 0, 25.0), _opt(p=425), praxis)
        assert "**Reserve und Ankunft gemeinsam:**" in text and "statt früherer" not in text


def test_ohne_reserve_praktisch_gleich_wie_mit():
    _, text = ev.verdict_reserve(0.3, A.Loesung(417, 0, 20.02), _opt(), A.Loesung(425, 0, 40.0))
    assert "praktisch gleich viel" in text and "0,1 %" not in text and "**0,0 %**" not in text


def test_gegenbeispiel_schlafende_sechs_uhr():
    _, a, (_, text) = _lauf(schlafende=360)
    assert (ev.uhr(a.gemeinsam.p), ev.uhr(a.nur.p)) == ("6:05", "6:54") and "Reserve und Ankunft gemeinsam" in text


# --- Praxisregel ohne Puffer zum Termin ------------------------------------------------------------------------------------------------

def test_hinweis_nur_ohne_puffer():
    s = Scenario()
    assert ev.praxis_hinweis(s, A.praxis(s), A.optimum(s)) == ""                 # Abfahrt 7:15, am Ziel 8:00
    for takt, c, ziel in ((120, 30, "9:15"), (120, 15, "9:00")):
        s = Scenario(takt=takt, c=c)
        text = ev.praxis_hinweis(s, A.praxis(s), A.optimum(s))
        assert f"erst um {ziel} am Ziel" in text and "kommt vor allem von Verspätungen" in text, (takt, c)


def test_hinweis_nennt_reserve_wenn_das_optimum_denselben_anschluss_nimmt():
    s = ev.Settings(**C.PRESETS["Zweistundentakt, lange Verspätungen"]).szenario()
    praxis, gem = A.praxis(s), A.optimum(s)
    assert gem.p == praxis.p and gem.rho > 0                                     # gleiche Ankunft, nur die Reserve unterscheidet
    assert f"denselben Anschluss, hat aber {gem.rho} min Reserve" in ev.praxis_hinweis(s, praxis, gem)


def test_hinweis_ohne_reserve_nennt_keine_null_minuten():
    """Teure Reserve: Das Optimum hat keine und nimmt denselben Anschluss, dann liegt der Unterschied in der früheren Ankunft."""
    s = Scenario(takt=120, c=45, mu=26.0, puenkt=0.1, g=2.0, frueh=4.0, schlaf=1.0, termingew=1.0, schlafende=465)
    praxis, gem = A.praxis(s), A.optimum(s)
    assert gem.rho == 0 and gem.p < praxis.p and A.abfahrt(gem.p, s.takt, s.c) == A.abfahrt(praxis.p, s.takt, s.c)
    text = ev.praxis_hinweis(s, praxis, gem)
    assert "0 min" not in text and f"kommt aber schon um {ev.uhr(gem.p)} an" in text
    anderer = ev.praxis_hinweis(s, praxis, A.Optimum(gem.p - 120, 0, praxis.kosten - 100.0, False, False, 0))
    assert "0 min" not in anderer


def test_hinweis_ohne_termingewicht_behauptet_nicht_den_grund():
    s = Scenario(takt=120, c=30, termingew=0.0)
    text = ev.praxis_hinweis(s, A.praxis(s), A.optimum(s))
    assert "keinen Puffer" in text and "vor allem daher" not in text


@pytest.mark.parametrize("name", ["Zweistundentakt, lange Verspätungen", "Schlaf endet erst 7:30"])
def test_presets_ohne_puffer_tragen_den_hinweis(name):
    _, _, (_, text) = _lauf(**C.PRESETS[name])
    assert "keinen Puffer zum Termin" in text


# --- Gleichstände ----------------------------------------------------------------------------------------------------------------------

def test_nah_exakt_gerundet_gleich_und_verschieden():
    gem = _opt(kosten=14.575602822207594)
    exakt = ev.verdict_nah(gem, A.Loesung(348, 0, 14.575602822207594))
    assert "kostet genau gleich viel" in exakt and "kleinste Reserve, dann späteste Ankunft" in exakt and "statt" not in exakt
    knapp = ev.verdict_nah(gem, A.Loesung(348, 0, gem.kosten + 0.001))
    assert "Unterschied unter 0,01" in knapp and "statt" not in knapp
    weit = ev.verdict_nah(gem, A.Loesung(348, 0, gem.kosten + 0.02))
    assert "14,60 statt 14,58" in weit


def test_gegenbeispiel_exakter_gleichstand():
    _, a, _ = _lauf(takt=30, c=0, mu=4, puenkt=80, g=1.95, frueh=0.0, schlaf=0.0, termingew=5.5, schlafende=480)
    assert abs(a.nah.kosten - a.gemeinsam.kosten) < C.TIE_TOL
    assert "genau gleich viel" in ev.verdict_nah(a.gemeinsam, a.nah)


def _z(wert, p, rho=0, gleich=0, rand=False):
    return {"wert": wert, "p": p, "rho": rho, "gleich": gleich, "rand": rand}


def test_sweeps_bei_gleichstand_und_rand():
    _, text = ev.verdict_lage([_z(360, 365, gleich=1), _z(420, 425)], 0.3)
    assert "genau gleich viel" in text and "nicht bei jeder Änderung" in text
    assert "genau gleich viel" not in ev.verdict_lage([_z(360, 365), _z(420, 425)], 0.3)[1]
    _, text = ev.verdict_mu([_z(3, 425, 9), _z(60, 485, 180, gleich=2, rand=True)], 0.05)
    assert "genau gleich viel" in text and "Ende des Rasters, kein Optimum" in text


def test_eine_lage_heisst_nicht_zwischen():
    _, text = ev.verdict_mu([_z(3, 510), _z(60, 510)], 1.5)
    assert "liegt jeweils bei **8:30**" in text and "zwischen" not in text


def test_lage_behauptet_nur_die_geprueften_werte():
    _, text = ev.verdict_lage([_z(360, 425), _z(420, 425)], 0.3)
    assert "Bei den geprüften Werten" in text and "egal wann" not in text
    # Gegenbeispiel: bei 6:15 (nicht geprüft) weicht die Ankunft ab
    s = ev.Settings(takt=120, c=25, mu=11, puenkt=40, g=1.15, frueh=4.0, schlaf=0.5, termingew=4.0)
    alle = ev.sweep(s, "schlafende", C.SCHLAFENDE_OPTIONEN)
    geprueft = [r for r in alle if r["wert"] in C.SCHLAFENDE_SWEEP]
    assert len({r["p"] for r in geprueft}) == 1 and len({r["p"] for r in alle}) == 2


# --- Reservepreis 0 --------------------------------------------------------------------------------------------------------------------

def test_preis_null_in_den_verdikten():
    rows = [_z(3, 425, 180, gleich=1, rand=True), _z(60, 485, 180, gleich=1, rand=True)]
    for fn in (ev.verdict_lage, ev.verdict_mu):
        kind, text = fn(rows, 0.0)
        assert kind == "warning" and text == "Bei Preis 0 haben diese Tabellen keine Aussage: Die Reserve steht am Rasterende."
    _, text = ev.verdict_reserve(0.0, NUR, _opt(rho=180, gleich=1), A.Loesung(425, 0, 40.0))
    assert "kein Optimum" in text and "genau gleich viel; angezeigt ist die späteste" in text


def test_preis_null_zaehlt_gleiche_ankuenfte():
    o = A.optimum(Scenario(g=0.0, puenkt=1.0))       # 7:05 und 8:05 kosten beide genau 10
    assert o.p == 485 and o.gleichstaende == 1


def test_preis_null_verspaetung_hinter_das_fenster_braucht_keine_reserve():
    """Gegenbeispiel: Die Verspätung schiebt die Ankunft hinter 8:30 in günstigere Zeiten; dann ist auch umsonst keine Reserve am günstigsten."""
    s, a, (kind, text) = _lauf(takt=60, c=0, mu=3, puenkt=10, g=0.0, frueh=0.0, schlaf=2.0, termingew=0.0, schlafende=480)
    assert a.gemeinsam.kosten == pytest.approx(a.nur.kosten)                    # gemeinsam nie teurer als nur die Ankunft
    assert (a.gemeinsam.rho, a.gemeinsam.rand_rho) == (0, False)
    assert kind == "info" and "lohnt keine Reserve" in text and "kein Optimum" not in text and "hinter das Planungsfenster" in text
    rows = ev.sweep(s, "mu", C.MU_SWEEP)
    assert any(not r["rand"] for r in rows)
    for fn in (ev.verdict_lage, ev.verdict_mu):
        zeilen = rows if fn is ev.verdict_mu else ev.sweep(s, "schlafende", C.SCHLAFENDE_SWEEP)
        _, sweep_text = fn(zeilen, 0.0)
        ohne = sum(r["rho"] == 0 for r in zeilen)
        assert f"In {ohne} von {len(zeilen)} Zeilen" in sweep_text


def test_preis_null_in_der_app():
    at = AppTest.from_file(APP, default_timeout=300)
    at.run()
    at.sidebar.select_slider(key="g_select").set_value(0.0).run()
    texte = [x.value for x in list(at.info) + list(at.success) + list(at.warning)]
    assert not at.exception
    assert sum("Bei Preis 0 haben diese Tabellen keine Aussage" in t for t in texte) == 2
    assert not any("Die optimale Ankunft liegt" in t or "Die Ankunft bleibt" in t or "Lage des Optimums" in t for t in texte)


# --- Strecke ---------------------------------------------------------------------------------------------------------------------------

def _strecke(opt, hinten, praxis):
    return [{"name": n, "verfehlen": v} for n, v in (("Beste gefundene Verteilung", opt), ("So weit hinten wie möglich", hinten),
                                                      ("Praxisregel (proportional zur Fahrzeit)", praxis))]


def test_gerundet_gleich_ist_kein_vorziehen():
    # 0,06 Punkte Abstand, beide gerundet 12,0 %
    _, text = ev.verdict_strecke(_strecke(0.11955, 0.12044, 0.3), True, 40)
    assert "praktisch nichts" in text and "weiter nach vorn" not in text
    _, text = ev.verdict_strecke(_strecke(0.10, 0.12044, 0.11955), True, 40)
    assert "weiter nach vorn" in text and "schlägt hier sogar" not in text
