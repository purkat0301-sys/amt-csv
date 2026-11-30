from decimal import Decimal
from pathlib import Path
from amt_csv.check import audit

EX = Path(__file__).resolve().parents[1] / "examples"


def test_clean():
    findings, summary = audit(EX / "lines-clean.csv", total=EX / "invoices-clean.csv")
    assert findings == []
    assert summary["rows"] == 3
    assert summary["docs"] == 2


def test_messy():
    findings, _ = audit(EX / "lines.csv", total=EX / "invoices.csv")
    codes = {f.code for f in findings}
    assert "amount-mismatch" in codes
    assert "total-mismatch" in codes
    assert "unused-total" in codes
    assert "missing-total-row" in codes
    mismatch = [f for f in findings if f.code == "amount-mismatch"][0]
    assert mismatch.key == "WIDGET-A"
    assert "25.00" in mismatch.message
    inv101 = [f for f in findings if f.code == "total-mismatch" and f.key == "INV-101"][0]
    assert "12.50" in inv101.message and "10.00" in inv101.message


def test_tolerance():
    findings, _ = audit(EX / "lines.csv", total=None, tolerance=Decimal("1.00"))
    # 25.00 vs 24.00 is within 1.00
    assert all(f.code != "amount-mismatch" for f in findings)
