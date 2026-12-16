"""
What drives customer satisfaction? A best-subset regression case study (HBAT).

Question
--------
Which parts of the customer experience are most strongly associated with
overall satisfaction, and where should a business invest first?

Method in one line
------------------
Exhaustive best-subset ordinary least squares (OLS) over all 8,191 non-empty
subsets of 13 performance-perception ratings, compared by adjusted R-squared
and BIC, then checked with VIFs, residual diagnostics and repeated
cross-validation. OLS, selection, diagnostics and CV are implemented here
with numpy/pandas/matplotlib only (no scikit-learn / statsmodels / R), so
every number in the README can be traced to this file.

Data
----
data/HBAT.csv -- 100 customers, 24 columns. Outcome: X19 (satisfaction,
0-10). Candidate drivers: X6-X18 (performance perceptions, 0-10).
Variable labels follow the standard HBAT data dictionary (Hair et al.,
Multivariate Data Analysis); the source CSV itself carries only the codes.

Run:  python analysis.py
Outputs: printed report, outputs/model_summary.txt, figures/*.svg
"""

from itertools import combinations
from pathlib import Path
import math

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "HBAT.csv"
FIGDIR = ROOT / "figures"
OUTDIR = ROOT / "outputs"

LABELS = {
    "X6": "Product quality",
    "X7": "E-commerce / website",
    "X8": "Technical support",
    "X9": "Complaint resolution",
    "X10": "Advertising",
    "X11": "Product line",
    "X12": "Salesforce image",
    "X13": "Competitive pricing",
    "X14": "Warranty & claims",
    "X15": "New products",
    "X16": "Ordering & billing",
    "X17": "Price flexibility",
    "X18": "Delivery speed",
    "X19": "Satisfaction (outcome)",
}
PREDICTORS = [f"X{i}" for i in range(6, 19)]  # X6..X18
OUTCOME = "X19"

NAVY, TEAL, RUST, GREY = "#1f3a5f", "#1b7f79", "#c0563b", "#6b7280"
plt.rcParams.update(
    {
        "figure.dpi": 150,
        "savefig.dpi": 150,
        "font.size": 10,
        "axes.edgecolor": "#cccccc",
        "axes.grid": True,
        "grid.color": "#e5e7eb",
        "grid.linewidth": 0.6,
    }
)


# --------------------------------------------------------------------------
# Small distribution helpers (so no scipy is needed)
# --------------------------------------------------------------------------
def _betacf(a, b, x):
    """Continued fraction for the incomplete beta function (Numerical Recipes)."""
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    if abs(d) < 1e-300:
        d = 1e-300
    d = 1.0 / d
    h = d
    for m in range(1, 200):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < 1e-300:
            d = 1e-300
        c = 1.0 + aa / c
        if abs(c) < 1e-300:
            c = 1e-300
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < 1e-300:
            d = 1e-300
        c = 1.0 + aa / c
        if abs(c) < 1e-300:
            c = 1e-300
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 3e-12:
            break
    return h


def regularized_beta(x, a, b):
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    bt = math.exp(
        math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
        + a * math.log(x) + b * math.log(1.0 - x)
    )
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def t_two_sided_p(t_stat, df):
    """Two-sided p-value for a t statistic, via the incomplete beta."""
    x = df / (df + t_stat * t_stat)
    return regularized_beta(x, df / 2.0, 0.5)


def _gammaincc(a, x):
    """Regularized upper incomplete gamma Q(a, x) (Numerical Recipes)."""
    if x < 0 or a <= 0:
        return float("nan")
    if x == 0:
        return 1.0
    gln = math.lgamma(a)
    if x < a + 1.0:  # series for P, then Q = 1 - P
        ap, total, delta = a, 1.0 / a, 1.0 / a
        for _ in range(500):
            ap += 1.0
            delta *= x / ap
            total += delta
            if abs(delta) < abs(total) * 1e-12:
                break
        return 1.0 - total * math.exp(-x + a * math.log(x) - gln)
    # continued fraction for Q directly
    tiny = 1e-300
    b, c, d = x + 1.0 - a, 1.0 / tiny, 1.0 / max(x + 1.0 - a, tiny)
    h = d
    for i in range(1, 500):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        if abs(d) < tiny:
            d = tiny
        c = b + an / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-12:
            break
    return math.exp(-x + a * math.log(x) - gln) * h


