"""Stap 1 tot 5 achter elkaar: van camerabeeld naar letterrooster."""
from dataclasses import dataclass

import numpy as np

from .herkenning import Herkend, herkenner
from .letters import Letters, isoleer_letters
from .perspectief import Rechtgetrokken, trek_recht
from .raster import Raster, bepaal_raster
from .rooster import vind_rooster


@dataclass
class Gelezen:
    hoeken: np.ndarray
    recht: Rechtgetrokken
    letters: Letters
    raster: Raster
    herkend: Herkend


def lees_woordzoeker(beeld, hoeken=None, methode="combi", soort="zacht"):
    """Geeft Gelezen, of None als er geen leesbare woordzoeker in beeld is."""
    if hoeken is None:
        hoeken = vind_rooster(beeld)
    if hoeken is None:
        return None
    recht = trek_recht(beeld, hoeken)
    letters = isoleer_letters(recht.beeld)
    raster = bepaal_raster(letters)
    if raster is None:
        return None
    return Gelezen(hoeken, recht, letters, raster, herkenner(methode, soort).herken(letters, raster))
