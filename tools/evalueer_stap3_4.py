"""Meet stap 3 en 4 op roosters die stap 1 en 2 gevonden en rechtgetrokken hebben.

    python -m tools.evalueer_stap3_4 --data data/synthetisch --uit resultaten/stap3_4.md
"""
import argparse
import json
import time
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np

from tools.evalueer import GRENS, ZONDER, celgrootte, hoekfout, pct, tabel
from woordzoeker.letters import binariseer, isoleer_letters
from woordzoeker.perspectief import transformeer, trek_recht
from woordzoeker.raster import bepaal_raster
from woordzoeker.rooster import naar_grijs, vind_rooster

STAP3 = {
    "adaptief + dichten+opening": ("adaptief", "dichten+opening"),
    "otsu + dichten+opening": ("otsu", "dichten+opening"),
    "achtergrond + dichten+opening": ("achtergrond", "dichten+opening"),
    "achtergrond + opening": ("achtergrond", "opening"),
    "achtergrond + component": ("achtergrond", "component"),
    "adaptief-contrast + opening": ("adaptief-contrast", "opening"),
    "adaptief-contrast + component": ("adaptief-contrast", "component"),
    "adaptief-contrast + dichten+opening": ("adaptief-contrast", "dichten+opening"),
    "adaptief + opening": ("adaptief", "opening"),
    "adaptief + component": ("adaptief", "component"),
    "adaptief + hough": ("adaptief", "hough"),
    "adaptief + geen": ("adaptief", "geen"),
}
STAP4 = {
    "clustering": dict(methode="clustering"),
    "steek": dict(methode="steek"),
    "hough": dict(methode="hough"),
    "steek, zonder verfijning": dict(methode="steek", verfijn=False),
}
STANDAARD3, STANDAARD4 = "achtergrond + opening", "steek"


def scoor_letters(centra_comp, vakken, echt, cel):
    """(precies een component, meerdere, geen) per letter en het aantal valse componenten."""
    plat = echt.reshape(-1, 2)
    telling = np.zeros(len(plat), int)
    vals = 0
    for p in centra_comp:
        d = np.abs(plat - p).max(1)
        j = int(np.argmin(d))
        if d[j] < 0.35 * cel:
            telling[j] += 1
        else:
            vals += 1
    return (telling == 1).sum(), (telling > 1).sum(), (telling == 0).sum(), vals