def chi2_sf(x, df):
    return _gammaincc(df / 2.0, x / 2.0)


# --------------------------------------------------------------------------
# OLS core
# --------------------------------------------------------------------------
def design(df, cols, rows=None):
    """Intercept-first design matrix for `cols` (optionally a row subset)."""
    sub = df if rows is None else df.iloc[rows]
    return np.column_stack([np.ones(len(sub))] + [sub[c].to_numpy(float) for c in cols])


def ols(df, cols):
    """Fit OLS; return coefficients, SEs, t, p, fit stats, residuals, leverage."""
    y = df[OUTCOME].to_numpy(float)
    X = design(df, cols)
    n, k = X.shape  # k includes the intercept
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    fitted = X @ beta
    resid = y - fitted
    rss = float(resid @ resid)
    tss = float(((y - y.mean()) ** 2).sum())
    dof = n - k
    s2 = rss / dof
    xtx_inv = np.linalg.inv(X.T @ X)
    se = np.sqrt(np.diag(s2 * xtx_inv))
    t_stat = beta / se
    p_val = np.array([t_two_sided_p(t, dof) for t in t_stat])
    r2 = 1.0 - rss / tss
    adj_r2 = 1.0 - (1.0 - r2) * (n - 1) / dof
    bic = n * math.log(rss / n) + k * math.log(n)
    aic = n * math.log(rss / n) + 2 * k
    leverage = np.einsum("ij,jk,ik->i", X, xtx_inv, X)
    cooks = (resid**2 / (k * s2)) * (leverage / (1.0 - leverage) ** 2)
    std_beta = np.array(
        [np.nan] + [beta[i + 1] * df[c].std(ddof=1) / df[OUTCOME].std(ddof=1)
                    for i, c in enumerate(cols)]
    )
    return {
        "cols": cols, "beta": beta, "se": se, "t": t_stat, "p": p_val,
        "std_beta": std_beta, "fitted": fitted, "resid": resid, "rss": rss,
        "r2": r2, "adj_r2": adj_r2, "bic": bic, "aic": aic,
        "resid_se": math.sqrt(s2), "dof": dof, "leverage": leverage,
        "cooks": cooks, "n": n,
    }


def best_subsets(df):
    """Exhaustive search over all 2^13 - 1 = 8,191 non-empty subsets.

    RSS for each subset is computed from the precomputed cross-products
    X'X and X'y (solving the small sub-system), which is exact OLS and
    fast enough to enumerate everything instead of using a greedy search.
    """
    y = df[OUTCOME].to_numpy(float)
    X = design(df, PREDICTORS)
    n = len(y)
    xtx, xty, yty = X.T @ X, X.T @ y, float(y @ y)
    tss = float(((y - y.mean()) ** 2).sum())
    rows = []
    for size in range(1, len(PREDICTORS) + 1):
        for combo in combinations(range(len(PREDICTORS)), size):
            idx = [0] + [c + 1 for c in combo]
            beta = np.linalg.solve(xtx[np.ix_(idx, idx)], xty[idx])
            rss = yty - float(beta @ xty[idx])
            k = size + 1
            r2 = 1.0 - rss / tss
            rows.append(
                {
                    "size": size,
                    "cols": tuple(PREDICTORS[c] for c in combo),
                    "r2": r2,
                    "adj_r2": 1.0 - (1.0 - r2) * (n - 1) / (n - k),
                    "bic": n * math.log(rss / n) + k * math.log(n),
                    "aic": n * math.log(rss / n) + 2 * k,
                }
            )
    return rows


def vif(df, cols):
    """Variance inflation factor for each predictor in `cols`."""
    out = {}
    for c in cols:
        others = [o for o in cols if o != c]
        X = design(df, others)
        target = df[c].to_numpy(float)
        beta, *_ = np.linalg.lstsq(X, target, rcond=None)
        resid = target - X @ beta
        r2 = 1.0 - float(resid @ resid) / float(((target - target.mean()) ** 2).sum())
        out[c] = 1.0 / (1.0 - r2)
    return out


