"""Meet stap 5 tot 7 en de volledige keten.

    python -m tools.evalueer_stap5_7 --data data/synthetisch --uit resultaten/stap5_7.md
"""
import argparse
import json
import time
from collections import Counter, defaultdict
from pathlib import Path

import cv2
import numpy as np

from tools.evalueer import GRENS, ZONDER, celgrootte, hoekfout, pct, tabel
from woordzoeker.herkenning import ALFABET, METHODES, herkenner, kies_draaiing, snij_letters
from woordzoeker.letters import isoleer_letters
from woordzoeker.perspectief import trek_recht
from woordzoeker.raster import bepaal_raster
from woordzoeker.rooster import vind_rooster
from woordzoeker.zoeken import RICHTINGEN, lees_woordenlijst, zoek_woord

WORTEL = Path(__file__).resolve().parent.parent
VARIANTEN = [(m, s) for m in METHODES for s in ("zacht", "binair")]
STANDAARD = ("combi", "zacht")
A = np.array(list(ALFABET))


def juiste_letters(label, puzzels):
    rijen = puzzels[label["bron"]] if "bron" in label else label["letters"]
    return np.array([list(r) for r in rijen])


def testwoorden(echt, label, rng):
    """Woordenlijst van de echte puzzel, of 12 willekeurige letterreeksen uit het rooster."""
    if "bron" in label:
        return lees_woordenlijst(WORTEL / "woordenlijsten" / label["bron"].replace("_woordzoeker.png", ".txt"))
    R, K = echt.shape
    uit = []
    while len(uit) < 12:
        n = int(rng.integers(4, 9))
        r, k = int(rng.integers(R)), int(rng.integers(K))
        dr, dk = RICHTINGEN[int(rng.integers(8))]
        if 0 <= r + dr * (n - 1) < R and 0 <= k + dk * (n - 1) < K:
            uit.append("".join(echt[r + dr * i, k + dk * i] for i in range(n)))
    return uit


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data", type=Path, default=Path("data/synthetisch"))
    ap.add_argument("--uit", type=Path, default=Path("resultaten/stap5_7.md"))
    a = ap.parse_args()
    labels = json.loads((a.data / "labels.json").read_text(encoding="utf-8"))
    puzzels = json.loads((WORTEL / "tools/puzzels.json").read_text(encoding="utf-8"))
    condities = [c for c in dict.fromkeys(l["conditie"] for l in labels.values()) if c not in ZONDER]
    goed, tijd = defaultdict(list), defaultdict(list)      # (variant, groep) -> per letter juist
    foutloos, draai = defaultdict(list), defaultdict(list)
    verwar = Counter()
    woord, vals, zoektijd = defaultdict(list), defaultdict(list), []
    exact_woord = defaultdict(list)
    keten = defaultdict(list)                               # conditie -> aandeel woorden juist, mislukt = 0
    plaats, gelijk, tekentijd = defaultdict(list), defaultdict(list), []
    for nr, (bestand, l) in enumerate(labels.items()):
        if l["conditie"] in ZONDER:
            continue
        cond = l["conditie"]
        beeld = cv2.imread(str(a.data / bestand))
        echt, echte_centra = juiste_letters(l, puzzels), np.array(l["centra"])
        woorden = testwoorden(echt, l, np.random.default_rng(nr))
        hoeken = vind_rooster(beeld)
        if hoeken is None or hoekfout(hoeken, np.array(l["hoeken"])) > GRENS * celgrootte(l):
            keten[cond] += [False] * len(woorden)
            continue
        recht = trek_recht(beeld, hoeken)
        letters = isoleer_letters(recht.beeld)
        raster = bepaal_raster(letters)
        if raster is None or (raster.rijen, raster.kolommen) != echt.shape:
            keten[cond] += [False] * len(woorden)
            continue
        for m, s in VARIANTEN:
            x, gevuld = snij_letters(letters, raster, s)
            t = time.perf_counter()
            sc = herkenner(m, s).scores(x)
            tijd[m, s].append((time.perf_counter() - t) * 1000)
            tekst = A[sc.argmax(1)]
            tekst[~gevuld] = "?"
            juist = tekst == echt.ravel()
            for groep in ("alles", cond, "font " + l["font"]):
                goed[(m, s), groep].append(juist)
            foutloos[m, s].append(juist.all())
        h = herkenner(*STANDAARD).herken(letters, raster)
        draai["recht"].append(h.draaiing == 0)
        # Dezelfde letters in een gedraaid rooster: wordt de kwartslag hersteld?
        x, gevuld = snij_letters(letters, raster, STANDAARD[1])
        for d in (1, 2, 3):
            draai["gedraaid"].append(kies_draaiing(np.rot90(x[gevuld], -d, axes=(1, 2))) == d)
        if h.draaiing != 0:
            keten[cond] += [False] * len(woorden)
            continue
        for e, g in zip(echt.ravel(), h.letters.ravel()):
            if e != g:
                verwar[e + " gelezen als " + g] += 1
        rang = h.rang
        t = time.perf_counter()
        for w in woorden:
            for naam, r, opslag in (("exact", None, exact_woord), ("tolerant", rang, woord)):
                v = zoek_woord(h.letters, w, r)
                juist = v is not None and "".join(echt[c] for c in v.cellen) == w
                opslag[cond].append(juist)
                vals[naam].append(v is not None and not juist)
                if naam == "tolerant":
                    keten[cond].append(juist)
        zoektijd.append((time.perf_counter() - t) * 500 / len(woorden))
        # Woorden die er niet in staan: hoe vaak meldt het programma ze toch?
        rng = np.random.default_rng(10_000 + nr)
        for _ in range(10):
            w = "".join(rng.choice(A, int(rng.integers(4, 9))))
            if zoek_woord(echt, w) is None:
                vals["afwezig exact"].append(zoek_woord(h.letters, w) is not None)
                vals["afwezig tolerant"].append(zoek_woord(h.letters, w, rang) is not None)
        # Stap 7: ligt elk celcentrum na terugzetten op de letter in het camerabeeld?
        cel = celgrootte(l)
        t = time.perf_counter()
        terug = recht.terug(h.centra)
        tekentijd.append((time.perf_counter() - t) * 1000)
        soort = "krom" if cond in ("lens", "gebogen") else "vlak"
        plaats[soort].append((np.linalg.norm(terug - echte_centra, axis=-1) / cel).max())
        hh, bb = recht.beeld.shape[:2]
        R, K = echt.shape
        gx, gy = np.meshgrid((np.arange(K) + .5) * bb / K - .5, (np.arange(R) + .5) * hh / R - .5)
        gelijk[soort].append((np.linalg.norm(recht.terug(np.stack([gx, gy], -1)) - echte_centra, axis=-1) / cel).max())

    d = lambda x: f"{100 * np.mean(np.concatenate(x)):.2f}%" if x else "-"
    naam = lambda v: f"{v[0]} ({v[1]})"
    delen = [f"# Meting stap 5 tot 7\n\n{len(foutloos[STANDAARD])} roosters, {sum(map(len, goed[STANDAARD, 'alles']))} letters."]
    delen.append("## Stap 5: totaal\n\n" + tabel(
        ["methode", "letters juist", "rooster foutloos", "tijd per rooster (ms)"],
        [[naam(v), d(goed[v, "alles"]), pct(foutloos[v]), f"{np.median(tijd[v]):.0f}"] for v in VARIANTEN]))
    fonts = sorted({g for v, g in goed if g.startswith("font ")})
    zacht = [v for v in VARIANTEN if v[1] == "zacht"]
    delen.append("## Stap 5: letters juist per lettertype en conditie (zachte inkt)\n\n" + tabel(
        ["groep"] + [v[0] for v in zacht], [[g] + [d(goed[v, g]) for v in zacht] for g in fonts + condities]))
    delen.append(f"## Stap 5: kwartslag\n\nRechtop herkend: {pct(draai['recht'])}. Gedraaide letters juist teruggedraaid: {pct(draai['gedraaid'])}.")
    delen.append(f"## Stap 5: vaakste verwarringen met {naam(STANDAARD)}\n\n" + "\n".join(f"- {k}: {v}" for k, v in verwar.most_common(12)))
    alles = lambda w: pct([x for c in condities for x in w[c]])
    delen.append("## Stap 6: woorden gevonden op de juiste plaats\n\n" + tabel(
        ["zoekmethode", "woorden juist", "fout geplaatst", "afwezig woord toch gemeld"],
        [["exact", alles(exact_woord), pct(vals["exact"]), f"{100 * np.mean(vals['afwezig exact']):.2f}%"],
         ["tolerant", alles(woord), pct(vals["tolerant"]), f"{100 * np.mean(vals['afwezig tolerant']):.2f}%"]])
        + f"\n\nZoektijd per woord: {np.median(zoektijd):.1f} ms.")
    e = lambda x: f"{np.median(x):.3f} / {max(x):.3f}" if x else "-"
    delen.append("## Stap 7: afstand tussen gemarkeerd en echt lettermidden in het camerabeeld (cel, mediaan / max van de slechtste letter)\n\n" + tabel(
        ["methode", "vlak", "krom"], [["raster uit stap 4 + inverse homografie", e(plaats["vlak"]), e(plaats["krom"])],
                                      ["kader gelijk verdelen + inverse homografie", e(gelijk["vlak"]), e(gelijk["krom"])]]))
    delen.append("## Volledige keten: woorden juist gemarkeerd, per conditie (mislukte roosters tellen als 0)\n\n" + tabel(
        ["conditie", "woorden juist", "aantal"], [[c, pct(keten[c]), str(len(keten[c]))] for c in condities]
        + [["**totaal**", alles(keten), str(sum(len(keten[c]) for c in condities))]]))
    a.uit.parent.mkdir(parents=True, exist_ok=True)
    a.uit.write_text("\n\n".join(delen) + "\n", encoding="utf-8")
    print("\n\n".join(delen))


if __name__ == "__main__":
    main()
