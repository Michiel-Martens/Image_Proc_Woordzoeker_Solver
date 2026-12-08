"""Stap 3: rasterlijnen verwijderen en letters isoleren in het rechtgetrokken beeld."""
from dataclasses import dataclass

import cv2
import numpy as np

from .perspectief import _inkt, meet_steek
from .rooster import naar_grijs

BINARISATIES = ("adaptief", "adaptief-contrast", "otsu", "achtergrond")
LIJNMETHODES = ("opening", "dichten+opening", "component", "hough", "geen")


@dataclass
class Letters:
    labels: np.ndarray     # labelbeeld: 0 = achtergrond, i + 1 = component i
    vakken: np.ndarray   # n x 4: x, y, breedte, hoogte per component
    zacht: np.ndarray    # inkt als grijswaarde 0..1, met de belichting weggedeeld
    oppervlak: np.ndarray  # aantal inktpixels per component
    steek: float         # geschatte celgrootte in pixels

    @property
    def inkt(self):
        return np.where(self.labels > 0, 255, 0).astype(np.uint8)

    @property
    def centra(self):
        return self.vakken[:, :2] + (self.vakken[:, 2:] - 1) / 2


def schat_steek(grijs):
    """Celgrootte in pixels; de cellen zijn na stap 2 vierkant, dus x en y zijn gelijk."""
    inkt = _inkt(grijs)
    gemeten = [s for s in (meet_steek(inkt, 0), meet_steek(inkt, 1)) if s]
    # Een as die een veelvoud van de steek meet, geeft een te grote waarde: neem de kleinste.
    return min(gemeten) if gemeten else max(grijs.shape) / 14


def egaliseer(glad, steek):
    """Deelt de belichting weg: papier wordt 255, ook in de schaduw."""
    # Closing wist de inkt uit en laat de belichting over.
    k = max(9, int(0.6 * steek)) | 1
    achtergrond = cv2.morphologyEx(glad, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    achtergrond = cv2.GaussianBlur(achtergrond, (0, 0), k / 3)
    return np.clip(glad.astype(np.float32) / np.maximum(achtergrond, 1) * 255, 0, 255).astype(np.uint8)


def binariseer(grijs, steek, methode="achtergrond"):
    """Inkt wit op zwart."""
    glad = cv2.GaussianBlur(grijs, (3, 3), 0)
    if methode in ("adaptief", "adaptief-contrast"):
        venster = max(15, int(1.2 * steek)) | 1
        drempel = 10
        if methode == "adaptief-contrast":
            # Vaste drempel = vette letters bij hoog contrast, dus schaal mee met het contrast.
            kern = np.ones((max(3, int(0.8 * steek)),) * 2, np.uint8)
            contrast = cv2.subtract(cv2.dilate(glad, kern), cv2.erode(glad, kern))
            drempel = max(5.0, 0.25 * float(np.median(contrast)))
        return cv2.adaptiveThreshold(glad, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                     cv2.THRESH_BINARY_INV, venster, drempel)
    if methode == "otsu":
        return cv2.threshold(glad, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)[1]
    if methode == "achtergrond":
        return cv2.threshold(egaliseer(glad, steek), 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)[1]
    raise ValueError(f"onbekende binarisatie: {methode}")


def lijnmasker(inkt, steek, methode="opening"):
    """Masker van rasterlijnen en kader."""
    if methode == "opening":
        # Alleen rechte stukken langer dan een cel overleven: geen enkele letterhaal is zo lang.
        lengte = int(1.3 * steek)
        masker = np.zeros_like(inkt)
        for vorm in ((lengte, 1), (1, lengte)):
            kern = cv2.getStructuringElement(cv2.MORPH_RECT, vorm)
            masker |= cv2.morphologyEx(inkt, cv2.MORPH_OPEN, kern)
        return cv2.dilate(masker, np.ones((3, 3), np.uint8)) & inkt
    if methode == "dichten+opening":
        # Dunne lijnen breken door ruis of scheefstand: eerst dwars verdikken en
        # gaten dichten die kleiner zijn dan de ruimte tussen twee letters.
        lengte, gat = int(1.3 * steek), max(3, int(0.15 * steek))
        masker = np.zeros_like(inkt)
        for dwars, dicht, lang in (((1, 3), (gat, 1), (lengte, 1)), ((3, 1), (1, gat), (1, lengte))):
            kern = lambda v: cv2.getStructuringElement(cv2.MORPH_RECT, v)
            lijn = cv2.morphologyEx(cv2.dilate(inkt, kern(dwars)), cv2.MORPH_CLOSE, kern(dicht))
            masker |= cv2.morphologyEx(lijn, cv2.MORPH_OPEN, kern(lang))
        return masker & inkt
    if methode == "hough":
        masker = np.zeros_like(inkt)
        lijnen = cv2.HoughLinesP(inkt, 1, np.pi / 360, int(1.2 * steek), minLineLength=2 * steek, maxLineGap=3)
        for x1, y1, x2, y2 in ([] if lijnen is None else lijnen.reshape(-1, 4)):
            if min(abs(x2 - x1), abs(y2 - y1)) < 0.05 * max(abs(x2 - x1), abs(y2 - y1)):
                cv2.line(masker, (int(x1), int(y1)), (int(x2), int(y2)), 255, 3)
        return masker & inkt
    if methode in ("component", "geen"):
        return np.zeros_like(inkt)
    raise ValueError(f"onbekende lijnmethode: {methode}")


def isoleer_letters(recht, binarisatie="achtergrond", lijnen="opening"):
    """Geeft de lettercomponenten van een rechtgetrokken rooster."""
    grijs = naar_grijs(recht)
    steek = schat_steek(grijs)
    inkt = binariseer(grijs, steek, binarisatie)
    inkt = cv2.subtract(inkt, lijnmasker(inkt, steek, lijnen))
    n, labels, stats, _ = cv2.connectedComponentsWithStats(inkt, connectivity=8)
    x, y, b, h, opp = stats.T
    cx, cy = x + (b - 1) / 2, y + (h - 1) / 2
    H, B = inkt.shape
    rand = 0.25 * steek
    houd = np.maximum(b, h) >= 0.18 * steek                       # geen ruisspikkels
    houd &= opp >= 0.004 * steek ** 2
    if lijnen != "geen":
        houd &= np.maximum(b, h) <= 1.0 * steek                   # geen lijnen of kader
        houd &= (cx > rand) & (cx < B - rand) & (cy > rand) & (cy < H - rand)
    houd[0] = False
    nieuw = np.where(houd, np.cumsum(houd), 0)[labels]
    egaal = egaliseer(cv2.GaussianBlur(grijs, (3, 3), 0), steek).astype(np.float32)
    donker = np.percentile(egaal[nieuw > 0], 20) if (nieuw > 0).any() else 0.0
    zacht = np.clip((255 - egaal) / max(255 - donker, 20), 0, 1)
    return Letters(nieuw, stats[houd, :4].astype(int), zacht, stats[houd, 4].astype(int), float(steek))
