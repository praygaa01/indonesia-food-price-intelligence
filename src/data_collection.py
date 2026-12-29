"""Download daily province prices from PIHPS (Bank Indonesia).

Each commodity-year is saved unchanged as one JSON file in data/raw/pihps/.
Files that already exist are skipped, so an interrupted run can be restarted.

Example (one commodity, one year):
    python src/data_collection.py --commodities cat_8 --start-year 2025 --end-year 2025
"""
import argparse
import json
import re
import time
from datetime import date, datetime, timezone

import pandas as pd
import requests

import config

DATE_KEY = re.compile(r"^\d{2}/\d{2}/\d{4}$")
MISSING = {"", "-", "0", None}


class AccessBlocked(RuntimeError):
    """PIHPS answered with something other than price data."""


def fetch(commodity_id, year, session=None):
    """Request one commodity-year and return the decoded JSON."""
    params = {
        "price_type_id": config.MARKET_TYPE_ID,
        "comcat_id": commodity_id,
        "province_id": "",
        "regency_id": "",
        "showKota": "false",
        "showPasar": "false",
        "tipe_laporan": config.DAILY_REPORT,
        "start_date": f"{year}-01-01",
        "end_date": min(date(year, 12, 31), date.today()).isoformat(),
    }
    response = (session or requests).get(
        config.PIHPS_URL,
        params=params,
        headers={"User-Agent": config.USER_AGENT},
        timeout=config.TIMEOUT_SECONDS,
    )
    try:
        payload = response.json()
    except ValueError:
        payload = None
    if response.status_code != 200 or not isinstance(payload, dict) or "data" not in payload:
        raise AccessBlocked(
            f"HTTP {response.status_code}, but no price data. "
            f"Reply starts with: {response.text[:200]!r}"
        )
    return payload


def fetch_with_retry(commodity_id, year, session=None, attempts=3):
    """Retry dropped connections and timeouts. A block is never retried."""
    for attempt in range(1, attempts + 1):
        try:
            return fetch(commodity_id, year, session)
        except requests.RequestException as error:
            if attempt == attempts:
                raise
            print(f"  {type(error).__name__}, trying again in {10 * attempt} seconds")
            time.sleep(10 * attempt)


def raw_path(commodity_id, year):
    return config.RAW_DIR / f"{commodity_id}_{year}.json"


def collect(commodity_id, year, force=False, session=None):
    """Return the raw record, downloading it only when needed."""
    path = raw_path(commodity_id, year)
    # The current year is still growing, so it is always refreshed.
    if path.exists() and not force and year < date.today().year:
        return json.loads(path.read_text(encoding="utf-8"))
    record = {
        "commodity_id": commodity_id,
        "year": year,
        "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "payload": fetch_with_retry(commodity_id, year, session),
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
    temporary.replace(path)  # a half-written file never looks complete
    return record


def to_long(record):
    """Turn the wide PIHPS table (one column per date) into one row per price.

    Missing prices are kept as empty values, not dropped or filled.
    BI's own national row ("Semua Provinsi") is left out.
    """
    commodity, unit = config.COMMODITIES[record["commodity_id"]]
    rows = []
    for item in record["payload"]["data"]:
        if item.get("level") != 1:
            continue
        for key, value in item.items():
            if DATE_KEY.match(key):
                price = None if value in MISSING else float(str(value).replace(",", ""))
                rows.append((key, item["name"].strip(), price))
    table = pd.DataFrame(rows, columns=["date", "province", "price"])
    table["date"] = pd.to_datetime(table["date"], format="%d/%m/%Y")
    table["price"] = table["price"].astype("float64")
    table["commodity"] = commodity
    table["unit"] = unit
    table["data_source"] = "PIHPS"
    table["retrieved_at"] = record["retrieved_at"]
    return table.sort_values(["province", "date"], ignore_index=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commodities", nargs="+", default=list(config.COMMODITIES),
                        choices=list(config.COMMODITIES))
    parser.add_argument("--start-year", type=int, default=config.START_YEAR)
    parser.add_argument("--end-year", type=int, default=config.END_YEAR)
    parser.add_argument("--force", action="store_true", help="download again")
    args = parser.parse_args()

    with requests.Session() as session:
        for commodity_id in args.commodities:
            for year in range(args.start_year, args.end_year + 1):
                before = raw_path(commodity_id, year).exists()
                table = to_long(collect(commodity_id, year, args.force, session))
                name = config.COMMODITIES[commodity_id][0]
                print(f"{name} {year}: {table['price'].notna().sum():,} prices, "
                      f"{table['province'].nunique()} provinces", flush=True)
                if not before or args.force or year >= date.today().year:
                    time.sleep(config.PAUSE_SECONDS)


if __name__ == "__main__":
    main()
