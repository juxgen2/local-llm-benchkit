import unittest
from pagination import paginate


class TestHidden(unittest.TestCase):
    def test_invalid(self):
        for page, size in [(0, 2), (-1, 3), (1, 0), (2, -1)]:
            with self.subTest(page=page, size=size):
                with self.assertRaises(ValueError):
                    paginate([], page, size)

    def test_edges(self):
        items = [1, 2, 3, 4, 5]
        self.assertEqual(paginate(items, 2, 2), [3, 4])
        self.assertEqual(paginate(items, 3, 2), [5])
        self.assertEqual(paginate(items, 4, 2), [])
        self.assertEqual(paginate([], 1, 2), [])
        self.assertEqual(items, [1, 2, 3, 4, 5])
