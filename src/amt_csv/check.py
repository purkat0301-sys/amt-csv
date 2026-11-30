"""Check line amounts against quantity times unit price, and optional document totals."""
from __future__ import annotations

import csv
import io
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path

ALIASES = {
    "doc": ("invoice_id", "invoice", "doc_id", "document", "order_id", "id"),
    "sku": ("sku", "item", "item_code", "product", "part", "line"),
    "qty": ("qty", "quantity", "qty_invoiced", "units"),
    "price": ("unit_price", "price", "unitprice", "rate", "unit_cost"),
    "amount": ("amount", "line_total", "line_amount", "ext", "extended", "net_amount"),
    "total": ("total", "doc_total", "invoice_total", "grand_total", "amount_total"),
}


@dataclass(frozen=True)
class Finding:
    level: str
    code: str
    key: str
    message: str

    def line(self) -> str:
        who = self.key or "list"
        return f"{who}: {self.level}: {self.code}: {self.message}"


def _open(path: Path) -> io.StringIO:
    data = path.read_bytes()
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return io.StringIO(data.decode("utf-16"))
    return io.StringIO(data.decode("utf-8-sig"))


def _col(headers: list[str], aliases: tuple[str, ...], explicit: str | None = None) -> str | None:
    lower = {h.lower().strip().replace(" ", "_"): h for h in headers}
    if explicit:
        if explicit in headers:
            return explicit
        return lower.get(explicit.lower().replace(" ", "_"))
    for a in aliases:
        if a in lower:
            return lower[a]
    return None


def _dec(s: str | None) -> Decimal | None:
    if s is None:
        return None
    t = str(s).strip().replace(" ", "").replace(",", "")
    if t == "":
        return None
    try:
        return Decimal(t)
    except InvalidOperation:
        raise ValueError(f"not a number: {s!r}") from None


def _read(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with _open(path) as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames:
            raise ValueError(f"{path}: no header row")
        return list(reader.fieldnames), list(reader)


def audit(
    lines: Path,
    *,
    total: Path | None = None,
    qty_col: str | None = None,
    price_col: str | None = None,
    amount_col: str | None = None,
    key_col: str | None = None,
    total_key: str | None = None,
    total_col: str | None = None,
    tolerance: Decimal = Decimal("0.01"),
) -> tuple[list[Finding], dict]:
    if tolerance < 0:
        raise ValueError("tolerance must be zero or positive")
    headers, records = _read(lines)
    c_qty = _col(headers, ALIASES["qty"], qty_col)
    c_price = _col(headers, ALIASES["price"], price_col)
    c_amt = _col(headers, ALIASES["amount"], amount_col)
    c_key = _col(headers, ALIASES["doc"], key_col)
    c_sku = _col(headers, ALIASES["sku"])
    if c_qty is None or c_price is None or c_amt is None:
        raise ValueError(f"{lines}: need qty, unit_price and amount columns (use --qty-col / --price-col / --amount-col)")
    findings: list[Finding] = []
    sums: dict[str, Decimal] = defaultdict(lambda: Decimal("0"))
    rows = 0
    for i, rec in enumerate(records, start=1):
        rows += 1
        sku = ((rec.get(c_sku) or "").strip() if c_sku else "") or f"row {i}"
        doc = ((rec.get(c_key) or "").strip() if c_key else "") or sku
        try:
            qty = _dec(rec.get(c_qty))
            price = _dec(rec.get(c_price))
            amount = _dec(rec.get(c_amt))
        except ValueError as e:
            findings.append(Finding("error", "bad-number", sku, f"{lines.name} row {i}: {e}"))
            continue
        if qty is None:
            findings.append(Finding("error", "missing-qty", sku, f"{lines.name} row {i}: qty is empty"))
        if price is None:
            findings.append(Finding("error", "missing-price", sku, f"{lines.name} row {i}: unit price is empty"))
        if amount is None:
            findings.append(Finding("error", "missing-amount", sku, f"{lines.name} row {i}: amount is empty"))
            continue
        if qty is None or price is None:
            continue
        expected = qty * price
        if abs(expected - amount) > tolerance:
            findings.append(
                Finding(
                    "error",
                    "amount-mismatch",
                    sku,
                    f"{lines.name} row {i}: qty {qty} x price {price} = {expected}, amount is {amount}",
                )
            )
        sums[doc] += amount

    if total is not None:
        theaders, trecords = _read(total)
        t_key = _col(theaders, ALIASES["doc"], total_key or key_col)
        t_tot = _col(theaders, ALIASES["total"], total_col)
        if t_key is None or t_tot is None:
            raise ValueError(f"{total}: need a key column and a total column (use --key / --total-col)")
        declared: dict[str, tuple[int, Decimal]] = {}
        for i, rec in enumerate(trecords, start=1):
            key = (rec.get(t_key) or "").strip()
            if key == "":
                findings.append(Finding("error", "empty-total-key", "total", f"{total.name} row {i}: key is empty"))
                continue
            try:
                val = _dec(rec.get(t_tot))
            except ValueError as e:
                findings.append(Finding("error", "bad-number", key, f"{total.name} row {i}: {e}"))
                continue
            if val is None:
                findings.append(Finding("error", "missing-total", key, f"{total.name} row {i}: total is empty"))
                continue
            if key in declared:
                findings.append(Finding("warning", "duplicate-total", key, f"{total.name}: key appears more than once"))
            declared[key] = (i, val)
        for key, (i, val) in declared.items():
            got = sums.get(key)
            if got is None:
                findings.append(Finding("error", "unused-total", key, f"{total.name}: no lines in {lines.name}"))
                continue
            if abs(got - val) > tolerance:
                findings.append(
                    Finding(
                        "error",
                        "total-mismatch",
                        key,
                        f"lines sum to {got}, {total.name} total is {val}",
                    )
                )
        for key in sorted(set(sums) - set(declared)):
            findings.append(Finding("error", "missing-total-row", key, f"lines sum to {sums[key]}, not in {total.name}"))

    summary = {
        "rows": rows,
        "docs": len(sums),
        "errors": sum(1 for f in findings if f.level == "error"),
        "warnings": sum(1 for f in findings if f.level == "warning"),
    }
    return findings, summary
