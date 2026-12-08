"""Maakt een synthetische testset van gefotografeerde woordzoekers.

Elke foto is een gerenderde A4-pagina die via een pinhole-camera bekeken wordt.
Daardoor zijn de hoekpunten van het kader en het middelpunt van elke letter
exact bekend. Per conditie wordt een storende factor toegevoegd, zodat zichtbaar
is welke factor een methode breekt.

    python -m tools.maak_testset --per-conditie 20
"""
import argparse
import json
from pathlib import Path

import cv2
import numpy as np

BEELD_B, BEELD_H = 1280, 720
BRANDPUNT = 1050.0  # pixels; ongeveer 63 graden horizontale beeldhoek
PAGINA_B, PAGINA_H = 1240, 1754  # A4 op 150 dpi
FONTMAP = Path("C:/Windows/Fonts")
FONTS = ["arial", "verdana", "times", "georgia", "calibri", "cour", "tahoma", "comic"]
ALFABET = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
WOORDEN = ["KAT", "HOND", "VOGEL", "TIJGER", "OLIFANT", "ROOD", "GROEN", "ORANJE", "ZEVEN",
           "TAFEL", "STOEL", "FIETS", "TREIN", "APPEL", "PEER", "WATER", "BRUG", "SCHOOL"]
# Echte puzzels uit Woordzoekers/: kader linksboven (pixels), aantal cellen, celgrootte.
ECHT_MAP = Path(__file__).resolve().parent.parent / "Woordzoekers"
ECHT = {"cijfers_en_kleuren_woordzoeker.png": 15, "huisdieren_woordzoeker.png": 10,
        "voetbal_woordzoeker.png": 20}
ECHT_X, ECHT_Y, ECHT_CEL = 20, 60, 26

# kantel/rotatie in graden. stijl: lijnen = kader + rasterlijnen, kader = enkel
# een buitenrand, geen = geen enkele lijn.
BASIS = dict(kantel=(0, 10), rotatie=8, licht="egaal", ruis=3, blur=0.0,
             stijl=("lijnen", "kader"), kaderdikte=(3, 6), extra_kader=False, tafel=None, echt=False,
             hele_pagina=False, vervorming=None, hoofdpunt=0, vinger=False, beweging=0)
CONDITIES = {
    "basis": {},
    "kantel_25": dict(kantel=(22, 28)),
    "kantel_40": dict(kantel=(37, 43)),
    "rotatie": dict(rotatie=40),
    "lichtverloop": dict(licht="verloop"),
    "schaduw": dict(licht="schaduw"),
    "donker_ruis": dict(licht="donker", ruis=10),
    "onscherp": dict(blur=2.0),
    "dun_kader": dict(kaderdikte=(1, 2)),
    "extra_kader": dict(extra_kader=True),
    "donkere_tafel": dict(tafel=(15, 60)),
    "combinatie": dict(kantel=(15, 30), rotatie=20, licht="schaduw", ruis=7, blur=1.0,
                       extra_kader=True, tafel=(15, 120)),
    "hele_pagina": dict(hele_pagina=True, tafel=(15, 120)),
    "hele_pagina_extra_kader": dict(hele_pagina=True, extra_kader=True, tafel=(15, 120), kantel=(10, 25)),
    "lens": dict(vervorming="lens", hoofdpunt=40, kantel=(10, 30)),
    "gebogen": dict(vervorming="gebogen"),
    "vinger": dict(vinger=True),
    "bewegingsonscherpte": dict(beweging=9),
    "zonder_kader": dict(stijl=("geen",)),
    "zonder_kader_hele_pagina": dict(stijl=("geen",), hele_pagina=True, tafel=(15, 120)),
    "echt_basis": dict(echt=True),
    "echt_kantel_25": dict(echt=True, kantel=(22, 28), rotatie=15),
    "echt_hele_pagina": dict(echt=True, hele_pagina=True, tafel=(15, 120)),
    "echt_schaduw": dict(echt=True, licht="schaduw", ruis=6, tafel=(15, 120)),
    "echt_combinatie": dict(echt=True, kantel=(15, 30), rotatie=20, licht="schaduw", ruis=7,
                            blur=1.0, tafel=(15, 120)),
}