def repeated_cv_rmse(df, cols, repeats=20, folds=5, seed0=1000):
    """Mean RMSE over repeated 5-fold CV (fixed seeds -> reproducible).

    Note: `cols` were selected on the full data, so these errors are
    slightly optimistic as estimates for a fully re-selected model; they
    are used here to compare model sizes on equal footing.
    """
    y = df[OUTCOME].to_numpy(float)
    n = len(y)
    rmses, maes = [], []
    for rep in range(repeats):
        rng = np.random.default_rng(seed0 + rep)
        order = rng.permutation(n)
        errors = []
        for fold in np.array_split(order, folds):
            train = np.setdiff1d(np.arange(n), fold)
            beta, *_ = np.linalg.lstsq(design(df, cols, train), y[train], rcond=None)
            errors.extend(y[fold] - design(df, cols, fold) @ beta)
        errors = np.array(errors)
        rmses.append(math.sqrt(float(np.mean(errors**2))))
        maes.append(float(np.mean(np.abs(errors))))
    return float(np.mean(rmses)), float(np.std(rmses)), float(np.mean(maes))


def fmt_p(p):
    return "<0.001" if p < 0.001 else f"{p:.3f}"


# --------------------------------------------------------------------------
# Figures
# --------------------------------------------------------------------------
def save(fig, name):
    path = FIGDIR / name
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path


def fig_drivers(model, df):
    cols = model["cols"]
    order = np.argsort(np.abs(model["std_beta"][1:]))  # smallest -> largest
    names = [f"{LABELS[cols[i]]} ({cols[i]})" for i in order]
    vals = model["std_beta"][1:][order]
    raw = model["beta"][1:][order]
    colors = [TEAL if v >= 0 else RUST for v in vals]
    fig, ax = plt.subplots(figsize=(8.5, 4.6))
    bars = ax.barh(names, vals, color=colors, height=0.62)
    ax.axvline(0, color="#374151", linewidth=0.9)
    for bar, v, b in zip(bars, vals, raw):
        x = v + (0.02 if v >= 0 else -0.02)
        ax.text(x, bar.get_y() + bar.get_height() / 2,
                f"{v:+.2f}  (b = {b:+.2f}/pt)",
                va="center", ha="left" if v >= 0 else "right", fontsize=9)
    ax.set_xlim(-0.62, 0.95)
    ax.set_xlabel("Standardised coefficient (SD of satisfaction per 1 SD of driver)")
    ax.set_title("Salesforce image is the standout driver of satisfaction",
                 loc="left", fontsize=12, fontweight="bold", color=NAVY)
    ax.text(0, -0.14, "HBAT, n = 100 customers. Negative e-commerce bar is a "
            "collinearity artefact — see README.", transform=ax.transAxes,
            fontsize=8, color=GREY)
    return save(fig, "drivers.svg")


def fig_subset_curve(best_by_size):
    sizes = [r["size"] for r in best_by_size]
    fig, ax = plt.subplots(figsize=(8.5, 4.4))
    ax.plot(sizes, [r["adj_r2"] for r in best_by_size], "o-", color=TEAL,
            label="Best adjusted R² at each size")
    best_adj = max(best_by_size, key=lambda r: r["adj_r2"])
    ax.annotate(f"peak: {best_adj['size']} drivers, adj. R² = {best_adj['adj_r2']:.3f}",
                (best_adj["size"], best_adj["adj_r2"]), textcoords="offset points",
                xytext=(8, 8), fontsize=9, color=TEAL)
    ax.set_xlabel("Number of drivers in the model")
    ax.set_ylabel("Adjusted R²", color=TEAL)
    ax.tick_params(axis="y", labelcolor=TEAL)
    ax2 = ax.twinx()
    ax2.plot(sizes, [r["bic"] for r in best_by_size], "s--", color=NAVY,
             label="Best BIC at each size")
    best_bic = min(best_by_size, key=lambda r: r["bic"])
    ax2.annotate(f"BIC minimum: {best_bic['size']} drivers",
                 (best_bic["size"], best_bic["bic"]), textcoords="offset points",
                 xytext=(8, -14), fontsize=9, color=NAVY)
    ax2.set_ylabel("BIC (lower is better)", color=NAVY)
    ax2.tick_params(axis="y", labelcolor=NAVY)
    ax2.grid(False)
    ax.set_xticks(sizes)
    ax.set_title("Five drivers capture nearly all the signal; more adds noise",
                 loc="left", fontsize=12, fontweight="bold", color=NAVY)
    ax.text(0, -0.16, "All 8,191 subsets of the 13 candidate drivers fitted; "
            "best model of each size shown. HBAT, n = 100.",
            transform=ax.transAxes, fontsize=8, color=GREY)
    return save(fig, "subset-size-vs-fit.svg")


