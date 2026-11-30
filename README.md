> **Need to check that every line amount still equals quantity times unit price, and that the lines still add up to the invoice total, before you post it? Start here.**
> amt-csv reads a line CSV, recomputes `qty x unit_price` with `Decimal`, and compares the result with the amount column. With a second file, it sums the lines by document and compares that sum with the total.

<div align="center">

# amt-csv

**Does each line amount equal quantity times price, and do the lines add up?**

[![CI](https://github.com/purkat0301-sys/amt-csv/actions/workflows/ci.yml/badge.svg)](https://github.com/purkat0301-sys/amt-csv/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB.svg)](pyproject.toml)
[![Dependencies: 0](https://img.shields.io/badge/dependencies-0-brightgreen.svg)](pyproject.toml)

<img src="docs/messy.svg" alt="amt-csv reporting a line amount that does not match qty times price, and invoice totals that do not match the line sums" width="900">

<sub>Real output on the fictional files in <a href="examples">examples/</a>. Made with <a href="https://github.com/purkat0301-sys/readme-shots">readme-shots</a>.</sub>

</div>

---

## Why

A line can still show 24.00 when 2 x 12.50 is 25.00, or an invoice total that was typed in and no longer matches the sum of the lines. amt-csv is a local arithmetic check on those CSVs.

## Quick start

```bash
pip install git+https://github.com/purkat0301-sys/amt-csv

amt-csv lines.csv
amt-csv lines.csv --total invoices.csv
amt-csv lines.csv --total invoices.csv --tolerance 0.01
```

Default columns (with aliases): `qty` / `quantity`, `unit_price` / `price`, `amount` / `line_total`, optional `invoice_id` / `doc_id` (used with `--total`), optional `sku`. On the totals file: the same key, and `total` / `invoice_total`.

## What it checks

| Code | Meaning |
|---|---|
| `amount-mismatch` | `qty x unit_price` differs from `amount` by more than `--tolerance` (default 0.01) |
| `total-mismatch` | The sum of line amounts for a document differs from the total file |
| `missing-qty`, `missing-price`, `missing-amount`, `missing-total`, `bad-number` | A required cell is empty or not a number |
| `unused-total` | A total row has no lines |
| `missing-total-row` | Lines exist for a key that is not in the total file |
| `duplicate-total`, `empty-total-key` | Warning or error on the total file key |

Exit codes: `0` clean, `1` errors (or warnings with `--strict`), `2` usage or read error.

## Use it in CI

```yaml
- run: pip install git+https://github.com/purkat0301-sys/amt-csv
- run: amt-csv lines.csv --total invoices.csv
```

## Limitations

- Thousands separators are stripped; a decimal comma is not treated as a decimal in 0.1.0 (normalise first, for example with [locale-sniff](https://github.com/purkat0301-sys/locale-sniff)).
- Tax, discounts and currency rounding rules are not applied. The check is qty times price, and a plain sum.
- Tested on made-up files, not on a live billing extract.

## Compared with other options

[threeway-csv](https://github.com/purkat0301-sys/threeway-csv) matches a purchase order, a receipt and an invoice against each other. amt-csv checks the arithmetic inside one invoice (or one line file). A GitHub search on 2026-12-01 found no dedicated zero-dependency Python CLI for that line-amount check. Related: [ccy-decimals](https://github.com/purkat0301-sys/ccy-decimals), [csv-ref](https://github.com/purkat0301-sys/csv-ref).

## Develop

```bash
python -m pip install -r requirements-dev.txt -e .
python -m pytest
```

Dependencies are pinned in `requirements-dev.txt`, and the workflow actions are pinned to commit SHAs. Plan: [ROADMAP.md](ROADMAP.md). Changes: [CHANGELOG.md](CHANGELOG.md). How it was checked: [docs/EVAL.md](docs/EVAL.md).

## License

MIT, see [LICENSE](LICENSE).
