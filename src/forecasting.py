"""Compare forecasts on national monthly prices, and test the early-warning signal.

SARIMA settings are chosen on 2025 only. 2026 is the untouched test year.
Every forecast is one month ahead and uses only data before that month.
"""
import warnings

import numpy as np
import pandas as pd
from statsmodels.tsa.statespace.sarimax import SARIMAX

ORDERS = [((1, 1, 0), (0, 0, 0, 0)), ((1, 1, 1), (0, 0, 0, 0)),
          ((1, 1, 0), (1, 0, 0, 12)), ((1, 1, 1), (0, 1, 1, 12))]


def sarima_step(history, order, seasonal, steps=1):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        fit = SARIMAX(history, order=order, seasonal_order=seasonal,
                      enforce_stationarity=False, enforce_invertibility=False).fit(disp=False, maxiter=100)
        forecast = fit.get_forecast(steps)
    return forecast.predicted_mean, forecast.conf_int(alpha=0.2)


def rolling(series, months, order, seasonal):
    out = []
    for month in months:
        history = series[series.index < month].to_numpy()
        mean, interval = sarima_step(history, order, seasonal)
        out.append((mean[0], interval[0, 0], interval[0, 1]))
    return np.array(out)


def evaluate(monthly, last_full_month):
    scores, forecasts, future = [], [], []
    for commodity, data in monthly[monthly["province"] == "Nasional"].groupby("commodity"):
        series = np.log(data.set_index("month")["price"]).loc[:last_full_month].asfreq("MS").interpolate()
        tune, test = series.loc["2025"].index, series.loc["2026"].index
        errors = [np.abs(rolling(series, tune, *o)[:, 0] - series[tune]).mean() for o in ORDERS]
        best = ORDERS[int(np.argmin(errors))]
        sarima = rolling(series, test, *best)
        actual = np.exp(series[test])
        models = {"Last month's price": np.exp(series.shift(1)[test]),
                  "Seasonal naive": np.exp(series.shift(12)[test]),
                  "SARIMA": pd.Series(np.exp(sarima[:, 0]), test)}
        for name, predicted in models.items():
            error = predicted - actual
            scores.append({"commodity": commodity, "model": name, "MAE": error.abs().mean(),
                           "RMSE": np.sqrt((error ** 2).mean()), "MAPE": (error / actual).abs().mean(),
                           "test_months": len(test)})
        forecasts.append(pd.DataFrame({
            "commodity": commodity, "month": test, "actual": actual.values,
            **{k: v.values for k, v in models.items()},
            "sarima_low80": np.exp(sarima[:, 1]), "sarima_high80": np.exp(sarima[:, 2]),
            "sarima_order": str(best)}))
        mean, interval = sarima_step(series.to_numpy(), *best, steps=3)
        future.append(pd.DataFrame({
            "commodity": commodity, "month": pd.date_range(series.index[-1], periods=4, freq="MS")[1:],
            "forecast": np.exp(mean), "low80": np.exp(interval[:, 0]), "high80": np.exp(interval[:, 1])}))
    return pd.DataFrame(scores), pd.concat(forecasts, ignore_index=True), pd.concat(future, ignore_index=True)


def early_warning(weekly, big_move=0.10, horizon=4):
    """Signal: 8-week volatility above the 80th percentile of the previous 104 weeks.
    Outcome: price moves more than 10% within the next 4 weeks."""
    data = weekly.sort_values(["commodity", "province", "week"]).copy()
    groups = data.groupby(["commodity", "province"])
    data["volatility_8w"] = groups["log_change"].transform(lambda s: s.rolling(8, min_periods=6).std())
    data["threshold"] = data.groupby(["commodity", "province"])["volatility_8w"].transform(
        lambda s: s.shift().rolling(104, min_periods=52).quantile(0.8))
    data["elevated"] = data["volatility_8w"] > data["threshold"]
    ahead = pd.concat([groups["log_price"].shift(-h) - data["log_price"] for h in range(1, horizon + 1)], axis=1)
    data["next_big_move"] = (ahead.abs().max(axis=1) > np.log(1 + big_move)).where(ahead.notna().all(axis=1))
    known = data[(data["week"] >= "2025-01-01") & data["threshold"].notna() & data["next_big_move"].notna()]
    rows = []
    for commodity, part in list(known.groupby("commodity")) + [("All", known)]:
        outcome, flag = part["next_big_move"].astype(bool), part["elevated"]
        rows.append({"commodity": commodity, "weeks_tested": len(part), "base_rate": outcome.mean(),
                     "rate_when_elevated": outcome[flag].mean(), "rate_when_not": outcome[~flag].mean(),
                     "share_big_moves_caught": flag[outcome].mean()})
    return pd.DataFrame(rows), data
