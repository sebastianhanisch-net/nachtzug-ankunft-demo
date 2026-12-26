"""Nachtzug: Wann soll er ankommen? - interaktive Fall-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Planankunft gegen Fahrzeitreserve gegen Anschluss im Takt (Tab 1) und die Verteilung der Reserve auf der Strecke (Tab 2).
Alle Parameter sind Annahmen. Lauffähig mit: streamlit run app.py
"""

# pandas vollständig laden, bevor gezeichnet wird: beim Kaltstart mit zwei gleichzeitigen Sitzungen sah plotly sonst ein halb geladenes Modul.
import pandas  # noqa: F401
import streamlit as st

import nza_algorithm as A
import nza_constants as C
import nza_strecke as S
from nza_evaluation import (
    Settings,
    analysiere,
    delta_text,
    karte,
    kurve,
    praxis_hinweis,
    sweep,
    uhr,
    verdict_lage,
    verdict_mu,
    verdict_nah,
    verdict_reserve,
    verdict_strecke,
    verdict_zahn,
    zahl,
)
from nza_layout import dunkles_design, kopf_css
from nza_pdf_export import pdf_bytes
from nza_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)
from nza_scenario import mean_delay
from nza_sim import simuliere
from nza_visualization import build_karte, build_saegezahn, build_strecke

