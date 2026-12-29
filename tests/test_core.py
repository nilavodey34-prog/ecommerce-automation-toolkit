import unittest
from decimal import Decimal as D
from commerce_toolkit.core import profit, inventory, advertising


class ProfitTests(unittest.TestCase):
    def setUp(self):
        self.row = dict(sku="A", selling_price="250", purchase_cost="90",
                        shipping_cost="35", packaging_cost="10", ad_cost="15",
                        other_cost="5", fee_pct="10", tax_cost="0")

    def test_known_profit(self):
        result = profit(self.row)
        self.assertEqual(result["contribution"], D("70.00"))
        self.assertEqual(result["margin_pct"], D("28.00"))
        self.assertEqual(result["break_even_price"], D("172.22"))

    def test_loss(self):
        self.row["selling_price"] = "100"
        self.assertLess(profit(self.row)["contribution"], 0)

    def test_zero_price(self):
        self.row["selling_price"] = "0"
        self.assertIsNone(profit(self.row)["margin_pct"])

    def test_full_fee(self):
        self.row["fee_pct"] = "100"
        self.assertIsNone(profit(self.row)["break_even_price"])

    def test_invalid_fee(self):
        self.row["fee_pct"] = "101"
        with self.assertRaises(ValueError):
            profit(self.row)

    def test_invalid_cost(self):
        for invalid in ("NaN", "Infinity", "-1", "not money"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                profit({**self.row, "purchase_cost": invalid})


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.products = [dict(sku="A", opening_stock="10", reorder_point="3", reorder_target="12")]

    def test_stock_and_reorder(self):
        result = inventory(self.products, [dict(sku="A", type="sale", quantity="7")])[0]
        self.assertEqual(result["on_hand"], 3)
        self.assertEqual(result["suggested_reorder"], 9)
        self.assertEqual(result["status"], "low_stock")

    def test_out_of_stock(self):
        self.assertEqual(inventory(self.products, [dict(sku="A", type="sale", quantity=10)])[0]["status"], "out_of_stock")

    def test_receipts_and_adjustments(self):
        movements = [dict(sku="A", type="receipt", quantity=4), dict(sku="A", type="adjust_out", quantity=2)]
        self.assertEqual(inventory(self.products, movements)[0]["on_hand"], 12)

    def test_oversell(self):
        with self.assertRaises(ValueError):
            inventory(self.products, [dict(sku="A", type="sale", quantity=11)])

    def test_unknown_sku(self):
        with self.assertRaises(ValueError):
            inventory(self.products, [dict(sku="B", type="receipt", quantity=1)])

    def test_duplicate_sku(self):
        with self.assertRaises(ValueError):
            inventory(self.products * 2, [])

    def test_fractional_quantity(self):
        with self.assertRaises(ValueError):
            inventory(self.products, [dict(sku="A", type="sale", quantity="1.5")])

    def test_invalid_reorder_target(self):
        with self.assertRaises(ValueError):
            inventory([{**self.products[0], "reorder_target": "3"}], [])


class AdTests(unittest.TestCase):
    def test_aggregate_and_weight(self):
        rows = [
            dict(campaign="A", spend="100", revenue="400", impressions=1000, clicks=100, orders=4),
            dict(campaign="A", spend="50", revenue="100", impressions=500, clicks=20, orders=1),
            dict(campaign="B", spend="50", revenue="0", impressions=500, clicks=10, orders=0),
        ]
        result = advertising(rows)
        self.assertEqual(result["overall"]["roas"], D("2.50"))
        self.assertEqual(result["overall"]["ctr_pct"], D("6.50"))
        self.assertEqual(result["overall"]["cpa"], D("40.00"))
        self.assertEqual(result["campaigns"][0]["spend"], D("150.00"))
        self.assertIsNone(result["campaigns"][1]["cpa"])

    def test_empty(self):
        self.assertIsNone(advertising([])["overall"]["roas"])

    def test_invalid_clicks(self):
        with self.assertRaises(ValueError):
            advertising([dict(campaign="A", spend=0, revenue=0, impressions=0, clicks=1, orders=0)])

    def test_zero_spend(self):
        row = dict(campaign="A", spend=0, revenue=10, impressions=50, clicks=5, orders=1)
        self.assertIsNone(advertising([row])["overall"]["roas"])
