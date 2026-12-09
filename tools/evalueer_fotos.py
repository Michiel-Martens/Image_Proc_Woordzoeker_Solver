"""Meting op echte foto's in TestFotos/.

    python -m tools.evalueer_fotos

Per foto `naam.jpg` hoort een woordenlijst `naam.txt`. Een bestand `naam.rooster` (een rij letters per regel)
is optioneel: dan worden ook de letters geteld.
"""
from pathlib import Path

import cv2
import numpy as np

from woordzoeker.pijplijn import lees_woordzoeker
from woordzoeker.zoeken import lees_woordenlijst, zoek

MAP = Path(__file__).resolve().parent.parent / "TestFotos"


def meet(foto):
    beeld = cv2.imread(str(foto))
    if beeld is None:
        return f"| {foto.name} | niet leesbaar | | | |"
    woorden = lees_woordenlijst(foto.with_suffix(".txt"))
    g = lees_woordzoeker(beeld)
    if g is None:
        return f"| {foto.name} | geen rooster | | 0/{len(woorden)} | |"
    letters = g.herkend.letters
    rijen, kolommen = letters.shape
    juist_letters = ""
    echt_pad = foto.with_suffix(".rooster")
    if echt_pad.exists():
        echt = np.array([list(r.strip()) for r in echt_pad.read_text(encoding="utf-8").split() if r.strip()])
        if echt.shape == letters.shape:
            juist_letters = f"{int((echt == letters).sum())}/{echt.size}"
        else:
            juist_letters = f"afmetingen fout (echt {echt.shape[0]}x{echt.shape[1]})"
    vondsten = zoek(letters, woorden, g.herkend.rang)
    gemist = [w for w in woorden if w not in {v.woord for v in vondsten}]
    return (f"| {foto.name} | {rijen}x{kolommen} | {juist_letters} | {len(vondsten)}/{len(woorden)} | "
            f"{', '.join(gemist)} |")


def main():
    print("| Foto | Rooster | Letters juist | Woorden gevonden | Gemist |")
    print("|---|---|---|---|---|")
    for foto in sorted(MAP.glob("*.jpg")):
        print(meet(foto))


if __name__ == "__main__":
    main()
