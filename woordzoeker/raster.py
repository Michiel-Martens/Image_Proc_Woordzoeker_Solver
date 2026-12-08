"""Stap 4: aantal rijen en kolommen bepalen en elke letter aan een cel koppelen."""
from dataclasses import dataclass

import cv2
import numpy as np

METHODES = ("clustering", "steek", "hough")


@dataclass
class Raster:
    rijen: int
    kolommen: int
    centra: np.ndarray    # rijen x kolommen x 2, in het rechtgetrokken beeld
    cellen: list          # cellen[r][k] = indices van de componenten in die cel
    celgrootte: float

    def vak(self, letters, r, k):
        """Omsluitend vak (x, y, b, h) van de letter in een cel, of None."""
        idx = self.cellen[r][k]
        if not idx:
            return None
        v = letters.vakken[idx]
        x, y = v[:, 0].min(), v[:, 1].min()
        return int(x), int(y), int((v[:, 0] + v[:, 2]).max() - x), int((v[:, 1] + v[:, 3]).max() - y)


def _as_clustering(c, maat):
    """Groepeert posities waar het gat groter is dan een halve letter; geeft de groepsmiddens."""
    c = np.sort(c)
    groepen = np.split(c, np.where(np.diff(c) > 0.5 * maat)[0] + 1)
    vol = np.median([len(g) for g in groepen])
    return np.array([np.median(g) for g in groepen if len(g) >= 0.3 * vol])


def _as_steek(c, gewicht, steek):
    """Past een regelmatig rooster (fase + steek) aan op de posities.

    Gewogen met het inktoppervlak: lijnresten zijn dun en tellen zo amper mee.
    """
    n_cel = np.ptp(c) / steek
    # Verfijn de steek rond de schatting: de posities moeten op dezelfde fase uitkomen.
    marge = min(0.15, 0.6 / max(n_cel, 1))
    proef = steek * np.linspace(1 - marge, 1 + marge, 121)
    z = np.exp(2j * np.pi * c[None] / proef[:, None]) @ gewicht
    i = int(np.argmax(np.abs(z)))
    steek, fase = proef[i], (np.angle(z[i]) / (2 * np.pi) * proef[i]) % proef[i]
    idx = np.round((c - fase) / steek).astype(int)
    telling = np.bincount(idx - idx.min(), weights=gewicht)
    vol = np.where(telling >= 0.3 * np.median(telling[telling > 0]))[0] + idx.min()
    return fase + steek * np.arange(vol.min(), vol.max() + 1)


def _as_hough(inkt, steek, verticaal):
    """Celmiddens tussen gevonden rasterlijnen; None als er te weinig lijnen zijn."""
    n = inkt.shape[0] if verticaal else inkt.shape[1]
    lijnen = cv2.HoughLines(inkt, 1, np.pi / 720, int(0.6 * n))
    if lijnen is None:
        return None
    rho, theta = lijnen.reshape(-1, 2).T
    doel = 0 if verticaal else np.pi / 2
    afwijking = np.abs(theta - doel)
    if verticaal:
        afwijking = np.minimum(afwijking, np.pi - theta)
    # Positie van de lijn halverwege het beeld, zodat een kleine hoek niet stoort.
    h = afwijking < np.deg2rad(2)
    if verticaal:
        pos = (rho[h] - inkt.shape[0] / 2 * np.sin(theta[h])) / np.cos(theta[h])
    else:
        pos = (rho[h] - inkt.shape[1] / 2 * np.cos(theta[h])) / np.sin(theta[h])
    if len(pos) < 3:
        return None
    pos = np.sort(pos)
    groepen = np.split(pos, np.where(np.diff(pos) > 0.4 * steek)[0] + 1)
    p = np.array([np.mean(g) for g in groepen])
    return (p[1:] + p[:-1]) / 2 if len(p) >= 3 else None


def _verfijn(centra, cellen, posities):
    """Past x(r,k) en y(r,k) als kwadratisch vlak aan op de gevonden letters.

    Een homografie laat bij lensvervorming of bol papier een kromming over; een
    kwadratisch vlak volgt die, terwijl losse letters (Q, J) weinig invloed hebben.
    """
    R, K = centra.shape[:2]
    rk, p = [], []
    for r in range(R):
        for k in range(K):
            if len(cellen[r][k]) == 1:
                rk.append((r, k))
                p.append(posities[cellen[r][k][0]])
    if len(p) < 24 or R < 4 or K < 4:
        return centra
    rk, p = np.array(rk, float), np.array(p)

    def basis(r, k):
        r, k = r / (R - 1) * 2 - 1, k / (K - 1) * 2 - 1
        return np.stack([np.ones_like(r), r, k, r * k, r * r, k * k, r * r * k, r * k * k], -1)
    A = basis(rk[:, 0], rk[:, 1])
    gewicht = np.ones(len(p))
    for _ in range(4):  # herwogen kleinste kwadraten
        W = np.sqrt(gewicht)[:, None]
        coef = np.linalg.lstsq(A * W, p * W, rcond=None)[0]
        res = np.linalg.norm(A @ coef - p, axis=1)
        s = 1.5 * np.median(res) + 1e-6
        gewicht = 1 / np.maximum(1, res / s)
    gk, gr = np.meshgrid(np.arange(K, dtype=float), np.arange(R, dtype=float))
    return basis(gr, gk) @ coef


def _koppel(posities, centra, celgrootte):
    """Koppelt elk component aan het dichtste celcentrum; wat op een celgrens ligt valt weg."""
    R, K = centra.shape[:2]
    cellen = [[[] for _ in range(K)] for _ in range(R)]
    plat = centra.reshape(-1, 2)
    for i, p in enumerate(posities):
        d = np.abs(plat - p).max(1)
        j = int(np.argmin(d))
        if d[j] <= 0.38 * celgrootte:
            cellen[j // K][j % K].append(i)
    return cellen


def bepaal_raster(letters, methode="steek", inkt_met_lijnen=None, verfijn=True):
    """Bepaalt het raster; None als dat niet lukt."""
    if len(letters.vakken) < 9:
        return None
    c = letters.centra
    maat = float(np.median(letters.vakken[:, 2:].max(1)))
    if methode == "clustering":
        xs, ys = _as_clustering(c[:, 0], maat), _as_clustering(c[:, 1], maat)
    elif methode == "steek":
        xs, ys = (_as_steek(c[:, i], letters.oppervlak.astype(float), letters.steek) for i in (0, 1))
    elif methode == "hough":
        xs = _as_hough(inkt_met_lijnen, letters.steek, True)
        ys = _as_hough(inkt_met_lijnen, letters.steek, False)
    else:
        raise ValueError(f"onbekende methode: {methode}")
    if xs is None or ys is None or len(xs) < 2 or len(ys) < 2:
        return None
    cel = float(np.median(np.concatenate([np.diff(xs), np.diff(ys)])))
    centra = np.stack(np.meshgrid(xs, ys), -1)
    cellen = _koppel(c, centra, cel)
    if verfijn:
        centra = _verfijn(centra, cellen, c)
        cellen = _koppel(c, centra, cel)
    return Raster(len(ys), len(xs), centra, cellen, cel)
