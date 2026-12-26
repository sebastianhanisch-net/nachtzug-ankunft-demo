"""Jede Zahl der README wird hier mit dem Code der Demo nachgerechnet; der Annahmentext steht in App und README gleich."""

from pathlib import Path

import numpy as np
import pytest

import nza_algorithm as A
import nza_constants as C
import nza_strecke as S
from nza_evaluation import Settings, analysiere, kurve, prozent_weniger, sweep, uhr
from nza_scenario import Scenario, pmf

README = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")


def _r(x, n=1):
    return round(x, n)


def _praxis(**kw):
    return A.praxis(Scenario(**kw))


def test_annahmen_in_app_und_readme_gleich():
    assert C.ANNAHMEN_MARKDOWN.strip() in README


def test_voreinstellung_ist_die_beschriebene():
    s = Settings()
    assert (s.takt, s.c, s.puenkt, s.mu, s.g, s.frueh, s.schlaf, s.schlafende, s.termingew) == (60, 15, 50, 10, 0.3, 2.0, 0.5, 420, 3.0)
    assert C.MT == 10 and C.FAHRT_WEITER == 45 and C.TERMIN == 540 and C.RHO_MAX == 180 and C.SCHLAFBEDARF_H == 7.5


def test_saegezahn():
    ps, w = kurve(Settings(), 0)
    by = dict(zip(ps.tolist(), w.tolist()))
    assert [_r(by[p]) for p in (415, 425, 426, 461, 485, 486)] == [27.0, 35.2, 64.2, 38.6, 125.2, 244.2]
    tal = min(range(436, 481), key=lambda p: by[p])
    assert uhr(tal) == "7:41"
    assert all(by[p + 1] < by[p] for p in range(426, 461)) and all(by[p + 1] > by[p] for p in range(461, 485))   # erst fallend, dann steigend


def test_standardfall():
    a = analysiere(Settings())
    assert (uhr(a.praxis.p), uhr(a.nur.p), uhr(a.gemeinsam.p), a.gemeinsam.rho) == ("7:05", "6:57", "7:05", 21)
    assert [_r(a.praxis.kosten), _r(a.nur.kosten), _r(a.gemeinsam.kosten)] == [35.2, 26.8, 19.1]
    assert _r(prozent_weniger(a.gemeinsam.kosten, a.nur.kosten)) == 29.0
    assert _r(prozent_weniger(a.gemeinsam.kosten, a.praxis.kosten)) == 45.9


def test_laengere_verspaetungen():
    rows = sweep(Settings(), "mu", C.MU_SWEEP)
    assert [uhr(r["p"]) for r in rows] == ["7:05"] * 6
    assert [r["rho"] for r in rows] == [9, 14, 21, 29, 51, 80]
    spar = []
    for mu in C.MU_SWEEP:
        a = analysiere(Settings(mu=mu))
        spar.append(prozent_weniger(a.gemeinsam.kosten, a.nur.kosten))
    assert _r(min(spar)) == 19.5 and _r(max(spar)) == 29.0
    assert _r(min(spar[:5])) == 22.7          # μ 3 bis 40: die Spanne 22,7 bis 29,0 %


def test_ersparnis_und_preisschwelle_ueber_alle_mittelwerte_bis_40():
    spar = []
    for mu in range(3, 41):
        s = Scenario(mu=float(mu))
        nur, gem = A.nur_ankunft(s), A.optimum(s)
        assert gem.p == 425
        spar.append(prozent_weniger(gem.kosten, nur.kosten))
        assert A.optimum(Scenario(mu=float(mu), g=0.75)).rho > 0, mu
        assert A.optimum(Scenario(mu=float(mu), g=0.9)).rho == 0, mu
    assert (_r(min(spar)), _r(max(spar))) == (22.7, 29.4)


def test_zweistundentakt_bei_jedem_mittelwert_ab_5():
    assert {A.optimum(Scenario(takt=120, mu=float(mu))).p for mu in range(5, 61)} == {485}


def test_hilfetexte_der_presets():
    r = {name: analysiere(Settings(**p)) for name, p in C.PRESETS.items()}
    std, lang, teuer, spaet = r.values()
    assert (std.gemeinsam.rho, lang.gemeinsam.rho) == (21, 117)              # „die Reserve wird viel größer“
    assert C.PRESETS["Reserve ist teuer"]["g"] == 1.0 and teuer.gemeinsam.rho == 0 and teuer.gemeinsam.p == 418   # „weicht aus“ (6:58)
    assert spaet.gemeinsam.p - std.gemeinsam.p == 60                          # „um eine Taktperiode“