def fig_pred_vs_actual(model, df):
    y = df[OUTCOME].to_numpy(float)
    fig, ax = plt.subplots(figsize=(6.8, 5.2))
    ax.scatter(model["fitted"], y, s=42, color=TEAL, edgecolors="white",
               linewidths=0.6, zorder=3)
    lo, hi = min(y.min(), model["fitted"].min()) - 0.3, max(y.max(), model["fitted"].max()) + 0.3
    ax.plot([lo, hi], [lo, hi], color=NAVY, linewidth=1.2, label="Perfect prediction")
    ax.set_xlim(lo, hi); ax.set_ylim(lo, hi)
    ax.set_xlabel("Predicted satisfaction (0–10)")
    ax.set_ylabel("Actual satisfaction (0–10)")
    ax.set_title(f"The 5-driver model tracks satisfaction closely (R² = {model['r2']:.2f})",
                 loc="left", fontsize=12, fontweight="bold", color=NAVY)
    ax.legend(frameon=False, loc="upper left")
    ax.text(0, -0.13, "HBAT, n = 100 customers; in-sample fit of the BIC-selected model.",
            transform=ax.transAxes, fontsize=8, color=GREY)
    return save(fig, "predicted-vs-actual.svg")


def fig_residuals(model):
    resid, fitted = model["resid"], model["fitted"]
    fig, axes = plt.subplots(1, 2, figsize=(8.5, 4.2),
                             gridspec_kw={"width_ratios": [1.5, 1]})
    axes[0].scatter(fitted, resid, s=38, color=TEAL, edgecolors="white", linewidths=0.6)
    axes[0].axhline(0, color=NAVY, linewidth=1.1)
    axes[0].set_xlabel("Fitted satisfaction")
    axes[0].set_ylabel("Residual (actual − predicted)")
    axes[0].set_title("No strong funnel or curve", loc="left", fontsize=11,
                      fontweight="bold", color=NAVY)
    axes[1].hist(resid, bins=14, color=TEAL, edgecolor="white")
    axes[1].axvline(0, color=NAVY, linewidth=1.1)
    axes[1].set_xlabel("Residual")
    axes[1].set_ylabel("Customers")
    axes[1].set_title("Mild left skew, no extreme outliers", loc="left",
                      fontsize=11, fontweight="bold", color=NAVY)
    fig.suptitle("Residual diagnostics for the 5-driver model", x=0.02,
                 ha="left", fontsize=12, fontweight="bold", color=NAVY)
    fig.text(0.02, -0.02, "HBAT, n = 100. See README appendix for Breusch–Pagan, "
             "leverage and Cook's distance checks.", fontsize=8, color=GREY)
    return save(fig, "residual-diagnostics.svg")


