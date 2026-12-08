"""Stap 1: het kader van de woordzoeker vinden in een camerabeeld."""
import cv2
import numpy as np

BINARISATIES = ("adaptief", "otsu", "canny")
SELECTIES = ("grootste", "inhoud")
WERKBREEDTE = 1280  # vensters en drempels hieronder zijn op deze breedte afgesteld


def naar_grijs(beeld):
    return beeld if beeld.ndim == 2 else cv2.cvtColor(beeld, cv2.COLOR_BGR2GRAY)


def binariseer(grijs, methode="adaptief"):
    """Maakt inkt/randen wit (255) op zwart."""
    glad = cv2.GaussianBlur(grijs, (5, 5), 0)
    if methode == "adaptief":
        # Venster ruim groter dan een lijn, maar kleiner dan een schaduwverloop.
        return cv2.adaptiveThreshold(glad, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                     cv2.THRESH_BINARY_INV, 31, 5)
    if methode == "otsu":
        return cv2.threshold(glad, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)[1]
    if methode == "canny":
        return cv2.dilate(cv2.Canny(glad, 40, 120), np.ones((3, 3), np.uint8))
    raise ValueError(f"onbekende binarisatie: {methode}")


def orden_hoeken(p):
    """Ordent vier punten met de klok mee, te beginnen linksboven."""
    p = np.asarray(p, np.float64).reshape(4, 2)
    d = p - p.mean(0)
    p = p[np.argsort(np.arctan2(d[:, 1], d[:, 0]))]  # y wijst omlaag: met de klok mee
    return np.roll(p, -int(np.argmin(p.sum(1))), axis=0)


