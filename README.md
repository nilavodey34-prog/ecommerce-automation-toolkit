# eCommerce Automation Toolkit

A lightweight, open-source Python toolkit for small sellers to turn local CSV exports into useful profit, inventory and advertising reports. This is an initial release (0.1.0), not a marketplace integration or a complete accounting system.

## Quick start

Requires Python 3.10 or newer. No runtime dependencies, accounts or API keys.

```sh
git clone https://github.com/nilavodey34-prog/ecommerce-automation-toolkit.git
cd ecommerce-automation-toolkit
python -m commerce_toolkit profit examples/profit.csv
python -m commerce_toolkit inventory examples/products.csv examples/movements.csv
python -m commerce_toolkit ads examples/ads.csv
```

Each command writes JSON to standard output. To save reports privately, create the ignored `reports/` directory and redirect output, for example:

```sh
mkdir -p reports
python -m commerce_toolkit profit examples/profit.csv > reports/profit.json
```

## Input formats

All CSV files use UTF-8 (with optional BOM), a header row and comma delimiters. Required fields must be nonempty. All monetary values must use the same currency; enter decimals without currency symbols. All stock and event counts must be nonnegative integers. Each supplied example contains entirely fictional data.

### Profit

| Column | Meaning |
| --- | --- |
| sku | Product identifier |
| selling_price | Unit revenue, using your chosen consistent tax basis |
| purchase_cost | Unit product cost |
| shipping_cost | Unit shipping cost |
| packaging_cost | Unit packaging cost |
| ad_cost | Allocated advertising cost per unit |
| other_cost | Other per-unit costs, including expected returns or refunds if appropriate |
| fee_pct | Percentage of selling price charged as marketplace fee (0–100) |
| tax_cost | Additional nonrecoverable tax cost per unit (0 if already included) |

Contribution = selling price − all listed costs − marketplace fee. Margin is contribution divided by selling price. Break-even price is fixed per-unit cost divided by (1 − fee rate). It assumes the fee rate and other costs remain constant; it is an estimate rounded to the nearest cent, not a guaranteed minimum price.

The first example reports a contribution of 70.00 and a margin of 28.00%. Contribution excludes business overhead not entered, so it is not audited net profit. Tax and platform fees must be supplied by the seller; no tax advice or current marketplace rates are embedded.

### Inventory

`products.csv`: sku, opening_stock, reorder_point, reorder_target. Each SKU must be unique, and its target must exceed its reorder point.

`movements.csv`: sku, type, quantity. Allowed movement types are receipt, sale, adjust_in, adjust_out. List movements chronologically from the opening balance; quantities are positive. Unknown SKUs and negative balances are rejected. Stock at or below the reorder point triggers a suggested reorder to the target. This is a batch report, not a live stock database or purchase order system.

### Advertising

`ads.csv`: campaign, spend, revenue, impressions, clicks, orders. Rows with the same campaign name are combined. Use a consistent reporting period, currency and attribution model, and avoid duplicate/double-counted rows. Clicks must not exceed impressions.

Outputs include ROAS (attributed revenue / spend), CTR (clicks / impressions), CPC (spend / clicks), CPA (spend / orders), and orders per click (%). Overall ratios are computed from totals, not averages of ratios. These are descriptive metrics, not proof of incremental sales or profitability.

Undefined ratios appear as JSON null. Money and calculated ratios are rounded to two decimal places and emitted as strings to preserve decimal representation. Invalid input results in a nonzero exit code and an error message, with no report.

## Tests

Run from the repository root:

```sh
python -m unittest discover -s tests -v
```

The tests cover calculations, aggregation, validation, overselling, undefined ratios, and command-line examples. GitHub Actions is configured to run them on Python 3.10 and 3.12.

## Privacy and security

The toolkit reads local files and makes no network requests. Keep real exports in a private location (e.g. the ignored local-data/ directory); never commit customer details, credentials or actual business records to this public repository. Review your Git diff before pushing. Reports contain the identifiers and amounts provided in the input and should also be treated as private when derived from real data.

## Contributing

Open an issue to describe a bug or proposal. Include a minimal synthetic CSV that reproduces the problem. For changes, create a branch, update tests and documentation, run the test suite, then open a pull request. Do not submit actual customer records or platform credentials.

Possible future work: configurable fee schedules, date-aware forecast reports, and optional read-only marketplace adapters with explicit permission handling. These are not implemented.

Licensed under the MIT License; see LICENSE.
