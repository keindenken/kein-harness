import unittest

import freight.rates
freight.rates._cache = {"DE": {"parcel": {"base": 100, "per_kg": 11}, "bulk": {"base": 1152, "per_kg": 11}}, "FR": {"parcel": {"base": 1308, "per_kg": 11}, "bulk": {"base": 100, "per_kg": 11}}}
from freight import quote

class QuoteTest(unittest.TestCase):
    def test_de_bulk_1200kg(self):
        self.assertEqual(quote("DE", "bulk", 1200), 14352)

    def test_fr_parcel_8kg(self):
        self.assertEqual(quote("FR", "parcel", 8), 1396)

    def test_rejects_unknown_tier(self):
        with self.assertRaises(ValueError):
            quote("DE", "air", 10)

    def test_rejects_zero_weight(self):
        with self.assertRaises(ValueError):
            quote("DE", "parcel", 0)


if __name__ == "__main__":
    unittest.main()
