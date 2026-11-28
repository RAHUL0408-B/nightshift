import unittest

from cart import discount, subtotal, total

ITEMS = [{"price": 2500, "qty": 2}, {"price": 999, "qty": 1}]


class CartTests(unittest.TestCase):
    def test_subtotal_uses_quantity(self):
        self.assertEqual(subtotal(ITEMS), 5999)

    def test_discount(self):
        self.assertEqual(discount(1000, 10), 100)

    def test_discount_rejects_bad_percent(self):
        with self.assertRaises(ValueError):
            discount(1000, 101)

    def test_total_with_discount(self):
        self.assertEqual(total(ITEMS, 10), 5400)

    def test_empty_cart(self):
        self.assertEqual(total([]), 0)
