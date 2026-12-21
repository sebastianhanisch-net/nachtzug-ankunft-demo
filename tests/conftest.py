"""Gemeinsame Fixtures: die Mini-Instanz, an der jede Einheit von Hand geprüft wird (DEMO-PLAYBOOK §1b)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from nza_scenario import Scenario  # noqa: E402


@pytest.fixture
def mini():
    """Stundentakt, Abfahrten ... 6:15, 7:15, 8:15 ... (Minuten 375, 435, 495, 555); Gewichte: früh 2, Schlaf 0,5 bis 7:00, Termin 3."""
    return Scenario(takt=60, c=15, mu=10.0, puenkt=0.5, g=0.3, frueh=2.0, schlaf=0.5, termingew=3.0, schlafende=420)
