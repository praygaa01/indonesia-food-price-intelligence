"""Stage 2: can Python on this PC read PIHPS, and do the prices match the website?

Downloads one commodity-year (Cabai Rawit 2025) and compares it with prices
read from the PIHPS website in a browser on 29 December 2026.
The result is printed and saved to reports/access_test_result.txt.
"""
import platform
import sys

import pandas as pd
import requests

import config
from data_collection import AccessBlocked, collect, to_long

COMMODITY_ID, YEAR = "cat_8", 2025
REFERENCE = config.EXTERNAL_DIR / "pihps_reference_cabai_rawit_2025.csv"


def run_checks(table, reference):
    """Return a list of (check name, passed, detail)."""
    keys = ["date", "province"]
    merged = reference.merge(table[keys + ["price"]], on=keys, how="left")
    wrong = merged[merged["price"] != merged["website_price"]]
    provinces = table["province"].nunique()
    days = table["date"].nunique()
    duplicates = int(table.duplicated(keys).sum())
    share = table["price"].notna().mean() if len(table) else 0
    bad = int((table["price"].dropna() <= 0).sum())
    return [
        ("34 provinces", provinces == config.EXPECTED_PROVINCES, f"found {provinces}"),
        ("Full year of weekdays", days >= 250, f"found {days} dates"),
        ("Only dates from the test year", bool((table["date"].dt.year == YEAR).all()), f"year {YEAR}"),
        ("No duplicate province-dates", duplicates == 0, f"found {duplicates}"),
        ("At least 95% of prices present", share >= 0.95, f"{share:.1%} present"),
        ("All prices above zero", bad == 0, f"found {bad} bad"),
        ("Prices match the website", wrong.empty,
         f"{len(merged) - len(wrong)} of {len(merged)} match"),
    ]


def main():
    lines = [f"Python {platform.python_version()} | pandas {pd.__version__}"]
    passed = False
    try:
        table = to_long(collect(COMMODITY_ID, YEAR, force=True))
        checks = run_checks(table, pd.read_csv(REFERENCE, parse_dates=["date"]))
        lines += [f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}" for name, ok, detail in checks]
        passed = all(ok for _, ok, _ in checks)
        lines.append("RESULT: PASSED" if passed else "RESULT: FAILED - do not start Stage 3")
    except AccessBlocked as error:
        lines += [f"[BLOCKED] {error}",
                  "RESULT: BLOCKED - do not retry repeatedly; use the manual download route"]
    except requests.RequestException as error:
        lines += [f"[NETWORK] {type(error).__name__}: {error}",
                  "RESULT: NETWORK ERROR - check your internet connection, then run again"]
    report = "\n".join(lines)
    print(report)
    config.REPORTS_DIR.mkdir(exist_ok=True)
    (config.REPORTS_DIR / "access_test_result.txt").write_text(report + "\n", encoding="utf-8")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
