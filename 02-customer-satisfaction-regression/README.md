# What Drives Customer Satisfaction — and Where Should We Invest First?

**Muslimah Yusuff** · MS Data Analytics, University of Houston–Downtown · marketing & consumer research

> **Headline:** Five experience ratings explain **78% of the variation in customer satisfaction** (adjusted R² = 0.780, n = 100). **Salesforce image is the standout driver** — a 1-point higher rating is associated with **+0.78 points** of satisfaction — followed by product quality (+0.37) and complaint resolution (+0.32). If budget is limited, invest in the sales relationship and in fixing problems well before spending on advertising, new products, or price flexibility, none of which survived model selection.

![Salesforce image is the standout driver of satisfaction](figures/drivers.svg)

## The business question

A B2B supplier (HBAT, a paper-products company in this classic customer dataset) can only fund a few improvement programmes at a time. Thirteen parts of the customer experience are rated by every customer — product quality, delivery speed, advertising, pricing, support, and more. Which ones actually move overall satisfaction, which are redundant echoes of each other, and where is there both **impact** and **headroom** (a low current rating) to justify investment?

## Recommendation (up front)

1. **Invest first in salesforce image** (current mean **5.12/10** — lots of headroom, strongest association: standardised β = **+0.70**). Account-manager capability, responsiveness, and credibility are the highest-leverage lever in this data.
2. **Invest second in complaint resolution** (mean **5.44/10**, β = **+0.32**). How problems are handled matters more than most "front-end" attributes. A combined +0.5-point improvement in salesforce image and complaint resolution is associated with about **+0.55 points** of satisfaction, other drivers held fixed.
3. **Protect product quality** (mean **7.81/10**, β = **+0.43**). It is the second-strongest driver but already the highest-rated attribute, so the job is defending it, not fixing it.
4. **Broaden/strengthen the product line** where gaps are known (mean **5.80/10**, β = **+0.19**) — a real but smaller effect.
5. **Keep ordering & billing on the watchlist.** It is the next driver in line (adding it lifts adjusted R² from 0.780 to 0.784, p = 0.088), so it is a plausible sixth lever, just not proven at this sample size.
6. **Do not cut the website/e-commerce budget because of its negative coefficient** (see "the e-commerce puzzle" below — that sign is a statistical artefact of overlap with salesforce image, and the website is in fact the lowest-rated attribute at **3.67/10**, which deserves its own investigation).
7. **Validate before scaling:** these are associations from one survey, not causal effects. Pilot the salesforce/complaint-resolution changes with a subset of accounts (or phase the rollout) and measure satisfaction change against a comparison group before committing the full budget. Cost per point of improvement is not in this data, so a final ROI ranking needs programme costs alongside these effect sizes.

## Data

- **Source:** `data/HBAT.csv` — the HBAT customer dataset (Hair et al., *Multivariate Data Analysis*), 100 customers × 24 columns, no missing values. HBAT is a well-known teaching dataset of a hypothetical paper-products supplier; treat the findings as a worked example of the method and the decision logic, not as live market evidence.
- **Outcome:** satisfaction with past purchases (X19), 0–10 graphic rating scale. Mean **6.92**, SD **1.19**, range 4.7–9.9.
- **Candidate drivers:** 13 performance-perception ratings (X6–X18), each 0–10: product quality, e-commerce/website, technical support, complaint resolution, advertising, product line, salesforce image, competitive pricing, warranty & claims, new products, ordering & billing, price flexibility, delivery speed. (The CSV carries only the X-codes; labels follow the standard HBAT data dictionary.) The file's classification columns (X1–X5) and other outcome measures (X20–X23) were out of scope for this question.
- **Grain:** one row per customer firm, one survey snapshot — no time dimension.

Lowest-rated attributes overall are e-commerce/website (3.67), delivery speed (3.89), advertising (4.01) and ordering & billing (4.28); highest are product quality (7.81) and competitive pricing (6.97). A low rating alone does not make something a satisfaction lever — that is what the model is for.

## Approach, in plain English

