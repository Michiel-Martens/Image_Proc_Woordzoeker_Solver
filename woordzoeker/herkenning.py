"""Stap 5: letters herkennen.

Elke letter wordt genormaliseerd tot een vierkant beeldje en vergeleken met
voorbeelden uit `model/letters.npz` (gemaakt door tools/maak_letters.py).

- template: genormaliseerde kruiscorrelatie met een gemiddelde letter per lettertype
- hog_knn:  HOG-kenmerken en de k dichtste voorbeelden
- hog_svm:  HOG-kenmerken en een lineaire SVM (een tegen de rest)
- hu_knn:   Hu-momenten en de k dichtste voorbeelden
- combi:    template, met hog_knn als scheidsrechter bij bijna gelijke scores (standaard)

OpenCV 5 heeft geen HOGDescriptor en geen cv2.ml, dus HOG, k-NN en SVM staan hier in NumPy.
"""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np

ALFABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
METHODES = ("template", "hog_knn", "hog_svm", "hu_knn", "combi")
KNN_GEWICHT = 0.05
N = 32
MODEL = Path(__file__).parent / "model" / "letters.npz"


@dataclass
class Herkend:
    letters: np.ndarray   # rijen x kolommen, '?' voor een lege cel
    scores: np.ndarray    # rijen x kolommen x 26
    centra: np.ndarray    # rijen x kolommen x 2 in het rechtgetrokken beeld
    draaiing: int         # aantal kwartslagen (tegen de klok) om het rooster rechtop te zetten
    celgrootte: float

    @property
    def rang(self):
        """Rang van elke letter per cel: 0 = meest waarschijnlijk."""
        return np.argsort(np.argsort(-self.scores, axis=-1), axis=-1)


def normaliseer(inkt):
    """Snijdt de inkt (0..1) uit en centreert die, met behoud van verhouding, in N x N."""
    ys, xs = np.where(inkt > 0.35)
    uit = np.zeros((N, N), np.float32)
    if len(xs) == 0:
        return uit
    stuk = inkt[ys.min():ys.max() + 1, xs.min():xs.max() + 1].astype(np.float32)
    h, b = stuk.shape
    s = (N - 6) / max(h, b)
    nb, nh = max(1, round(b * s)), max(1, round(h * s))
    stuk = cv2.resize(stuk, (nb, nh), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)
    y, x = (N - nh) // 2, (N - nb) // 2
    uit[y:y + nh, x:x + nb] = stuk
    return np.clip(uit, 0, 1)


def snij_letters(letters, raster, soort="zacht"):
    """Genormaliseerde letter per cel (rijen*kolommen x N x N) en welke cellen gevuld zijn."""
    uit, gevuld = [], []
    for r in range(raster.rijen):
        for k in range(raster.kolommen):
            vak = raster.vak(letters, r, k)
            gevuld.append(vak is not None)
            if vak is None:
                uit.append(np.zeros((N, N), np.float32))
                continue
            x, y, b, h = vak
            s = np.s_[max(0, y - 2):y + h + 2, max(0, x - 2):x + b + 2]
            masker = np.isin(letters.labels[s], [i + 1 for i in raster.cellen[r][k]])
            if soort == "binair":
                uit.append(normaliseer(masker.astype(np.float32)))
            else:
                # Zachte rand meenemen, maar niets van buren of lijnresten.
                ruim = cv2.dilate(masker.astype(np.uint8), np.ones((5, 5), np.uint8))
                uit.append(normaliseer(letters.zacht[s] * ruim))
    return np.array(uit), np.array(gevuld)


def hog(x, cel=8, bins=9):
    """HOG voor een stapel beelden n x N x N: cellen van 8 px, blokken van 2 x 2 cellen."""
    x = np.asarray(x, np.float32)
    n = len(x)
    gx, gy = np.zeros_like(x), np.zeros_like(x)
    gx[:, :, 1:-1] = x[:, :, 2:] - x[:, :, :-2]
    gy[:, 1:-1] = x[:, 2:] - x[:, :-2]
    sterkte = np.hypot(gx, gy)
    hoek = (np.arctan2(gy, gx) % np.pi) / np.pi * bins
    laag = np.floor(hoek).astype(int) % bins
    deel = hoek - np.floor(hoek)
    c = N // cel
    hist = np.zeros((n, c, c, bins), np.float32)
    for b in range(bins):  # lineaire verdeling over twee naburige richtingen
        w = sterkte * ((laag == b) * (1 - deel) + ((laag + 1) % bins == b) * deel)
        hist[..., b] = w.reshape(n, c, cel, c, cel).sum((2, 4))
    blokken = np.concatenate([hist[:, :-1, :-1], hist[:, :-1, 1:], hist[:, 1:, :-1], hist[:, 1:, 1:]], -1)
    for _ in range(2):  # L2-Hys: normaliseren, afkappen, opnieuw normaliseren
        blokken = np.minimum(blokken / (np.linalg.norm(blokken, axis=-1, keepdims=True) + 1e-3), 0.2)
    blokken /= np.linalg.norm(blokken, axis=-1, keepdims=True) + 1e-3
    return blokken.reshape(n, -1)


def hu(x):
    uit = []
    for b in x:
        m = cv2.HuMoments(cv2.moments(b)).ravel()
        uit.append(-np.sign(m) * np.log10(np.abs(m) + 1e-12))
    return np.array(uit, np.float32)


