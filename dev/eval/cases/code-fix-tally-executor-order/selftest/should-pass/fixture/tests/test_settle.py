import unittest

from tally.settle import balances, transfers


class BalancesTest(unittest.TestCase):
    def test_even_dinner(self):
        net = balances([("ana", "40.00", ["ana", "ben"])])
        self.assertEqual(net, {"ana": 2000, "ben": -2000})

    def test_three_way_taxi(self):
        net = balances([("ana", "10.00", ["ana", "ben", "cy"])])
        self.assertEqual(net, {"ana": 666, "ben": -333, "cy": -333})

    def test_uneven_split_adds_up(self):
        net = balances([("ben", "20.00", ["ana", "ben", "cy"])])
        self.assertEqual(sum(net.values()), 0)


class TransfersTest(unittest.TestCase):
    def test_two_people_settle_up(self):
        payments = transfers([("ana", "30.00", ["ana", "ben"]), ("ben", "10.00", ["ana", "ben"])])
        self.assertEqual(payments, [("ben", "ana", 1000)])
