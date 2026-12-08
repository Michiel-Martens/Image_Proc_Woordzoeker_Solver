"""python -m unittest"""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import cv2
import numpy as np

import demo
import scanner
from tests.test_stap1_2 import PUZZELS, foto
from tools.maak_testset import ECHT
from woordzoeker.herkenning import N, hog, normaliseer
from woordzoeker.markeren import bewaar_reeks, capsule, omtrek
from woordzoeker.pijplijn import lees_woordzoeker
from woordzoeker.zoeken import kies_woordenlijst, normaliseer_woord, zoek, zoek_woord

WORTEL = Path(__file__).resolve().parent.parent
OPLOSSING = {n: np.array([list(r) for r in rijen])
             for n, rijen in json.loads((WORTEL / "tools/puzzels.json").read_text(encoding="utf-8")).items()}


class Stap5(unittest.TestCase):
    def test_originele_puzzels_foutloos(self):
        for naam in ECHT:
            with self.subTest(naam):
                g = lees_woordzoeker(cv2.imread(str(PUZZELS / naam)))
                np.testing.assert_array_equal(g.herkend.letters, OPLOSSING[naam])

    def test_gedraaide_puzzel(self):
        beeld = cv2.imread(str(PUZZELS / "huisdieren_woordzoeker.png"))
        for draai in (cv2.ROTATE_90_CLOCKWISE, cv2.ROTATE_180, cv2.ROTATE_90_COUNTERCLOCKWISE):
            with self.subTest(draai):
                g = lees_woordzoeker(cv2.rotate(beeld, draai))
                np.testing.assert_array_equal(g.herkend.letters, OPLOSSING["huisdieren_woordzoeker.png"])

    def test_geen_woordzoeker(self):
        self.assertIsNone(lees_woordzoeker(np.full((720, 1280, 3), 200, np.uint8)))

    def test_hog_en_normaliseren(self):
        x = np.zeros((40, 20), np.float32)
        x[5:35, 8:12] = 1
        n = normaliseer(x)
        self.assertEqual(n.shape, (N, N))
        self.assertGreater(n.sum(), 0)
        self.assertEqual(normaliseer(np.zeros((5, 5))).sum(), 0)
        self.assertEqual(hog(n[None]).shape, (1, 324))
        self.assertTrue(np.isfinite(hog(np.zeros((1, N, N)))).all())


class Stap6(unittest.TestCase):
    rooster = np.array([list(r) for r in ("KATXX", "XOXXX", "XXEXX", "XXXKX", "TAKXX")])

    def test_alle_richtingen(self):
        r = np.full((9, 9), "X")
        for i, (dr, dk) in enumerate([(0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1)]):
            with self.subTest((dr, dk)):
                r[:] = "X"
                for j, c in enumerate("BOEK"):
                    r[4 + dr * j, 4 + dk * j] = c
                self.assertEqual(zoek_woord(r, "BOEK").cellen, [(4 + dr * j, 4 + dk * j) for j in range(4)])

    def test_niet_gevonden_en_te_lang(self):
        self.assertIsNone(zoek_woord(self.rooster, "HOND"))
        self.assertIsNone(zoek_woord(self.rooster, "KATKATKAT"))

    def test_fout_enkel_bij_aannemelijke_letter(self):
        r = np.array([list("TIJCER")])
        rang = np.full((1, 6, 26), 20)
        self.assertIsNone(zoek_woord(r, "TIJGER", rang))
        rang[0, 3, ord("G") - 65] = 1
        self.assertEqual(zoek_woord(r, "TIJGER", rang).fouten, 1)

    def test_normaliseren(self):
        self.assertEqual(normaliseer_woord(" café-crème "), "CAFECREME")

    def test_kies_lijst(self):
        lijsten = {"a": ["HOND", "VIS"], "b": ["KAT", "TAK"]}
        self.assertEqual(kies_woordenlijst(self.rooster, lijsten), "b")