def test_raster_von_540_faellen():
    faelle, treffer, rest, schlechter = 0, 0, [], 0
    verschieden = {}
    for takt in C.TAKT_OPTIONEN:
        for c in range(0, 60, 5):
            for mu in (3, 10, 20, 40, 60):
                for g in (0.1, 0.3, 0.6):
                    s = Scenario(takt=takt, c=c, mu=float(mu), g=g)
                    o = A.optimum(s)
                    faelle += 1
                    verschieden[(takt, c % takt, mu, g)] = A.abfahrt(o.p, takt, c) - o.p == C.MT
                    if A.abfahrt(o.p, takt, c) - o.p == C.MT:
                        treffer += 1
                    else:
                        rest.append((takt, g, o.rho, A.abfahrt(o.p, takt, c) - o.p > C.MT))
                    schlechter += o.kosten > A.praxis(s).kosten + 1e-9
    assert (faelle, treffer, len(rest), schlechter) == (540, 532, 8, 0)
    assert (len(verschieden), len(verschieden) - sum(verschieden.values())) == (450, 4)   # Takt 30: Abfahrtsminute c und c + 30 sind gleich
    assert set(rest) == {(30, 0.6, 0, True)}


def test_schlafende():
    rows = sweep(Settings(), "schlafende", C.SCHLAFENDE_SWEEP)
    assert [(uhr(r["wert"]), uhr(r["p"])) for r in rows] == [("6:00", "6:05"), ("6:30", "7:05"), ("7:00", "7:05"), ("7:30", "8:05"), ("8:00", "8:05")]


def test_fast_gleichstand_ohne_schlafposten():
    a = analysiere(Settings(schlaf=0.0))
    assert uhr(a.gemeinsam.p) == "6:05" and uhr(a.nah.p) == "7:05"
    assert (_r(a.gemeinsam.kosten, 2), _r(a.nah.kosten, 2)) == (19.04, 19.06)


def test_praxisregel_bei_spaetem_schlafende():
    p = _praxis(schlafende=450)
    assert uhr(p.p) == "8:05" and _r(p.kosten) == 125.2
    assert A.abfahrt(p.p, 60, 15) + C.FAHRT_WEITER == C.TERMIN


def test_reservepreis():
    rows = sweep(Settings(), "g", (0.1, 0.3, 0.6, 0.8, 1.0))
    assert [r["rho"] for r in rows] == [31, 21, 14, 5, 0]


@pytest.mark.parametrize("mu, grenze", [(3, 0.8), (10, 0.85), (20, 0.75), (40, 0.75), (60, 0.45)])
def test_groesster_preis_mit_reserve(mu, grenze):
    mit = [g for g in C.G_OPTIONEN if A.optimum(Scenario(mu=float(mu), g=g)).rho > 0]
    assert max(mit) == pytest.approx(grenze)


def test_puenktlichkeit():
    werte = []
    for p0 in (20, 50, 80):
        a = analysiere(Settings(mu=20, puenkt=p0))
        werte.append(_r(prozent_weniger(a.gemeinsam.kosten, a.nur.kosten)))
    assert werte == [26.8, 24.6, 5.7]


def test_zweistundentakt():
    out = [A.optimum(Scenario(takt=120, mu=float(mu))) for mu in (5, 10, 20, 40, 60)]
    assert [uhr(o.p) for o in out] == ["8:05"] * 5
    assert [o.rho for o in out] == [23, 42, 72, 117, 156]
    praxis = [A.praxis(Scenario(takt=120, mu=float(mu))).kosten for mu in (5, 10, 20, 40, 60)]
    assert 240 <= min(praxis) < 241 and 256.5 < max(praxis) < 257
    assert uhr(A.optimum(Scenario(takt=120, mu=40.0), rho_max=60).p) == "6:05"


def test_lage_des_anschlusses():
    out = [A.optimum(Scenario(mu=20.0, c=c)) for c in range(0, 60, 10)]
    assert (uhr(out[0].p), uhr(out[-1].p)) == ("6:50", "7:40")
    kosten = [o.kosten for o in out]
    assert _r(min(kosten)) == 24.5 and _r(max(kosten)) == 31.0


