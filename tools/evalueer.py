"""Meet stap 1 en 2 op een gelabelde testset en schrijft tabellen weg.

    python -m tools.evalueer --data data/synthetisch --uit resultaten/stap1_2.md
"""
import argparse
import json
import time
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np

from woordzoeker.perspectief import schat_verhouding, transformeer, VERHOUDINGEN
from woordzoeker.rooster import vind_rooster

GRENS = 0.25  # gevonden = elke hoek binnen een kwart cel van de echte hoek
ZONDER = ("zonder_kader", "zonder_kader_hele_pagina")  # hier bestaat geen kader: goed = niets teruggeven

STAP1 = {
    "adaptief + grootste": dict(binarisatie="adaptief", selectie="grootste"),
    "otsu + grootste": dict(binarisatie="otsu", selectie="grootste"),
    "canny + grootste": dict(binarisatie="canny", selectie="grootste"),
    "adaptief + inhoud": dict(binarisatie="adaptief", selectie="inhoud"),
    "otsu + inhoud": dict(binarisatie="otsu", selectie="inhoud"),
    "canny + inhoud": dict(binarisatie="canny", selectie="inhoud"),
    "adaptief + inhoud, globale verfijning": dict(binarisatie="adaptief", selectie="inhoud", verfijn="globaal"),
    "adaptief + inhoud, zonder verfijning": dict(binarisatie="adaptief", selectie="inhoud", verfijn=None),
}
STANDAARD = "adaptief + inhoud"


def hoekfout(gevonden, echt):
    """Grootste hoekfout in pixels, los van welke hoek als eerste genoemd wordt."""
    return min(np.linalg.norm(np.roll(gevonden, k, 0) - echt, axis=1).max() for k in range(4))


def celgrootte(label):
    c = np.array(label["centra"])
    return float(np.mean([np.linalg.norm(np.diff(c, axis=0), axis=-1).mean(),
                          np.linalg.norm(np.diff(c, axis=1), axis=-1).mean()]))


def celvorm(centra, hoeken, verhouding):
    """Verhouding celbreedte/celhoogte na rechttrekken (1 = vierkant)."""
    doel = np.array([[0, 0], [verhouding, 0], [verhouding, 1], [0, 1]], np.float32)
    r = transformeer(centra, cv2.getPerspectiveTransform(np.asarray(hoeken, np.float32), doel))
    return (np.linalg.norm(np.diff(r, axis=1), axis=-1).mean()
            / np.linalg.norm(np.diff(r, axis=0), axis=-1).mean())


def restfout(centra, hoeken):
    """Afwijking van de lettercentra t.o.v. een perfect regelmatig raster, in cellen.

    Dit meet of de homografie het perspectief echt weghaalt, los van de verhouding.
    """
    doel = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], np.float32)
    r = transformeer(centra, cv2.getPerspectiveTransform(np.asarray(hoeken, np.float32), doel))
    R, K = r.shape[:2]
    ki, ri = np.meshgrid(np.arange(K), np.arange(R))
    fx = r[..., 0] - np.polyval(np.polyfit(ki.ravel(), r[..., 0].ravel(), 1), ki)
    fy = r[..., 1] - np.polyval(np.polyfit(ri.ravel(), r[..., 1].ravel(), 1), ri)
    px = np.diff(r[..., 0], axis=1).mean()
    py = np.diff(r[..., 1], axis=0).mean()
    return float(np.hypot(fx / px, fy / py).max())


def tabel(kop, rijen):
    uit = ["| " + " | ".join(kop) + " |", "|" + "---|" * len(kop)]
    return "\n".join(uit + ["| " + " | ".join(r) + " |" for r in rijen])


