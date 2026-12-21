"""Simulation als Probe der exakten Erwartung: gezogene Verspätungen aus SplitMix64, Kosten je Fahrt, Mittel und Standardfehler."""

import numpy as np

import nza_algorithm as A
import nza_constants as C
from nza_rng import uniform_block
from nza_scenario import Scenario


def ziehe_verspaetungen(mu: float, puenkt: float, n: int, seed: int) -> np.ndarray:
    """n Verspätungen: null mit Wahrscheinlichkeit puenkt, sonst 1 + geometrisch mit Mittel mu (Umkehrverfahren, zwei Zahlen je Fahrt)."""
    u = uniform_block(seed, 2 * n)
    g = 1.0 - 1.0 / mu
    d = 1 + np.floor(np.log1p(-u[1::2]) / np.log(g)).astype(np.int64)
    return np.where(u[0::2] < puenkt, 0, np.minimum(d, C.DMAX))


def simuliere(p: int, rho: int, s: Scenario, seed: int, bloecke: int = C.SIM_BLOCKS, pro_block: int = C.SIM_PRO_BLOCK) -> dict:
    """Mittlere Kosten über bloecke * pro_block Fahrten mit Standardfehler."""
    n = bloecke * pro_block
    d = ziehe_verspaetungen(s.mu, s.puenkt, n, seed)
    werte = A.kosten(p + np.maximum(0, d - rho), s) + s.g * rho
    return {"mittel": float(werte.mean()), "se": float(werte.std(ddof=1) / np.sqrt(n)), "n": n,
            "bloecke": [float(werte[i * pro_block:(i + 1) * pro_block].mean()) for i in range(bloecke)]}
