import json
from pathlib import Path
from amt_csv.cli import main

EX = Path(__file__).resolve().parents[1] / "examples"


def test_clean():
    assert main([str(EX / "lines-clean.csv"), "--total", str(EX / "invoices-clean.csv")]) == 0


def test_messy(capsys):
    assert main([str(EX / "lines.csv"), "--total", str(EX / "invoices.csv"), "--format", "json"]) == 1
    data = json.loads(capsys.readouterr().out)
    assert data["summary"]["errors"] >= 1


def test_missing():
    assert main(["/no/lines.csv"]) == 2
