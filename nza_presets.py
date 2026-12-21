"""Permalink (Begrenzen, Einrasten), Presets und Zufalls-Seed-Button (Standardmuster aus dem Demo-Portfolio)."""

import random
from dataclasses import dataclass

import streamlit as st

import nza_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: float | None = None
    hi: float | None = None
    step: float | None = None          # Regler mit Schrittweite: URL-Werte rasten auf lo + k * step ein
    options: tuple | None = None       # Auswahlregler: URL-Werte rasten auf den nächsten Eintrag ein


def _spec(url, caster, default, lo, hi, step=None, options=None):
    return SettingSpec(url, caster, default, lo, hi, step, options)


SETTING_SPECS = {
    "takt_select": _spec("takt", int, C.DEFAULT_TAKT, C.TAKT_OPTIONEN[0], C.TAKT_OPTIONEN[-1], options=C.TAKT_OPTIONEN),
    "c_slider": _spec("c", int, C.DEFAULT_C, C.C_MIN, C.C_MAX, step=C.C_STEP),
    "mu_slider": _spec("mu", int, C.DEFAULT_MU, C.MU_MIN, C.MU_MAX, step=1),
    "puenkt_slider": _spec("p", int, C.DEFAULT_PUENKT, C.PUENKT_MIN, C.PUENKT_MAX, step=C.PUENKT_STEP),
    "g_select": _spec("g", float, C.DEFAULT_G, C.G_OPTIONEN[0], C.G_OPTIONEN[-1], options=C.G_OPTIONEN),
    "frueh_slider": _spec("frueh", float, C.DEFAULT_FRUEH, C.FRUEH_MIN, C.FRUEH_MAX, step=C.FRUEH_STEP),
    "schlaf_slider": _spec("schlaf", float, C.DEFAULT_SCHLAF, C.SCHLAF_MIN, C.SCHLAF_MAX, step=C.SCHLAF_STEP),
    "termin_slider": _spec("termin", float, C.DEFAULT_TERMINGEW, C.TERMINGEW_MIN, C.TERMINGEW_MAX, step=C.TERMINGEW_STEP),
    "ende_select": _spec("ende", int, C.SCHLAFENDE_DEFAULT, C.SCHLAFENDE_OPTIONEN[0], C.SCHLAFENDE_OPTIONEN[-1], options=C.SCHLAFENDE_OPTIONEN),
    "rho_slider": _spec("rho", int, 0, 0, C.RHO_MAX, step=C.RHO_VIEW_STEP),
    "seed_input": _spec("seed", int, C.DEFAULT_SEED, 0, C.SEED_MAX, step=1),
}
PRESET_KEYS = {
    "takt": "takt_select", "c": "c_slider", "mu": "mu_slider", "puenkt": "puenkt_slider", "g": "g_select", "frueh": "frueh_slider",
    "schlaf": "schlaf_slider", "termingew": "termin_slider", "schlafende": "ende_select", "rho": "rho_slider", "seed": "seed_input",
}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def einrasten(spec: SettingSpec, value):
    """Wert auf Grenzen, Schrittweite bzw. Auswahlliste bringen."""
    if spec.options is not None:
        return min(spec.options, key=lambda o: abs(o - value))
    value = min(max(value, spec.lo), spec.hi)
    if spec.step:
        value = spec.lo + round((value - spec.lo) / spec.step) * spec.step
    return spec.caster(value)


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf die Reglergrenzen begrenzt."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            try:
                value = float(qp[spec.url_param])
                if value != value or value in (float("inf"), float("-inf")):
                    continue
            except (ValueError, TypeError):
                continue
            st.session_state[state_key] = einrasten(spec, value)
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def apply_preset(name):
    """Setzt JEDEN Regler: ein Preset ohne Eintrag für einen Regler meint dessen Standardwert (wie `aktives_preset`)."""
    for key, state_key in PRESET_KEYS.items():
        st.session_state[state_key] = C.PRESETS[name].get(key, SETTING_SPECS[state_key].default)


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None (zustandslos)."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(
            st.session_state.get(state_key, spec.default) == preset.get(preset_key_of.get(state_key), spec.default)
            for state_key, spec in SETTING_SPECS.items()
        ):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def randomize_seed():
    st.session_state["seed_input"] = random.randint(0, C.SEED_MAX)
