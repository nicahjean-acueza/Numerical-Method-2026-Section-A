import math

from scripts.benchmark_report import build_rows


def test_every_benchmark_row_passes():
    rows = build_rows()

    assert len(rows) >= 60

    names = {row["benchmark"] for row in rows}
    assert {"B1", "B2a", "B2b", "B3"} <= names

    for row in rows:
        assert not math.isnan(row["computed"])
        assert not math.isnan(row["abs_error"])

    failed = [
        f"{row['benchmark']} {row['case']} {row['quantity']}"
        for row in rows
        if not row["passed"]
    ]
    assert not failed, failed
