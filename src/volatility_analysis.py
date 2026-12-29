"""Commodity volatility, regional price gaps and how far provinces move together."""
import numpy as np
import pandas as pd

import config


def commodity_volatility(weekly, national, monthly):
    """Main measure: SD of weekly log changes in the typical (median) province."""
    by_province = weekly.groupby(["commodity", "province"])["log_change"].std()
    nat = national.groupby("commodity")
    m = monthly[monthly["province"] == "Nasional"].groupby("commodity")
    table = pd.DataFrame({
        "weekly_volatility": by_province.groupby("commodity").median(),
        "national_weekly_volatility": nat["log_change"].std(),
        "mean_price": nat["price"].mean(),
        "std_price": nat["price"].std(),
        "min_price": nat["price"].min(),
        "max_price": nat["price"].max(),
        "avg_mom_change": m["mom_change"].mean(),
        "avg_abs_mom_change": m["mom_change"].apply(lambda s: s.abs().mean()),
        "max_mom_increase": m["mom_change"].max(),
        "max_mom_decrease": m["mom_change"].min(),
        "share_months_big_move": m["mom_change"].apply(
            lambda s: (s.dropna().abs() > config.BIG_MONTHLY_MOVE).mean()),
    })
    table["cv"] = table["std_price"] / table["mean_price"]
    table["price_range"] = table["max_price"] - table["min_price"]
    table["rank"] = table["weekly_volatility"].rank(ascending=False).astype(int)
    return table.sort_values("rank").reset_index()


def province_volatility(weekly):
    """1.0 = as volatile as the typical province for the same commodity."""
    sd = weekly.groupby(["commodity", "province"])["log_change"].std().rename("weekly_volatility").reset_index()
    sd["relative_volatility"] = sd["weekly_volatility"] / sd.groupby("commodity")["weekly_volatility"].transform("median")
    return sd


def regional_gaps(monthly):
    """Gap from the median province, and how often a province is in the top or bottom 3."""
    data = monthly[(monthly["province"] != "Nasional") & monthly["price"].notna()].copy()
    groups = data.groupby(["commodity", "month"])["price"]
    data["gap"] = data["price"] / groups.transform("median") - 1
    data["top3"] = groups.rank(ascending=False, method="min") <= 3
    data["bottom3"] = groups.rank(method="min") <= 3
    return data.groupby(["commodity", "province"], as_index=False).agg(
        avg_gap=("gap", "mean"), share_months_top3=("top3", "mean"),
        share_months_bottom3=("bottom3", "mean"), avg_price=("price", "mean"))


def comovement(weekly):
    """Share of a province's weekly movement explained by all other provinces (median R2)."""
    rows = []
    for commodity, data in weekly.groupby("commodity"):
        wide = data.pivot(index="week", columns="province", values="log_change")
        r2 = [wide[p].corr(wide.drop(columns=p).mean(axis=1)) ** 2 for p in wide]
        rows.append((commodity, float(np.nanmedian(r2))))
    return pd.DataFrame(rows, columns=["commodity", "median_r2_with_others"]).sort_values(
        "median_r2_with_others", ascending=False, ignore_index=True)
