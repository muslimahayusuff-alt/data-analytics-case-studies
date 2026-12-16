# Data Analytics Case Studies — Muslimah Yusuff

Three portfolio case studies built from my graduate coursework in Python for Data Analytics, applied regression, and time series analysis (MS in Data Analytics, University of Houston–Downtown), reframed around business questions in marketing and consumer behaviour — my research area. Each case study is self-contained: a business-first README, clean runnable Python, the data used, and figures generated from that data. Every number in the READMEs is printed by the accompanying `analysis.py`.

## The case studies

### 1. [When discounts stop paying: margin analysis for a retail superstore](01-superstore-discount-profit/)
*Python · pandas · seaborn · exploratory analysis*

8,399 order lines, $14.9M in sales at a 10.2% overall margin — yet half of all lines lose money. Margin steps down sharply once discounts pass 5%, and Furniture discounted beyond 5% earns essentially nothing (−0.3%), while Technology stays profitable at the same discount depth. Recommendation: cap Furniture discounts, fix Tables and Bookcases, and investigate why even undiscounted lines lose money.

### 2. [What actually drives customer satisfaction?](02-customer-satisfaction-regression/)
*Regression · best-subset selection · model diagnostics · cross-validation*

Exhaustive search over all 8,191 subsets of 13 service attributes (HBAT, n = 100). A five-driver model (adjusted R² = 0.78) beats the full model: salesforce image dominates, followed by product quality and complaint resolution. Includes an honest treatment of a suppressor effect (e-commerce) and why delivery speed — the second-strongest single correlate — is never selected.

### 3. [Forecasting monthly retail sales — and knowing how much to trust the forecast](03-retail-sales-forecasting/)
*Time series · decomposition · holdout validation · prediction intervals*

48 months of retail sales. A seasonal-lag regression beats both a seasonal-naive baseline (RMSE 32% lower on a 12-month holdout) and Holt-Winters, which is reported honestly as the textbook method losing on noisy, level-shifting data. The 12-month forecast ($3.91M) is presented with residual-based uncertainty intervals, not as a guarantee.

## Skills demonstrated

- **Python data analysis:** pandas wrangling, validation/reconciliation checks, seaborn/matplotlib storytelling charts
- **Statistical modelling:** OLS implemented and diagnosed from first principles, best-subset selection (adjusted R²/BIC), VIF, residual diagnostics, repeated cross-validation
- **Forecasting:** decomposition, autocorrelation analysis, baseline-first model comparison, holdout scoring (MAE/RMSE/MAPE), prediction intervals
- **Communication:** decision-first READMEs — recommendation up front, limitations stated plainly, correlation never sold as causation

## More of my work

- [python-case-study-exploration](https://github.com/muslimahayusuff-alt/python-case-study-exploration) — Python coursework explorations
- Portfolio: https://muslimahyusuff.myportfolio.com/

## Reproducing

Each folder has its own `requirements.txt` and `analysis.py`:

```bash
cd 01-superstore-discount-profit
pip install -r requirements.txt
python analysis.py
```

## Credits

Case-study structure informed by the portfolio guidance of [Karina Samsonova](https://karina-datascientist.beehiiv.com/authors/karina-samsonova). Datasets are standard teaching datasets (Superstore; HBAT from Hair et al.), documented in each case study.
