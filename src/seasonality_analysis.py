"""Price behaviour around holidays, compared with ordinary weeks, plus STL.

Windows, in weeks relative to the event week:
  baseline  -8 to -5 | early -4 to -2 | final -1 | after +1 to +4
For Eid al-Fitr, "early" and "final" fall within Ramadan.
"""
import numpy as np
import pandas as pd
from statsmodels.tsa.seasonal import STL

import config

WINDOWS = {"early": range(-4, -1), "final": range(-1, 0), "after": range(1, 5)}
BASELINE = range(-8, -4)


def window_changes(prices, position):
    """Percent change of each window from the baseline before it."""
    def mean(offsets):
        spots = [position + o for o in offsets]
        if min(spots) < 0 or max(spots) >= len(prices):
            return np.nan
        return np.nanmean(prices[spots]) if np.isfinite(prices[spots]).any() else np.nan
    base = mean(BASELINE)
    return {name: mean(offsets) / base - 1 for name, offsets in WINDOWS.items()}


def event_study(national, events):
    """Return one row per event-year, and a summary against ordinary weeks."""
    detail, ordinary = [], []
    for commodity, data in national.groupby("commodity"):
        data = data.sort_values("week")
        prices, weeks = data["price"].to_numpy(), pd.DatetimeIndex(data["week"])
        used = set()
        for event in events.itertuples():
            monday = event.event_date - pd.Timedelta(days=event.event_date.weekday())
            if monday not in weeks:
                continue
            spot = weeks.get_loc(monday)
            if event.event == "Eid al-Fitr":
                used.update(range(spot - 4, spot + 5))
            detail.append({"commodity": commodity, "event": event.event, "year": event.year,
                           **window_changes(prices, spot)})
        ordinary += [{"commodity": commodity, **window_changes(prices, i)}
                     for i in range(len(weeks)) if i not in used]
    detail, ordinary = pd.DataFrame(detail), pd.DataFrame(ordinary)

    rows = []
    for (commodity, event), data in detail.groupby(["commodity", "event"]):
        normal = ordinary[ordinary["commodity"] == commodity]
        for window in WINDOWS:
            values, usual = data[window].dropna(), normal[window].dropna()
            rows.append({
                "commodity": commodity, "event": event, "window": window,
                "years": len(values), "years_up": int((values > 0).sum()),
                "median_change": values.median(),
                "ordinary_median_change": usual.median(),
                # Share of ordinary weeks with a change at least this large.
                "share_ordinary_as_large": (usual >= values.median()).mean(),
            })
    return detail, pd.DataFrame(rows)


def stl_strength(national):
    """Strength of trend and calendar-year seasonality, from 0 (none) to 1 (dominant)."""
    parts, rows = [], []
    for commodity, data in national.groupby("commodity"):
        series = np.log(data.set_index("week")["price"]).interpolate(limit_direction="both")
        fit = STL(series, period=52, robust=True).fit()
        rows.append({
            "commodity": commodity,
            "seasonal_strength": max(0, 1 - fit.resid.var() / (fit.resid + fit.seasonal).var()),
            "trend_strength": max(0, 1 - fit.resid.var() / (fit.resid + fit.trend).var())})
        parts.append(pd.DataFrame({"commodity": commodity, "week": series.index, "trend": fit.trend.values,
                                   "seasonal": fit.seasonal.values, "residual": fit.resid.values}))
    return pd.DataFrame(rows).sort_values("seasonal_strength", ascending=False, ignore_index=True), \
        pd.concat(parts, ignore_index=True)


def calendar_month_pattern(monthly):
    """Average national month-on-month change by calendar month."""
    data = monthly[monthly["province"] == "Nasional"].dropna(subset=["mom_change"]).copy()
    data["calendar_month"] = data["month"].dt.month
    return data.groupby(["commodity", "calendar_month"], as_index=False).agg(
        median_mom=("mom_change", "median"),
        share_years_up=("mom_change", lambda s: (s > 0).mean()), years=("mom_change", "size"))


def load_events():
    return pd.read_csv(config.EXTERNAL_DIR / "events.csv", parse_dates=["start_date", "event_date"])