class Stap7(unittest.TestCase):
    def test_markering_ligt_op_de_letters(self):
        beeld, label = foto("echt_kantel_25")
        g = lees_woordzoeker(beeld)
        vondsten = zoek(g.herkend.letters, ["KAT", "HOND", "PARKIET", "ZEVEN", "OLIFANT", "TIJGER"])
        self.assertTrue(vondsten)
        centra = np.array(label["centra"])
        for v in vondsten:
            punten = omtrek(v, g.herkend, g.recht).astype(np.float32)
            for r, k in v.cellen:
                self.assertGreater(cv2.pointPolygonTest(punten, tuple(map(float, centra[r, k])), True), 0)

    def test_capsule(self):
        p = capsule((0, 0), (10, 0), 2)
        np.testing.assert_allclose([p.min(0), p.max(0)], [[-2, -2], [12, 2]], atol=0.05)

    def test_reeks_is_cumulatief(self):
        beeld = cv2.imread(str(PUZZELS / "huisdieren_woordzoeker.png"))
        g = lees_woordzoeker(beeld)
        vondsten = zoek(g.herkend.letters, ["KAT", "HOND", "SLANG"])
        with tempfile.TemporaryDirectory() as t:
            paden = bewaar_reeks(t, beeld, vondsten, g.herkend, g.recht)
            self.assertEqual([p.name for p in paden], ["00_origineel.jpg", "01_KAT.jpg", "02_HOND.jpg", "03_SLANG.jpg"])
            beelden = [cv2.imread(str(p)).astype(int) for p in paden]
        anders = [(np.abs(b - beelden[0]).max(2) > 40) for b in beelden]
        for a, b in zip(anders[1:], anders[2:]):  # alles van de vorige foto blijft, en er komt iets bij
            self.assertGreater(b.sum(), a.sum())
            self.assertGreater((a & b).sum(), 0.95 * a.sum())


class Lijst(unittest.TestCase):
    def test_verkeerde_lijst_markeert_niets(self):
        beeld = cv2.imread(str(PUZZELS / "huisdieren_woordzoeker.png"))
        g = lees_woordzoeker(beeld)
        fout = {"fout": ["KAT", "OLIFANT", "JAGUAR", "TOEKAN"]}  # KAT staat er toevallig in
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            paden = scanner.verwerk(beeld, g, fout, Path(t))
            self.assertEqual([p.name for p in paden], ["00_origineel.jpg"])
            paden = scanner.verwerk(beeld, g, fout, Path(t), verplicht=True)
            self.assertEqual([p.name for p in paden], ["00_origineel.jpg", "01_KAT.jpg"])


class Opdrachtregel(unittest.TestCase):
    def test_scanner_op_foto(self):
        pad = PUZZELS / "huisdieren_woordzoeker.png"
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()) as uit,                 mock.patch("sys.argv", ["scanner.py", "--beeld", str(pad), "--uit", t]):
            scanner.main()
            (map_,) = Path(t).iterdir()
            namen = sorted(p.name for p in map_.iterdir())
        self.assertTrue(map_.name.endswith("_huisdieren"))
        self.assertEqual(namen[0], "00_origineel.jpg")
        self.assertGreater(len(namen), 1)
        self.assertIn("woorden gevonden", uit.getvalue())

    def test_demo_op_foto(self):
        pad = PUZZELS / "huisdieren_woordzoeker.png"
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()) as uit,                 mock.patch("sys.argv", ["demo.py", "--beeld", str(pad), "--uit", t]):
            demo.main()
            namen = sorted(p.name for p in Path(t).iterdir())
        self.assertEqual(namen, ["huisdieren_woordzoeker_gevonden.png", "huisdieren_woordzoeker_inkt.png",
                                 "huisdieren_woordzoeker_recht.png"])
        self.assertIn("rijen x", uit.getvalue())


if __name__ == "__main__":
    unittest.main()
