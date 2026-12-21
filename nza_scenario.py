"""Szenario der Ankunft: alle Einstellungen eines Falls und die Verteilung der Verspätung.

Verspätung d (ganze Minuten): mit Wahrscheinlichkeit `puenkt` null, sonst 1 + geometrisch mit Mittel `mu`. Alles Annahmen."""

from dataclasses import dataclass

import numpy as np

import nza_constants as C


@dataclass(frozen=True)
class Scenario:
    takt: int = C.DEFAULT_TAKT
    c: int = C.DEFAULT_C                  # Abfahrtsminute des Anschlusses: Abfahrten bei c + takt * k
    mu: float = C.DEFAULT_MU              # mittlere Verspätung der verspäteten Fahrten (min)
    puenkt: float = C.DEFAULT_PUENKT / 100  # Anteil pünktlicher Fahrten
    g: float = C.DEFAULT_G                # Preis einer Reserveminute
    frueh: float = C.DEFAULT_FRUEH        # Gewicht je Minute Ankunft vor 6:00
    schlaf: float = C.DEFAULT_SCHLAF      # Gewicht je Minute Ankunft vor dem Schlafende
    termingew: float = C.DEFAULT_TERMINGEW  # Gewicht je Minute Verspätung gegen den Termin
    schlafende: int = C.SCHLAFENDE_DEFAULT


def pmf(mu: float, puenkt: float, dmax: int = C.DMAX) -> np.ndarray:
    """P(d = k) für k = 0..dmax; die Masse oberhalb von dmax liegt auf dmax."""
    g = 1.0 - 1.0 / mu
    out = np.zeros(dmax + 1)
    out[0] = puenkt
    out[1:dmax] = (1.0 - puenkt) * (1.0 - g) * g ** np.arange(0, dmax - 1)
    out[dmax] = max(0.0, 1.0 - out[:dmax].sum())
    return out


def mean_delay(mu: float, puenkt: float) -> float:
    """Erwartete Verspätung je Fahrt (min) der unbegrenzten Verteilung."""
    return (1.0 - puenkt) * mu
