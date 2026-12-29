"""Flag unusual weekly prices with rolling robust z-scores and an IQR check.

Each week is compared only with EARLIER weeks, so a flag never uses the future.
"""
import numpy as np
import pandas as pd

import config


def rolling_scores(series, window):
    """Robust z-score and IQR outlier test against the previous `window` weeks."""
    values = series.to_numpy()
    z = np.full(len(values), np.nan)
    outside = np.zeros(len(values), dtype=bool)
    centre = np.full(len(values), np.nan)
    for i in range(len(values)):
        past = values[max(0, i - window):i]
        past = past[np.isfinite(past)]
        if len(past) < window * 0.7 or not np.isfinite(values[i]):
            continue
        median = np.median(past)
        # The floor stops very stable prices from producing huge scores.
        spread = max(1.4826 * np.median(np.abs(past - median)), 0.01)
        q1, q3 = np.percentile(past, [25, 75])
        z[i], centre[i] = (values[i] - median) / spread, median
        outside[i] = values[i] < q1 - 1.5 * (q3 - q1) or values[i] > q3 + 1.5 * (q3 - q1)
    return z, outside, centre


def detect(weekly):
    found = []
    for (commodity, province), data in weekly.groupby(["commodity", "province"]):
        data = data.sort_values("week")
        for column, window, up, down in [
            ("log_price", config.LEVEL_WINDOW, "Unusually high price", "Unusually low price"),
            ("log_change", config.CHANGE_WINDOW, "Sudden price increase", "Sudden price decrease"),
        ]:
            z, outside, centre = rolling_scores(data[column], window)
            size = data[column].to_numpy() - (centre if column == "log_price" else 0)
            hit = (np.abs(z) > config.ROBUST_Z) & (np.abs(size) > np.log(1 + config.MIN_MOVE)) \
                & (np.sign(z) == np.sign(size))
            rows = data.loc[hit, ["week", "price"]].assign(
                commodity=commodity, province=province, robust_z=z[hit],
                size_pct=np.exp(size[hit]) - 1, iqr_agrees=outside[hit],
                anomaly_type=np.where(z[hit] > 0, up, down))
            found.append(rows)
    table = pd.concat(found, ignore_index=True)

    # Consecutive weeks of the same type are one episode.
    table = table.sort_values(["commodity", "province", "anomaly_type", "week"], ignore_index=True)
    same = table[["commodity", "province", "anomaly_type"]].eq(
        table[["commodity", "province", "anomaly_type"]].shift()).all(axis=1)
    new = ~(same & (table["week"].diff() <= pd.Timedelta(days=14)))
    table["episode_id"] = new.cumsum()

    reporting = weekly.dropna(subset=["price"]).groupby(["commodity", "week"])["province"].nunique()
    affected = table.groupby(["commodity", "week", "anomaly_type"])["province"].transform("nunique")
    total = pd.MultiIndex.from_frame(table[["commodity", "week"]]).map(reporting)
    table["share_provinces"] = affected / np.asarray(total, dtype=float)
    table["scope"] = pd.cut(table["share_provinces"], [0, 0.2, 0.5, 1],
                            labels=["Local", "Multi-region", "Nationwide"]).astype(str)
    return table
