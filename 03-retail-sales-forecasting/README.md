# Monthly Retail Sales Forecasting (2009–2012)

**Muslimah Yusuff — MS Data Analytics, University of Houston–Downtown**

> This is a portfolio forecasting study applying graduate time-series coursework methods to retail sales data. It was built for this portfolio and was not submitted coursework.

## The business question

A retail manager planning inventory purchases and staffing rosters a year ahead needs two things: a realistic monthly sales expectation, and an honest range around it. Planning to a single number in a volatile series means either stock-outs and understaffed peak months, or cash tied up in excess inventory and idle labour.

**Headline answer:** monthly sales averaged **$310,742** over 2009–2012 but swung widely (standard deviation $63,548, about 20.5% of the mean). In a genuine out-of-sample test — fit on 2009–2011, scored on 2012 — a simple seasonal-lag regression beat both a seasonal-naive baseline and Holt-Winters exponential smoothing, cutting RMSE by **32.1%** versus the baseline. Refit on all 48 months, it forecasts **$3,908,908** for the next 12 months (about **$325,742/month**, +5.1% versus 2012), with an approximate 80% prediction band of roughly **±$57,570 per month**. Plan the base around $326k/month; keep flexible capacity toward ~$383k/month rather than committing fixed cost to the point forecast.

## Data

- **Source:** `Superstore.xlsx`, sheet "Orders" — 8,399 retail order lines with order dates from 1 Jan 2009 to 30 Dec 2012. This is a teaching/sample retail dataset, not a named company's live trading data, so the 2013 forecast below is a planning-method demonstration on historical data, not a current trading call.
- **Derivation of [`data/monthly_sales.csv`](data/monthly_sales.csv):** order lines were grouped by calendar month of `Order Date`; `Sales` was summed within each month and order lines counted. That gives **48 consecutive months** (Jan 2009–Dec 2012) with no gaps, no missing dates, and no missing or non-positive sales values. Monthly sales sum to **$14,915,600.85**, matching the source-file total to within $0.03 of monthly rounding. Only these monthly aggregates are in this repository — no customer-level fields.
- **Grain and definitions:** one row per month; `sales` is summed order-line sales in dollars (not profit, not units, and with no returns adjustment available); `order_lines` is the count of source rows in that month.
- **Outliers kept:** the highest month, Jan 2009 at $516,303, is 2.6× the lowest (Jun 2011, $197,741). Nothing was dropped or capped — in retail, extreme months can be real trading, and silently removing them would flatter every model. The cost of keeping them shows up honestly in the error metrics.

| Year | Total sales | Monthly mean |
|---|---:|---:|
| 2009 | $4,209,139 | $350,762 |
| 2010 | $3,549,681 | $295,807 |
| 2011 | $3,436,817 | $286,401 |
| 2012 | $3,719,964 | $309,997 |

Annual sales fell 18.3% from 2009 to 2011, then recovered 8.2% in 2012 — a level shift that punishes any method that simply repeats last year.

![Monthly sales and trend](figures/01_series_and_trend.svg)

## What the series looks like

**Trend.** A centred 12-month moving average (each point averages a full year, so seasonality cancels) falls from $343,271 in Aug 2009 to $308,921 in Jul 2012, about −10%. There is no sustained growth trend to extrapolate; most of the action is month-to-month volatility around a roughly flat level.

**Seasonality.** Splitting each month into trend + seasonal index + remainder (classical additive decomposition) suggests December runs about **+$71,111** above trend, with September (+$36,200) and October (+$42,125) also strong, while June (−$41,567), July (−$43,084) and August (−$36,161) run cool. But each index averages only **3 detrended observations** (the moving average cannot be computed for the first and last six months), and the remainder still has a standard deviation of $39,361 — so the seasonal pattern is indicative, not precise.

![Seasonal indices by month](figures/02_seasonal_pattern.svg)

