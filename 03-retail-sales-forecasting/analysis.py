"""
Monthly retail sales forecasting — portfolio case study.

Author: Muslimah Yusuff (MS Data Analytics, University of Houston-Downtown)

What this script does
---------------------
Reads data/monthly_sales.csv (48 months, Jan 2009-Dec 2012) and:
  1. Summarises the monthly sales series.
  2. Decomposes it into trend (centred 12-month moving average),
     seasonal indices by calendar month, and remainder.
  3. Computes the autocorrelation function (ACF) by hand, lags 1-24.
  4. Holds out the last 12 months (2012) and compares three forecasts
     fitted only on the first 36 months (2009-2011):
       a. Seasonal-naive baseline (same month last year),
       b. Additive Holt-Winters exponential smoothing (implemented here,
          smoothing parameters chosen by grid search on one-step errors),
       c. Seasonal-lag regression estimated by ordinary least squares:
          sales_t ~ intercept + trend + sales_{t-1} + sales_{t-12}.
  5. Scores each model on the holdout with MAE, RMSE and MAPE.
  6. Refits the holdout winner on all 48 months and forecasts the next
     12 months with simple residual-based prediction intervals.

Only pandas, numpy and matplotlib are used. No statsmodels / sklearn:
every method above is implemented explicitly so each step can be read
and checked.

Data derivation (data/monthly_sales.csv)
---------------------------------------
Source file: Superstore.xlsx, sheet "Orders" (8,399 order lines,
23 columns), a retail orders dataset used in the author's Python
coursework. The derived file was built by:
  - parsing "Order Date" (range 2009-01-01 to 2012-12-30, no missing
    dates and no missing or non-positive "Sales" values),
  - grouping order lines by calendar month of Order Date,
  - summing "Sales" within each month (-> `sales`, rounded to cents)
    and counting order lines (-> `order_lines`).
This gives 48 consecutive months with no gaps. The monthly sales sum
to $14,915,600.85, matching the source-file Sales total to within
$0.03 of monthly rounding. Customer-level fields from the source file
are not carried into this repository; only the monthly aggregates are.

Outputs
-------
figures/01_series_and_trend.svg
figures/02_seasonal_pattern.svg
figures/03_holdout_comparison.svg
figures/04_forecast_with_interval.svg
outputs/holdout_metrics.csv
outputs/forecast_next_12_months.csv
A printed summary of every number quoted in README.md.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent
DATA = BASE / "data" / "monthly_sales.csv"
FIGDIR = BASE / "figures"
OUTDIR = BASE / "outputs"
SEASON = 12
HOLDOUT = 12
HORIZON = 12

NAVY = "#1f3a5f"
TEAL = "#1b9aaa"
ORANGE = "#ef6f6c"
GREY = "#8a8d93"
LIGHT = "#dbe7f3"

plt.rcParams.update(
    {
        "figure.figsize": (10, 5.2),
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.25,
        "font.size": 10,
    }
)


def money(x, _pos=None):
    return f"${x:,.0f}"


def load_series() -> pd.Series:
    df = pd.read_csv(DATA, parse_dates=["month"])
    df = df.sort_values("month").reset_index(drop=True)
    expected = pd.date_range(df["month"].iloc[0], periods=len(df), freq="MS")
    assert (df["month"].values == expected.values).all(), "months must be consecutive"
    assert df["sales"].notna().all() and (df["sales"] > 0).all()
    return pd.Series(df["sales"].values, index=df["month"], name="sales")


# ----------------------------------------------------------------------
# Decomposition and ACF (by hand)
# ----------------------------------------------------------------------
def decompose(s: pd.Series):
    """Classical additive decomposition with a centred 2x12 moving average."""
    trend = s.rolling(SEASON, center=True).mean().rolling(2, center=True).mean()
    detrended = s - trend
    seasonal = detrended.groupby(detrended.index.month).mean()
    seasonal = seasonal - seasonal.mean()  # normalise: indices sum to ~0
    seasonal_component = pd.Series(
        [seasonal[m] for m in s.index.month], index=s.index
    )
    remainder = s - trend - seasonal_component
    return trend, seasonal, remainder


def acf(y: np.ndarray, lags: int = 24) -> np.ndarray:
    """Sample autocorrelation at lags 1..lags, computed directly."""
    y = np.asarray(y, dtype=float)
    centred = y - y.mean()
    denom = np.sum(centred**2)
    return np.array(
        [np.sum(centred[k:] * centred[:-k]) / denom for k in range(1, lags + 1)]
    )


# ----------------------------------------------------------------------
# Models
# ----------------------------------------------------------------------
def seasonal_naive(train: np.ndarray, h: int = HORIZON) -> np.ndarray:
    """Forecast each future month as the same month one year earlier."""
    reps = int(np.ceil(h / SEASON))
    return np.tile(train[-SEASON:], reps)[:h]


def holt_winters_fit(y: np.ndarray, alpha: float, beta: float, gamma: float):
    """Additive Holt-Winters. Returns (level, trend, seasonal list, 1-step errors).

    Initialisation: level = mean of first season; trend = change between
    the first two season means divided by 12; seasonal = first-season
    deviations from the level. Updates then run from t = 12 onward.
    """
    level = float(np.mean(y[:SEASON]))
    trend = float((np.mean(y[SEASON : 2 * SEASON]) - level) / SEASON)
    seasonal = list(y[:SEASON] - level)
    errors = []
    for t in range(SEASON, len(y)):
        s_lag = seasonal[t - SEASON]
        errors.append(y[t] - (level + trend + s_lag))
        new_level = alpha * (y[t] - s_lag) + (1 - alpha) * (level + trend)
        new_trend = beta * (new_level - level) + (1 - beta) * trend
        seasonal.append(
            gamma * (y[t] - level - trend) + (1 - gamma) * s_lag
        )
        level, trend = new_level, new_trend
    return level, trend, seasonal, np.array(errors)


def holt_winters_forecast(y, alpha, beta, gamma, h=HORIZON):
    level, trend, seasonal, errors = holt_winters_fit(y, alpha, beta, gamma)
    fc = np.array(
        [
            level + (i + 1) * trend + seasonal[len(y) - SEASON + i]
            for i in range(h)
        ]
    )
    return fc, errors


def holt_winters_grid_search(y: np.ndarray):
    """Pick (alpha, beta, gamma) minimising one-step SSE: coarse grid, then refine."""
    best = None

    def scan(alphas, betas, gammas):
        nonlocal best
        for a in alphas:
            for b in betas:
                for g in gammas:
                    _, errs = holt_winters_forecast(y, a, b, g, h=1)
                    sse = float(np.sum(errs**2))
                    if best is None or sse < best[0]:
                        best = (sse, float(a), float(b), float(g))

    scan(np.arange(0.05, 1.0, 0.05), np.arange(0.01, 1.0, 0.05), np.arange(0.05, 1.0, 0.05))
    _, ba, bb, bg = best
    scan(
        np.clip(np.arange(ba - 0.04, ba + 0.041, 0.01), 0.01, 0.99),
        np.clip(np.arange(bb - 0.04, bb + 0.041, 0.01), 0.001, 0.99),
        np.clip(np.arange(bg - 0.04, bg + 0.041, 0.01), 0.01, 0.99),
    )
    return best  # (sse, alpha, beta, gamma)


def lag_regression_fit(y: np.ndarray):
    """OLS: sales_t ~ 1 + t + sales_{t-1} + sales_{t-12}, t = 12..n-1."""
    X, target = [], []
    for t in range(SEASON, len(y)):
        X.append([1.0, t, y[t - 1], y[t - SEASON]])
        target.append(y[t])
    X = np.array(X)
    target = np.array(target)
    coef, *_ = np.linalg.lstsq(X, target, rcond=None)
    residuals = target - X @ coef
    return coef, residuals


def lag_regression_forecast(y: np.ndarray, h: int = HORIZON):
    """Recursive multi-step forecast: forecasts feed the lag-1 term."""
    coef, residuals = lag_regression_fit(y)
    history = list(y)
    out = []
    for _ in range(h):
        t = len(history)
        value = float(coef @ np.array([1.0, t, history[t - 1], history[t - SEASON]]))
        out.append(value)
        history.append(value)
    return np.array(out), coef, residuals


def metrics(actual: np.ndarray, predicted: np.ndarray) -> dict:
    err = actual - predicted
    return {
        "MAE": float(np.mean(np.abs(err))),
        "RMSE": float(np.sqrt(np.mean(err**2))),
        "MAPE_%": float(np.mean(np.abs(err / actual)) * 100),
    }


# ----------------------------------------------------------------------
# Figures
# ----------------------------------------------------------------------
def save(fig, name):
    fig.tight_layout()
    fig.savefig(FIGDIR / name, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(f"wrote figures/{name}")


def fig_series(s, trend):
    fig, ax = plt.subplots()
    ax.plot(s.index, s.values, color=NAVY, lw=1.6, marker="o", ms=3, label="Monthly sales")
    ax.plot(trend.index, trend.values, color=ORANGE, lw=2.4, label="Trend (centred 12-month average)")
    ax.axhline(s.mean(), color=GREY, ls="--", lw=1.2, label=f"Overall mean ({money(s.mean())})")
    peak = s.idxmax()
    ax.annotate(
        f"Peak: {peak:%b %Y}\n{money(s.max())}",
        xy=(peak, s.max()),
        xytext=(peak + pd.DateOffset(months=7), s.max() - 15000),
        arrowprops=dict(arrowstyle="->", color=GREY),
        fontsize=9,
    )
    ax.set_title("Monthly sales swing widely around a flat-to-falling trend", loc="left", fontweight="bold")
    ax.set_ylabel("Sales")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(money))
    ax.legend(frameon=False, loc="lower left")
    fig.text(0.01, -0.01, "Source: Superstore orders aggregated by Order Date month (8,399 order lines), Jan 2009-Dec 2012.", fontsize=8, color=GREY)
    save(fig, "01_series_and_trend.svg")


def fig_seasonal(seasonal):
    labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    colours = [TEAL if v >= 0 else ORANGE for v in seasonal.values]
    fig, ax = plt.subplots()
    ax.bar(labels, seasonal.values, color=colours)
    ax.axhline(0, color=NAVY, lw=1)
    for i, v in enumerate(seasonal.values):
        ax.text(i, v + (2500 if v >= 0 else -6500), f"{v/1000:+.0f}k", ha="center", fontsize=8)
    ax.set_title("December and autumn run hot; summer runs cool (seasonal indices)", loc="left", fontweight="bold")
    ax.set_ylabel("Seasonal index ($ vs trend)")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(money))
    fig.text(0.01, -0.01, "Additive decomposition of 48 months; indices are averages over only 3 detrended observations per month, so treat as indicative.", fontsize=8, color=GREY)
    save(fig, "02_seasonal_pattern.svg")


def fig_holdout(dates, actual, forecasts):
    fig, ax = plt.subplots()
    ax.plot(dates, actual, color=NAVY, lw=2.4, marker="o", label="Actual 2012")
    styles = {
        "Seasonal naive": (GREY, "--"),
        "Holt-Winters": (ORANGE, "-"),
        "Seasonal-lag regression": (TEAL, "-"),
    }
    for name, fc in forecasts.items():
        colour, ls = styles[name]
        ax.plot(dates, fc, color=colour, lw=1.8, ls=ls, marker="s", ms=3, label=name)
    ax.set_title("Holdout test: the simple lag regression tracked 2012 best", loc="left", fontweight="bold")
    ax.set_ylabel("Monthly sales")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(money))
    ax.legend(frameon=False, ncol=2)
    fig.text(0.01, -0.01, "Models fitted on Jan 2009-Dec 2011 only; 2012 was not used in fitting.", fontsize=8, color=GREY)
    save(fig, "03_holdout_comparison.svg")


def fig_forecast(s, fc_dates, fc, lower95, upper95, lower80, upper80):
    fig, ax = plt.subplots()
    ax.plot(s.index, s.values, color=NAVY, lw=1.6, marker="o", ms=3, label="Actual monthly sales")
    ax.plot(fc_dates, fc, color=TEAL, lw=2.4, marker="s", ms=4, label="Forecast (lag regression, refit on all 48 months)")
    ax.fill_between(fc_dates, lower80, upper80, color=TEAL, alpha=0.30, label="80% prediction interval")
    ax.fill_between(fc_dates, lower95, upper95, color=TEAL, alpha=0.15, label="95% prediction interval")
    ax.axvline(s.index[-1], color=GREY, ls="--", lw=1.2)
    ax.set_title("Next-12-months forecast is roughly flat — with wide uncertainty bands", loc="left", fontweight="bold")
    ax.set_ylabel("Monthly sales")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(money))
    ax.legend(frameon=False, loc="upper left", fontsize=9)
    fig.text(0.01, -0.01, "Intervals are residual-based approximations, not guarantees; see README limitations.", fontsize=8, color=GREY)
    save(fig, "04_forecast_with_interval.svg")


# ----------------------------------------------------------------------
def main():
    FIGDIR.mkdir(exist_ok=True)
    OUTDIR.mkdir(exist_ok=True)
    s = load_series()
    y = s.values
    n = len(y)
    train, test = y[:-HOLDOUT], y[-HOLDOUT:]
    test_dates = s.index[-HOLDOUT:]

    trend, seasonal, remainder = decompose(s)
    acf_values = acf(y, 24)
    bound = 1.96 / np.sqrt(n)  # rough white-noise band for the ACF

    # --- Holdout comparison (fit on 2009-2011, score on 2012) ---
    snaive_fc = seasonal_naive(train)
    _, alpha, beta, gamma = holt_winters_grid_search(train)
    hw_fc, _ = holt_winters_forecast(train, alpha, beta, gamma)
    lag_fc, lag_coef_train, _ = lag_regression_forecast(train)

    forecasts = {
        "Seasonal naive": snaive_fc,
        "Holt-Winters": hw_fc,
        "Seasonal-lag regression": lag_fc,
    }
    rows = []
    for name, fc in forecasts.items():
        m = metrics(test, fc)
        rows.append({"model": name, **m})
    results = pd.DataFrame(rows).set_index("model")
    winner = results["RMSE"].idxmin()
    assert winner == "Seasonal-lag regression", f"unexpected winner: {winner}"

    # --- Refit winner on all 48 months, forecast next 12 ---
    fc, lag_coef_full, lag_resid_full = lag_regression_forecast(y)
    fc_dates = pd.date_range(s.index[-1] + pd.DateOffset(months=1), periods=HORIZON, freq="MS")
    # Interval scale: the winner's out-of-sample holdout RMSE. Width is held
    # constant across horizons because the fitted lag coefficients are small
    # (forecasts barely feed on themselves); this ignores parameter
    # uncertainty, so the bands are a minimum-uncertainty approximation.
    sigma = float(results.loc[winner, "RMSE"])
    lower80, upper80 = fc - 1.28 * sigma, fc + 1.28 * sigma
    lower95, upper95 = fc - 1.96 * sigma, fc + 1.96 * sigma

    forecast_df = pd.DataFrame(
        {
            "month": fc_dates.strftime("%Y-%m"),
            "forecast": np.round(fc, 2),
            "lower_80": np.round(lower80, 2),
            "upper_80": np.round(upper80, 2),
            "lower_95": np.round(lower95, 2),
            "upper_95": np.round(upper95, 2),
        }
    )
    forecast_df.to_csv(OUTDIR / "forecast_next_12_months.csv", index=False)
    results.round(2).to_csv(OUTDIR / "holdout_metrics.csv")

    fig_series(s, trend)
    fig_seasonal(seasonal)
    fig_holdout(test_dates, test, forecasts)
    fig_forecast(s, fc_dates, fc, lower95, upper95, lower80, upper80)

    # --- Printed summary: every number quoted in README.md ---
    yearly = s.groupby(s.index.year).agg(["sum", "mean"])
    print("\n=== SERIES ===")
    print(f"months: {n}  range: {s.index[0]:%Y-%m} to {s.index[-1]:%Y-%m}")
    print(f"total sales: {y.sum():,.2f}")
    print(f"mean: {y.mean():,.2f}  median: {np.median(y):,.2f}  sd: {y.std(ddof=1):,.2f}  CV: {y.std(ddof=1)/y.mean()*100:.1f}%")
    print(f"max: {s.idxmax():%Y-%m} {s.max():,.2f}   min: {s.idxmin():%Y-%m} {s.min():,.2f}")
    print("yearly totals/means:")
    print(yearly.round(2).to_string())
    print(f"2012 vs 2011 total change: {(yearly.loc[2012,'sum']/yearly.loc[2011,'sum']-1)*100:+.1f}%")
    print(f"2009 vs 2011 total change: {(yearly.loc[2011,'sum']/yearly.loc[2009,'sum']-1)*100:+.1f}%")

    print("\n=== DECOMPOSITION ===")
    valid_trend = trend.dropna()
    print(f"trend first valid {valid_trend.index[0]:%Y-%m}: {valid_trend.iloc[0]:,.2f}")
    print(f"trend last valid  {valid_trend.index[-1]:%Y-%m}: {valid_trend.iloc[-1]:,.2f}")
    print("seasonal indices:")
    print(seasonal.round(2).to_string())
    print(f"remainder sd: {remainder.std():,.2f}")

    print("\n=== ACF (lags 1-24) ===")
    print(np.round(acf_values, 3))
    print(f"lag1={acf_values[0]:.3f} lag12={acf_values[11]:.3f} rough 95% white-noise bound=+/-{bound:.3f}")
    print(f"lags outside bound: {[i+1 for i, v in enumerate(acf_values) if abs(v) > bound]}")

    print("\n=== HOLDOUT (fit 2009-2011, score 2012) ===")
    print(f"Holt-Winters params: alpha={alpha:.3f} beta={beta:.3f} gamma={gamma:.3f}")
    print(f"lag regression (train) coef [intercept, trend, lag1, lag12]: {np.round(lag_coef_train, 4)}")
    print(results.round(2).to_string())
    base_rmse = results.loc["Seasonal naive", "RMSE"]
    for name in results.index:
        print(f"{name}: RMSE vs seasonal-naive {(results.loc[name,'RMSE']/base_rmse-1)*100:+.1f}%")
    print(f"2012 actual total: {test.sum():,.2f}  mean: {test.mean():,.2f}")
    for name, f in forecasts.items():
        print(f"{name} 2012 forecast total: {f.sum():,.2f}  monthly: {np.round(f).astype(int)}")

    print("\n=== FINAL FORECAST (winner refit on all 48 months) ===")
    print(f"lag regression (full) coef [intercept, trend, lag1, lag12]: {np.round(lag_coef_full, 4)}")
    print(f"in-sample residual sd (full fit): {lag_resid_full.std(ddof=4):,.2f}")
    print(f"interval sigma (holdout RMSE): {sigma:,.2f}; 80% half-width {1.28*sigma:,.2f}; 95% half-width {1.96*sigma:,.2f}")
    print(forecast_df.to_string(index=False))
    print(f"forecast 12-month total: {fc.sum():,.2f}  monthly mean: {fc.mean():,.2f}")
    print(f"forecast total vs 2012 actual: {(fc.sum()/test.sum()-1)*100:+.1f}%")
    print(f"forecast monthly range: {fc.min():,.2f} to {fc.max():,.2f}")


if __name__ == "__main__":
    main()
