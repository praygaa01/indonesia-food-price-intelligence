"""Weekly changes, national averages, monthly prices and the food price index."""
import numpy as np
import pandas as pd

import config


def add_changes(weekly):
    """Weekly log change, only between two consecutive observed weeks."""
    weekly = weekly.sort_values(["commodity", "province", "week"], ignore_index=True)
    weekly["log_price"] = np.log(weekly["price"])
    weekly["log_change"] = weekly.groupby(["commodity", "province"])["log_price"].diff()
    return weekly


def national_weekly(weekly):
    """Equal-weight mean of provinces. Gaps of up to 4 weeks are interpolated
    first, so a province dropping out does not move the average."""
    filled = weekly.copy()
    filled["price"] = filled.groupby(["commodity", "province"])["price"].transform(
        lambda s: s.interpolate(limit=4, limit_area="inside"))
    national = filled.groupby(["commodity", "week"]).agg(
        price=("price", "mean"), provinces=("price", "count")).reset_index()
    national.loc[national["provinces"] < config.MIN_PROVINCES_PER_DAY, "price"] = np.nan
    national["log_change"] = national.groupby("commodity")["price"].transform(
        lambda s: np.log(s).diff())
    return national


def monthly_prices(weekly, national):
    """Mean of weekly prices, by the month in which the week starts."""
    both = pd.concat([weekly[["commodity", "province", "week", "price"]],
                      national[["commodity", "week", "price"]].assign(province="Nasional")])
    both["month"] = both["week"].dt.to_period("M").dt.to_timestamp()
    monthly = both.groupby(["commodity", "province", "month"], as_index=False)["price"].mean()
    monthly["mom_change"] = monthly.groupby(["commodity", "province"])["price"].transform(
        lambda s: s.pct_change(fill_method=None))
    monthly["yoy_change"] = monthly.groupby(["commodity", "province"])["price"].transform(
        lambda s: s.pct_change(12, fill_method=None))
    return monthly


def food_price_index(monthly):
    national = monthly[monthly["province"] == "Nasional"].copy()
    base = national[national["month"].dt.year == config.INDEX_BASE_YEAR].groupby("commodity")["price"].mean()
    national["index"] = national["price"] / national["commodity"].map(base) * 100
    weights = national["commodity"].map(config.WEIGHTS)
    total = (national["index"] * weights).groupby(national["month"]).sum() / sum(config.WEIGHTS.values())
    combined = total.rename("index").reset_index().assign(commodity="Semua (tertimbang)")
    return pd.concat([national[["commodity", "month", "index"]], combined], ignore_index=True)
