"""Stap 6: woorden zoeken in 8 richtingen."""
import unicodedata
from dataclasses import dataclass
from pathlib import Path

import numpy as np

RICHTINGEN = [(0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1)]


@dataclass
class Vondst:
    woord: str
    cellen: list   # [(rij, kolom), ...] in leesvolgorde
    fouten: int    # aantal letters dat anders herkend was


def normaliseer_woord(w):
    """Hoofdletters zonder accenten, spaties of leestekens."""
    w = unicodedata.normalize("NFKD", w).upper()
    return "".join(c for c in w if "A" <= c <= "Z")


def lees_woordenlijst(pad):
    woorden = (normaliseer_woord(r) for r in Path(pad).read_text(encoding="utf-8-sig").splitlines())
    return list(dict.fromkeys(w for w in woorden if len(w) >= 2))


def toegelaten_fouten(woord):
    """Korte woorden moeten exact kloppen, anders zijn er te veel toevalstreffers."""
    return 0 if len(woord) < 5 else 1 if len(woord) < 8 else 2


def zoek_woord(letters, woord, rang=None, top=3):
    """Beste plaats van een woord, of None.

    Een fout telt enkel mee als de gezochte letter bij de `top` beste kandidaten
    van die cel zat (`rang`: rijen x kolommen x 26).
    """
    R, K = letters.shape
    n = len(woord)
    grens = toegelaten_fouten(woord) if rang is not None else 0
    codes = [ord(c) - 65 for c in woord]
    # Per letter van het woord: waar staat die exact en waar is hij denkbaar?
    exact = [letters == c for c in woord]
    mogelijk = exact if rang is None else [e | (rang[..., c] < top) for e, c in zip(exact, codes)]
    beste = None
    for dr, dk in RICHTINGEN:
        r0, r1 = max(0, -dr * (n - 1)), min(R, R - dr * (n - 1))
        k0, k1 = max(0, -dk * (n - 1)), min(K, K - dk * (n - 1))
        if r0 >= r1 or k0 >= k1:
            continue
        ok = np.ones((r1 - r0, k1 - k0), bool)
        fouten = np.zeros((r1 - r0, k1 - k0), int)
        for i in range(n):
            s = np.s_[r0 + dr * i:r1 + dr * i, k0 + dk * i:k1 + dk * i]
            ok &= mogelijk[i][s]
            fouten += ~exact[i][s]
        fouten[~ok] = n + 1
        r, k = np.unravel_index(np.argmin(fouten), fouten.shape)
        f = int(fouten[r, k])
        if f <= grens and (beste is None or f < beste.fouten):
            beste = Vondst(woord, [(int(r0 + r + dr * i), int(k0 + k + dk * i)) for i in range(n)], f)
    return beste


def zoek(letters, woorden, rang=None):
    """Alle gevonden woorden, in de volgorde van de lijst."""
    vondsten = (zoek_woord(letters, w, rang) for w in woorden)
    return [v for v in vondsten if v is not None]


def kies_woordenlijst(letters, lijsten, rang=None):
    """Kiest uit {naam: woorden} de lijst waarvan het grootste deel gevonden wordt."""
    return max(lijsten, key=lambda n: (len(zoek(letters, lijsten[n], rang)) / max(1, len(lijsten[n])), n))
