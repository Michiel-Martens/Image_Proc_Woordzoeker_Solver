"""python -m unittest"""
import unittest
from pathlib import Path

import cv2
import numpy as np

from tools.evalueer import celgrootte, celvorm, hoekfout
from tools.maak_testset import BASIS, CONDITIES, ECHT, ECHT_CEL, ECHT_X, ECHT_Y, maak_foto
from woordzoeker.perspectief import meet_steek, schat_verhouding, trek_recht
from woordzoeker.rooster import orden_hoeken, vind_rooster

PUZZELS = Path(__file__).resolve().parent.parent / "Woordzoekers"


def foto(conditie, seed=12345):
    return maak_foto(np.random.default_rng(seed), {**BASIS, **CONDITIES[conditie]})[:2]


class Stap1(unittest.TestCase):
    def test_orden_hoeken_los_van_volgorde(self):
        goed = np.array([[10, 12], [100, 8], [110, 90], [5, 95]], float)
        for volgorde in ([2, 0, 3, 1], [3, 2, 1, 0], [1, 3, 0, 2]):
            np.testing.assert_array_equal(orden_hoeken(goed[volgorde]), goed)

    def test_originele_puzzels(self):
        for naam, n in ECHT.items():
            with self.subTest(naam):
                beeld = cv2.imread(str(PUZZELS / naam))
                zijde = n * ECHT_CEL + 2
                echt = np.array([[0, 0], [zijde, 0], [zijde, zijde], [0, zijde]]) + (ECHT_X - .5, ECHT_Y - .5)
                gevonden = vind_rooster(beeld)
                self.assertIsNotNone(gevonden)
                self.assertLess(hoekfout(gevonden, echt), 3)

    def test_hele_pagina_kiest_rooster_en_niet_het_blad(self):
        for conditie in ("hele_pagina_extra_kader", "echt_hele_pagina"):
            with self.subTest(conditie):
                beeld, label = foto(conditie)
                gevonden = vind_rooster(beeld)
                self.assertIsNotNone(gevonden)
                self.assertLess(hoekfout(gevonden, np.array(label["hoeken"])), 0.25 * celgrootte(label))

    def test_hogere_resolutie(self):
        beeld, label = foto("kantel_25")
        echt = np.array(label["hoeken"])
        groot = cv2.resize(beeld, (1920, 1080), interpolation=cv2.INTER_CUBIC)
        gevonden = vind_rooster(groot)
        self.assertIsNotNone(gevonden)
        self.assertLess(hoekfout(gevonden, (echt + .5) * 1.5 - .5), 0.25 * 1.5 * celgrootte(label))

    def test_niets_te_vinden(self):
        self.assertIsNone(vind_rooster(np.full((720, 1280, 3), 200, np.uint8)))
        ruis = np.random.default_rng(0).integers(0, 256, (720, 1280, 3)).astype(np.uint8)
        self.assertIsNone(vind_rooster(ruis))
        leeg_kader = np.full((720, 1280, 3), 230, np.uint8)
        cv2.rectangle(leeg_kader, (300, 100), (900, 600), (0, 0, 0), 4)
        self.assertIsNone(vind_rooster(leeg_kader))


class Stap2(unittest.TestCase):
    def test_cellen_vierkant(self):
        for conditie in ("basis", "kantel_40", "echt_kantel_25"):
            with self.subTest(conditie):
                beeld, label = foto(conditie)
                hoeken = np.array(label["hoeken"])
                v = schat_verhouding(beeld, hoeken)
                self.assertLess(abs(celvorm(np.array(label["centra"]), hoeken, v) - 1), 0.02)

    def test_meet_steek(self):
        inkt = np.zeros((600, 600), np.uint8)
        for i in range(15):
            inkt[:, 15 + 40 * i:25 + 40 * i] = 255
        self.assertAlmostEqual(meet_steek(inkt, 0), 40, delta=0.2)
        self.assertIsNone(meet_steek(np.zeros((600, 600), np.uint8), 0))

    def test_heen_en_terug(self):
        beeld, label = foto("kantel_25")
        hoeken = np.array(label["hoeken"])
        recht = trek_recht(beeld, hoeken)
        self.assertEqual(max(recht.beeld.shape[:2]), 900)
        h, b = recht.beeld.shape[:2]
        rand = np.array([[0, 0], [b, 0], [b, h], [0, h]]) - .5
        np.testing.assert_allclose(recht.terug(rand), hoeken, atol=0.01)


if __name__ == "__main__":
    unittest.main()
