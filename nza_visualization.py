"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import numpy as np
import plotly.graph_objects as go

import nza_algorithm as A
import nza_constants as C
from nza_evaluation import uhr


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=380):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.22), plot_bgcolor="rgba(0,0,0,0)")
    return lock_axes(fig)


def _zeitachse(fig, lo: int, hi: int):
    ticks = [t for t in range(lo, hi + 1) if t % 30 == 0]
    fig.update_xaxes(title_text="Planmäßige Ankunft", tickmode="array", tickvals=ticks, ticktext=[uhr(t) for t in ticks], range=[lo, hi])


def build_saegezahn(curves: list[dict], praxis: A.Loesung, gem: A.Optimum, zaehne: list[int], y_max: float):
    """curves: [{name, ps, werte, farbe, strich}]. Sterne/Rauten markieren Optimum und Praxisregel; senkrechte Linien = Anschluss minus Umsteigezeit."""
    fig = go.Figure()
    hi = max(int(c["ps"][-1]) for c in curves)
    for z in zaehne:
        fig.add_vline(x=z, line=dict(color="rgba(128,128,128,0.45)", width=1, dash="dot"))
    for c in curves:
        fig.add_trace(go.Scatter(x=c["ps"], y=np.round(c["werte"], 3), mode="lines", name=c["name"], line=dict(color=c["farbe"], width=2.5, dash=c["strich"]),
                                 customdata=[uhr(p) for p in c["ps"]], hovertemplate="Ankunft %{customdata}: %{y:.1f}<extra>" + c["name"] + "</extra>"))
    fig.add_trace(go.Scatter(x=[praxis.p], y=[min(praxis.kosten, y_max)], mode="markers", name="Praxisregel", marker=dict(symbol="diamond", size=13, color=C.COLOR_PRAXIS),
                             customdata=[[uhr(praxis.p), praxis.kosten]], hovertemplate="Praxisregel %{customdata[0]}: %{customdata[1]:.1f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=[gem.p], y=[min(gem.kosten, y_max)], mode="markers", name="Optimum (Ankunft und Reserve)", marker=dict(symbol="star", size=17, color=C.COLOR_OPT),
                             customdata=[[uhr(gem.p), gem.rho]], hovertemplate="Optimum: Ankunft %{customdata[0]}, Reserve %{customdata[1]} min<extra></extra>"))
    _zeitachse(fig, C.P_MIN, hi)
    fig.update_yaxes(title_text="Erwartete Kosten (Warteminuten)", range=[0, y_max])
    return _base(fig, 420)


def build_karte(ps, rhos, werte, praxis: A.Loesung, gem: A.Optimum, schritt: int = 2):
    """Karte Ankunft × Reserve. Farbskala oben bei min + 60 Warteminuten abgeschnitten."""
    z = werte[::schritt, ::schritt].T
    x, y = ps[::schritt], rhos[::schritt]
    lo = float(werte.min())
    fig = go.Figure(go.Heatmap(x=x, y=y, z=np.round(z, 2), zmin=lo, zmax=lo + 60, colorscale="Viridis", reversescale=True,
                               colorbar=dict(title=dict(text="Kosten", side="top"), nticks=4),
                               customdata=np.tile(np.array([uhr(p) for p in x]), (len(y), 1)),
                               hovertemplate="Ankunft %{customdata}, Reserve %{y} min: %{z:.1f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=[gem.p], y=[gem.rho], mode="markers", name="Optimum", marker=dict(symbol="star", size=17, color="white", line=dict(color="black", width=1)),
                             hovertemplate="Optimum<extra></extra>"))
    if C.P_MIN <= praxis.p <= C.P_MAX:
        fig.add_trace(go.Scatter(x=[praxis.p], y=[0], mode="markers", name="Praxisregel", marker=dict(symbol="diamond", size=13, color=C.COLOR_PRAXIS, line=dict(color="white", width=1)),
                                 hovertemplate="Praxisregel<extra></extra>"))
    _zeitachse(fig, C.P_MIN, C.P_MAX)
    fig.update_yaxes(title_text="Fahrzeitreserve (min)", range=[0, C.RHO_MAX])
    return _base(fig, 420)


def build_strecke(plaene: list[dict], grenzen: list[int]):
    """Reserve je Abschnitt für ausgewählte Verteilungen; die Striche zeigen die Aufholgrenze."""
    labels = [f"A{k + 1}" for k in range(len(C.FAHRZEIT))]
    farben = [C.COLOR_PRAXIS, C.COLOR_VIEW, C.COLOR_OPT]
    fig = go.Figure()
    for farbe, p in zip(farben, plaene):
        fig.add_trace(go.Bar(x=labels, y=p["plan"], name=p["name"], marker_color=farbe, hovertemplate="%{x}: %{y} min<extra>" + p["name"] + "</extra>"))
    fig.add_trace(go.Scatter(x=labels, y=grenzen, mode="markers", name="Aufholgrenze", marker=dict(symbol="line-ew", size=24, line=dict(width=2, color="rgba(128,128,128,0.9)")),
                             hovertemplate="%{x}: höchstens %{y} min<extra></extra>"))
    fig.update_layout(barmode="group")
    fig.update_yaxes(title_text="Reserve im Abschnitt (min)")
    fig.update_xaxes(title_text="Abschnitt")
    return _base(fig, 360)
