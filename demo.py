"""Toont stap 1 tot 4 op een foto.

    python demo.py --beeld foto.jpg --uit resultaten/demo
"""
import argparse
from pathlib import Path

import cv2
import numpy as np

from woordzoeker.letters import isoleer_letters
from woordzoeker.perspectief import trek_recht
from woordzoeker.raster import bepaal_raster
from woordzoeker.rooster import vind_rooster


def teken(beeld, hoeken):
    uit = beeld.copy()
    if hoeken is None:
        cv2.putText(uit, "geen rooster", (15, 35), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
        return uit
    cv2.polylines(uit, [np.int32(np.round(hoeken))], True, (0, 200, 0), 2, cv2.LINE_AA)
    for i, p in enumerate(hoeken):  # hoek 0 (rood) is linksboven
        cv2.circle(uit, tuple(int(round(v)) for v in p), 6, (0, 0, 255) if i == 0 else (255, 80, 0), -1)
    return uit


def teken_raster(recht, letters, raster):
    uit = recht.beeld.copy()
    for r in range(raster.rijen):
        for k in range(raster.kolommen):
            vak = raster.vak(letters, r, k)
            if vak is None:  # cel zonder letter: kruis op het verwachte midden
                cv2.drawMarker(uit, tuple(int(v) for v in raster.centra[r, k]), (0, 0, 255), cv2.MARKER_TILTED_CROSS, 20, 2)
            else:
                x, y, b, h = vak
                cv2.rectangle(uit, (x - 2, y - 2), (x + b + 1, y + h + 1), (0, 160, 0), 1)
    return uit


def verwerk(beeld):
    """Geeft (tussenbeelden per naam, raster of None)."""
    hoeken = vind_rooster(beeld)
    beelden = {"gevonden": teken(beeld, hoeken)}
    if hoeken is None:
        return beelden, None
    recht = trek_recht(beeld, hoeken)
    letters = isoleer_letters(recht.beeld)
    raster = bepaal_raster(letters)
    beelden["inkt"] = letters.inkt
    beelden["recht"] = recht.beeld if raster is None else teken_raster(recht, letters, raster)
    return beelden, raster


def bewaar(map_, naam, beelden):
    map_.mkdir(parents=True, exist_ok=True)
    for soort, beeld in beelden.items():
        pad = map_ / f"{naam}_{soort}.png"
        if not cv2.imwrite(str(pad), beeld):
            raise SystemExit(f"kon {pad} niet wegschrijven")
        print(pad)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--beeld", type=Path, required=True, help="foto van een woordzoeker")
    ap.add_argument("--uit", type=Path, default=Path("resultaten/demo"))
    a = ap.parse_args()
    beeld = cv2.imread(str(a.beeld))
    if beeld is None:
        raise SystemExit(f"kan {a.beeld} niet lezen")
    beelden, raster = verwerk(beeld)
    if raster is not None:
        print(f"{raster.rijen} rijen x {raster.kolommen} kolommen")
    else:
        print("geen rooster gevonden" if len(beelden) == 1 else "rooster gevonden, maar geen raster")
    bewaar(a.uit, a.beeld.stem, beelden)


if __name__ == "__main__":
    main()
