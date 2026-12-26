import unittest
from pagination import paginate


class TestVisible(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(paginate([1, 2, 3], 1, 2), [1, 2])
