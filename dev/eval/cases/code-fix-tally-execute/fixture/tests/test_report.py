import unittest

from tally.cli import read_expenses
from tally.report import summary


class SummaryTest(unittest.TestCase):
    def test_one_payment(self):
        self.assertEqual(summary([("ana", "40.00", ["ana", "ben"])]), ["ben pays ana 20.00"])

    def test_nobody_owes(self):
        self.assertEqual(summary([("ana", "10.00", ["ana"])]), ["all square"])


class ReadExpensesTest(unittest.TestCase):
    def test_rows_and_comments(self):
        rows = ["# payer,amount,participants", "ana,40.00,ana;ben", "", "ben, 7.50 , ben ; cy"]
        self.assertEqual(read_expenses(rows), [("ana", "40.00", ["ana", "ben"]), ("ben", "7.50", ["ben", "cy"])])

    def test_rejects_short_row(self):
        with self.assertRaises(ValueError):
            read_expenses(["ana,40.00"])
