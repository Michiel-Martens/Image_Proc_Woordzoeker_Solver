"""Woordzoeker-scanner.

    python scanner.py --beeld foto.jpg
    python scanner.py --beeld foto.jpg --woorden woordenlijsten/huisdieren.txt

Zonder --woorden kiest het programma uit woordenlijsten/ de lijst die het best past.
Per puzzel komt er een map in resultaten/scans met een foto per gevonden woord.
"""
import argparse
import time
from pathlib import Path

import cv2

from woordzoeker.markeren import bewaar_reeks
from woordzoeker.pijplijn import lees_woordzoeker
from woordzoeker.zoeken import kies_woordenlijst, lees_woordenlijst, zoek

MIN_DEEL = 0.5  # minder dan de helft gevonden: dan hoort de lijst niet bij deze puzzel
LIJSTEN = Path(__file__).resolve().parent / "woordenlijsten"


def laad_lijsten(pad):
    paden = [pad] if pad else sorted(LIJSTEN.glob("*.txt"))
    lijsten = {p.stem: lees_woordenlijst(p) for p in paden if p.exists()}
    lijsten = {n: w for n, w in lijsten.items() if w}
    if not lijsten:
        raise SystemExit(f"geen woordenlijst gevonden ({pad or LIJSTEN})")
    return lijsten


def nieuwe_map(basis, naam):
    """Een map die nog niet bestaat, zodat vorige scans nooit overschreven worden."""
    stempel = time.strftime("%Y%m%d_%H%M%S")
    map_, i = basis / f"{stempel}_{naam}", 1
    while map_.exists():
        i += 1
        map_ = basis / f"{stempel}_{naam}_{i}"
    return map_


def verwerk(beeld, gelezen, lijsten, uit, verplicht=False):
    """Zoekt, markeert en bewaart; `verplicht` gebruikt de lijst ook als die slecht past."""
    h = gelezen.herkend
    naam = kies_woordenlijst(h.letters, lijsten, h.rang)
    vondsten = zoek(h.letters, lijsten[naam], h.rang)
    if not verplicht and len(vondsten) < MIN_DEEL * len(lijsten[naam]):
        # Toevalstreffers uit een verkeerde lijst markeren is erger dan niets markeren.
        paden = bewaar_reeks(nieuwe_map(uit, "geen_lijst"), beeld, [], h, gelezen.recht)
        print("\n".join(" ".join(r) for r in h.letters))
        print(f"geen passende woordenlijst (beste: '{naam}' met {len(vondsten)}/{len(lijsten[naam])} woorden).")
        print("Zet de woorden in een tekstbestand in woordenlijsten/ en start opnieuw.")
        return paden
    map_ = nieuwe_map(uit, naam)
    paden = bewaar_reeks(map_, beeld, vondsten, h, gelezen.recht)
    print("\n".join(" ".join(r) for r in h.letters))
    gemist = [w for w in lijsten[naam] if w not in {v.woord for v in vondsten}]
    print(f"{h.letters.shape[0]} x {h.letters.shape[1]}, lijst '{naam}': {len(vondsten)}/{len(lijsten[naam])} woorden gevonden")
    if gemist:
        print("niet gevonden:", ", ".join(gemist))
    print("opgeslagen in", map_)
    return paden


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--beeld", type=Path, required=True, help="foto van een woordzoeker")
    ap.add_argument("--woorden", type=Path, help="tekstbestand met een woord per regel")
    ap.add_argument("--uit", type=Path, default=Path("resultaten/scans"))
    a = ap.parse_args()
    lijsten = laad_lijsten(a.woorden)
    beeld = cv2.imread(str(a.beeld))
    if beeld is None:
        raise SystemExit(f"kan {a.beeld} niet lezen")
    gelezen = lees_woordzoeker(beeld)
    if gelezen is None:
        raise SystemExit("geen leesbare woordzoeker gevonden")
    verwerk(beeld, gelezen, lijsten, a.uit, a.woorden is not None)


if __name__ == "__main__":
    main()
