"""Clean the raw PIHPS files and build daily and weekly tables.

Nothing is deleted. Doubtful prices stay in the daily table with a flag, and
only the weekly table leaves them out. Rules are listed in reports/methodology.md.
"""
import json

import holidays
import numpy as np
import pandas as pd

import config
from data_collection import raw_path, to_long

KEYS = ["commodity", "province", "date"]


def load_raw():
    tables = []
    for commodity_id in config.COMMODITIES:
        for year in range(config.START_YEAR, config.END_YEAR + 1):
            path = raw_path(commodity_id, year)
            if not path.exists():
                raise FileNotFoundError(f"{path.name} is missing. Run run_collection.bat again.")
            tables.append(to_long(json.loads(path.read_text(encoding="utf-8"))))
    daily = pd.concat(tables, ignore_index=True)
    placeholder = daily["province"].isin(config.NOT_PROVINCES)
    print(f"Placeholder prices excluded: {int((placeholder & daily['price'].notna()).sum())}")
    return daily[~placeholder].reset_index(drop=True)


def holiday_dates():
    """National holidays plus collective leave (cuti bersama)."""
    calendar = holidays.Indonesia(
        years=range(config.START_YEAR, config.END_YEAR + 1), categories=("public", "government"))
    return pd.to_datetime(sorted(calendar))


def add_flags(daily):
    daily = daily.sort_values(KEYS, ignore_index=True)
    groups = daily.groupby(["commodity", "province"])["price"]
    last_known = groups.transform(lambda s: s.ffill().shift())
    next_known = groups.transform(lambda s: s.bfill().shift(-1))

    daily["is_holiday"] = daily["date"].isin(holiday_dates())
    daily["is_suspected_carry_forward"] = (
        daily["is_holiday"] & daily["price"].notna() & daily["price"].eq(last_known))

    reporting = daily.groupby(["commodity", "date"])["price"].transform("count")
    into = np.log(daily["price"] / last_known)
    out = np.log(next_known / daily["price"])
    # A real shock rarely appears and fully disappears within one day.
    one_day_spike = (into.abs() > config.SUSPICIOUS_JUMP) & (out.abs() > config.SUSPICIOUS_JUMP) \
        & (np.sign(into) != np.sign(out))

    daily["quality_flag"] = np.select(
        [daily["price"].isna(), one_day_spike, reporting < config.MIN_PROVINCES_PER_DAY],
        ["missing", "suspicious", "low_coverage"], default="ok")
    return daily


def build_weekly(daily):
    """Average usable days in each Monday-Friday week."""
    usable = daily[(daily["quality_flag"] == "ok") & ~daily["is_holiday"]].copy()
    usable["week"] = usable["date"] - pd.to_timedelta(usable["date"].dt.weekday, unit="D")
    weekly = usable.groupby(["commodity", "province", "week"], as_index=False).agg(
        price=("price", "mean"), days=("price", "size"))
    weekly.loc[weekly["days"] < config.MIN_DAYS_PER_WEEK, "price"] = np.nan
    index = pd.MultiIndex.from_product(
        [weekly["commodity"].unique(), weekly["province"].unique(),
         pd.date_range(weekly["week"].min(), weekly["week"].max(), freq="7D")],
        names=["commodity", "province", "week"])
    weekly = weekly.set_index(["commodity", "province", "week"]).reindex(index).reset_index()
    weekly["days"] = weekly["days"].fillna(0).astype(int)
    return weekly


def validate(daily, weekly):
    checks = {
        "10 commodities": daily["commodity"].nunique() == len(config.COMMODITIES),
        "34 provinces": daily["province"].nunique() == config.EXPECTED_PROVINCES,
        "no duplicate keys": not daily.duplicated(KEYS).any(),
        "prices above zero": bool((daily["price"].dropna() > 0).all()),
        "weekdays only": bool((daily["date"].dt.weekday < 5).all()),
        "weekly prices at least 90% complete": weekly["price"].notna().mean() >= 0.90,
    }
    for name, passed in checks.items():
        print(f"[{'PASS' if passed else 'FAIL'}] {name}")
    if not all(checks.values()):
        raise SystemExit("Validation failed. Fix the data before analysing it.")


def main():
    daily = add_flags(load_raw())
    weekly = build_weekly(daily)
    print(f"Daily rows: {len(daily):,} | weekly rows: {len(weekly):,}")
    print(daily["quality_flag"].value_counts().to_string())
    print("Suspected carry-forward:", int(daily["is_suspected_carry_forward"].sum()))
    print(f"Weekly completeness: {weekly['price'].notna().mean():.1%}")
    validate(daily, weekly)
    config.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    daily.to_parquet(config.PROCESSED_DIR / "fact_price_daily.parquet", index=False)
    weekly.to_parquet(config.PROCESSED_DIR / "fact_price_weekly.parquet", index=False)


if __name__ == "__main__":
    main()