def test_reserve_ohne_preis():
    o = A.optimum(Scenario(g=0.0))
    assert o.rho == 180 and o.rand_rho
    s = Scenario(c=0, mu=3.0, puenkt=0.1, g=0.0, frueh=0.0, schlaf=2.0, termingew=0.0, schlafende=480)   # Gegenbeispiel der README
    o = A.optimum(s)
    assert (o.rho, o.rand_rho, _r(o.kosten)) == (0, False, 27.3)
    assert _r(float(A.tabelle(s, A.fenster(), np.array([180])).min())) == 30.0
    # „allein reicht das nicht immer“: hinter dem Fenster ist es günstiger (10 statt 15), trotzdem steht die Reserve am Rasterende
    s = Scenario(takt=120, c=45, mu=53.0, puenkt=0.6, g=0.0, frueh=2.0, schlaf=2.0, termingew=0.0, schlafende=405)
    assert (A.kosten(A.fenster(), s).min(), A.kosten(np.arange(C.P_MAX + 1, C.P_MAX + 200), s).min()) == (15.0, 10.0)
    assert A.optimum(s).rand_rho


def _by(s):
    return {r["name"]: r for r in S.strategien(s)}


def test_strecke_ohne_klippen():
    by = _by(S.Strecke(slot=False, sperr=False))
    assert _r(100 * by["So weit hinten wie möglich"]["verfehlen"]) == 3.3
    assert _r(100 * by["Praxisregel (proportional zur Fahrzeit)"]["verfehlen"]) == 7.8


def test_strecke_mit_beiden_klippen():
    s = S.Strecke()
    assert (s.budget, s.cap_pct, s.slot_h, s.slot_z, s.sperr_m, s.sperr_l, s.tol) == (40, 15, 10, 30, 15, 60, 15)
    by = _by(s)
    erwartet = {"Keine Reserve": 58.3, "Praxisregel (proportional zur Fahrzeit)": 27.6, "So weit hinten wie möglich": 35.4, "Beste gefundene Verteilung": 18.4}
    assert {n: _r(100 * by[n]["verfehlen"]) for n in erwartet} == erwartet
    assert by["Beste gefundene Verteilung"]["schwerpunkt"] < by["So weit hinten wie möglich"]["schwerpunkt"]


def test_strecke_36_einstellungen():
    vorn = besser = praxis_schlaegt = 0
    ohne_wahl = []
    for cap in (10, 15, 25, 40):
        for budget in (20, 40, 60):
            for slot, sperr in ((True, False), (False, True), (True, True)):
                by = _by(S.Strecke(budget=budget, cap_pct=cap, slot=slot, sperr=sperr))
                opt, hinten = by["Beste gefundene Verteilung"], by["So weit hinten wie möglich"]
                weiter_vorn = opt["schwerpunkt"] < hinten["schwerpunkt"] - 1e-9
                gewinn = opt["verfehlen"] < hinten["verfehlen"] - 1e-9
                vorn += weiter_vorn
                besser += gewinn
                praxis_schlaegt += by["Praxisregel (proportional zur Fahrzeit)"]["verfehlen"] < hinten["verfehlen"]
                if not gewinn:
                    ohne_wahl.append((budget, cap, sum(S.aufholgrenzen(cap))))
    assert (vorn, besser, praxis_schlaegt) == (33, 33, 29)
    assert ohne_wahl == [(60, 10, 60)] * 3


def test_werte_des_streckenmodells_im_annahmentext():
    text = C.ANNAHMEN_MARKDOWN
    assert ", ".join(str(x) for x in C.FAHRZEIT) + " min" in text
    assert f"Wahrscheinlichkeit {round(100 * C.P_STOER)} %, dann im Mittel {C.MU_STOER:.0f} min" in text
    assert f"(A5 bis A7) {round(100 * C.P_BAU)} % und {C.MU_BAU:.0f} min" in text
    assert [k + 1 for k in C.BAUSTELLE] == [5, 6, 7]
    (p4, m4), (p8, m8) = C.WECHSEL[3], C.WECHSEL[7]
    assert sorted(C.WECHSEL) == [3, 7] and (p4, m4) == (p8, m8)
    assert f"nach A4 und A8 zusätzlich {round(100 * p4)} % und {m4:.0f} min" in text


def test_mu_ist_das_mittel_der_verspaeteten_fahrten():
    """Der Annahmentext sagt: mindestens 1 Minute, geometrisch verteilt mit dem eingestellten Mittel."""
    for mu in (3, 10, 60):
        p = pmf(float(mu), 0.5)
        spaet = p[1:]
        assert float((np.arange(1, len(p)) * spaet).sum() / spaet.sum()) == pytest.approx(mu, rel=1e-4)
    assert "sonst mindestens 1 Minute, geometrisch verteilt mit dem eingestellten Mittel" in C.ANNAHMEN_MARKDOWN
