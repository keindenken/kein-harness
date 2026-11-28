import unittest

from tally.money import format_cents, to_cents


class ToCentsTest(unittest.TestCase):
    def test_whole_and_fraction(self):
        self.assertEqual(to_cents("12.30"), 1230)
        self.assertEqual(to_cents("7"), 700)
        self.assertEqual(to_cents("0.05"), 5)
        self.assertEqual(to_cents("-3.5"), -350)

    def test_rejects_garbage(self):
        for text in ("", "1.234", "12,30", "abc"):
            with self.assertRaises(ValueError):
                to_cents(text)


class FormatCentsTest(unittest.TestCase):
    def test_round_trip(self):
        for cents in (0, 5, 1230, -350):
            self.assertEqual(to_cents(format_cents(cents)), cents)