**Memory.** The autocorrelation function (ACF — how strongly a month resembles the month *k* steps earlier), computed by hand for lags 1–24, is weak everywhere: lag 1 is 0.075 and lag 12 (same month last year) is 0.015, and **no lag** falls outside the rough ±0.283 white-noise band for 48 observations. In plain terms: last month, and even the same month last year, tell you surprisingly little about this month. That single fact explains the model results below.

## Methods (plain English)

Three forecasting approaches were compared, all implemented from scratch in [`analysis.py`](analysis.py) using only pandas, NumPy and Matplotlib — no forecasting library — so every step can be inspected:

1. **Seasonal-naive baseline** — "next January will look like last January." The honest yardstick any smarter model must beat.
2. **Holt-Winters exponential smoothing (additive)** — tracks a level, a trend and a seasonal factor for each month, updating each with weights (α, β, γ) chosen by grid search to minimise one-step-ahead errors on the training years. This is the textbook method for seasonal data.
3. **Seasonal-lag regression (OLS)** — a linear regression predicting this month from a time trend, last month's sales (lag 1) and the same month last year's sales (lag 12). Multi-month forecasts are recursive: each forecast feeds the next month's lag-1 term.

**Validation design:** models were fitted only on Jan 2009–Dec 2011 (36 months) and scored on the held-out year 2012, which none of them had seen. Scores are MAE (average absolute miss, in dollars), RMSE (like MAE but penalising big misses more) and MAPE (average absolute miss as a percentage of actual sales). Only after this comparison was the winning model refit on all 48 months to forecast the next 12.

## Findings: the simple model won the holdout

![Holdout comparison for 2012](figures/03_holdout_comparison.svg)

| Model (fit 2009–2011, scored on 2012) | MAE | RMSE | MAPE | Forecast 2012 total (actual: $3,719,964) |
|---|---:|---:|---:|---:|
| Seasonal naive (baseline) | $57,061 | $66,192 | 18.5% | $3,436,817 (−7.6%) |
| Holt-Winters | $72,802 | $85,830 | 22.2% | $2,877,958 (−22.6%) |
| **Seasonal-lag regression** | **$39,022** | **$44,976** | **13.2%** | **$3,802,334 (+2.2%)** |

Three lessons for a planning team:

- **Repeating last year under-plans a recovering business.** The baseline simply replayed weak 2011, missing 2012 by 18.5% on average.
- **The textbook seasonal method did worst.** Holt-Winters (fitted α = 0.09, β = 0.001, γ = 0.64) leaned hard on seasonal factors estimated from a declining, noisy training period and anchored its level too low, under-forecasting 2012 by 22.6% in total. Complexity fitted the past's seasonality; it did not predict the future's level.
- **A near-flat forecast near the mean was hard to beat.** The lag regression's fitted weights are small — on the training years, a $1 higher value last month added only about $0.18 to this month's forecast, and $1 higher in the same month last year added about $0.07 — exactly what the weak ACF promised. Its 2012 forecasts sat in a narrow $308,801–$330,254 band and were typically within 13.2% of actuals. In a series this noisy, admitting "about $315k, give or take" beats pretending to know each month's shape.

## Forecast for the next 12 months, with uncertainty

Refitting the lag regression on all 48 months (intercept $229,079; trend +$1,131/month; lag-1 weight 0.045; lag-12 weight 0.069) gives a roughly flat 2013 profile:

![Forecast with prediction intervals](figures/04_forecast_with_interval.svg)

| Month | Forecast | Approx. 95% interval |
|---|---:|---:|
| 2013-01 | $322,869 | $234,715 – $411,023 |
| 2013-02 | $318,099 | $229,945 – $406,253 |
| 2013-03 | $324,023 | $235,869 – $412,177 |
| 2013-04 | $319,850 | $231,696 – $408,004 |
| 2013-05 | $328,890 | $240,736 – $417,044 |
| 2013-06 | $322,924 | $234,770 – $411,077 |
| 2013-07 | $321,443 | $233,289 – $409,597 |
| 2013-08 | $326,670 | $238,516 – $414,824 |
| 2013-09 | $329,113 | $240,959 – $417,267 |
| 2013-10 | $332,643 | $244,490 – $420,797 |
| 2013-11 | $327,319 | $239,165 – $415,473 |
| 2013-12 | $335,066 | $246,912 – $423,220 |
| **12-month total** | **$3,908,908** | — |

