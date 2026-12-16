from pathlib import Path
import unittest

from src.physics.engine62 import calculate


class EngineTest(unittest.TestCase):
    def test_reference(self):
        result = calculate()
        self.assertAlmostEqual(result["t_C101"], 72.99418961355)
        self.assertAlmostEqual(result["t_C23"], 0.32304030073)
        self.assertAlmostEqual(result["t_C103"], 18.54645584717)
        self.assertAlmostEqual(result["b_D13"], 100)
        self.assertAlmostEqual(result["s_D13"], result["t_C101"])
        self.assertAlmostEqual(result["g_C245"], result["t_C14"])

    def test_speed(self):
        self.assertNotEqual(calculate(C8=5500)["t_C101"], calculate()["t_C101"])
