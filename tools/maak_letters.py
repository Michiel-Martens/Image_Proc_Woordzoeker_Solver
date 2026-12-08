"""Maakt woordzoeker/model/letters.npz: voorbeeldletters en de getrainde SVM.

De lettertypes hieronder komen bewust niet voor in de testset (tools/maak_testset.py).
Zo meet de evaluatie hoe goed de herkenning werkt op lettertypes die ze nooit zag.
Elke letter wordt op meerdere resoluties vervaagd, zoals een camera dat doet.

    python -m tools.maak_letters
"""
from pathlib import Path

import cv2
import numpy as np

from tools.maak_testset import FONTMAP, FONTS as TESTFONTS
from woordzoeker.herkenning import ALFABET, MODEL, N, hog, normaliseer, train_svm

FONTS = ["segoeui", "segoeuib", "trebuc", "trebucbd", "consola", "corbel", "Candara", "constan", "pala",
         "lucon", "framd", "GOTHIC", "GARA", "BOOKOS", "CENTURY", "ROCK", "GIL_____", "LSANS", "malgun",
         "ebrima", "micross", "bahnschrift", "PER_____", "TCM_____", "LTYPE", "MAIAN", "segoepr", "sylfaen",
         "FRABK", "LBRITE", "CALIFR", "ARLRDBD", "ARIALN", "REFSAN", "LHANDW", "LFAX"]
# (letterhoogte in camerapixels, onscherpte in camerapixels)
DEGRADATIES = [(6, .4), (6, .8), (8, .4), (8, 1.0), (11, .5), (11, 1.3), (16, .6), (16, 2.0), (26, .8),
               (26, 2.8), (40, 1.0), (12, "beweging")]


def render(font, letter, h=160):
    vak = np.full((2 * h, 3 * h), 255, np.uint8)
    _, vak = cv2.putText(vak, letter, (h // 2, int(1.5 * h)), 0, font, h)
    ys, xs = np.where(vak < 128)
    if len(xs) == 0:
        raise ValueError(f"niets gerenderd voor {letter}")
    return 1 - vak[ys.min():ys.max() + 1, xs.min():xs.max() + 1].astype(np.float32) / 255


def degradeer(rng, glyph, hoogte, blur):
    """Verkleint een letter tot camerapixels, vervaagt, voegt ruis toe en vergroot terug."""
    rand = 40
    g = cv2.copyMakeBorder(glyph, rand, rand, rand, rand, cv2.BORDER_CONSTANT, value=0)
    h, b = g.shape
    hoek = np.deg2rad(rng.normal(0, 2))
    A = np.array([[np.cos(hoek), -np.sin(hoek) + rng.normal(0, .03)], [np.sin(hoek), np.cos(hoek)]])
    A[0] *= rng.uniform(0.95, 1.05)
    c = np.array([b / 2, h / 2])
    g = cv2.warpAffine(g, np.column_stack([A, c - A @ c]), (b, h), flags=cv2.INTER_LINEAR)
    s = hoogte / glyph.shape[0]
    # Willekeurige ligging ten opzichte van het pixelraster.
    M = np.array([[1, 0, rng.uniform(0, 1 / s)], [0, 1, rng.uniform(0, 1 / s)]])
    g = cv2.warpAffine(g, M, (b, h))
    g = cv2.resize(g, (max(4, round(b * s)), max(4, round(h * s))), interpolation=cv2.INTER_AREA)
    g = cv2.copyMakeBorder(g, 5, 5, 5, 5, cv2.BORDER_CONSTANT, value=0)
    if blur == "beweging":
        kern = np.zeros((5, 5), np.float32)
        kern[2] = 0.2
        kern = cv2.warpAffine(kern, cv2.getRotationMatrix2D((2, 2), rng.uniform(0, 180), 1), (5, 5))
        g = cv2.filter2D(g, -1, kern / kern.sum())
    else:
        g = cv2.GaussianBlur(g, (0, 0), blur)
    g = g + rng.normal(0, 0.02, g.shape).astype(np.float32)
    g = cv2.resize(g, None, fx=30 / hoogte, fy=30 / hoogte, interpolation=cv2.INTER_CUBIC)
    g = cv2.GaussianBlur(g, (3, 3), 0)
    top = np.percentile(g[g > 0.3 * g.max()], 60)
    g = np.clip(g / top, 0, 1)
    # Alleen de letter zelf, net zoals snij_letters dat doet.
    masker = cv2.dilate((g > 0.45).astype(np.uint8), np.ones((5, 5), np.uint8))
    return normaliseer(g * masker)


def main():
    assert not {f.lower() for f in FONTS} & set(TESTFONTS)
    rng = np.random.default_rng(0)
    beelden, y, fontnr = [], [], []
    for fi, naam in enumerate(FONTS):
        font = cv2.FontFace(str(FONTMAP / f"{naam}.ttf"))
        for c, letter in enumerate(ALFABET):
            glyph = render(font, letter)
            for hoogte, blur in DEGRADATIES:
                beelden.append(degradeer(rng, glyph, hoogte, blur))
                y.append(c)
                fontnr.append(fi)
    X, y = np.array(beelden, np.float32), np.array(y)
    binair = np.array([normaliseer((b > 0.5).astype(np.float32)) for b in X])
    svm = {"svm_zacht": train_svm(hog(X), y), "svm_binair": train_svm(hog(binair), y)}
    for naam, data in (("zacht", X), ("binair", binair)):
        W = svm[f"svm_{naam}"]
        print(naam, "juist op trainingsdata:", np.mean((hog(data) @ W[:-1] + W[-1]).argmax(1) == y).round(4))
    MODEL.parent.mkdir(exist_ok=True)
    np.savez_compressed(MODEL, beelden=(X * 255).round().astype(np.uint8), y=y.astype(np.uint8),
                        font=np.array(fontnr, np.uint8), fontnamen=np.array(FONTS), **svm)
    print(len(X), "voorbeelden,", len(FONTS), "lettertypes,", MODEL.stat().st_size // 1024, "kB")
    # Overzicht voor de readme: een lettertype per rij.
    rijen = [np.hstack([X[(np.array(fontnr) == f) & (y == c)][4] for c in range(26)]) for f in range(len(FONTS))]
    Path("resultaten").mkdir(exist_ok=True)
    cv2.imwrite("resultaten/trainingsletters.png", 255 - (np.vstack(rijen) * 255).astype(np.uint8))


if __name__ == "__main__":
    main()
