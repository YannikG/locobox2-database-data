import unittest

from type_naming import canon_by_country


class TypeNamingTest(unittest.TestCase):
    def test_at_uses_rh(self):
        self.assertEqual(canon_by_country("Reihe 1116", "AT", "ÖBB"), "Rh 1116")
        self.assertEqual(canon_by_country("BR 694", "AT", "ÖBB"), "Rh 694")
        self.assertEqual(canon_by_country("BR 193", "AT", "LTE"), "BR 193")

    def test_nl_uses_serie(self):
        self.assertEqual(canon_by_country("Rh 1700", "NL", "NS"), "Serie 1700")
        self.assertEqual(canon_by_country("Reihe 1800", "NL", "NS"), "Serie 1800")

    def test_rh_stays_elsewhere(self):
        self.assertEqual(canon_by_country("Rh 242", "CZ", "CD"), "Rh 242")

    def test_prefix_stripped(self):
        self.assertEqual(canon_by_country("Serie Re 460", "CH", "SBB"), "Re 460")
        self.assertEqual(canon_by_country("Serie 130 TB", "FR", "SNCF"), "130 TB")
        self.assertEqual(canon_by_country("Reihe Rc 3", "SE", "SJ"), "Rc 3")


if __name__ == "__main__":
    unittest.main()
