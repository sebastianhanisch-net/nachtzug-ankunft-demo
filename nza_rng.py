"""SplitMix64 (Vigna), Ganzzahl-Arithmetik: gleiche Folge auf jeder Plattform.

`SplitMix64` ist die Referenz je Aufruf, `splitmix_block` rechnet dieselbe Folge in einem Block (numpy, uint64 mit Überlauf)."""

import numpy as np

_MASK = (1 << 64) - 1
_GOLDEN = 0x9E3779B97F4A7C15
_M1 = 0xBF58476D1CE4E5B9
_M2 = 0x94D049BB133111EB


class SplitMix64:
    def __init__(self, seed):
        self.state = seed & _MASK

    def next(self):
        self.state = (self.state + _GOLDEN) & _MASK
        z = self.state
        z = ((z ^ (z >> 30)) * _M1) & _MASK
        z = ((z ^ (z >> 27)) * _M2) & _MASK
        return z ^ (z >> 31)

    def uniform(self):
        """Gleichverteilt in [0, 1) mit 53 Bit Auflösung."""
        return (self.next() >> 11) / float(1 << 53)


def splitmix_block(seed: int, n: int) -> np.ndarray:
    """Die ersten n Zufallszahlen von SplitMix64(seed) als uint64-Feld."""
    steps = np.arange(1, n + 1, dtype=np.uint64)
    with np.errstate(over="ignore"):
        z = np.uint64(seed & _MASK) + steps * np.uint64(_GOLDEN)
        z = (z ^ (z >> np.uint64(30))) * np.uint64(_M1)
        z = (z ^ (z >> np.uint64(27))) * np.uint64(_M2)
        return z ^ (z >> np.uint64(31))


def uniform_block(seed: int, n: int) -> np.ndarray:
    """n Zahlen in [0, 1) aus derselben Folge wie `SplitMix64(seed).uniform()`."""
    return (splitmix_block(seed, n) >> np.uint64(11)).astype(np.float64) / float(1 << 53)