1. **Look at simple relationships first.** One at a time, complaint resolution correlates most with satisfaction (r = +0.60), then delivery speed (+0.58), product line (+0.55), ordering & billing (+0.52), salesforce image (+0.50) and product quality (+0.49). But drivers overlap heavily — e.g. complaint resolution and delivery speed correlate at r = +0.87 — so single correlations double-count the same underlying experience.
2. **Try every combination.** With 13 candidate drivers there are 8,191 possible models. I fitted all of them (ordinary least squares, implemented from scratch in numpy) and ranked them two ways: **adjusted R²** (explanatory power, penalised for extra drivers) and **BIC** (a stricter penalty that favours simpler models).
3. **Pick the simplest model that keeps the signal.** Adjusted R² peaks at 6 drivers (0.784); BIC is minimised at 5 drivers (0.780). The difference is trivial, so the 5-driver BIC model is the headline and the 6th driver (ordering & billing) is reported as a watchlist item. Forcing in all 13 drivers is worse on both criteria (adjusted R² = 0.774).
4. **Check the model is trustworthy.** Variance inflation factors (collinearity), residual plots, a Breusch–Pagan heteroscedasticity test, leverage/Cook's distance, and repeated 5-fold cross-validation comparing model sizes out of sample.

![Five drivers capture nearly all the signal; more adds noise](figures/subset-size-vs-fit.svg)

## Findings

**1. A five-driver model explains most of satisfaction.** Salesforce image, product quality, complaint resolution, product line and e-commerce/website together give R² = 0.791 (adjusted 0.780). Out of sample, repeated cross-validation RMSE is **0.58 points** on the 0–10 scale (MAE 0.47), versus 1.19 if you simply predicted the average satisfaction for everyone — roughly halving the error. The 6-driver and 13-driver models do no better out of sample (CV RMSE 0.58 and 0.61), confirming that extra drivers add noise, not insight.

![The 5-driver model tracks satisfaction closely](figures/predicted-vs-actual.svg)

**2. Salesforce image dominates — and has headroom.** Its standardised coefficient (+0.70) is well clear of product quality (+0.43) and complaint resolution (+0.32). Customers in the top satisfaction quartile rate the salesforce 5.82/10 versus 4.53 in the bottom quartile; complaint resolution shows an even wider gap (6.35 vs 4.50), and product quality 8.59 vs 6.96. Because salesforce image and complaint resolution sit near 5/10 today, they combine high impact with room to improve; product quality (7.81/10) is mainly a strength to protect.

**3. The e-commerce puzzle (why a negative sign does not mean "make the website worse").** On its own, e-commerce/website rating correlates *positively* with satisfaction (r = +0.28). Inside the model its coefficient flips negative (−0.42 per point) because it overlaps strongly with salesforce image (r = +0.79): once salesforce image is accounted for, the remaining e-commerce variation acts as a statistical suppressor, not evidence that a better website hurts satisfaction. The honest reading is: *this data cannot separate the website's effect from the sales relationship* — and since the website is the lowest-rated attribute (3.67/10), it needs direct investigation (usability testing, task-completion metrics) rather than a budget decision from this coefficient.

**4. A curiosity: delivery speed disappears.** Delivery speed is the second-strongest single correlate of satisfaction (r = +0.58), yet it is in none of the best models — because it is almost the same signal as complaint resolution (r = +0.87) and ordering & billing (r = +0.75). Customers seem to experience one "service reliability" bundle; the model keeps the bundle's best representative (complaint resolution). Operationally, delivery improvements may still pay off *through* that bundle — the model just cannot credit them separately. Similarly, competitive pricing is the only attribute negatively correlated with satisfaction on its own (r = −0.21) and is never selected: being rated competitive on price, by itself, does not track happier customers here.

**5. What did not make the cut.** Technical support, advertising, warranty & claims, new products, price flexibility, competitive pricing and delivery speed add no reliable explanatory power once the five headline drivers are in. That is not proof they never matter — with n = 100, small effects are hard to detect — but this data gives no case for prioritising them for satisfaction.

## Limitations

