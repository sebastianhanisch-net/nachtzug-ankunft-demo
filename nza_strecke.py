"""Tab „Wo im Zug?“: eine Nachtstrecke mit 12 Abschnitten, Reserve je Abschnitt, Klippen und Aufholgrenze.

Eigenes Modell (nicht die Verspätungsverteilung der Ankunftsfrage). Verspätung nach Abschnitt k: A = max(0, A + Störung - Reserve),
der Zug fährt nie vor Plan. Klippen nach einem Abschnitt: 'slot' (A > h: Trasse im Nachbarnetz verloren, A += z) und
'sperr' (A > m: Warten bis zum Ende der Sperrpause, A = max(A, m + l)). Ziel: Wahrscheinlichkeit, das Fenster (A <= tol) zu verfehlen.
Alle Werte sind Annahmen."""

from dataclasses import dataclass

import numpy as np

import nza_constants as C

N = len(C.FAHRZEIT)


@dataclass(frozen=True)
class Strecke:
    budget: int = C.DEFAULT_BUDGET
    cap_pct: int = C.DEFAULT_CAP
    slot: bool = True
    slot_h: int = C.DEFAULT_SLOT_H
    slot_z: int = C.DEFAULT_SLOT_Z
    sperr: bool = True
    sperr_m: int = C.DEFAULT_SPERR_M
    sperr_l: int = C.DEFAULT_SPERR_L
    tol: int = C.DEFAULT_TOL


