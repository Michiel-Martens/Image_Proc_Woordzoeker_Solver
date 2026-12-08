"""Stap 2: perspectief rechttrekken zodat de cellen vierkant zijn.

Vier hoekpunten leggen een homografie vast naar een rechthoek, maar niet de
verhouding breedte/hoogte van die rechthoek. Drie manieren om die te schatten:

- zijden:   verhouding van de gemiddelde zijdelengtes in het beeld
- geometrie: uit de homografie zelf, met het hoofdpunt in het beeldmidden
             (Zhang & He, whiteboard scanning)
- steek:    zijden, daarna gecorrigeerd met de gemeten letterafstand in x en y
"""
from dataclasses import dataclass

import cv2
import numpy as np

from .rooster import naar_grijs

VERHOUDINGEN = ("zijden", "geometrie", "steek")


@dataclass
class Rechtgetrokken:
    beeld: np.ndarray
    H: np.ndarray         # camerabeeld -> rechtgetrokken beeld
    verhouding: float     # breedte / hoogte

    def terug(self, punten):
        """Zet punten uit het rechtgetrokken beeld om naar het camerabeeld."""
        return transformeer(punten, np.linalg.inv(self.H))


def transformeer(punten, H):
    p = np.asarray(punten, np.float64)
    return cv2.perspectiveTransform(p.reshape(1, -1, 2), H)[0].reshape(p.shape)


def verhouding_zijden(hoeken):
    z = np.linalg.norm(np.roll(hoeken, -1, 0) - hoeken, axis=1)
    return float((z[0] + z[2]) / (z[1] + z[3]))


def verhouding_geometrie(hoeken, beeldvorm):
    """Verhouding uit de homografie; valt terug op de zijden als die slecht bepaald is."""
    h, b = beeldvorm[:2]
    eenheid = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], np.float32)
    p = (hoeken - ((b - 1) / 2, (h - 1) / 2)) / max(h, b)
    H = cv2.getPerspectiveTransform(eenheid, p.astype(np.float32))
    h1, h2 = H[:, 0], H[:, 1]
    # h1 en h2 staan loodrecht onder de camera: daaruit volgt de brandpuntsafstand.
    noemer = h1[2] * h2[2]
    if abs(noemer) < 1e-3:
        return verhouding_zijden(hoeken)
    f2 = -(h1[0] * h2[0] + h1[1] * h2[1]) / noemer
    if not 0.3 ** 2 < f2 < 3.0 ** 2:  # geen geloofwaardige camera
        return verhouding_zijden(hoeken)
    norm = lambda v: np.sqrt((v[0] ** 2 + v[1] ** 2) / f2 + v[2] ** 2)
    return float(norm(h1) / norm(h2))


def _warp(beeld, hoeken, verhouding, lang):
    b = int(round(lang * min(1.0, verhouding)))
    h = int(round(lang / max(1.0, verhouding)))
    doel = np.array([[0, 0], [b, 0], [b, h], [0, h]], np.float32) - 0.5
    H = cv2.getPerspectiveTransform(np.asarray(hoeken, np.float32), doel)
    return cv2.warpPerspective(beeld, H, (b, h), flags=cv2.INTER_CUBIC,
                               borderMode=cv2.BORDER_REPLICATE), H


def meet_steek(inkt, as_, minimum=14):
    """Celafstand langs een as via de autocorrelatie van het inktprofiel, subpixel.

    Zoekt de kleinste afstand waarop het patroon zich herhaalt en meet daarna op
    een zo groot mogelijk veelvoud daarvan: dat deelt de meetfout.
    """
    profiel = inkt.mean(as_).astype(np.float64)
    n = len(profiel)
    r = n // 40
    profiel = profiel[r:n - r]
    n = len(profiel)
    p = profiel - cv2.blur(profiel.reshape(-1, 1), (1, 2 * (n // 12) + 1)).ravel()
    ac = np.correlate(p, p, "full")[n - 1:]
    if ac[0] <= 0:
        return None
    ac = ac / np.arange(n, 0, -1)
    ac /= ac[0]
    toppen = [i for i in range(minimum, n // 4)
              if ac[i] > ac[i - 1] and ac[i] >= ac[i + 1] and ac[i] > 0.15]
    if not toppen:
        return None
    sterkste = max(ac[i] for i in toppen)
    steek = float(next(i for i in toppen if ac[i] > 0.7 * sterkste))
    for k in range(1, int(0.6 * n / steek) + 1):
        verwacht = k * steek
        straal = max(2, int(0.2 * steek / k ** 0.5))
        lo = int(round(verwacht)) - straal
        hi = int(round(verwacht)) + straal + 1
        if lo < 1 or hi >= n - 1:
            break
        i = lo + int(np.argmax(ac[lo:hi]))
        if ac[i] < 0.1:
            break
        if i in (lo, hi - 1):  # geen echte top
            continue
        a, c, e = ac[i - 1], ac[i], ac[i + 1]
        noemer = a - 2 * c + e
        steek = (i + (0.5 * (a - e) / noemer if noemer else 0)) / k
    return steek


def _inkt(recht):
    g = cv2.GaussianBlur(naar_grijs(recht), (3, 3), 0)
    blok = max(15, min(g.shape) // 20) | 1
    return cv2.adaptiveThreshold(g, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                 cv2.THRESH_BINARY_INV, blok, 7)


def verhouding_steek(beeld, hoeken, beeldvorm, lang=900):
    start = verhouding_geometrie(hoeken, beeldvorm)
    recht, _ = _warp(naar_grijs(beeld), hoeken, start, lang)
    inkt = _inkt(recht)
    px, py = meet_steek(inkt, 0), meet_steek(inkt, 1)
    if not px or not py:
        return start
    # Een correctie van meer dan 25% betekent dat een steek fout gemeten is.
    return start * py / px if 0.8 < py / px < 1.25 else start


def schat_verhouding(beeld, hoeken, methode="steek"):
    hoeken = np.asarray(hoeken, np.float64)
    if methode == "zijden":
        return verhouding_zijden(hoeken)
    if methode == "geometrie":
        return verhouding_geometrie(hoeken, beeld.shape)
    if methode == "steek":
        return verhouding_steek(beeld, hoeken, beeld.shape)
    raise ValueError(f"onbekende methode: {methode}")


def trek_recht(beeld, hoeken, methode="steek", lang=900):
    """Trekt het rooster recht; de langste zijde wordt `lang` pixels."""
    v = schat_verhouding(beeld, hoeken, methode)
    recht, H = _warp(beeld, hoeken, v, lang)
    return Rechtgetrokken(recht, H, v)
