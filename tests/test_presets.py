"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen."""

import nza_constants as C
import nza_presets as P
from nza_evaluation import Settings, analysiere


def test_jedes_preset_hat_hilfe_und_alle_schluessel():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_werte_liegen_in_den_grenzen_und_auf_dem_raster():
    for name, preset in C.PRESETS.items():
        for key, state_key in P.PRESET_KEYS.items():
            spec = P.SETTING_SPECS[state_key]
            assert P.einrasten(spec, preset[key]) == preset[key], (name, key)


def test_standard_preset_gleich_standardeinstellungen():
    assert Settings(**C.PRESETS["Stundentakt, kurze Verspätungen (Standard)"]) == Settings()


def test_setting_specs_decken_jeden_preset_schluessel():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_presets_unterscheiden_sich_im_ergebnis():
    ergebnisse = {(analysiere(Settings(**p)).gemeinsam.p, analysiere(Settings(**p)).gemeinsam.rho) for p in C.PRESETS.values()}
    assert len(ergebnisse) == len(C.PRESETS)
