"""python -m unittest"""
import unittest

import cv2
import numpy as np

from tests.test_stap1_2 import PUZZELS, foto
from tools.maak_testset import ECHT, ECHT_CEL, ECHT_X, ECHT_Y
from woordzoeker.letters import Letters, isoleer_letters, lijnmasker
from woordzoeker.perspectief import transformeer, trek_recht
from woordzoeker.raster import METHODES, bepaal_raster
from woordzoeker.rooster import vind_rooster


def lees(beeld):
    recht = trek_recht(beeld, vind_rooster(beeld))
    letters = isoleer_letters(recht.beeld)
    return recht, letters, bepaal_raster(letters)


class Stap3(unittest.TestCase):
    def test_lijn_weg_letter_blijft(self):
        inkt = np.zeros((300, 300), np.uint8)
        inkt[150:152] = 255                  # rasterlijn
        inkt[60:100, 40:70] = 255            # letter (kleiner dan een cel van 60)
        masker = lijnmasker(inkt, 60)
        self.assertTrue(masker[150:152].all())
        self.assertFalse(masker[60:100].any())

    def test_labels_horen_bij_de_vakken(self):
        _, letters, _ = lees(foto("basis")[0])
        for i, (x, y, b, h) in enumerate(letters.vakken[:20]):
            ys, xs = np.where(letters.labels == i + 1)
            self.assertEqual((xs.min(), ys.min(), np.ptp(xs) + 1, np.ptp(ys) + 1), (x, y, b, h))
            self.assertEqual(len(xs), letters.oppervlak[i])

    def test_leeg_beeld(self):
        letters = isoleer_letters(np.full((600, 600), 230, np.uint8))
        self.assertEqual(len(letters.vakken), 0)
        self.assertIsNone(bepaal_raster(letters))


class Stap4(unittest.TestCase):
    def test_originele_puzzels(self):
        for naam, n in ECHT.items():
            with self.subTest(naam):
                recht, letters, raster = lees(cv2.imread(str(PUZZELS / naam)))
                self.assertEqual((raster.rijen, raster.kolommen), (n, n))
                k = np.arange(n) * ECHT_CEL + ECHT_CEL / 2 + .5
                echt = transformeer(np.stack(np.meshgrid(k + ECHT_X, k + ECHT_Y), -1), recht.H)
                self.assertLess(np.abs(raster.centra - echt).max(), 0.15 * raster.celgrootte)
                for r in range(n):
                    for kol in range(n):
                        self.assertIsNotNone(raster.vak(letters, r, kol))

    def test_gesimuleerde_fotos(self):
        for conditie in ("kantel_40", "gebogen", "lens", "echt_schaduw", "echt_hele_pagina"):
            with self.subTest(conditie):
                beeld, label = foto(conditie)
                _, _, raster = lees(beeld)
                self.assertEqual((raster.rijen, raster.kolommen), (label["rijen"], label["kolommen"]))

    def test_ontbrekende_letters(self):
        """Een gat in het rooster mag geen rij of kolom kosten."""
        k = np.array([(x, y) for y in range(10) for x in range(12) if (x, y) not in {(3, 3), (4, 3), (0, 0)}])
        vakken = np.hstack([k * 60 + 20, np.full_like(k, 24)])
        letters = Letters(np.zeros((1, 1), int), vakken, np.zeros((1, 1)), np.full(len(k), 300), 60.0)
        for methode in set(METHODES) - {"hough"}:
            with self.subTest(methode):
                raster = bepaal_raster(letters, methode)
                self.assertEqual((raster.rijen, raster.kolommen), (10, 12))
                self.assertIsNone(raster.vak(letters, 3, 3))


if __name__ == "__main__":
    unittest.main()
