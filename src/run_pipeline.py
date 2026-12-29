"""Run every step after collection: clean, analyse, and export tables.

Outputs:
  data/processed/powerbi/*.csv   tables for the Power BI star schema (local only)
  reports/tables/*.csv           small summary results
"""
import numpy as np
import pandas as pd

import anomaly_detection
import config
import data_cleaning
import feature_engineering as features
import forecasting
import seasonality_analysis as seasonality
import volatility_analysis as volatility


def main():
    data_cleaning.main()
    daily = pd.read_parquet(config.PROCESSED_DIR / "fact_price_daily.parquet")
    weekly = features.add_changes(pd.read_parquet(config.PROCESSED_DIR / "fact_price_weekly.parquet"))
    events = seasonality.load_events()

    print("Volatility and regions")
    national = features.national_weekly(weekly)
    monthly = features.monthly_prices(weekly, national)
    index = features.food_price_index(monthly)
    commodity = volatility.commodity_volatility(weekly, national, monthly)
    province = volatility.province_volatility(weekly)
    regional = volatility.regional_gaps(monthly)
    together = volatility.comovement(weekly)

    print("Seasonality")
    event_detail, event_summary = seasonality.event_study(national, events)
    strength, decomposition = seasonality.stl_strength(national)
    calendar = seasonality.calendar_month_pattern(monthly)

    print("Anomalies")
    anomalies = anomaly_detection.detect(weekly)

    print("Forecasting and early warning (the slowest step)")
    last_day = daily.loc[daily["price"].notna(), "date"].max()
    # The latest month counts only if its last working day has data.
    month_end = (last_day + pd.offsets.BMonthEnd(0)).normalize()
    last_full = last_day.to_period("M") if last_day >= month_end else last_day.to_period("M") - 1
    scores, forecasts, future = forecasting.evaluate(monthly, last_full.to_timestamp())
    error = scores.pivot(index="commodity", columns="model", values="MAPE")
    future["beats_last_price"] = future["commodity"].map(error["SARIMA"] < error["Last month's price"])
    warning_test, signals = forecasting.early_warning(weekly)

    tables = config.REPORTS_DIR / "tables"
    powerbi = config.PROCESSED_DIR / "powerbi"
    tables.mkdir(parents=True, exist_ok=True)
    powerbi.mkdir(parents=True, exist_ok=True)

    for name, table in {
        "commodity_volatility": commodity, "province_volatility": province, "regional_gaps": regional,
        "comovement": together, "event_detail": event_detail, "event_summary": event_summary,
        "seasonal_strength": strength, "calendar_month_pattern": calendar,
        "forecast_scores": scores, "early_warning_test": warning_test,
    }.items():
        table.to_csv(tables / f"{name}.csv", index=False)

    weeks = pd.DatetimeIndex(sorted(weekly["week"].unique()))
    dates = pd.DataFrame({"date": pd.date_range(f"{config.START_YEAR}-01-01", f"{config.END_YEAR}-12-31")})
    dates["year"], dates["month_no"] = dates["date"].dt.year, dates["date"].dt.month
    dates["month_name"] = dates["date"].dt.strftime("%b")
    dates["year_month"] = dates["date"].dt.strftime("%Y-%m")
    dates["year_quarter"] = dates["year"].astype(str) + " Q" + dates["date"].dt.quarter.astype(str)
    dates["is_ramadan"] = False
    for e in events[events["event"] == "Eid al-Fitr"].itertuples():
        dates.loc[(dates["date"] >= e.start_date) & (dates["date"] < e.event_date), "is_ramadan"] = True

    # Gap from the median province in the same month, for the regional page.
    monthly["gap_vs_median"] = np.nan
    provinces_only = monthly["province"] != "Nasional"
    median = monthly[provinces_only].groupby(["commodity", "month"])["price"].transform("median")
    monthly.loc[provinces_only, "gap_vs_median"] = monthly.loc[provinces_only, "price"] / median - 1

    # History, the 2026 test and the next three months in one table for the forecast chart.
    past = monthly[~provinces_only & (monthly["month"] >= f"{config.END_YEAR - 2}-01-01")
                   & (monthly["month"] <= last_full.to_timestamp())][["commodity", "month", "price"]]
    tested = forecasts.rename(columns={"SARIMA": "forecast", "sarima_low80": "low80", "sarima_high80": "high80"})
    ahead = pd.concat([tested[["commodity", "month", "forecast", "low80", "high80"]],
                       future[["commodity", "month", "forecast", "low80", "high80"]]])
    forecast_view = past.rename(columns={"price": "actual"}).merge(ahead, on=["commodity", "month"], how="outer")
    better = future.groupby("commodity")["beats_last_price"].first().map({True: "Yes", False: "No"})
    scores["sarima_beats_last_price"] = scores["commodity"].map(better)

    window_names = {"early": "1. 4-2 weeks before", "final": "2. Final week before", "after": "3. 1-4 weeks after"}
    event_view = event_summary.assign(window=event_summary["window"].map(window_names))
    provinces = pd.read_csv(config.EXTERNAL_DIR / "provinces.csv")
    if set(provinces["province"]) != set(weekly["province"]):
        raise SystemExit("provinces.csv does not match the provinces in the data.")

    latest = signals[signals["week"].isin(weeks[-2:]) & signals["volatility_8w"].notna() & signals["price"].notna()]
    latest = latest.sort_values("week").groupby(["commodity", "province"], as_index=False).tail(1)
    for name, table in {
        "dim_date": dates,
        "dim_province": provinces,
        "dim_commodity": commodity[["commodity", "rank"]].rename(columns={"rank": "volatility_rank"}),
        "dim_event": events,
        "fact_price_weekly": weekly[["week", "commodity", "province", "price", "log_change", "days"]].dropna(subset=["price"]),
        "fact_price_monthly": monthly.dropna(subset=["price"]),
        "fact_food_index": index, "fact_anomaly": anomalies,
        "fact_commodity_volatility": commodity, "fact_province_volatility": province,
        "fact_regional_gap": regional, "fact_event_effect": event_view,
        "fact_calendar_month": calendar, "fact_stl": decomposition,
        "fact_forecast_test": forecasts, "fact_forecast_future": future, "fact_forecast": forecast_view,
        "fact_warning_test": warning_test,
        "fact_early_warning": latest[["week", "commodity", "province", "price", "volatility_8w", "threshold", "elevated"]],
        "fact_forecast_scores": scores,
    }.items():
        table.to_csv(powerbi / f"{name}.csv", index=False, encoding="utf-8")
    print("PIPELINE FINISHED")


if __name__ == "__main__":
    main()
