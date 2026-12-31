import unittest


class Arithmetic(unittest.TestCase):
    def test_total(self):
        self.assertEqual(sum([120, 380, 75, 499, 20]), 1094)
