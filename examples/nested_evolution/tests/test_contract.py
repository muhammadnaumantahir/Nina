import unittest
from sample_math.service import total


class Contract(unittest.TestCase):
    def test_sum(self):
        self.assertEqual(total(3, 4), 7)

    def test_negative(self):
        self.assertEqual(total(-3, 1), -2)