def ink_iou(letters, raster, masker, echt, cel):
    """Overlap (IoU) per cel tussen de gekoppelde letterinkt en de echte letterinkt."""
    naar_cel = np.full(len(letters.vakken) + 1, -1)
    K = raster.kolommen
    for r in range(raster.rijen):
        for k in range(K):
            for i in raster.cellen[r][k]:
                naar_cel[i + 1] = r * K + k
    inkt = naar_cel[letters.labels]
    h = int(0.5 * cel)
    uit = []
    for j, (x, y) in enumerate(np.round(echt.reshape(-1, 2)).astype(int)):
        s = np.s_[max(0, y - h):y + h + 1, max(0, x - h):x + h + 1]
        a, b = inkt[s] == j, masker[s] > 110
        # Delen van buurcellen in het venster tellen niet mee bij de voorspelling.
        uit.append((a & b).sum() / max(1, (a | b).sum()))
    return np.array(uit)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data", type=Path, default=Path("data/synthetisch"))
    ap.add_argument("--uit", type=Path, default=Path("resultaten/stap3_4.md"))
    a = ap.parse_args()
    labels = json.loads((a.data / "labels.json").read_text(encoding="utf-8"))
    condities = [c for c in dict.fromkeys(l["conditie"] for l in labels.values()) if c not in ZONDER]
    s3 = defaultdict(lambda: np.zeros(5, int))  # goed, gesplitst, gemist, vals, totaal
    perfect3 = defaultdict(list)
    juist, fout, koppel, t3, t4 = (defaultdict(list) for _ in range(5))
    iou, raster_ok = defaultdict(list), defaultdict(list)
    mislukt, overgeslagen = [], 0
    for bestand, l in labels.items():
        if l["conditie"] in ZONDER:
            continue
        beeld = cv2.imread(str(a.data / bestand))
        if beeld is None:
            raise FileNotFoundError(a.data / bestand)
        hoeken = vind_rooster(beeld)
        if hoeken is None or hoekfout(hoeken, np.array(l["hoeken"])) > GRENS * celgrootte(l):
            overgeslagen += 1
            continue
        recht = trek_recht(beeld, hoeken)
        echt = transformeer(np.array(l["centra"]), recht.H)
        cel = float(np.linalg.norm(np.diff(echt, axis=0), axis=-1).mean())
        cond, stijl = l["conditie"], l["stijl"]
        masker = cv2.imread(str(a.data / bestand.replace(".jpg", "_masker.png")), cv2.IMREAD_GRAYSCALE)
        masker = cv2.warpPerspective(masker, recht.H, recht.beeld.shape[1::-1], flags=cv2.INTER_CUBIC)
        for naam, (bin_, lijn) in STAP3.items():
            t = time.perf_counter()
            letters = isoleer_letters(recht.beeld, bin_, lijn)
            t3[naam].append((time.perf_counter() - t) * 1000)
            g, sp, m, v = scoor_letters(letters.centra, letters.vakken, echt, cel)
            for sleutel in ((naam, "alles"), (naam, stijl), (naam, cond)):
                s3[sleutel] += (g, sp, m, v, echt.shape[0] * echt.shape[1])
            perfect3[naam].append(m == 0 and v == 0 and sp == 0)
            raster = bepaal_raster(letters, STANDAARD4)
            ok = raster is not None and (raster.rijen, raster.kolommen) == echt.shape[:2]
            raster_ok[naam].append(ok)
            if ok:
                waarden = ink_iou(letters, raster, masker, echt, cel)
                iou[naam].append(waarden)
                iou[naam, stijl].append(waarden)
        bin_, lijn = STAP3[STANDAARD3]
        letters = isoleer_letters(recht.beeld, bin_, lijn)
        grijs = naar_grijs(recht.beeld)
        for naam, opties in STAP4.items():
            t = time.perf_counter()
            ruw = binariseer(grijs, letters.steek, bin_) if naam == "hough" else None
            raster = bepaal_raster(letters, inkt_met_lijnen=ruw, **opties)
            t4[naam].append((time.perf_counter() - t) * 1000)
            goed = raster is not None and (raster.rijen, raster.kolommen) == echt.shape[:2]
            for sleutel in ((naam, "alles"), (naam, stijl), (naam, cond)):
                juist[sleutel].append(goed)
            if goed:
                f = np.abs(raster.centra - echt).max(-1) / cel
                krom = "krom" if cond in ("lens", "gebogen") else "vlak"
                fout[naam, krom].append(f.max())
                koppel[naam].append(np.mean([len(x) > 0 for rij in raster.cellen for x in rij]))
            elif naam == STANDAARD4:
                wat = "geen raster" if raster is None else f"{raster.rijen}x{raster.kolommen}"
                mislukt.append(f"{bestand}: {wat} in plaats van {echt.shape[0]}x{echt.shape[1]} ({l['font']}, {stijl})")

    d = lambda x: f"{100 * x:.2f}%"
    delen = [f"# Meting stap 3 en 4\n\n{len(juist[STANDAARD4, 'alles'])} roosters ({overgeslagen} overgeslagen omdat stap 1 ze niet vond)."]
    rijen = []
    for naam in STAP3:
        g, sp, m, v, n = s3[naam, "alles"]
        rijen.append([naam, d(g / n), d(sp / n), d(m / n), d(v / n), pct(perfect3[naam]), pct(raster_ok[naam]),
                      f"{np.median(np.concatenate(iou[naam])):.3f}", d(np.mean(np.concatenate(iou[naam]) < 0.5)),
                      d(np.mean(np.concatenate(iou[naam, "lijnen"]) < 0.5)), f"{np.median(t3[naam]):.0f}"])
    delen.append("## Stap 3: totaal (per letter)\n\n" + tabel(
        ["methode", "precies 1 component", "gesplitst", "gemist", "vals", "rooster foutloos", "raster juist (stap 4)", "IoU mediaan", "IoU < 0.5", "IoU < 0.5, rasterlijnen", "tijd (ms)"], rijen))
    delen.append("## Stap 3: letters met precies 1 component, per stijl en conditie\n\n" + tabel(
        ["groep"] + list(STAP3), [[c] + [d(s3[n, c][0] / s3[n, c][4]) if s3[n, c][4] else "-" for n in STAP3]
                                  for c in ["lijnen", "kader"] + condities]))
    rijen = []
    for naam in STAP4:
        e = lambda soort: f"{np.median(fout[naam, soort]):.3f} / {max(fout[naam, soort]):.3f}" if fout[naam, soort] else "-"
        rijen.append([naam, pct(juist[naam, "alles"]), pct(juist[naam, "lijnen"]), pct(juist[naam, "kader"]),
                      e("vlak"), e("krom"), f"{100 * np.mean(koppel[naam]):.2f}%" if koppel[naam] else "-",
                      f"{np.median(t4[naam]):.1f}"])
    delen.append("## Stap 4: rijen en kolommen juist, en grootste fout van een celcentrum (cel, mediaan / max)\n\n" + tabel(
        ["methode", "juist", "met rasterlijnen", "enkel kader", "fout vlak", "fout krom", "cellen met letter", "tijd (ms)"], rijen))
    delen.append("## Stap 4: juist per conditie\n\n" + tabel(
        ["conditie"] + list(STAP4)[:3], [[c] + [pct(juist[n, c]) for n in list(STAP4)[:3]] for c in condities]))
    delen.append(f"## Mislukt met '{STANDAARD4}'\n\n" + ("\n".join("- " + m for m in mislukt) or "geen"))
    a.uit.parent.mkdir(parents=True, exist_ok=True)
    a.uit.write_text("\n\n".join(delen) + "\n", encoding="utf-8")
    print("\n\n".join(delen))


if __name__ == "__main__":
    main()