- **Correlation is not causation.** One cross-sectional, observational survey: satisfied customers may rate everything generously (halo/common-method bias), and unmeasured factors (account size, tenure, a recent problem) could drive both ratings and satisfaction. Use the ranking to prioritise *tests*, not as guaranteed returns.
- **Small sample (n = 100)** and a **hypothetical teaching dataset** — effect sizes are illustrative; confidence intervals are wide enough that the ordering of the smaller drivers could shuffle in new data.
- **Post-selection inference:** drivers were chosen by searching all 8,191 subsets on the same data, so p-values are optimistic and cross-validation of the *fixed* chosen sets is slightly optimistic versus re-selecting inside each fold.
- **Linear, additive model** on bounded 0–10 ratings; interactions (e.g. quality mattering more when support is weak) and ceiling effects are not modelled.
- **No cost data.** The recommendation ranks by association × headroom; a true investment case needs the cost of moving each rating by a point.
- **Next steps with real data:** re-run on current customer data with segment controls (firm size, industry, region are in the file as X1–X5), add cost-per-point estimates, and validate the top two levers with a phased rollout.

## Reproducibility

```bash
pip install -r requirements.txt
python analysis.py
```

`analysis.py` uses only **pandas, numpy and matplotlib** — OLS, exhaustive best-subset selection, VIFs, residual diagnostics and repeated cross-validation are implemented directly (no scikit-learn/statsmodels), with fixed CV seeds. It prints the full report, saves it to `outputs/model_summary.txt`, and regenerates all four figures in `figures/`. Every number in this README comes from that output.

```
02-customer-satisfaction-regression/
├── README.md
├── analysis.py
├── requirements.txt
├── data/HBAT.csv
├── figures/            # drivers, subset-size-vs-fit, predicted-vs-actual, residual-diagnostics
└── outputs/model_summary.txt
```

## Appendix: model detail

Headline (BIC-selected) model — satisfaction regressed on five drivers, n = 100, R² = 0.791, adjusted R² = 0.780, residual SE = 0.56, BIC = −94.7:

| Term | b (per 1 pt) | SE | t | p | Standardised β | Mean rating | VIF |
|---|---:|---:|---:|---:|---:|---:|---:|
| Intercept | −1.15 | 0.50 | −2.30 | 0.023 | — | — | — |
| X12 Salesforce image | +0.78 | 0.09 | 8.71 | <0.001 | +0.70 | 5.12 | 2.88 |
| X6 Product quality | +0.37 | 0.05 | 7.82 | <0.001 | +0.43 | 7.81 | 1.37 |
| X9 Complaint resolution | +0.32 | 0.06 | 5.26 | <0.001 | +0.32 | 5.44 | 1.70 |
| X11 Product line | +0.17 | 0.06 | 2.86 | 0.005 | +0.19 | 5.80 | 2.03 |
| X7 E-commerce / website | −0.42 | 0.13 | −3.16 | 0.002 | −0.25 | 3.67 | 2.70 |

Runner-up model (best adjusted R²) adds X16 ordering & billing: b = +0.16, p = 0.088, standardised β = +0.12, adjusted R² = 0.784, BIC = −93.3, CV RMSE = 0.58 — effectively tied with the headline model.

Diagnostics: all headline VIFs ≤ 2.88 (no serious collinearity *within* the chosen set; forcing all 13 drivers in pushes VIFs to 44.0 for delivery speed, 38.0 for product line and 33.3 for price flexibility — exactly the redundancy best-subset selection removes). Residuals: SD 0.55, range −1.40 to +0.91, skew −0.61 (mild left tail, no extreme outliers); Breusch–Pagan LM = 4.39, df = 5, p = 0.495 (no evidence of heteroscedasticity); max leverage 0.169, max Cook's distance 0.088 (no single customer drives the result).

![Residual diagnostics for the 5-driver model](figures/residual-diagnostics.svg)

Cross-validation (repeated 5-fold, 20 repeats, fixed candidate sets): 1 driver RMSE 0.97 → 2 drivers 0.79 → 3 drivers 0.62 → 4 drivers 0.60 → **5 drivers 0.58** → 6 drivers 0.58 → all 13 drivers 0.61. Predicting the mean for everyone: ≈1.19.

---

*Developed from graduate coursework in applied regression, rebuilt as a standalone business case study. Portfolio structure inspired by [Karina Samsonova's data-analytics writing](https://karina-datascientist.beehiiv.com/authors/karina-samsonova).*
