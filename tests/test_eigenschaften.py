"""Eigenschaften und Zweige: Monotonie, Anschlusslage, Randlagen; jede Regel weicht auf mindestens einer Instanz ab."""

from dataclasses import replace

import numpy as np
import pytest

import nza_algorithm as A
import nza_constants as C
from nza_evaluation import Settings, analysiere
from nza_scenario import Scenario
from nza_rng import SplitMix64, splitmix_block, uniform_block


def _raster():
    return [Scenario(takt=t, c=c, mu=float(mu), g=g) for t in (60, 120) for c in (0, 25, 50) for mu in (5, 20, 60) for g in (0.1, 0.3, 1.0)]


def test_kosten_nehmen_mit_dem_reservepreis_zu_bei_fester_wahl():
    for p, rho in ((425, 10), (400, 60)):
        werte = [A.erwartung(p, rho, Scenario(g=g)) for g in (0.0, 0.3, 0.6, 1.2)]
        assert werte == sorted(werte) and werte[0] < werte[-1]


def test_reserve_faellt_nicht_mit_laengeren_verspaetungen():
    for takt in C.TAKT_OPTIONEN:
        rhos = [A.optimum(Scenario(takt=takt, mu=float(mu))).rho for mu in (3, 5, 10, 20, 40, 60)]
        assert rhos == sorted(rhos) and rhos[0] < rhos[-1], takt


def test_ankunft_genau_mindestumsteigezeit_vor_abfahrt_wenn_reserve_lohnt():
    n = 0
    for s in _raster():
        o = A.optimum(s)
        if o.rho > 0:
            assert A.abfahrt(o.p, s.takt, s.c) - o.p == C.MT, (s, o)
            n += 1
    assert n >= 30


def test_optimum_ist_nie_schlechter_als_die_beiden_anderen_regeln():
    for s in _raster():
        o, nur, praxis = A.optimum(s), A.nur_ankunft(s), A.praxis(s)
        assert o.kosten <= nur.kosten + 1e-9 <= praxis.kosten + 1e-9 or o.kosten <= praxis.kosten + 1e-9, s
        assert o.kosten <= nur.kosten + 1e-9, s


def test_lage_des_anschlusses_aendert_die_kosten():
    """Schutz gegen das Gleichstand-Artefakt der ersten Vormessung (ohne Tageszeit-Posten waren die Kosten für jedes c gleich)."""
    kosten = [A.optimum(Scenario(mu=20.0, c=c)).kosten for c in range(0, 60, 10)]
    assert max(kosten) - min(kosten) > 1.0


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_kein_preset_liegt_am_rand_des_rasters_oder_hat_gleichstaende(name):
    a = analysiere(Settings(**C.PRESETS[name]))
    assert not a.gemeinsam.rand_rho and not a.gemeinsam.rand_p
    assert a.gemeinsam.gleichstaende == 0


def test_langer_zweistundentakt_braucht_das_raster_bis_180():
    """Befund der Prüfung: mit einem Raster bis 60 entstünde bei T = 120 und langen Verspätungen eine falsche Lage."""
    s = Scenario(takt=120, mu=40.0)
    voll = A.optimum(s)
    kurz = A.optimum(s, rho_max=60)
    assert voll.p == 485 and voll.rho > 60
    assert kurz.p == 365 and kurz.kosten > voll.kosten + 1


def test_jede_regel_weicht_auf_einer_instanz_ab():
    s = Scenario()
    o, nur, praxis = A.optimum(s), A.nur_ankunft(s), A.praxis(s)
    assert len({(praxis.p, 0), (nur.p, 0), (o.p, o.rho)}) == 3
    assert praxis.kosten > nur.kosten > o.kosten + 1


def test_reserve_ist_teuer_gemeinsam_gleich_nur_ankunft():
    s = Scenario(g=1.0, mu=20.0)
    o, nur = A.optimum(s), A.nur_ankunft(s)
    assert o.rho == 0 and o.p == nur.p and o.kosten == pytest.approx(nur.kosten)


def test_zufall_block_gleich_einzelaufrufen():
    r = SplitMix64(4711)
    assert [r.next() for _ in range(50)] == splitmix_block(4711, 50).tolist()
    r = SplitMix64(12)
    assert [r.uniform() for _ in range(20)] == pytest.approx(uniform_block(12, 20).tolist(), rel=0)
    assert np.all((uniform_block(3, 1000) >= 0) & (uniform_block(3, 1000) < 1))


def test_einstellungen_wirken_auf_das_szenario():
    s = Settings(takt=120, c=5, mu=7, puenkt=80, g=0.5, frueh=1.0, schlaf=1.0, termingew=2.0, schlafende=450).szenario()
    assert (s.takt, s.c, s.mu, s.puenkt, s.g, s.frueh, s.schlaf, s.termingew, s.schlafende) == (120, 5, 7.0, 0.8, 0.5, 1.0, 1.0, 2.0, 450)


def test_jeder_regler_wirkt():
    """Kein toter Regler: jede Einstellung ändert an mindestens einer Stelle die Kosten einer der Regeln."""
    base = analysiere(Settings())
    for feld, wert in (("takt", 30), ("c", 40), ("mu", 30), ("puenkt", 80), ("g", 0.8), ("schlaf", 2.0), ("termingew", 0.0), ("schlafende", 360)):
        andere = analysiere(replace(Settings(), **{feld: wert}))
        assert (andere.praxis, andere.nur, andere.gemeinsam) != (base.praxis, base.nur, base.gemeinsam), feld


def test_fruehgewicht_aendert_die_beste_ankunft_nur_in_randfaellen():
    s = Scenario(takt=120, mu=40.0)
    assert A.nur_ankunft(s).p == 360 and A.nur_ankunft(replace(s, frueh=0.0)).p < 360


def test_ohne_schlafposten_sind_zwei_ankuenfte_fast_gleich():
    """Ehrlichkeit: die Lage entscheidet hier eine Differenz von Hundertsteln; der Hinweis muss erscheinen."""
    s = Scenario(schlaf=0.0)
    o = A.optimum(s)
    nah = A.fast_gleich_gut(s, o)
    assert o.p == 365 and nah is not None and nah.p == 425 and 0 < nah.kosten - o.kosten < 0.05
    assert A.fast_gleich_gut(Scenario(), A.optimum(Scenario())) is None


def test_optimum_ab_sechs_bleibt_bei_hoeherem_fruehgewicht():
    """Hilfetext des Reglers: Liegt die optimale Ankunft ab 6:00, bleibt sie bei höherem Wert dieselbe."""
    n = 0
    for s in _raster():
        o = A.optimum(replace(s, frueh=0.0))
        if o.p < C.FRUEH_GRENZE:
            continue
        for frueh in (C.FRUEH_STEP, C.FRUEH_MAX):
            hoeher = A.optimum(replace(s, frueh=frueh))
            assert (hoeher.p, hoeher.rho) == (o.p, o.rho), (s, frueh)
        n += 1
    assert n > 0


def test_fruehgewicht_wirkt_vor_sechs():
    s = Scenario(schlafende=360, frueh=0.0)
    assert A.kosten(350, replace(s, frueh=4.0)) - A.kosten(350, s) == 40