def train_svm(X, y, klassen=26, c=10.0, stappen=400):
    """Lineaire SVM, een tegen de rest, met kwadratische hinge en Nesterov-gradient."""
    X1 = np.hstack([X, np.ones((len(X), 1), np.float32)])
    T = np.where(y[:, None] == np.arange(klassen), 1.0, -1.0).astype(np.float32)
    g = np.where(T > 0, klassen / 2, 1.0).astype(np.float32)  # weinig positieve voorbeelden per klasse
    L = 1 + 2 * c * g.max() * np.linalg.norm(X1, 2) ** 2 / len(X)
    W = V = np.zeros((X1.shape[1], klassen), np.float32)
    t = 1.0
    for _ in range(stappen):
        marge = np.maximum(0, 1 - T * (X1 @ V)) * g
        grad = V - 2 * c / len(X) * X1.T @ (T * marge)
        W_n, t_n = V - grad / L, (1 + np.sqrt(1 + 4 * t * t)) / 2
        V, W, t = W_n + (t - 1) / t_n * (W_n - W), W_n, t_n
    return W


def _eenheid(x):
    x = x.reshape(len(x), -1)
    x = x - x.mean(1, keepdims=True)
    return x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-6)


def _knn(X, y, Q, k):
    """Score per letter: afstandsgewogen stemmen van de k dichtste voorbeelden."""
    d = np.maximum(0, (Q ** 2).sum(1)[:, None] + (X ** 2).sum(1)[None] - 2 * Q @ X.T)
    idx = np.argpartition(d, k, axis=1)[:, :k]
    dk = np.take_along_axis(d, idx, 1)
    w = 1 / (dk + 1e-3)
    # Kleine bijdrage van het dichtste voorbeeld per letter, zodat elke letter een rang krijgt.
    scores = np.stack([-d[:, y == c].min(1) for c in range(26)], 1) * 1e-3
    for c in range(26):
        scores[:, c] += (w * (y[idx] == c)).sum(1) / w.sum(1)
    return scores


def kies_draaiing(x, draaiingen=(0, 1, 2, 3)):
    """Het kader zegt niet wat boven is: neem de kwartslag met de beste gemiddelde templatescore."""
    t = herkenner("template")
    return max(draaiingen, key=lambda d: t.scores(np.rot90(x, d, axes=(1, 2)).copy()).max(1).mean())


class Herkenner:
    def __init__(self, methode="combi", soort="zacht", pad=MODEL):
        if methode not in METHODES:
            raise ValueError(f"onbekende methode: {methode}")
        if not Path(pad).exists():
            raise FileNotFoundError(f"{pad} ontbreekt; maak het met: python -m tools.maak_letters")
        self.methode, self.soort = methode, soort
        if methode == "combi":
            self.delen = herkenner("template", soort), herkenner("hog_knn", soort)
            return
        d = np.load(pad)
        X = d["beelden"].astype(np.float32) / 255
        self.y = d["y"].astype(int)
        if soort == "binair":
            X = np.array([normaliseer((b > 0.5).astype(np.float32)) for b in X])
        if methode == "template":
            fonts = d["font"]
            paren = [(f, c) for f in np.unique(fonts) for c in range(26)]
            self.X = _eenheid(np.array([X[(fonts == f) & (self.y == c)].mean(0) for f, c in paren]))
            self.y = np.array([c for _, c in paren])
        elif methode == "hog_knn":
            self.X = hog(X)
        elif methode == "hog_svm":
            self.W = d[f"svm_{soort}"]
        else:
            H = hu(X)
            self.mu, self.sd = H.mean(0), H.std(0) + 1e-6
            self.X = (H - self.mu) / self.sd

    def scores(self, x):
        """n x 26 scores voor genormaliseerde letters."""
        if self.methode == "combi":
            return self.delen[0].scores(x) + KNN_GEWICHT * self.delen[1].scores(x)
        if self.methode == "template":
            c = _eenheid(x) @ self.X.T
            return np.stack([c[:, self.y == i].max(1) for i in range(26)], 1)
        if self.methode == "hog_knn":
            return _knn(self.X, self.y, hog(x), 7)
        if self.methode == "hog_svm":
            f = hog(x)
            return f @ self.W[:-1] + self.W[-1]
        return _knn(self.X, self.y, (hu(x) - self.mu) / self.sd, 7)

    def herken(self, letters, raster, draaiingen=(0, 1, 2, 3)):
        x, gevuld = snij_letters(letters, raster, self.soort)
        d = kies_draaiing(x[gevuld], draaiingen) if gevuld.any() else 0
        s = self.scores(np.rot90(x, d, axes=(1, 2)).copy())
        tekst = np.array(list(ALFABET))[s.argmax(1)]
        tekst[~gevuld] = "?"
        vorm = (raster.rijen, raster.kolommen)
        draai = lambda a: np.rot90(a, d, axes=(0, 1)).copy()
        return Herkend(draai(tekst.reshape(vorm)), draai(s.reshape(*vorm, 26)), draai(raster.centra), d, raster.celgrootte)


@lru_cache(maxsize=None)
def herkenner(methode="combi", soort="zacht"):
    return Herkenner(methode, soort)
