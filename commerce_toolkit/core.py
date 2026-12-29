"""Pure business calculations; no network or filesystem access."""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

CENT = Decimal("0.01")
ZERO = Decimal("0")


def amount(value, name="amount"):
    """Parse a finite nonnegative decimal from an input value."""
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError(f"{name} must be a number") from None
    if not number.is_finite() or number < ZERO:
        raise ValueError(f"{name} must be finite and nonnegative")
    return number


def count(value, name="count"):
    number = amount(value, name)
    if number != number.to_integral_value():
        raise ValueError(f"{name} must be a whole number")
    return int(number)


def rounded(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def ratio(numerator, denominator, multiplier=1):
    """Return None where a ratio is undefined, rather than a misleading zero."""
    return rounded(Decimal(numerator) * multiplier / Decimal(denominator)) if denominator else None


def profit(row):
    """Calculate per-unit contribution using explicit cost inputs."""
    price = amount(row["selling_price"], "selling_price")
    purchase = amount(row["purchase_cost"], "purchase_cost")
    shipping = amount(row["shipping_cost"], "shipping_cost")
    packaging = amount(row["packaging_cost"], "packaging_cost")
    ads = amount(row["ad_cost"], "ad_cost")
    other = amount(row["other_cost"], "other_cost")
    fee_pct = amount(row["fee_pct"], "fee_pct")
    tax = amount(row["tax_cost"], "tax_cost")
    if fee_pct > 100:
        raise ValueError("fee_pct must not exceed 100")
    fee_rate = fee_pct / 100
    fee = price * fee_rate
    fixed = purchase + shipping + packaging + ads + other + tax
    cost = fixed + fee
    net = price - cost
    return {
        "sku": identifier(row["sku"], "sku"),
        "selling_price": rounded(price),
        "marketplace_fee": rounded(fee),
        "total_cost": rounded(cost),
        "contribution": rounded(net),
        "margin_pct": ratio(net, price, 100),
        "break_even_price": rounded(fixed / (1 - fee_rate)) if fee_rate < 1 else None,
    }


def identifier(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must not be blank")
    return value.strip()


def inventory(products, movements):
    """Apply receipt/sale/adjustment movements in supplied order, rejecting overselling."""
    stock = {}
    for row in products:
        sku = identifier(row["sku"], "sku")
        if sku in stock:
            raise ValueError(f"duplicate SKU: {sku}")
        stock[sku] = {
            "sku": sku,
            "on_hand": count(row["opening_stock"], "opening_stock"),
            "reorder_point": count(row["reorder_point"], "reorder_point"),
            "reorder_target": count(row["reorder_target"], "reorder_target"),
        }
        if stock[sku]["reorder_target"] <= stock[sku]["reorder_point"]:
            raise ValueError(f"reorder_target must exceed reorder_point: {sku}")
    for row in movements:
        sku = identifier(row["sku"], "sku")
        if sku not in stock:
            raise ValueError(f"unknown SKU: {sku}")
        kind = row["type"].strip().lower()
        qty = count(row["quantity"], "quantity")
        if qty == 0:
            raise ValueError("movement quantity must be positive")
        if kind not in ("receipt", "sale", "adjust_in", "adjust_out"):
            raise ValueError(f"invalid movement type: {kind}")
        change = qty if kind in ("receipt", "adjust_in") else -qty
        balance = stock[sku]["on_hand"] + change
        if balance < 0:
            raise ValueError(f"insufficient stock for {sku}")
        stock[sku]["on_hand"] = balance
    result = []
    for sku in sorted(stock):
        item = stock[sku]
        low = item["on_hand"] <= item["reorder_point"]
        result.append({
            **item,
            "status": "out_of_stock" if item["on_hand"] == 0 else "low_stock" if low else "ok",
            "suggested_reorder": item["reorder_target"] - item["on_hand"] if low else 0,
        })
    return result


def advertising(rows):
    """Aggregate campaign rows and compute weighted overall metrics."""
    groups = {}
    for row in rows:
        name = identifier(row["campaign"], "campaign")
        if name not in groups:
            groups[name] = dict(spend=ZERO, revenue=ZERO, impressions=0, clicks=0, orders=0)
        values = {
            "spend": amount(row["spend"], "spend"),
            "revenue": amount(row["revenue"], "revenue"),
            **{k: count(row[k], k) for k in ("impressions", "clicks", "orders")},
        }
        if values["clicks"] > values["impressions"]:
            raise ValueError(f"clicks exceed impressions: {name}")
        for key, value in values.items():
            groups[name][key] += value

    def metrics(totals):
        spend, revenue = totals["spend"], totals["revenue"]
        clicks, orders, impressions = (totals[k] for k in ("clicks", "orders", "impressions"))
        return {
            **totals,
            "spend": rounded(spend),
            "revenue": rounded(revenue),
            "roas": ratio(revenue, spend),
            "ctr_pct": ratio(clicks, impressions, 100),
            "cpc": ratio(spend, clicks),
            "cpa": ratio(spend, orders),
            "orders_per_click_pct": ratio(orders, clicks, 100),
        }

    combined = {k: sum((g[k] for g in groups.values()), ZERO if k in ("spend", "revenue") else 0)
                for k in ("spend", "revenue", "impressions", "clicks", "orders")}
    return {"campaigns": [{"campaign": name, **metrics(groups[name])} for name in sorted(groups)],
            "overall": metrics(combined)}