# --------------------------------------------------------------------------
# Main report
# --------------------------------------------------------------------------
def main():
    FIGDIR.mkdir(exist_ok=True)
    OUTDIR.mkdir(exist_ok=True)
    df = pd.read_csv(DATA)
    lines = []

    def emit(text=""):
        print(text)
        lines.append(text)

    emit("=" * 72)
    emit("WHAT DRIVES CUSTOMER SATISFACTION?  (HBAT best-subset regression)")
    emit("=" * 72)

    # --- data audit -------------------------------------------------------
    emit(f"\nData: {DATA.name}  shape={df.shape}  "
         f"missing cells={int(df.isna().sum().sum())}")
    emit(f"Outcome X19 satisfaction: mean={df[OUTCOME].mean():.2f} "
         f"sd={df[OUTCOME].std(ddof=1):.2f} "
         f"min={df[OUTCOME].min():.1f} max={df[OUTCOME].max():.1f} (0-10 scale)")
    emit("\nCandidate drivers (0-10 performance perceptions), by mean rating:")
    means = df[PREDICTORS].mean().sort_values()
    corr = df[PREDICTORS + [OUTCOME]].corr()[OUTCOME]
    for c in means.index:
        emit(f"  {c:>4} {LABELS[c]:<24} mean={means[c]:.2f}  "
             f"sd={df[c].std(ddof=1):.2f}  r with satisfaction={corr[c]:+.3f}")

    # strongest predictor-predictor correlations (collinearity context)
    cm = df[PREDICTORS].corr()
    pairs = sorted(
        ((abs(cm.loc[a, b]), a, b, cm.loc[a, b])
         for i, a in enumerate(PREDICTORS) for b in PREDICTORS[i + 1:]),
        reverse=True,
    )
    emit("\nStrongest correlations among candidate drivers:")
    for _, a, b, r in pairs[:5]:
        emit(f"  {a} {LABELS[a]}  <->  {b} {LABELS[b]}:  r = {r:+.3f}")

    # --- exhaustive best-subset search ------------------------------------
    subsets = best_subsets(df)
    emit(f"\nExhaustive best-subset search: {len(subsets):,} subsets fitted.")
    best_by_size = []
    emit("\nBest model at each size (by adjusted R2):")
    for size in range(1, len(PREDICTORS) + 1):
        pool = [r for r in subsets if r["size"] == size]
        best_adj = max(pool, key=lambda r: r["adj_r2"])
        best_bic = min(pool, key=lambda r: r["bic"])
        best_by_size.append(best_adj)
        emit(f"  size={size:>2}  adjR2={best_adj['adj_r2']:.4f}  "
             f"BIC={best_adj['bic']:.1f}  {list(best_adj['cols'])}"
             + ("" if best_bic["cols"] == best_adj["cols"]
                else f"   [best BIC: {list(best_bic['cols'])} BIC={best_bic['bic']:.1f}]"))

    overall_adj = max(subsets, key=lambda r: r["adj_r2"])
    overall_bic = min(subsets, key=lambda r: r["bic"])
    emit(f"\nBest adjusted R2 overall: size={overall_adj['size']} "
         f"adjR2={overall_adj['adj_r2']:.4f} BIC={overall_adj['bic']:.1f} "
         f"{list(overall_adj['cols'])}")
    emit(f"Best BIC overall:         size={overall_bic['size']} "
         f"adjR2={overall_bic['adj_r2']:.4f} BIC={overall_bic['bic']:.1f} "
         f"{list(overall_bic['cols'])}")

    chosen_cols = list(overall_bic["cols"])  # headline = BIC (parsimonious)
    runner_cols = list(overall_adj["cols"])
    full = ols(df, PREDICTORS)
    emit(f"Full 13-driver model:     adjR2={full['adj_r2']:.4f} "
         f"BIC={full['bic']:.1f} R2={full['r2']:.4f}")

    # --- headline model ----------------------------------------------------
    model = ols(df, chosen_cols)
    emit(f"\nHeadline model (BIC-selected, {len(chosen_cols)} drivers): "
         f"R2={model['r2']:.4f} adjR2={model['adj_r2']:.4f} "
         f"residual SE={model['resid_se']:.3f} BIC={model['bic']:.1f}")
    emit(f"{'term':<28}{'b':>8}{'SE':>8}{'t':>8}{'p':>9}{'std b':>8}{'mean':>7}")
    emit(f"{'Intercept':<28}{model['beta'][0]:>8.3f}{model['se'][0]:>8.3f}"
         f"{model['t'][0]:>8.2f}{fmt_p(model['p'][0]):>9}{'-':>8}{'-':>7}")
    for i, c in enumerate(chosen_cols):
        emit(f"{c + ' ' + LABELS[c]:<28}{model['beta'][i+1]:>8.3f}"
             f"{model['se'][i+1]:>8.3f}{model['t'][i+1]:>8.2f}"
             f"{fmt_p(model['p'][i+1]):>9}{model['std_beta'][i+1]:>8.3f}"
             f"{df[c].mean():>7.2f}")

    runner = ols(df, runner_cols)
    extra = [c for c in runner_cols if c not in chosen_cols]
    emit(f"\nRunner-up (best adjusted R2, {len(runner_cols)} drivers, adds "
         f"{extra}): adjR2={runner['adj_r2']:.4f} BIC={runner['bic']:.1f}")
    for i, c in enumerate(runner_cols):
        if c in extra:
            emit(f"  added {c} {LABELS[c]}: b={runner['beta'][i+1]:+.3f} "
                 f"p={fmt_p(runner['p'][i+1])} std b={runner['std_beta'][i+1]:+.3f}")

    # --- collinearity -------------------------------------------------------
    vifs = vif(df, chosen_cols)
    emit("\nVIFs in headline model ( >5 would signal a collinearity problem):")
    for c in chosen_cols:
        emit(f"  {c} {LABELS[c]:<24} VIF={vifs[c]:.2f}")
    full_vifs = vif(df, PREDICTORS)
    worst = sorted(full_vifs.items(), key=lambda kv: -kv[1])[:3]
    emit("Worst VIFs if all 13 drivers are forced in: "
         + ", ".join(f"{c}={v:.1f}" for c, v in worst))

    # --- residual diagnostics ------------------------------------------------
    resid = model["resid"]
    centred = resid - resid.mean()
    skew = float(np.mean(centred**3) / np.mean(centred**2) ** 1.5)
    # Breusch-Pagan: regress squared residuals on the headline design
    X = design(df, chosen_cols)
    bp_beta, *_ = np.linalg.lstsq(X, resid**2, rcond=None)
    bp_resid = resid**2 - X @ bp_beta
    bp_r2 = 1.0 - float(bp_resid @ bp_resid) / float(
        ((resid**2 - np.mean(resid**2)) ** 2).sum())
    bp_lm = model["n"] * bp_r2
    bp_p = chi2_sf(bp_lm, len(chosen_cols))
    emit(f"\nResiduals: sd={resid.std(ddof=1):.3f} min={resid.min():.2f} "
         f"max={resid.max():.2f} skew={skew:.2f}")
    emit(f"Breusch-Pagan heteroscedasticity: LM={bp_lm:.2f} "
         f"df={len(chosen_cols)} p={bp_p:.3f}")
    emit(f"Max leverage={model['leverage'].max():.3f}  "
         f"max Cook's D={model['cooks'].max():.3f}  "
         f"Cook's D > 4/n: {int((model['cooks'] > 4 / model['n']).sum())} customers")

    # --- cross-validation ------------------------------------------------------
    emit("\nRepeated 5-fold CV (20 repeats, fixed seeds) for fixed candidate sets:")
    candidates = [list(best_by_size[s - 1]["cols"]) for s in (1, 2, 3, 4, 5, 6)]
    candidates.append(PREDICTORS)
    for cols in candidates:
        rmse, rmse_sd, mae = repeated_cv_rmse(df, cols)
        emit(f"  size={len(cols):>2}  CV RMSE={rmse:.3f} (sd {rmse_sd:.3f})  "
             f"CV MAE={mae:.3f}  {cols}")
    emit(f"  (predicting the mean for everyone would give RMSE ~= "
         f"{df[OUTCOME].std(ddof=1):.3f}, the SD of satisfaction)")

    # --- plain-English scenario ------------------------------------------------
    coef = dict(zip(chosen_cols, model["beta"][1:]))
    emit("\nScenario arithmetic (associations, not causal effects):")
    if "X12" in coef and "X9" in coef:
        emit(f"  +0.5 pt salesforce image and +0.5 pt complaint resolution "
             f"together are associated with "
             f"{0.5 * coef['X12'] + 0.5 * coef['X9']:+.2f} pts of satisfaction, "
             f"other drivers held fixed.")
    for c in chosen_cols:
        emit(f"  +1 pt {c} {LABELS[c]}: {coef[c]:+.3f} pts satisfaction "
             f"(current mean {df[c].mean():.2f}/10)")

    # satisfaction quartiles: how top vs bottom customers rate the drivers
    quart = df.assign(q=pd.qcut(df[OUTCOME], 4, labels=["Q1", "Q2", "Q3", "Q4"]))
    emit("\nMean driver ratings by satisfaction quartile:")
    table = quart.groupby("q", observed=True)[chosen_cols + [OUTCOME]].mean()
    emit(table.round(2).to_string())

    # --- figures ----------------------------------------------------------------
    paths = [
        fig_drivers(model, df),
        fig_subset_curve(best_by_size),
        fig_pred_vs_actual(model, df),
        fig_residuals(model),
    ]
    emit("\nFigures written:")
    for p in paths:
        emit(f"  figures/{p.name}")

    (OUTDIR / "model_summary.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    emit("\nFull report saved to outputs/model_summary.txt")


if __name__ == "__main__":
    main()