st.set_page_config(page_title="Nachtzug – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _analyse(settings):
    return analysiere(settings)


@st.cache_data(show_spinner=False)
def _kurve(settings, rho, hi):
    return kurve(settings, rho, hi)


@st.cache_data(show_spinner=False)
def _karte(settings):
    return karte(settings)


@st.cache_data(show_spinner=False)
def _sweep(settings, feld, werte):
    return sweep(settings, feld, werte)


@st.cache_data(show_spinner=False)
def _probe(settings, p, rho):
    return simuliere(p, rho, settings.szenario(), settings.seed)


@st.cache_data(show_spinner=False)
def _strategien(strecke):
    return S.strategien(strecke)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in nza_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🚆 Nachtzug: Wann soll er ankommen?")
st.markdown(
    """
Ein Nachtzug soll **nicht zu früh** ankommen (die Fahrgäste schlafen noch), **nicht zu spät** (Termin) und dabei einen **Anschluss im Takt** erreichen.
Diese Demo rechnet, welche **planmäßige Ankunft** und wie viel **Fahrzeitreserve** dafür am wenigsten kosten, und zeigt im zweiten Tab, **wo** auf der Strecke die Reserve liegen sollte.
Alle Zahlen beruhen auf **Annahmen**, nicht auf Messungen. Weiter unten stehen der **Methodenvergleich**, die **Formeln** und die **Annahmen und Grenzen**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/nachtzug-ankunft-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Ein Nachtzug soll nicht zu früh ankommen, weil die Fahrgäste noch schlafen, und nicht zu spät, weil sie Termine haben. Am Umsteigebahnhof fährt der Anschlusszug nur in festen Abständen. Kommt der Nachtzug knapp vor einer Abfahrt an, ist die Wartezeit klein, doch schon eine kleine Verspätung kann den Anschluss kosten. Dagegen hilft Luft im Fahrplan, die **Fahrzeitreserve**: Der Zug fährt früher ab und kann Verspätung aufholen. Diese Demo sucht Ankunftszeit und Reserve gemeinsam. Der zweite Tab fragt in einem eigenen Modell, auf welchem Stück der Strecke eine feste Reserve liegen sollte. Alle Zeiten, Verspätungen und Gewichte sind angenommen. Die Demo zeigt Zusammenhänge und ist kein Fahrplan.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/nachtzug-ankunft-erklaert.html)
        """
    )
# erklaerseite:einfach:end

st.caption("🔗 Die Adresszeile oben spiegelt die Einstellungen der Seitenleiste wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Anschluss am Knoten**")
    takt = st.select_slider("Takt der Anschlusszüge (min)", options=list(C.TAKT_OPTIONEN), key="takt_select")
    c = st.slider("Abfahrtsminute des Anschlusses", *bounds("c_slider"), step=C.C_STEP, key="c_slider",
                  help="Die Anschlusszüge fahren bei dieser Minute, dann im Takt weiter. 15 bei Stundentakt heißt: 6:15, 7:15, 8:15.")
    st.markdown("**Verspätung (Annahme)**")
    puenkt = st.slider("Anteil pünktlicher Fahrten (%)", *bounds("puenkt_slider"), step=C.PUENKT_STEP, key="puenkt_slider")
    mu = st.slider("Mittlere Verspätung der übrigen Fahrten (min)", *bounds("mu_slider"), key="mu_slider", help="Je größer, desto länger können die Verspätungen werden.")
    st.markdown("**Gewichte (Annahmen, in Warteminuten)**")
    g = st.select_slider("Preis einer Reserveminute", options=list(C.G_OPTIONEN), key="g_select", format_func=lambda v: zahl(v, 2),
                         help="Eine Reserveminute verlängert den Fahrplan (Abfahrt früher). 1,00 = so teuer wie eine Minute Warten am Knoten.")
    frueh = st.slider("Früh ankommen (vor 6:00), je Minute", *bounds("frueh_slider"), step=C.FRUEH_STEP, key="frueh_slider", format="%.1f",
                      help="Wirkt nur auf Ankünfte vor 6:00: In der Kurve links sichtbar. Liegt die optimale Ankunft ab 6:00, bleibt sie bei höherem Wert dieselbe.")
    ende = st.select_slider("Schlaf endet um", options=list(C.SCHLAFENDE_OPTIONEN), key="ende_select", format_func=uhr,
                            help="Bis zu dieser Uhrzeit zählt jede frühere Ankunft als verlorener Schlaf.")
    schlaf = st.slider("Verlorener Schlaf, je Minute", *bounds("schlaf_slider"), step=C.SCHLAF_STEP, key="schlaf_slider", format="%.2f")
    termin = st.slider("Verspätung zum Termin (9:00), je Minute", *bounds("termin_slider"), step=C.TERMINGEW_STEP, key="termin_slider", format="%.1f")
    st.markdown("**Diagramm**")
    rho_view = st.slider("Eigene Reserve für eine Vergleichskurve (min)", *bounds("rho_slider"), step=C.RHO_VIEW_STEP, key="rho_slider")
    st.markdown("**Simulationsprobe**")
    seed = st.number_input("Zufalls-Seed der Simulation", *bounds("seed_input"), key="seed_input", step=1)
    st.button("🎲 Neue Simulationsprobe", width="stretch", on_click=randomize_seed)

sync_query_params({
    "takt_select": int(takt), "c_slider": int(c), "mu_slider": int(mu), "puenkt_slider": int(puenkt), "g_select": float(g),
    "frueh_slider": float(frueh), "schlaf_slider": float(schlaf), "termin_slider": float(termin), "ende_select": int(ende),
    "rho_slider": int(rho_view), "seed_input": int(seed),
})

settings = Settings(takt=int(takt), c=int(c), mu=int(mu), puenkt=int(puenkt), g=float(g), frueh=float(frueh), schlaf=float(schlaf),
                    termingew=float(termin), schlafende=int(ende), rho=int(rho_view), seed=int(seed))
a = _analyse(settings)
praxis, nur, gem = a.praxis, a.nur, a.gemeinsam

tab_wann, tab_wo = st.tabs(["🕖 Wann soll er ankommen?", "🚆 Wo im Zug?"])

# ================================================================================================ Tab 1: Wann ankommen?
with tab_wann:
    st.markdown("## 🎯 Ergebnis")
    m1, m2, m3 = st.columns(3)
    m1.metric("Praxisregel", zahl(praxis.kosten), delta=f"Ankunft {uhr(praxis.p)}, Reserve 0 min", delta_color="off")
    for spalte, name, wert in ((m2, "Nur Ankunft optimiert", nur.kosten), (m3, "Ankunft und Reserve", gem.kosten)):
        text_d, farbe_d = delta_text(wert - praxis.kosten)
        spalte.metric(name, zahl(wert), delta=text_d, delta_color=farbe_d)
    st.caption(
        f"Erwartete Kosten je Fahrgast in Warteminuten. Ankunft nur optimiert: {uhr(nur.p)} ohne Reserve. Gemeinsam optimiert: "
        f"Ankunft **{uhr(gem.p)}** mit **{gem.rho} min** Reserve. Praxisregel: Mindestumsteigezeit vor der ersten Abfahrt nach dem Schlaf-Ende, keine Reserve. "
        f"Mittlere Verspätung im Modell: {zahl(mean_delay(mu, puenkt / 100))} min."
    )
    hinweis = praxis_hinweis(settings.szenario(), praxis, gem)
    if hinweis:
        st.info(hinweis)
    with st.container(border=True):
        st.markdown(
            f"**Annahmen hinter diesen Kosten** (frei gewählt, keine Messwerte; Regler in der Seitenleiste), in Warteminuten je Minute: "
            f"Ankunft vor 6:00 {zahl(frueh)}, verlorener Schlaf bis **{uhr(ende)}** {zahl(schlaf, 2)}, Verspätung zum Termin um 9:00 {zahl(termin)}, "
            f"Reserve {zahl(g, 2)}."
        )
    if gem.rand_rho and g > 0:
        st.warning(f"Randlage: Die optimale Reserve liegt am Ende des Rasters ({C.RHO_MAX} min).")
    if gem.rand_p:
        st.warning("Randlage: Die optimale Ankunft liegt am Rand des Planungsfensters 5:30 bis 8:30.")
    if not C.P_MIN <= praxis.p <= C.P_MAX:
        st.info(f"Die Praxisregel landet bei {uhr(praxis.p)}, außerhalb des Planungsfensters 5:30 bis 8:30.")

    curves = []
    ps0, w0 = _kurve(settings, 0, praxis.p)
    curves.append({"name": "ohne Reserve", "ps": ps0, "werte": w0, "farbe": C.COLOR_OHNE, "strich": "solid"})
    if gem.rho > 0:
        ps1, w1 = _kurve(settings, gem.rho, praxis.p)
        curves.append({"name": f"mit optimaler Reserve ({gem.rho} min)", "ps": ps1, "werte": w1, "farbe": C.COLOR_OPT, "strich": "solid"})
    if rho_view > 0 and rho_view != gem.rho:
        ps2, w2 = _kurve(settings, int(rho_view), praxis.p)
        curves.append({"name": f"eigene Reserve ({rho_view} min)", "ps": ps2, "werte": w2, "farbe": C.COLOR_VIEW, "strich": "dash"})
    y_max = float(min(max(3 * gem.kosten, 1.4 * praxis.kosten, 1.2 * nur.kosten, 80.0), 1.05 * max(c_["werte"].max() for c_ in curves)))
    st.plotly_chart(build_saegezahn(curves, praxis, gem, A.anschluss_ankuenfte(settings.szenario()), y_max), width="stretch", key="saegezahn")
    st.caption("Sägezahn: Gepunktete Linien sind Ankünfte genau 10 min vor einer Abfahrt. Kurz davor ist die Wartezeit klein, eine Minute danach kostet der "
               "verpasste Anschluss. Die Raute ist die Praxisregel, der Stern das gemeinsame Optimum. Sehr große Werte sind oben abgeschnitten.")
    if settings.g > 0:
        st.info(verdict_zahn(gem, settings.takt, settings.c))
    if a.nah is not None:
        st.warning(verdict_nah(gem, a.nah))

    if st.button("PDF erstellen", key="pdf_start"):
        st.session_state["pdf_done"] = settings
    if st.session_state.get("pdf_done") == settings:
        st.download_button("PDF herunterladen", pdf_bytes(settings, a), file_name="nachtzug-ankunft.pdf", mime="application/pdf", key="pdf_download")

    st.markdown("### Ankunft und Reserve auf einen Blick")
    ps_k, rhos_k, werte_k = _karte(settings)
    st.plotly_chart(build_karte(ps_k, rhos_k, werte_k, praxis, gem), width="stretch", key="karte")
    st.caption("Helle Felder sind günstig. Die Farbskala ist oben bei Minimum plus 60 Warteminuten abgeschnitten.")

    st.markdown("## ❓ Kernfrage: Reserve oder frühere Ankunft?")
    art, text = verdict_reserve(settings.g, nur, gem, praxis, hinweis)
    getattr(st, art)(text)

    st.markdown("## 🔬 Woran hängt das?")
    st.markdown("**Schlaf-Ende** (alle anderen Einstellungen bleiben)")
    rows_s = _sweep(settings, "schlafende", C.SCHLAFENDE_SWEEP)
    st.dataframe(
        [{"Schlaf endet": uhr(r["wert"]), "beste Ankunft": uhr(r["p"]), "Reserve (min)": r["rho"], "Kosten": zahl(r["kosten"]),
          "Praxisregel": uhr(r["praxis_p"]), "Kosten Praxisregel": zahl(r["praxis_kosten"])} for r in rows_s],
        hide_index=True, width="stretch",
    )
    art, text = verdict_lage(rows_s, settings.g)
    getattr(st, art)(text)

    st.markdown("**Länge der Verspätungen** (mittlere Verspätung der verspäteten Fahrten)")
    rows_m = _sweep(settings, "mu", C.MU_SWEEP)
    st.dataframe(
        [{"mittlere Verspätung (min)": r["wert"], "beste Ankunft": uhr(r["p"]), "Reserve (min)": r["rho"], "Kosten": zahl(r["kosten"]),
          "am Rasterende": "ja" if r["rand"] else "nein"} for r in rows_m],
        hide_index=True, width="stretch",
    )
    art, text = verdict_mu(rows_m, settings.g)
    getattr(st, art)(text)

    st.markdown("**Preis einer Reserveminute**")
    rows_g = _sweep(settings, "g", C.G_SWEEP)
    st.dataframe(
        [{"Preis": zahl(r["wert"], 2), "beste Ankunft": uhr(r["p"]), "Reserve (min)": r["rho"], "Kosten": zahl(r["kosten"]),
          "am Rasterende": "ja" if r["rand"] else "nein"} for r in rows_g],
        hide_index=True, width="stretch",
    )
    ohne = [r for r in rows_g if r["rho"] == 0]
    st.caption(f"Ab einem Preis von {zahl(ohne[0]['wert'], 2)} lohnt in dieser Tabelle keine Reserve mehr." if ohne
               else "In dieser Tabelle lohnt die Reserve bei jedem Preis.")

# ================================================================================================ Tab 2: Wo im Zug?
with tab_wo:
    st.markdown(
        "Ein eigenes Modell: Nachtstrecke mit **12 Abschnitten** (600 min Fahrzeit), Störungen je Abschnitt und an zwei Grenzen. Gegeben ist ein **Budget an Reserve**; "
        "gesucht ist die Verteilung, die das Ankunftsfenster am seltensten verfehlt. **Klippen** sind Punkte, an denen eine Verspätung über einer Schwelle "
        "sprunghaft teuer wird. Die Klippen und alle Werte sind **Annahmen**."
    )
    k1, k2, k3 = st.columns(3)
    budget = k1.slider("Budget an Reserve (min)", C.BUDGET_MIN, C.BUDGET_MAX, C.DEFAULT_BUDGET, step=C.BUDGET_STEP, key="s_budget")
    cap = k2.slider("Aufholgrenze je Abschnitt (% der Fahrzeit)", C.CAP_MIN, C.CAP_MAX, C.DEFAULT_CAP, step=C.CAP_STEP, key="s_cap",
                    help="Mehr Reserve als diesen Anteil der Fahrzeit kann ein Abschnitt nicht einholen.")
    tol = k3.slider("Fenster: höchstens so viele Minuten nach Plan", C.TOL_MIN, C.TOL_MAX, C.DEFAULT_TOL, key="s_tol")
    z1, z2 = st.columns(2)
    slot = z1.toggle("Klippe an den Grenzen (Trasse im Nachbarnetz verloren)", value=True, key="s_slot")
    slot_h, slot_z = C.DEFAULT_SLOT_H, C.DEFAULT_SLOT_Z
    if slot:
        slot_h = z1.slider("Schwelle: ab mehr als … min Verspätung", C.SLOT_H_MIN, C.SLOT_H_MAX, C.DEFAULT_SLOT_H, key="s_slot_h")
        slot_z = z1.slider("Zuschlag bei verlorener Trasse (min)", C.SLOT_Z_MIN, C.SLOT_Z_MAX, C.DEFAULT_SLOT_Z, key="s_slot_z")
    sperr = z2.toggle("Klippe: nächtliche Sperrpause nach Abschnitt 6", value=True, key="s_sperr")
    sperr_m, sperr_l = C.DEFAULT_SPERR_M, C.DEFAULT_SPERR_L
    if sperr:
        sperr_m = z2.slider("Puffer bis zum Beginn der Sperre (min)", C.SPERR_M_MIN, C.SPERR_M_MAX, C.DEFAULT_SPERR_M, key="s_sperr_m")
        sperr_l = z2.slider("Ende der Sperre nach Puffer plus (min)", C.SPERR_L_MIN, C.SPERR_L_MAX, C.DEFAULT_SPERR_L, key="s_sperr_l")

    strecke = S.Strecke(budget=int(budget), cap_pct=int(cap), slot=bool(slot), slot_h=int(slot_h), slot_z=int(slot_z), sperr=bool(sperr),
                        sperr_m=int(sperr_m), sperr_l=int(sperr_l), tol=int(tol))
    klippen = (strecke.slot and strecke.slot_z > 0) or (strecke.sperr and strecke.sperr_l > 1)
    with st.spinner("Suche die beste Verteilung..."):
        rows = _strategien(strecke)
    by = {r["name"]: r for r in rows}
    opt, hinten, praxis_s = by["Beste gefundene Verteilung"], by["So weit hinten wie möglich"], by["Praxisregel (proportional zur Fahrzeit)"]

    n1, n2, n3 = st.columns(3)
    n1.metric("Praxisregel (proportional): Fenster verfehlt", f"{zahl(100 * praxis_s['verfehlen'])} %", delta="Referenz", delta_color="off")
    for spalte, name, zeile in ((n2, "So weit hinten wie möglich", hinten), (n3, "Beste gefundene Verteilung", opt)):
        punkte = zahl(100 * (zeile["verfehlen"] - praxis_s["verfehlen"]))
        spalte.metric(name, f"{zahl(100 * zeile['verfehlen'])} %", delta=f"{punkte} Punkte", delta_color="off" if punkte == "0,0" else "inverse")
    art, text = verdict_strecke(rows, klippen, strecke.budget)
    getattr(st, art)(text)
    st.plotly_chart(build_strecke([praxis_s, hinten, opt], S.aufholgrenzen(strecke.cap_pct)), width="stretch", key="strecke_plan")
    st.caption("A1 bis A12 sind die Abschnitte. Grenzen liegen nach A4 und A8, die Sperrpause nach A6, die Baustelle liegt in A5 bis A7.")
    st.dataframe(
        [{"Verteilung": r["name"], "Fenster verfehlt": f"{zahl(100 * r['verfehlen'])} %", "Schwerpunkt (0 = Abfahrt, 1 = Ankunft)": zahl(r["schwerpunkt"], 2) if sum(r["plan"]) else "–",
          "Reserve je Abschnitt A1 bis A12 (min)": " ".join(str(x) for x in r["plan"])} for r in rows],
        hide_index=True, width="stretch",
    )
    st.caption("Alle Wahrscheinlichkeiten sind exakt über die Verteilung der Verspätung gerechnet. Die beste Verteilung stammt aus einer Tauschsuche "
               "(kein Optimalitätsbeweis). Alle Klippen sind angenommen: Ohne Beleg für reale Werte ist die Größe des Effekts offen.")

st.markdown("---")

# ================================================================================================ Methoden, Formeln, Annahmen
with st.expander("🔧 Wie wir das erreichen – vollständiger Methodenvergleich"):
    st.markdown(
        """
**Ankunftsfrage (Tab 1).** (1) **Praxisregel:** Ankunft die Mindestumsteigezeit vor der ersten Abfahrt nach dem Schlaf-Ende, keine Reserve.
(2) **Nur Ankunft optimiert:** beste Planankunft im Fenster 5:30 bis 8:30, Reserve 0. (3) **Ankunft und Reserve gemeinsam:** beste Kombination aus
Planankunft und Reserve 0 bis 180 min, beides in 1-min-Schritten, mit exakter Erwartung. (4) **Simulation** als Probe: gezogene Verspätungen statt Formel.

**Strecke (Tab 2).** Verglichen werden keine Reserve, proportional zur Fahrzeit, am Anfang, vor den Grenzen, so weit hinten wie möglich und die beste
durch Tauschsuche gefundene Verteilung (vier Startpunkte, Tausche von 5 und dann 1 min).
"""
    )
    st.markdown("**Kosten je Posten** (erwartet, in Warteminuten je Fahrgast)")
    teile = []
    for name, p, rho in (("Praxisregel", praxis.p, 0), ("Nur Ankunft optimiert", nur.p, 0), ("Ankunft und Reserve", gem.p, gem.rho)):
        t = A.teile_erwartung(p, rho, settings.szenario())
        teile.append({"Regel": name, "Ankunft": uhr(p), "Reserve (min)": rho, "Warten": zahl(t["warten"]), "Früh": zahl(t["frueh"]), "Schlaf": zahl(t["schlaf"]),
                      "Termin": zahl(t["termin"]), "Reserve": zahl(t["reserve"]), "Summe": zahl(sum(t.values()))})
    st.dataframe(teile, hide_index=True, width="stretch")
    st.markdown("**Simulationsprobe** für die gemeinsam optimierte Lösung")
    probe = _probe(settings, gem.p, gem.rho)
    abweichung = probe["mittel"] - gem.kosten
    st.markdown(
        f"Simulation: **{zahl(probe['mittel'], 2)}** ± {zahl(2 * probe['se'], 2)} (zwei Standardfehler, {C.SIM_BLOCKS} mal {C.SIM_PRO_BLOCK} Fahrten); "
        f"exakte Erwartung: **{zahl(gem.kosten, 2)}**; Differenz {zahl(abweichung, 2)}."
    )

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/nachtzug-ankunft-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind der Takt der Anschlusszüge, die Verteilung der Verspätung und die Gewichte für frühes Ankommen, verlorenen Schlaf, den Termin und die Reserve. Gesucht sind die planmäßige Ankunft und die Reserve mit den kleinsten erwarteten Kosten.

| Symbol | Bedeutung |
|---|---|
| $P$ | planmäßige Ankunft am Umsteigebahnhof |
| $\rho$ | Fahrzeitreserve in Minuten |
| $d$, $A$ | Verspätung ohne Reserve; tatsächliche Ankunft |
| $\pi$, $\mu$ | Anteil pünktlicher Fahrten; mittlere Verspätung der übrigen |
| $D(A)$ | erste Abfahrt, die nach der Ankunft mit Umsteigezeit erreichbar ist |
| $S$, $Z$, $F$ | Schlaf-Ende, Termin, Weiterfahrt |
| $w_F$, $w_S$, $w_T$ | Gewichte für früh, Schlaf und Termin |
| $\gamma$ | Preis einer Reserveminute |
| $k(A)$, $h(P)$ | Kosten einer Ankunft; erwartete Kosten, wenn der Zug verspätet ist |

[Schritt für Schritt erklärt, mit Modell und Formeln](https://sebastianhanisch.net/nachtzug-ankunft-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.latex(r"A = P + \max(0,\, d - \rho)")
    st.latex(r"k(A) = \big(D(A) - A\big) + w_F\,\max(0, 360 - A) + w_S\,\max(0, S - A) + w_T\,\max(0, D(A) + F - Z)")
    st.latex(r"\min_{P,\,\rho}\; \mathbb{E}\,[k(A)] + \gamma\,\rho")
    st.markdown(
        """
**Warum die Reserve so wirkt.** Weil die Verspätungen geometrisch auslaufen, hat *max(0, d − ρ)* wieder dieselbe Form wie *d*, nur mit höherem Anteil pünktlicher Fahrten
1 − (1 − π)·$q^{\\rho}$ (mit *q* = 1 − 1/*μ*). Bei festem *P* ist damit
"""
    )
    st.latex(r"""\begin{gathered}
\mathbb{E}[k(A)] + \gamma\,\rho = k(P) + (1-\pi)\,q^{\rho}\,\big(h(P) - k(P)\big) + \gamma\,\rho \\
h(P) = \mathbb{E}\,[k(P + Y)],\quad \Pr(Y=j) = (1-q)\,q^{j-1},\; j \ge 1
\end{gathered}""")
    st.markdown(
        """
Die Funktion ist in *ρ* konvex, solange *h(P) > k(P)*; das beste *ρ* in ganzen Minuten ist dann die erste Stelle, ab der eine weitere Minute nicht mehr bringt, als sie kostet (*γ*); gesucht wird bis 180 min.
In *P* ist *k(P)* ein Sägezahn: Die Wartezeit sinkt mit jeder Minute späterer Ankunft, solange der Anschluss erreichbar ist. Eine Minute nach der letzten passenden Ankunft (Mindestumsteigezeit vor der Abfahrt) ist er verpasst, und erst die Abfahrt eine Taktperiode später ist erreichbar.

**Strecke.** Verspätung nach Abschnitt *i*: *Aᵢ = max(0, Aᵢ₋₁ + dᵢ − aᵢ)* mit der Störung *dᵢ* und der Reserve *aᵢ*; an den Klippen kommt ein Sprung dazu. Gesucht sind *aᵢ* mit Σ *aᵢ* = Budget und *aᵢ* ≤ Aufholgrenze,
die P(*A₁₂* > Fenster) minimieren. Ohne Klippen ist „so weit hinten wie möglich“ auf jedem Störungsverlauf optimal: Die Endverspätung ist das Maximum aus null und den
Teilsummen ab einem Abschnitt bis zum Ende, und diese Teilsummen werden mit Reserve am Ende am stärksten gekürzt.
"""
    )

with st.expander("⚠️ Annahmen, Grenzen und bekannte Probleme"):
    st.markdown(C.ANNAHMEN_MARKDOWN)

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zum Thema: [Schienenverkehr optimieren](https://sebastianhanisch.net/schienenverkehr-optimierung.html)."
)