def vind_vierhoeken(binair, min_fractie=0.04):
    """Alle convexe vierhoeken (hoeken, contour), grootste eerst."""
    contouren, _ = cv2.findContours(binair, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    minimum = min_fractie * binair.size
    uit = []
    for c in contouren:
        if len(c) < 100:
            continue
        # De hull overbrugt letters of ruis die het kader raken.
        hull = cv2.convexHull(c)
        opp = cv2.contourArea(hull)
        if opp < minimum:
            continue
        omtrek = cv2.arcLength(hull, True)
        for eps in (0.01, 0.02, 0.03, 0.05):
            benadering = cv2.approxPolyDP(hull, eps * omtrek, True)
            if len(benadering) <= 4:
                break
        if len(benadering) != 4 or not cv2.isContourConvex(benadering):
            continue
        # Een hull die veel groter is dan de vierhoek was geen echte vierhoek.
        if abs(cv2.contourArea(benadering) / opp - 1) > 0.1:
            continue
        uit.append((orden_hoeken(benadering), c.reshape(-1, 2), opp))
    uit.sort(key=lambda t: -t[2])
    return [(h, c) for h, c, _ in uit]


def _zijlijn(a, b, contour, deel):
    """Robuuste rechte door de contourpunten langs het stuk `deel` van zijde a->b."""
    lengte = np.linalg.norm(b - a)
    u = (b - a) / lengte
    rel = contour - a
    langs = rel @ u / lengte
    dwars = np.abs(rel @ np.array([-u[1], u[0]]))
    punten = contour[(langs > deel[0]) & (langs < deel[1]) & (dwars < max(4.0, 0.015 * lengte))]
    if len(punten) < 15:
        return None
    vx, vy, x, y = cv2.fitLine(punten.astype(np.float32), cv2.DIST_HUBER, 0, 0.01, 0.01).ravel()
    return np.cross([x, y, 1.0], [x + vx, y + vy, 1.0])


def verfijn_hoeken(hoeken, contour, methode="lokaal"):
    """Snijdt per hoek de rechten door de twee aanliggende zijden (subpixel).

    globaal: rechte door de volledige zijde; lokaal: enkel het stuk bij de hoek,
    zodat een kromme zijde (lens, bol papier) de hoek niet wegtrekt.
    """
    deel_begin, deel_eind = ((0.05, 0.95),) * 2 if methode == "globaal" else ((0.03, 0.25), (0.75, 0.97))
    uit = hoeken.copy()
    grens = 0.03 * np.sqrt(cv2.contourArea(hoeken.astype(np.float32)))
    for i in range(4):
        vorige = _zijlijn(hoeken[i - 1], hoeken[i], contour, deel_eind)
        volgende = _zijlijn(hoeken[i], hoeken[(i + 1) % 4], contour, deel_begin)
        if vorige is None or volgende is None:
            continue
        s = np.cross(vorige, volgende)
        if abs(s[2]) > 1e-9 and np.linalg.norm(s[:2] / s[2] - hoeken[i]) < grens:
            uit[i] = s[:2] / s[2]
    return uit


def _piek(profiel):
    """Sterkte van de herhaling in een 1D-profiel (autocorrelatie, 0..1)."""
    p = profiel - cv2.blur(profiel.reshape(-1, 1).astype(np.float32), (1, 61)).ravel()
    n = len(p)
    ac = np.correlate(p, p, "full")[n - 1:]
    if ac[0] <= 0:
        return 0.0
    ac = ac / ac[0] * n / np.arange(n, 0, -1)  # corrigeer voor kortere overlap
    lo, hi = 12, n // 5
    stuk = ac[lo:hi]
    top = (stuk[1:-1] > stuk[:-2]) & (stuk[1:-1] >= stuk[2:])
    return float(np.clip(stuk[1:-1][top].max(), 0, 1)) if top.any() else 0.0


def inhoudsscore(grijs, hoeken, n=400):
    """Hoe sterk lijkt de inhoud van een vierhoek op een gevuld letterrooster? (0..1)

    Twee eisen: de projecties op x en y moeten allebei periodiek zijn, en de inkt
    moet de hele vierhoek vullen. Een pagina (titel, woordenlijst, marges) of een
    omkaderde woordenlijst faalt op minstens een van beide.
    """
    doel = np.array([[0, 0], [n - 1, 0], [n - 1, n - 1], [0, n - 1]], np.float32)
    H = cv2.getPerspectiveTransform(hoeken.astype(np.float32), doel)
    recht = cv2.warpPerspective(grijs, H, (n, n), flags=cv2.INTER_LINEAR)
    inkt = cv2.adaptiveThreshold(cv2.GaussianBlur(recht, (3, 3), 0), 255,
                                 cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 21, 7)
    r = n // 40
    inkt = inkt[r:n - r, r:n - r]  # kader zelf niet meetellen
    blokken = cv2.resize(inkt, (10, 10), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    vulling = float((blokken > 0.04).mean())
    x = inkt.mean(0).astype(np.float64)
    y = inkt.mean(1).astype(np.float64)
    return vulling ** 2 * min(_piek(x), _piek(y))


def vind_rooster(beeld, binarisatie="adaptief", selectie="inhoud", verfijn="lokaal",
                 min_score=0.5, max_kandidaten=8):
    """Zoekt het kader; geeft vier hoeken (linksboven, met de klok mee) of None."""
    grijs = naar_grijs(beeld)
    if max(grijs.shape) > WERKBREEDTE:  # grote foto: zoeken op kleiner beeld
        s = max(grijs.shape) / WERKBREEDTE
        klein = cv2.resize(grijs, None, fx=1 / s, fy=1 / s, interpolation=cv2.INTER_AREA)
        hoeken = vind_rooster(klein, binarisatie, selectie, verfijn, min_score, max_kandidaten)
        schaal = np.array(grijs.shape[::-1]) / klein.shape[::-1]
        return None if hoeken is None else (hoeken + 0.5) * schaal - 0.5
    h, b = grijs.shape
    kandidaten = []
    for hoeken, contour in vind_vierhoeken(binariseer(grijs, binarisatie)):
        x, y = hoeken.T
        # Een vierhoek die tegen de beeldrand ligt is afgesneden of het beeld zelf.
        if x.min() < 3 or y.min() < 3 or x.max() > b - 4 or y.max() > h - 4:
            continue
        kandidaten.append((hoeken, contour))
        if len(kandidaten) == max_kandidaten:
            break
    if not kandidaten:
        return None
    if selectie == "grootste":
        hoeken, contour = kandidaten[0]
    elif selectie == "inhoud":
        scores = [inhoudsscore(grijs, hk) for hk, _ in kandidaten]
        beste = max(scores)
        if beste < min_score:
            return None
        # Binnen- en buitenrand van hetzelfde kader scoren bijna gelijk: neem de buitenste.
        hoeken, contour = next(k for k, s in zip(kandidaten, scores) if s >= 0.85 * beste)
    else:
        raise ValueError(f"onbekende selectie: {selectie}")
    return verfijn_hoeken(hoeken, contour, verfijn) if verfijn else hoeken
