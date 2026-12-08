"""Stap 7: gevonden woorden op het originele camerabeeld markeren."""
from pathlib import Path

import cv2
import numpy as np


def capsule(a, b, straal, n=12):
    """Omtrek van een langwerpige ovaal rond het lijnstuk a-b (of een cirkel als a == b)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    hoek = np.arctan2(b[1] - a[1], b[0] - a[0])
    t = np.linspace(np.pi / 2, 3 * np.pi / 2, n) + hoek
    boog = lambda m, t: m + straal * np.stack([np.cos(t), np.sin(t)], -1)
    return np.concatenate([boog(a, t), boog(b, t + np.pi)])


def omtrek(vondst, herkend, recht):
    """Omtrek van een woord in het originele camerabeeld.

    De ovaal wordt in het rechtgetrokken beeld gemaakt en daarna met de inverse
    homografie teruggezet, zodat hij het perspectief van de puzzel volgt. Enkel
    punten omrekenen houdt het camerabeeld zelf onaangetast.
    """
    a, b = (herkend.centra[c] for c in (vondst.cellen[0], vondst.cellen[-1]))
    return recht.terug(capsule(a, b, 0.42 * herkend.celgrootte))


def kleur(i):
    """Goed onderscheidbare kleuren: telkens een gulden-snede-stap over de kleurcirkel."""
    hsv = np.uint8([[[int((i * 0.618034 % 1) * 179), 220, 235]]])
    return tuple(int(v) for v in cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)[0, 0])


def teken_omtrek(beeld, punten, kl, dekking=0.35, dikte=2):
    p = np.int32(np.round(punten * 16))
    laag = beeld.copy()
    cv2.fillPoly(laag, [p], kl, cv2.LINE_AA, 4)
    beeld = cv2.addWeighted(laag, dekking, beeld, 1 - dekking, 0)
    cv2.polylines(beeld, [p], True, kl, dikte, cv2.LINE_AA, 4)
    return beeld


def markeer(beeld, vondsten, herkend, recht):
    """Een beeld per woord, telkens met dat woord en alle vorige gemarkeerd."""
    dikte = max(2, round(beeld.shape[1] / 640))
    uit, huidig = [], beeld.copy()
    for i, v in enumerate(vondsten):
        huidig = teken_omtrek(huidig, omtrek(v, herkend, recht), kleur(i), dikte=dikte)
        uit.append(huidig)
    return uit


def bewaar_reeks(map_, beeld, vondsten, herkend, recht):
    """Slaat het origineel en per woord een foto op; geeft de paden."""
    map_ = Path(map_)
    map_.mkdir(parents=True, exist_ok=True)
    reeks = [("00_origineel", beeld)]
    reeks += [(f"{i:02d}_{v.woord}", b) for i, (v, b) in enumerate(zip(vondsten, markeer(beeld, vondsten, herkend, recht)), 1)]
    paden = []
    for naam, b in reeks:
        pad = map_ / f"{naam}.jpg"
        if not cv2.imwrite(str(pad), b, [cv2.IMWRITE_JPEG_QUALITY, 92]):
            raise OSError(f"kon {pad} niet wegschrijven")
        paden.append(pad)
    return paden