def aufholgrenzen(cap_pct: int) -> list[int]:
    """Höchste nutzbare Reserve je Abschnitt: cap_pct Prozent der Fahrzeit, ganze Minuten abgerundet."""
    return [(cap_pct * f) // 100 for f in C.FAHRZEIT]


def stoerung(p: float, mu: float, dmax: int = C.DMAX_S) -> np.ndarray:
    """Störung eines Abschnitts: null mit 1 - p, sonst 1 + geometrisch mit Mittel mu; der Rest liegt auf dmax."""
    q = 1.0 / mu
    out = np.zeros(dmax + 1)
    out[0] = 1.0 - p
    out[1:dmax] = p * q * (1.0 - q) ** np.arange(0, dmax - 1)
    out[dmax] = max(0.0, 1.0 - out[:dmax].sum())
    return out


def abschnitts_verteilungen(dmax: int = C.DMAX_S) -> list[np.ndarray]:
    """Verteilung der Störung je Abschnitt; an Grenzen kommt die Wechselstörung dazu (Faltung)."""
    out = []
    for k in range(N):
        d = stoerung(C.P_BAU, C.MU_BAU, dmax) if k in C.BAUSTELLE else stoerung(C.P_STOER, C.MU_STOER, dmax)
        if k in C.WECHSEL:
            voll = np.convolve(d, stoerung(*C.WECHSEL[k], dmax=dmax))
            d = voll[: dmax + 1].copy()
            d[dmax] += voll[dmax + 1:].sum()
        out.append(d)
    return out


def faltungsmatrix(d: np.ndarray) -> np.ndarray:
    """M[i, j] = Wahrscheinlichkeit, von Verspätung i nach i + Störung = j zu kommen; die letzte Spalte sammelt den Rest."""
    n = len(d)
    i, j = np.indices((n, n))
    m = np.where(j >= i, d[np.clip(j - i, 0, n - 1)], 0.0)
    rest = np.cumsum(d[::-1])[::-1]          # rest[x] = P(Störung >= x)
    m[:, -1] = rest[n - 1 - np.arange(n)]
    return m


_MATRIZEN: list | None = None


def matrizen() -> list[np.ndarray]:
    global _MATRIZEN
    if _MATRIZEN is None:
        _MATRIZEN = [faltungsmatrix(d) for d in abschnitts_verteilungen()]
    return _MATRIZEN


def wende_reserve(zustand: np.ndarray, r: np.ndarray) -> np.ndarray:
    """Reserve eines Abschnitts anwenden, je Zeile (Verteilung) eine eigene Reserve r: A = max(0, A - r)."""
    out = np.zeros_like(zustand)
    for wert in np.unique(r):
        zeilen = np.nonzero(r == wert)[0]
        w = int(wert)
        teil = zustand[zeilen]
        neu = np.zeros_like(teil)
        neu[:, 0] = teil[:, : w + 1].sum(axis=1)
        neu[:, 1: teil.shape[1] - w] = teil[:, w + 1:]
        out[zeilen] = neu
    return out


def klippe_slot(zustand: np.ndarray, h: int, z: int) -> np.ndarray:
    """Wer mit mehr als h Minuten ankommt, verliert die Trasse und bekommt z Minuten dazu."""
    if z <= 0:
        return zustand
    n = zustand.shape[1]
    out = zustand.copy()
    out[:, h + 1:] = 0.0
    ziel = np.arange(h + 1, n) + z
    innen = ziel < n - 1
    out[:, ziel[innen]] += zustand[:, h + 1:][:, innen]
    out[:, n - 1] += zustand[:, h + 1:][:, ~innen].sum(axis=1)
    return out


def klippe_sperr(zustand: np.ndarray, m: int, l: int) -> np.ndarray:
    """Wer mit mehr als m Minuten ankommt, trifft die Sperrpause und wartet bis m + l."""
    out = zustand.copy()
    ende = m + l
    if ende <= m + 1:
        return out
    masse = out[:, m + 1: ende].sum(axis=1)
    out[:, m + 1: ende] = 0.0
    out[:, ende] += masse
    return out


def verfehlen_batch(plaene: np.ndarray, s: Strecke) -> np.ndarray:
    """Wahrscheinlichkeit, das Fenster zu verfehlen, für jede Zeile (Reserve je Abschnitt) von plaene. Exakt über die Verteilung."""
    plaene = np.atleast_2d(plaene)
    zustand = np.zeros((len(plaene), C.DMAX_S + 1))
    zustand[:, 0] = 1.0
    for k, m in enumerate(matrizen()):
        zustand = wende_reserve(zustand @ m, plaene[:, k])
        if s.slot and k in C.SLOT_NACH:
            zustand = klippe_slot(zustand, s.slot_h, s.slot_z)
        if s.sperr and k == C.SPERR_NACH:
            zustand = klippe_sperr(zustand, s.sperr_m, s.sperr_l)
    return zustand[:, s.tol + 1:].sum(axis=1)


def verfehlen(plan, s: Strecke) -> float:
    return float(verfehlen_batch(np.array(plan), s)[0])


def proportional(budget: int) -> list[int]:
    """Praxisregel: Reserve proportional zur Fahrzeit, größter Rest, ganze Minuten."""
    gesamt = sum(C.FAHRZEIT)
    roh = [budget * f / gesamt for f in C.FAHRZEIT]
    a = [int(x) for x in roh]
    for i in sorted(range(N), key=lambda i: (-(roh[i] - a[i]), i))[: budget - sum(a)]:
        a[i] += 1
    return a


def fuelle(reihenfolge, grenzen: list[int], menge: int) -> list[int]:
    """Füllt die Abschnitte in der genannten Reihenfolge bis zur Aufholgrenze, bis die Menge verteilt ist."""
    a = [0] * N
    rest = menge
    for k in reihenfolge:
        x = min(grenzen[k] - a[k], rest)
        a[k] += x
        rest -= x
    if rest:
        raise ValueError("Die Aufholgrenzen reichen für das Budget nicht aus")
    return a


def hinten(budget: int, grenzen: list[int]) -> list[int]:
    return fuelle(range(N - 1, -1, -1), grenzen, budget)


def vorne(budget: int, grenzen: list[int]) -> list[int]:
    return fuelle(range(N), grenzen, budget)


def vor_klippen(budget: int, grenzen: list[int]) -> list[int]:
    """Bis zur halben Reserve vor die erste Grenze (Abschnitt 4 rückwärts), den Rest vor die zweite (Abschnitt 8 rückwärts);
    passt wegen der Aufholgrenze nicht alles dorthin, folgt der Rest ab Abschnitt 9 nach vorn weg."""
    erste, zweite = C.SLOT_NACH
    a = [0] * N
    for reihenfolge, obergrenze in ((range(erste, -1, -1), budget // 2), (range(zweite, erste, -1), budget),
                                    (range(zweite + 1, N), budget)):
        for k in reihenfolge:
            a[k] += max(0, min(grenzen[k] - a[k], obergrenze - sum(a)))
    if sum(a) < budget:
        rest = fuelle(range(N - 1, -1, -1), [g - x for g, x in zip(grenzen, a)], budget - sum(a))
        a = [x + y for x, y in zip(a, rest)]
    return a


def zuege(a: list[int], grenzen: list[int], schritt: int) -> np.ndarray:
    """Alle Tausche von `schritt` Minuten von einem Abschnitt in einen anderen, die die Aufholgrenzen einhalten."""
    out = []
    for i in range(N):
        if a[i] < schritt:
            continue
        for j in range(N):
            if i != j and a[j] + schritt <= grenzen[j]:
                b = list(a)
                b[i] -= schritt
                b[j] += schritt
                out.append(b)
    return np.array(out, dtype=np.int64).reshape(-1, N)


def abschnitt(vektor: np.ndarray, k: int, r: int, s: Strecke) -> np.ndarray:
    """Verteilung nach Abschnitt k mit Reserve r: Störung falten, Reserve abziehen, Klippe anwenden (eine Verteilung)."""
    v = vektor @ matrizen()[k]
    out = np.zeros_like(v)
    out[0] = v[: r + 1].sum()
    out[1: len(v) - r] = v[r + 1:]
    if (s.slot and k in C.SLOT_NACH) or (s.sperr and k == C.SPERR_NACH):
        zeile = out[None, :]
        if s.slot and k in C.SLOT_NACH:
            zeile = klippe_slot(zeile, s.slot_h, s.slot_z)
        if s.sperr and k == C.SPERR_NACH:
            zeile = klippe_sperr(zeile, s.sperr_m, s.sperr_l)
        out = zeile[0]
    return out


def rueckwaerts(wert: np.ndarray, k: int, r: int, s: Strecke) -> np.ndarray:
    """Adjungierter Abschnitt: aus dem Wert je Verspätung NACH Abschnitt k den Wert je Verspätung DAVOR (alle Schritte sind linear)."""
    n = len(wert)
    x = np.arange(n)
    v = wert
    if s.sperr and k == C.SPERR_NACH and s.sperr_m + s.sperr_l > s.sperr_m + 1:
        ende = s.sperr_m + s.sperr_l
        v = v[np.where((x > s.sperr_m) & (x < ende), ende, x)]
    if s.slot and k in C.SLOT_NACH and s.slot_z > 0:
        v = v[np.where(x > s.slot_h, np.minimum(x + s.slot_z, n - 1), x)]
    v = v[np.maximum(x - r, 0)]
    return matrizen()[k] @ v


def tausch_werte(a: list[int], grenzen: list[int], schritt: int, s: Strecke) -> list[tuple[float, int, int]]:
    """(Verfehlen, i, j) für jeden zulässigen Tausch von `schritt` Minuten von Abschnitt i nach j, ohne die unveränderten
    Abschnitte je Kandidat neu zu rechnen: Verteilung vor dem ersten geänderten Abschnitt, Wertfunktion nach dem zweiten."""
    anfang = np.zeros(C.DMAX_S + 1)
    anfang[0] = 1.0
    davor = [anfang]
    for k in range(N):
        davor.append(abschnitt(davor[-1], k, a[k], s))
    danach = [None] * (N + 1)
    danach[N] = (np.arange(C.DMAX_S + 1) > s.tol).astype(float)
    for k in range(N - 1, -1, -1):
        danach[k] = rueckwaerts(danach[k + 1], k, a[k], s)
    gibt = [a[k] >= schritt for k in range(N)]
    nimmt = [a[k] + schritt <= grenzen[k] for k in range(N)]
    out = []
    for erster in range(N):
        for vorzeichen in (-1, 1):          # -1: der erste Abschnitt gibt Reserve ab, +1: er nimmt Reserve auf
            if not (gibt[erster] if vorzeichen < 0 else nimmt[erster]):
                continue
            v = abschnitt(davor[erster], erster, a[erster] + vorzeichen * schritt, s)
            for zweiter in range(erster + 1, N):
                if nimmt[zweiter] if vorzeichen < 0 else gibt[zweiter]:
                    w = abschnitt(v, zweiter, a[zweiter] - vorzeichen * schritt, s)
                    i, j = (erster, zweiter) if vorzeichen < 0 else (zweiter, erster)
                    out.append((float(w @ danach[zweiter + 1]), i, j))
                v = abschnitt(v, zweiter, a[zweiter], s)
    out.sort(key=lambda t: (t[1], t[2]))
    return out


def tauschsuche(start: list[int], grenzen: list[int], s: Strecke) -> tuple[list[int], float]:
    """Steilster Abstieg mit Tauschen von 5, dann 1 Minute; endet ohne Verbesserung (kein Optimalitätsbeweis)."""
    a = list(start)
    wert = verfehlen(a, s)
    for schritt in (5, 1):
        while True:
            werte = tausch_werte(a, grenzen, schritt, s)
            if not werte:
                break
            v, i, j = min(werte, key=lambda t: t[0])      # bei Gleichstand der erste Tausch in (i, j)-Reihenfolge
            if v >= wert - 1e-12:
                break
            a[i] -= schritt
            a[j] += schritt
            wert = v
    return a, wert


def bestes(s: Strecke) -> tuple[list[int], float]:
    """Beste gefundene Verteilung: Tauschsuche von vier Startpunkten; bei Gleichstand gewinnt der frühere Start (zuerst „hinten“)."""
    grenzen = aufholgrenzen(s.cap_pct)
    starts = [hinten(s.budget, grenzen), proportional(s.budget), vor_klippen(s.budget, grenzen), vorne(s.budget, grenzen)]
    best: tuple[list[int], float] | None = None
    for start in starts:
        a, v = tauschsuche(start, grenzen, s)
        if best is None or v < best[1] - 1e-9:
            best = (a, v)
    return best


def schwerpunkt(plan) -> float:
    """Mittlere Lage der Reserve auf der Strecke: 0 = Abfahrt, 1 = Ankunft (Ende des Abschnitts, nach Fahrzeit gewichtet)."""
    total = sum(plan)
    if total == 0:
        return 0.0
    gesamt = sum(C.FAHRZEIT)
    lagen = np.cumsum(C.FAHRZEIT) / gesamt
    return float(np.dot(plan, lagen) / total)


def strategien(s: Strecke) -> list[dict]:
    """Alle verglichenen Verteilungen mit Wahrscheinlichkeit, das Fenster zu verfehlen."""
    grenzen = aufholgrenzen(s.cap_pct)
    opt, _ = bestes(s)
    liste = [
        ("Keine Reserve", [0] * N),
        ("Praxisregel (proportional zur Fahrzeit)", proportional(s.budget)),
        ("Am Anfang", vorne(s.budget, grenzen)),
        ("Vor den Grenzen", vor_klippen(s.budget, grenzen)),
        ("So weit hinten wie möglich", hinten(s.budget, grenzen)),
        ("Beste gefundene Verteilung", opt),
    ]
    werte = verfehlen_batch(np.array([p for _, p in liste]), s)
    return [{"name": n, "plan": list(p), "verfehlen": float(v), "schwerpunkt": schwerpunkt(p)} for (n, p), v in zip(liste, werte)]