def pct(x):
    return f"{100 * np.mean(x):.1f}%" if len(x) else "-"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data", type=Path, default=Path("data/synthetisch"))
    ap.add_argument("--uit", type=Path, default=Path("resultaten/stap1_2.md"))
    a = ap.parse_args()
    labels = json.loads((a.data / "labels.json").read_text(encoding="utf-8"))
    condities = list(dict.fromkeys(l["conditie"] for l in labels.values()))
    metend = [c for c in condities if c not in ZONDER]

    ok = defaultdict(list)         # (methode, conditie) -> gelukt?
    fout = defaultdict(list)       # methode -> hoekfout in pixels, enkel gevonden roosters
    tijd = defaultdict(list)
    vals = defaultdict(list)       # methode -> vals alarm zonder kader
    vorm = defaultdict(list)       # (bron, methode, conditie) -> |celvorm - 1|
    rest = defaultdict(list)
    mislukt = []
    for bestand, l in labels.items():
        beeld = cv2.imread(str(a.data / bestand))
        if beeld is None:
            raise FileNotFoundError(a.data / bestand)
        echt, centra = np.array(l["hoeken"]), np.array(l["centra"])
        cond, cel = l["conditie"], celgrootte(l)
        for naam, opties in STAP1.items():
            t = time.perf_counter()
            gevonden = vind_rooster(beeld, **opties)
            tijd[naam].append((time.perf_counter() - t) * 1000)
            if cond in ZONDER:
                vals[naam].append(gevonden is not None)
                continue
            f = np.inf if gevonden is None else hoekfout(gevonden, echt)
            goed = f < GRENS * cel
            ok[naam, cond].append(goed)
            if goed:
                fout[naam].append(f)
                krom = "krom" if cond in ("lens", "gebogen") else "vlak"
                fout[naam, krom].append(f)
            if naam == STANDAARD:
                if not goed:
                    mislukt.append(f"{bestand}: " + ("niets gevonden" if gevonden is None else f"hoekfout {f:.0f} px"))
                else:
                    k = min(range(4), key=lambda k: np.linalg.norm(np.roll(gevonden, k, 0) - echt, axis=1).max())
                    hk = np.roll(gevonden, k, 0)
                    rest[cond].append(restfout(centra, hk))
                    for m in VERHOUDINGEN:
                        vorm["gevonden", m, cond].append(abs(celvorm(centra, hk, schat_verhouding(beeld, hk, m)) - 1))
        if cond not in ZONDER:
            for m in VERHOUDINGEN:
                vorm["echt", m, cond].append(abs(celvorm(centra, echt, schat_verhouding(beeld, echt, m)) - 1))

    delen = [f"# Meting stap 1 en 2\n\n{len(labels)} beelden, {len(condities)} condities."]
    rijen = []
    for naam in STAP1:
        alles = [x for c in metend for x in ok[naam, c]]
        rijen.append([naam, pct(alles), f"{np.median(fout[naam]):.2f}", f"{np.percentile(fout[naam], 95):.2f}",
                      f"{np.percentile(fout[naam, 'vlak'], 95):.2f}", f"{np.percentile(fout[naam, 'krom'], 95):.2f}",
                      pct(vals[naam]), f"{np.median(tijd[naam]):.0f}"])
    delen.append("## Stap 1: totaal\n\n" + tabel(
        ["methode", "gevonden", "hoekfout mediaan (px)", "hoekfout p95 (px)", "p95 vlak", "p95 krom", "vals alarm zonder kader", "tijd (ms)"], rijen))
    namen = list(STAP1)[:6]
    delen.append("## Stap 1: gevonden per conditie\n\n" + tabel(
        ["conditie"] + namen, [[c] + [pct(ok[n, c]) for n in namen] for c in metend]))
    rijen = []
    for bron in ("echt", "gevonden"):
        for m in VERHOUDINGEN:
            v = np.array([x for c in metend for x in vorm[bron, m, c]]) * 100
            rijen.append([bron, m, f"{np.median(v):.2f}", f"{np.percentile(v, 95):.2f}", f"{v.max():.1f}"])
    delen.append("## Stap 2: afwijking van vierkante cellen (%)\n\n" + tabel(
        ["hoekpunten", "methode", "mediaan", "p95", "max"], rijen))
    delen.append("## Stap 2: p95-afwijking per conditie (%), gevonden hoekpunten, en restfout\n\n" + tabel(
        ["conditie"] + list(VERHOUDINGEN) + ["restfout mediaan (cel)", "restfout max (cel)"],
        [[c] + [f"{100 * np.percentile(vorm['gevonden', m, c], 95):.2f}" if vorm['gevonden', m, c] else "-" for m in VERHOUDINGEN]
         + ([f"{np.median(rest[c]):.3f}", f"{max(rest[c]):.3f}"] if rest[c] else ["-", "-"]) for c in metend]))
    delen.append(f"## Niet gevonden met '{STANDAARD}'\n\n" + ("\n".join("- " + m for m in mislukt) or "geen"))
    a.uit.parent.mkdir(parents=True, exist_ok=True)
    a.uit.write_text("\n\n".join(delen) + "\n", encoding="utf-8")
    print("\n\n".join(delen))


if __name__ == "__main__":
    main()
