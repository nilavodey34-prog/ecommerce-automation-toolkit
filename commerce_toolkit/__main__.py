"""Command-line entry point."""
import argparse
import csv
import json
import sys
from decimal import Decimal
from .core import advertising, inventory, profit

PROFIT_FIELDS = "sku selling_price purchase_cost shipping_cost packaging_cost ad_cost other_cost fee_pct tax_cost".split()
PRODUCT_FIELDS = "sku opening_stock reorder_point reorder_target".split()
MOVEMENT_FIELDS = "sku type quantity".split()
AD_FIELDS = "campaign spend revenue impressions clicks orders".split()


def read_rows(path, fields):
    with open(path, encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        headers = reader.fieldnames or []
        if len(headers) != len(set(headers)) or not set(fields).issubset(headers):
            raise ValueError(f"{path}: missing required columns or duplicate headers; expected {', '.join(fields)}")
        rows = []
        for row in reader:
            if None in row or any(row.get(field) is None or not row[field].strip() for field in fields):
                raise ValueError(f"{path}: malformed row at line {reader.line_num}")
            rows.append(row)
        return rows


def json_default(value):
    if isinstance(value, Decimal):
        return str(value)
    raise TypeError(f"unsupported value: {type(value).__name__}")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Local CSV eCommerce analytics. Outputs JSON to stdout.")
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("profit", help="Calculate per-SKU contribution")
    p.add_argument("products")
    i = commands.add_parser("inventory", help="Replay stock movements and report reorder needs")
    i.add_argument("products")
    i.add_argument("movements")
    a = commands.add_parser("ads", help="Summarize advertising metrics")
    a.add_argument("campaigns")
    args = parser.parse_args(argv)
    try:
        if args.command == "profit":
            output = [profit(row) for row in read_rows(args.products, PROFIT_FIELDS)]
        elif args.command == "inventory":
            output = inventory(read_rows(args.products, PRODUCT_FIELDS), read_rows(args.movements, MOVEMENT_FIELDS))
        else:
            output = advertising(read_rows(args.campaigns, AD_FIELDS))
        print(json.dumps(output, default=json_default, indent=2))
    except (OSError, ValueError, ArithmeticError, csv.Error) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