Full 80% and 95% intervals are in [`outputs/forecast_next_12_months.csv`](outputs/forecast_next_12_months.csv); holdout scores are in [`outputs/holdout_metrics.csv`](outputs/holdout_metrics.csv).

The intervals are **residual-based approximations, not guarantees**: their width comes from the winning model's out-of-sample holdout RMSE ($44,976), scaled by 1.28 for an 80% band (±$57,570) and 1.96 for a 95% band (±$88,154), held constant across horizons because the fitted lag weights are too small for forecast errors to compound much. They ignore parameter uncertainty, so treat them as a *minimum* statement of uncertainty. The honest message is in the width: a typical month could plausibly land anywhere in a ~$176k-wide 95% range.

One tension to flag: the decomposition says December is seasonally strong (+$71,111), but the winning regression has no calendar-month terms, so its December forecast ($335,066) is only the highest by a small margin. The holdout says trusting estimated seasonality hurt more than it helped here — but an operations team should still hold a December contingency rather than staffing December like February.

## Recommendation

1. **Budget the base case at ~$326k/month** ($3.91M over 12 months) for inventory purchasing and core staffing — not last year's month-by-month pattern, which the holdout showed under-plans by ~18.5% on average.
2. **Buy flexibility, not fixed capacity, for the upside:** hold supplier options / overtime / temporary staffing that can stretch toward the 80% upper band (~$383k in a typical month), especially for September, October and December, instead of committing fixed cost to the point forecast.
3. **Reforecast monthly on a rolling basis** and track MAE/MAPE against the 13.2% holdout benchmark; if errors drift above it for two to three consecutive months, revisit the model rather than explaining away the misses.
4. **Do not lock seasonal purchase quantities to the seasonal indices alone** — they rest on 3 observations per month, and the seasonal model built on them was the worst performer out of sample.

## Limitations

- **Short history:** 48 months is four seasonal cycles. Seasonal indices, Holt-Winters factors and the single holdout year (2012) could all look different with more data; one holdout year is evidence, not proof.
- **Historical teaching data:** orders end in Dec 2012, so the "next 12 months" (2013) demonstrate method, not a live forecast. The dataset is a sample/teaching file; its provenance and any sampling or cleaning upstream are unknown.
- **Sales only:** no prices, promotions, marketing spend, category/region mix, returns, stock-outs or profit. A month can be high in sales and poor in margin; this forecast plans revenue volume, not profitability. Aggregating to one series also hides category-level seasonality that inventory decisions actually need.
- **Model scope:** no ARIMA/state-space estimation, no exogenous regressors, and Holt-Winters results depend on initialisation (first-season level, first-two-seasons trend) — a different initialisation could change its score, though not the weak-ACF story underneath.
- **Intervals are approximate:** constant width, normal multipliers, no parameter or structural-break uncertainty. Jan 2009 shows breaks/spikes happen; the bands will not contain every month.
- **Correlation, not causation:** lag weights describe persistence in this sample; they do not show that last month's sales *cause* this month's.

## Reproducibility

```bash
pip install -r requirements.txt
python analysis.py
```

`analysis.py` reads `data/monthly_sales.csv`, prints every number quoted above, and regenerates the four figures in `figures/` plus the two CSVs in `outputs/`. It asserts the 48 months are consecutive with no missing or non-positive sales before modelling. Requirements: pandas, NumPy, Matplotlib only.

## Credits

Portfolio structure and business-first framing informed by Karina Samsonova's data-career writing: https://karina-datascientist.beehiiv.com/authors/karina-samsonova