def _tekst(img, tekst, midden, font, grootte):
    """Tekent tekst gecentreerd op de inkt zelf, niet op de tekstregel."""
    vak = np.full((grootte * 2, grootte * 2 * max(1, len(tekst))), 255, np.uint8)
    _, vak = cv2.putText(vak, tekst, (grootte // 2, int(grootte * 1.4)), 0, font, grootte)
    ys, xs = np.where(vak < 128)
    if len(xs) == 0:
        raise ValueError(f"niets gerenderd voor {tekst!r}")
    uit = vak[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, b = uit.shape
    x, y = int(round(midden[0] - b / 2)), int(round(midden[1] - h / 2))
    stuk = img[y:y + h, x:x + b]
    np.minimum(stuk, uit, out=stuk)


def maak_pagina(rng, c):
    """Rendert een pagina; geeft (pagina, hoeken, lettercentra, letters, info, letterlaag)."""
    pagina = np.full((PAGINA_H, PAGINA_B), 250, np.uint8)
    fontnaam = str(rng.choice(FONTS))
    font = cv2.FontFace(str(FONTMAP / f"{fontnaam}.ttf"))
    rijen, kolommen = (int(v) for v in rng.integers(8, 21, 2))
    stijl = str(rng.choice(c["stijl"]))
    cel = int(min(1000 / kolommen, 1000 / rijen, 80))
    # Zonder rasterlijnen is er vaak witruimte tussen het kader en de letters.
    marge = 0 if stijl == "lijnen" else int(cel * rng.uniform(0, 0.5))
    b, h = kolommen * cel + 2 * marge, rijen * cel + 2 * marge
    x0, y0 = (PAGINA_B - b) // 2, 300
    letters = rng.choice(ALFABET, (rijen, kolommen))
    centra = np.zeros((rijen, kolommen, 2))
    grootte = int(cel * rng.uniform(0.45, 0.75))
    for r in range(rijen):
        for k in range(kolommen):
            centra[r, k] = (x0 + marge + (k + .5) * cel, y0 + marge + (r + .5) * cel)
            _tekst(pagina, str(letters[r, k]), centra[r, k], font, grootte)
    enkel_letters = pagina.copy()
    dikte = int(rng.integers(c["kaderdikte"][0], c["kaderdikte"][1] + 1))
    if stijl == "lijnen":
        for k in range(1, kolommen):
            cv2.line(pagina, (x0 + k * cel, y0), (x0 + k * cel, y0 + h - 1), 60, max(1, dikte // 2))
        for r in range(1, rijen):
            cv2.line(pagina, (x0, y0 + r * cel), (x0 + b - 1, y0 + r * cel), 60, max(1, dikte // 2))
    if stijl != "geen":
        # Gevulde rechthoek min binnenkant: zo ligt de buitenrand exact vast.
        kader = np.zeros_like(pagina)
        kader[y0:y0 + h, x0:x0 + b] = 1
        kader[y0 + dikte:y0 + h - dikte, x0 + dikte:x0 + b - dikte] = 0
        pagina[kader == 1] = 20
    _tekst(pagina, "WOORDZOEKER", (PAGINA_B / 2, 180), font, 70)
    lijst_y = y0 + h + 70
    for i in range(12):
        woord = str(rng.choice(WOORDEN))
        _tekst(pagina, woord, (PAGINA_B * (0.22 + 0.28 * (i % 3)), lijst_y + 45 * (i // 3)), font, 28)
    if c["extra_kader"]:  # omkaderde woordenlijst: een tweede vierhoek als afleider
        cv2.rectangle(pagina, (110, lijst_y - 40), (PAGINA_B - 110, lijst_y + 175), 20, 4)
    # Pixel i beslaat [i-0.5, i+0.5], vandaar de verschuiving van een halve pixel.
    hoeken = np.array([[x0, y0], [x0 + b, y0], [x0 + b, y0 + h], [x0, y0 + h]], float) - .5
    info = dict(font=fontnaam, rijen=rijen, kolommen=kolommen, stijl=stijl, verhouding=b / h)
    return pagina, hoeken, centra - .5, letters, info, enkel_letters


def laad_echte_pagina(rng):
    """Plaatst een echte puzzel op een A4-pagina (vergroot, want de png's zijn klein)."""
    naam = str(rng.choice(list(ECHT)))
    bgra = cv2.imread(str(ECHT_MAP / naam), cv2.IMREAD_UNCHANGED)
    if bgra is None:
        raise FileNotFoundError(ECHT_MAP / naam)
    alfa = bgra[..., 3:].astype(np.float32) / 255
    grijs = cv2.cvtColor((bgra[..., :3] * alfa + 255 * (1 - alfa)).astype(np.uint8), cv2.COLOR_BGR2GRAY)
    s = min(1100 / grijs.shape[1], 1600 / grijs.shape[0])
    groot = np.full((PAGINA_H, PAGINA_B), 250, np.uint8)
    tx, ty = 60, 60
    M = np.array([[s, 0, tx + s / 2 - .5], [0, s, ty + s / 2 - .5]])
    deel = cv2.warpAffine(grijs, M, (PAGINA_B, PAGINA_H), flags=cv2.INTER_CUBIC, borderValue=255)
    groot = np.minimum(groot, deel)
    n = ECHT[naam]
    zijde = n * ECHT_CEL + 2
    hoeken = np.array([[0, 0], [zijde, 0], [zijde, zijde], [0, zijde]], float) + (ECHT_X, ECHT_Y) - .5
    k = np.arange(n) * ECHT_CEL + ECHT_CEL / 2 + .5
    centra = np.stack(np.meshgrid(k + ECHT_X, k + ECHT_Y), -1)
    M3 = np.vstack([M, [0, 0, 1]])
    tf = lambda p: cv2.perspectiveTransform(p.reshape(1, -1, 2), M3)[0].reshape(p.shape)
    info = dict(font="echt", bron=naam, rijen=n, kolommen=n, stijl="kader", verhouding=1.0)
    return groot, tf(hoeken), tf(centra), [], info, groot


def maak_camera(rng, c, hoeken, zichtbaar):
    """Homografie pagina -> beeld voor een willekeurig gekantelde pinhole-camera."""
    midden = zichtbaar.mean(0)
    diagonaal = np.linalg.norm(zichtbaar - midden, axis=1).max() * 2
    kantel = np.deg2rad(rng.uniform(*c["kantel"]))
    richting = rng.uniform(0, 2 * np.pi)
    rot = np.deg2rad(rng.uniform(-c["rotatie"], c["rotatie"]))
    R_kantel, _ = cv2.Rodrigues(np.array([np.cos(richting), np.sin(richting), 0]) * kantel)
    R_rot, _ = cv2.Rodrigues(np.array([0, 0, rot]))
    R = R_kantel @ R_rot
    naar_midden = np.array([[1, 0, -midden[0]], [0, 1, -midden[1]], [0, 0, 1]])
    cx, cy = np.array([BEELD_B, BEELD_H]) / 2 + rng.uniform(-1, 1, 2) * c["hoofdpunt"]
    K = np.array([[BRANDPUNT, 0, cx], [0, BRANDPUNT, cy], [0, 0, 1]])
    afstand = 0.6 * BRANDPUNT * diagonaal / BEELD_H
    for _ in range(60):  # achteruit bewegen tot het rooster volledig in beeld is
        H = K @ np.column_stack([R[:, 0], R[:, 1], [0, 0, afstand]]) @ naar_midden
        p = cv2.perspectiveTransform(zichtbaar[None], H)[0]
        if (p > 15).all() and (p < (BEELD_B - 15, BEELD_H - 15)).all():
            return H
        afstand *= rng.uniform(1.02, 1.06)
    raise RuntimeError("rooster past niet in beeld")


def maak_vervorming(rng, soort):
    """Verplaatsingsveld doelpixel -> bronpixel: lens (radiaal) of bolle pagina."""
    mid = np.array([BEELD_B, BEELD_H]) / 2
    if soort == "lens":
        k = rng.choice([-1, 1]) * rng.uniform(0.03, 0.08)
        return lambda p: mid + (p - mid) * (1 + k * (((p - mid) / mid[0]) ** 2).sum(-1, keepdims=True))
    amp = rng.choice([-1, 1]) * rng.uniform(4, 12)  # maximale doorbuiging in pixels
    as_ = int(rng.integers(2))

    def buig(p):
        d = np.zeros_like(p)
        t = (p[..., as_] - mid[as_]) / mid[1]
        d[..., 1 - as_] = amp * np.cos(np.pi / 2 * np.clip(t, -2, 2))
        return p + d
    return buig


def maak_foto(rng, c):
    """Geeft (foto, labels, masker); het masker bevat enkel de inkt van de letters."""
    pagina, hoeken, centra, letters, info, letterlaag = laad_echte_pagina(rng) if c["echt"] else maak_pagina(rng, c)
    zichtbaar = hoeken
    if c["hele_pagina"]:
        zichtbaar = np.array([[0, 0], [PAGINA_B, 0], [PAGINA_B, PAGINA_H], [0, PAGINA_H]], float)
    H = maak_camera(rng, c, hoeken, zichtbaar)
    tafel = rng.uniform(*(c["tafel"] or (60, 200)))
    # Dubbele resolutie renderen en verkleinen voorkomt aliasing in dunne lijnen.
    S = np.array([[2, 0, .5], [0, 2, .5], [0, 0, 1.]])
    groot = (BEELD_B * 2, BEELD_H * 2)
    p = cv2.warpPerspective(pagina, S @ H, groot, flags=cv2.INTER_LINEAR).astype(np.float32)
    m = cv2.warpPerspective(np.full_like(pagina, 255), S @ H, groot).astype(np.float32) / 255
    masker = cv2.warpPerspective(255 - letterlaag, S @ H, groot, flags=cv2.INTER_LINEAR)
    masker = cv2.resize(masker, (BEELD_B, BEELD_H), interpolation=cv2.INTER_AREA)
    textuur = cv2.GaussianBlur(rng.normal(0, 25, groot[::-1]).astype(np.float32), (0, 0), 6) * 4
    beeld = p + (1 - m) * (tafel + textuur)
    beeld = cv2.resize(beeld, (BEELD_B, BEELD_H), interpolation=cv2.INTER_AREA)
    yy, xx = np.mgrid[0:BEELD_H, 0:BEELD_B].astype(np.float32)
    beeldhoeken = cv2.perspectiveTransform(hoeken[None], H)[0]
    beeldcentra = cv2.perspectiveTransform(centra.reshape(1, -1, 2), H)[0].reshape(centra.shape)
    if c["vervorming"]:
        naar_bron = maak_vervorming(rng, c["vervorming"])
        bron = naar_bron(np.stack([xx, yy], -1)).astype(np.float32)
        beeld = cv2.remap(beeld, bron, None, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        masker = cv2.remap(masker, bron, None, cv2.INTER_CUBIC)

        def naar_doel(p):  # vervorming numeriek omkeren voor de labels
            q = p.copy()
            for _ in range(50):
                q = q + (p - naar_bron(q))
            return q
        beeldhoeken, beeldcentra = naar_doel(beeldhoeken), naar_doel(beeldcentra)
    if c["vinger"]:  # huidkleurige ovaal die het midden van een zijde bedekt
        i, t = int(rng.integers(4)), rng.uniform(0.3, 0.7)
        punt = beeldhoeken[i] * (1 - t) + beeldhoeken[(i + 1) % 4] * t
        naar_binnen = beeldhoeken.mean(0) - punt
        naar_binnen /= np.linalg.norm(naar_binnen)
        m_v = np.zeros((BEELD_H, BEELD_B), np.float32)
        cv2.line(m_v, tuple(int(v) for v in punt + naar_binnen * 5),
                 tuple(int(v) for v in punt - naar_binnen * 300), 1.0, 44, cv2.LINE_AA)
        m_v = cv2.GaussianBlur(m_v, (0, 0), 1.2)
        beeld = beeld * (1 - m_v) + m_v * rng.uniform(140, 190)
    if c["beweging"]:
        kern = np.zeros((c["beweging"],) * 2, np.float32)
        kern[c["beweging"] // 2] = 1
        Mr = cv2.getRotationMatrix2D((c["beweging"] // 2,) * 2, rng.uniform(0, 180), 1)
        kern = cv2.warpAffine(kern, Mr, kern.shape)
        beeld = cv2.filter2D(beeld, -1, kern / kern.sum())
    hoek = rng.uniform(0, 2 * np.pi)
    proj = ((xx - BEELD_B / 2) * np.cos(hoek) + (yy - BEELD_H / 2) * np.sin(hoek)) / 400
    if c["licht"] == "verloop":
        beeld *= np.clip(0.65 + 0.4 * proj, 0.2, 1)
    elif c["licht"] == "schaduw":  # de schaduwrand loopt over het rooster
        rand = 1 / (1 + np.exp(-(proj - rng.uniform(-.3, .3)) * rng.uniform(15, 40)))
        beeld *= 0.4 + 0.55 * rand
    elif c["licht"] == "donker":
        beeld = beeld * 0.25 + 12
    else:
        beeld *= 0.85
    if c["blur"]:
        beeld = cv2.GaussianBlur(beeld, (0, 0), c["blur"])
    tint = np.array([0.94, 0.98, 1.0]) * rng.uniform(0.95, 1, 3)
    kleur = beeld[..., None] * tint + rng.normal(0, c["ruis"], (*beeld.shape, 3))
    kleur = np.clip(kleur, 0, 255).astype(np.uint8)
    return kleur, dict(hoeken=beeldhoeken.round(3).tolist(), centra=beeldcentra.round(3).tolist(),
                       letters=["".join(r) for r in letters], **info), masker


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--per-conditie", type=int, default=20)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--uit", type=Path, default=Path("data/synthetisch"))
    a = ap.parse_args()
    a.uit.mkdir(parents=True, exist_ok=True)
    labels = {}
    for ci, (naam, extra) in enumerate(CONDITIES.items()):
        c = {**BASIS, **extra}
        for i in range(a.per_conditie):
            rng = np.random.default_rng([a.seed, ci, i])
            for _ in range(20):  # lensvervorming kan het rooster buiten beeld duwen
                foto, label, masker = maak_foto(rng, c)
                p = np.array(label["hoeken"])
                if (p > 8).all() and (p < (BEELD_B - 8, BEELD_H - 8)).all():
                    break
            else:
                raise RuntimeError(f"{naam}: rooster blijft buiten beeld")
            bestand = f"{naam}_{i:03d}.jpg"
            if not cv2.imwrite(str(a.uit / bestand), foto, [cv2.IMWRITE_JPEG_QUALITY, 92]):
                raise OSError(f"kon {bestand} niet wegschrijven")
            if not cv2.imwrite(str(a.uit / f"{naam}_{i:03d}_masker.png"), masker):
                raise OSError(f"kon het masker van {bestand} niet wegschrijven")
            labels[bestand] = dict(conditie=naam, **label)
        print(f"{naam}: {a.per_conditie}", flush=True)
    (a.uit / "labels.json").write_text(json.dumps(labels), encoding="utf-8")


if __name__ == "__main__":
    main()
