"""Command line for amt-csv."""
from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

from . import __version__
from .check import audit


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="amt-csv",
        description="Check that each line amount equals quantity times unit price, and that lines add up to a document total.",
    )
    p.add_argument("--version", action="version", version=f"amt-csv {__version__}")
    p.add_argument("lines", help="line CSV with qty, unit_price and amount")
    p.add_argument("--total", help="optional document CSV with a total column to compare against the line sum")
    p.add_argument("--qty-col")
    p.add_argument("--price-col")
    p.add_argument("--amount-col")
    p.add_argument("--key", help="document key column on the line file (and on --total unless --total-key is set)")
    p.add_argument("--total-key")
    p.add_argument("--total-col")
    p.add_argument("--tolerance", default="0.01", help="allowed difference (default 0.01)")
    p.add_argument("--strict", action="store_true", help="exit 1 on warnings as well as errors")
    p.add_argument("--format", choices=("text", "json"), default="text")
    a = p.parse_args(argv)
    try:
        findings, summary = audit(
            Path(a.lines),
            total=Path(a.total) if a.total else None,
            qty_col=a.qty_col,
            price_col=a.price_col,
            amount_col=a.amount_col,
            key_col=a.key,
            total_key=a.total_key,
            total_col=a.total_col,
            tolerance=Decimal(a.tolerance),
        )
    except (OSError, ValueError, UnicodeDecodeError, InvalidOperation) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if a.format == "json":
        json.dump({"summary": summary, "findings": [f.__dict__ for f in findings]}, sys.stdout, indent=2, default=str)
        sys.stdout.write("\n")
    else:
        print(
            f"{summary['rows']} line(s), {summary['docs']} document(s): "
            f"{summary['errors']} error(s), {summary['warnings']} warning(s)"
        )
        for f in findings:
            print(f"  {f.line()}")
    errors = any(f.level == "error" for f in findings)
    warnings = any(f.level == "warning" for f in findings)
    if errors or (a.strict and warnings):
        return 1
    return 0
