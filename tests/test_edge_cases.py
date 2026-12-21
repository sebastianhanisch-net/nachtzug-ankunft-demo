"""Randfälle an den Reglergrenzen und entartete Eingaben (DEMO-PLAYBOOK §12)."""

import os
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
from streamlit.testing.v1 import AppTest

import nza_algorithm as A
import nza_constants as C
import nza_presets as P
import nza_strecke as S
from nza_evaluation import Settings, analysiere, sweep
from nza_pdf_export import pdf_bytes
from nza_scenario import Scenario, pmf

APP = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def test_alle_puenktlich_braucht_keine_reserve():
    s = Scenario(puenkt=1.0)
    o = A.optimum(s)
    # ohne Verspätung kosten 7:05 und 8:05 beide genau 10 (8:05 reicht gerade zum Termin): ein echter Gleichstand, gemeldet
    assert o.rho == 0 and o.kosten == 10 and o.gleichstaende == 1
    assert A.erwartung(425, 0, s) == A.erwartung(485, 0, s) == 10


def test_keine_gewichte_und_kein_preis():
    s = Scenario(frueh=0.0, schlaf=0.0, termingew=0.0, g=0.0, puenkt=1.0)
    o = A.optimum(s)
    assert o.rho == C.RHO_MAX and o.rand_rho and o.kosten == 10
    assert A.fast_gleich_gut(s, o) is None


def test_mu_minimum_und_maximum_summieren_zu_eins():
    for mu in (C.MU_MIN, C.MU_MAX):
        p = pmf(float(mu), 0.1)
        assert p.sum() == pytest.approx(1.0) and np.all(p >= 0)


def test_extreme_einstellungen_laufen_durch():
    for s in (Settings(takt=120, c=55, mu=60, puenkt=10, g=0.0, frueh=4.0, schlaf=2.0, termingew=6.0, schlafende=480, rho=180),
              Settings(takt=30, c=0, mu=3, puenkt=90, g=2.0, frueh=0.0, schlaf=0.0, termingew=0.0, schlafende=360)):
        a = analysiere(s)
        assert np.isfinite(a.gemeinsam.kosten) and a.gemeinsam.kosten <= a.nur.kosten + 1e-9
        assert sweep(s, "schlafende", C.SCHLAFENDE_SWEEP)


def test_strecke_an_den_reglergrenzen():
    for s in (S.Strecke(budget=60, cap_pct=10, slot_h=0, slot_z=60, sperr_m=0, sperr_l=90, tol=5),
              S.Strecke(budget=20, cap_pct=40, slot_h=45, slot_z=0, sperr_m=60, sperr_l=0, tol=60)):
        rows = S.strategien(s)
        assert all(0.0 <= r["verfehlen"] <= 1.0 for r in rows)


def test_alle_regler_auf_minimum_und_auf_maximum():
    for rand in ("lo", "hi"):
        at = AppTest.from_file(APP, default_timeout=TIMEOUT)
        at.run()
        for key, spec in P.SETTING_SPECS.items():
            wert = getattr(spec, rand)
            at.session_state[key] = wert
        at.run()
        assert not at.exception, (rand, [str(e) for e in at.exception])


def test_permalink_rastet_ein_und_begrenzt():
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    for k, v in {"takt": "90", "c": "99", "g": "0.32", "p": "-5", "ende": "1000", "mu": "abc", "rho": "nan"}.items():
        at.query_params[k] = v
    at.run()
    assert not at.exception
    assert at.session_state["takt_select"] in (60, 120)
    assert at.session_state["c_slider"] == C.C_MAX
    assert at.session_state["g_select"] == 0.3
    assert at.session_state["puenkt_slider"] == C.PUENKT_MIN
    assert at.session_state["ende_select"] == C.SCHLAFENDE_OPTIONEN[-1]
    assert at.session_state["mu_slider"] == C.DEFAULT_MU and at.session_state["rho_slider"] == 0


def test_app_ohne_klippen_und_praxis_ausserhalb():
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.run()
    at.toggle(key="s_slot").set_value(False)
    at.toggle(key="s_sperr").set_value(False).run()
    assert not at.exception and any("Ohne Klippen" in s.value for s in at.success)
    at.sidebar.select_slider(key="takt_select").set_value(120)
    at.sidebar.select_slider(key="ende_select").set_value(480)
    at.sidebar.slider(key="c_slider").set_value(55).run()
    assert not at.exception
    assert any("außerhalb des Planungsfensters" in i.value for i in at.info)


def test_reserve_preis_null_wird_offen_gezeigt():
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.run()
    at.sidebar.select_slider(key="g_select").set_value(0.0).run()
    assert not at.exception and any("kein Optimum" in w.value for w in at.warning)


def test_pdf_knopf():
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.run()
    at.button(key="pdf_start").click().run()
    assert not at.exception
    assert replace(Settings()) == at.session_state["pdf_done"]


def test_pdf_fuer_randlage_und_fast_gleichstand():
    for s in (Settings(g=0.0), Settings(schlaf=0.0), Settings(takt=120, c=55, mu=60, g=0.05, schlafende=480)):
        assert pdf_bytes(s, analysiere(s)).startswith(b"%PDF")
