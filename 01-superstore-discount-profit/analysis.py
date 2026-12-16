"""
Superstore discount & profit analysis
=====================================
Business question: Are discounts buying profitable sales, or giving margin away?
And where — by category, region, and customer segment — is profit actually made?

Data: data/superstore.csv — the standard Superstore teaching dataset
(8,399 order lines, Jan 2009–Dec 2012). Customer name, city, and ZIP code
were removed before publishing; they are not needed for this analysis.

Run from this folder:
    python analysis.py

Outputs: printed summary tables (every number quoted in README.md comes
from this output) and five charts saved to figures/.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
import seaborn as sns

BASE = Path(__file__).resolve().parent
DATA = BASE / "data" / "superstore.csv"
FIGURES = BASE / "figures"

# --------------------------------------------------------------------------
# Style: one muted palette used across all charts. Colour carries meaning —
# rust = loss / problem, teal = healthy margin, navy = neutral headline.
# --------------------------------------------------------------------------
NAVY = "#1f3a5f"
TEAL = "#1b7f79"
AMBER = "#d99a2b"
RUST = "#b3402a"
GREY = "#8a8f98"
CATEGORY_COLOURS = {"Furniture": RUST, "Office Supplies": AMBER, "Technology": TEAL}

sns.set_theme(style="whitegrid", font_scale=1.05)
plt.rcParams.update(
    {
        "figure.dpi": 150,
        "savefig.dpi": 150,
        "axes.titlesize": 13,
        "axes.titleweight": "bold",
        "axes.labelsize": 11,
        "xtick.labelsize": 10,
        "ytick.labelsize": 10,
    }
)

FOOTER = "Source: Superstore teaching dataset, 8,399 order lines, 2009–2012."


def finish(fig, ax, filename):
    """Shared chart finishing: left-aligned sentence title, footer, save."""
    title = ax.get_title()
    for loc in ("left", "center", "right"):
        ax.set_title("", loc=loc)
    ax.set_title(title, loc="left", pad=14)
    fig.text(0.01, 0.01, FOOTER, fontsize=8, color=GREY)
    sns.despine(fig=fig)
    fig.tight_layout(rect=[0, 0.04, 1, 1])
    fig.savefig(FIGURES / filename, bbox_inches="tight")
    plt.close(fig)
    print(f"  saved figures/{filename}")


def money(x):
    return f"${x:,.0f}"


def pct(x, digits=1):
    return f"{x * 100:.{digits}f}%"


# --------------------------------------------------------------------------
# 1. Load and validate
# --------------------------------------------------------------------------
def load():
    df = pd.read_csv(DATA, parse_dates=["Order Date", "Ship Date"])
    print("=" * 72)
    print("DATA CHECKS")
    print("=" * 72)
    print(f"Rows (order lines): {len(df):,}   Columns: {df.shape[1]}")
    print(f"Distinct orders (Order ID): {df['Order ID'].nunique():,}")
    print(
        f"Order dates: {df['Order Date'].min().date()} to "
        f"{df['Order Date'].max().date()}"
    )
    missing = df.isna().sum()
    print("Missing values (only columns with any):")
    print(missing[missing > 0].to_string())
    print(
        "Note: Product Base Margin is missing on 63 lines and is not used "
        "in this analysis, so no rows are dropped."
    )
    print(f"Duplicate rows: {df.duplicated().sum()}")
    assert len(df) == 8399
    assert df["Sales"].gt(0).all(), "Sales should be positive on every line"

    # Derived fields. Margin is always profit / sales on summed dollars,
    # never the average of line-level margins (which would overweight
    # tiny orders).
    df["is_loss"] = df["Profit"] < 0
    df["discount_amount"] = df["Discount"] * df["Sales"]
    bins = [-0.001, 0, 0.02, 0.05, 0.08, 0.10, 1.0]
    labels = ["0%", ">0–2%", ">2–5%", ">5–8%", ">8–10%", ">10%"]
    df["discount_band"] = pd.cut(df["Discount"], bins=bins, labels=labels)
    return df


def summarise(df, group_col):
    """Sales, profit, margin, loss-line rate and average discount by group."""
    out = df.groupby(group_col, observed=True).agg(
        lines=("Sales", "size"),
        sales=("Sales", "sum"),
        profit=("Profit", "sum"),
        loss_rate=("is_loss", "mean"),
        avg_discount=("Discount", "mean"),
        median_profit=("Profit", "median"),
    )
    out["margin"] = out["profit"] / out["sales"]
    out["sales_share"] = out["sales"] / df["Sales"].sum()
    out["profit_share"] = out["profit"] / df["Profit"].sum()
    return out


def show(title, table):
    print(f"\n{title}")
    print("-" * len(title))
    fmt = table.copy()
    for col in ["sales", "profit", "median_profit"]:
        if col in fmt:
            fmt[col] = fmt[col].map(money)
    for col in ["margin", "loss_rate", "avg_discount", "sales_share", "profit_share"]:
        if col in fmt:
            fmt[col] = fmt[col].map(lambda v: pct(v))
    print(fmt.to_string())


# --------------------------------------------------------------------------
# 2. Headline numbers
# --------------------------------------------------------------------------
def headlines(df):
    print("\n" + "=" * 72)
    print("HEADLINE NUMBERS")
    print("=" * 72)
    total_sales, total_profit = df["Sales"].sum(), df["Profit"].sum()
    losses = df.loc[df["is_loss"], "Profit"].sum()
    gains = df.loc[~df["is_loss"], "Profit"].sum()
    print(f"Total sales:            {money(total_sales)}")
    print(f"Total profit:           {money(total_profit)}")
    print(f"Overall margin:         {pct(total_profit / total_sales)}")
    print(
        f"Loss-making lines:      {df['is_loss'].sum():,} of {len(df):,} "
        f"({pct(df['is_loss'].mean())}), losing {money(-losses)} in total"
    )
    print(f"Profitable lines earn:  {money(gains)} in total")
    print(f"Median line profit:     {money(df['Profit'].median())}")
    print(
        f"Discount: mean {pct(df['Discount'].mean())}, "
        f"median {pct(df['Discount'].median())}, "
        f"max {pct(df['Discount'].max())}; "
        f"{pct((df['Discount'] > 0).mean())} of lines carry some discount"
    )
    print(
        "Correlation, discount rate vs line profit: "
        f"{df['Discount'].corr(df['Profit']):.3f}; "
        "vs line margin (profit/sales): "
        f"{df['Discount'].corr(df['Profit'] / df['Sales']):.3f}"
    )
    print(
        "Reconciliation: category sales sum to total sales: "
        f"{np.isclose(df.groupby('Product Category')['Sales'].sum().sum(), total_sales)}"
    )


# --------------------------------------------------------------------------
# 3. Discounts and profit
# --------------------------------------------------------------------------
def discount_analysis(df):
    bands = summarise(df, "discount_band")
    show("MARGIN AND LOSS RATE BY DISCOUNT BAND", bands)

    for threshold in [0.05, 0.08]:
        above = df[df["Discount"] > threshold]
        below = df[df["Discount"] <= threshold]
        print(
            f"\nDiscount > {pct(threshold, 0)}: {len(above):,} lines "
            f"({pct(len(above) / len(df))}), sales {money(above['Sales'].sum())}, "
            f"margin {pct(above['Profit'].sum() / above['Sales'].sum())}, "
            f"loss lines {pct(above['is_loss'].mean())}"
        )
        print(
            f"Discount <= {pct(threshold, 0)}: {len(below):,} lines, "
            f"sales {money(below['Sales'].sum())}, "
            f"margin {pct(below['Profit'].sum() / below['Sales'].sum())}, "
            f"loss lines {pct(below['is_loss'].mean())}"
        )

    # The same split inside each category — this is where the story changes.
    print("\nDISCOUNT SPLIT WITHIN CATEGORY (above vs at/below 5%)")
    print("-" * 54)
    for cat, sub in df.groupby("Product Category"):
        for label, part in [(">5%", sub[sub["Discount"] > 0.05]),
                            ("<=5%", sub[sub["Discount"] <= 0.05])]:
            print(
                f"{cat:<16} discount {label:<5} {len(part):>5,} lines  "
                f"sales {money(part['Sales'].sum()):>12}  "
                f"profit {money(part['Profit'].sum()):>12}  "
                f"margin {pct(part['Profit'].sum() / part['Sales'].sum()):>7}  "
                f"loss lines {pct(part['is_loss'].mean())}"
            )
    return bands


# --------------------------------------------------------------------------
# 4. Where margin is made: category, sub-category, region, segment
# --------------------------------------------------------------------------
def segment_analysis(df):
    cat = summarise(df, "Product Category").sort_values("margin")
    show("BY PRODUCT CATEGORY (sorted by margin)", cat)

    sub = summarise(df, "Product Sub-Category").sort_values("margin")
    show("BY PRODUCT SUB-CATEGORY (sorted by margin)", sub)

    tables_bookcases = df[df["Product Sub-Category"].isin(["Tables", "Bookcases"])]
    print(
        f"\nTables + Bookcases combined: {len(tables_bookcases):,} lines, "
        f"sales {money(tables_bookcases['Sales'].sum())} "
        f"({pct(tables_bookcases['Sales'].sum() / df['Sales'].sum())} of all sales), "
        f"profit {money(tables_bookcases['Profit'].sum())}, "
        f"margin {pct(tables_bookcases['Profit'].sum() / tables_bookcases['Sales'].sum())}"
    )

    region = summarise(df, "Region").sort_values("margin")
    show("BY REGION (sorted by margin)", region)

    segment = summarise(df, "Customer Segment").sort_values("margin")
    show("BY CUSTOMER SEGMENT (sorted by margin)", segment)

    # Curiosity slice: ship mode. Delivery Truck looks like a shipping
    # problem until you check what it carries.
    ship = summarise(df, "Ship Mode").sort_values("margin")
    show("BY SHIP MODE (sorted by margin)", ship)
    truck = df[df["Ship Mode"] == "Delivery Truck"]
    mix = truck.groupby("Product Category")["Sales"].sum() / truck["Sales"].sum()
    print("\nDelivery Truck sales mix by category:")
    for name, share in mix.items():
        print(f"  {name:<16} {pct(share)} of Delivery Truck sales")
    return cat, sub, region, segment


# --------------------------------------------------------------------------
# 5. Sales and margin over time
# --------------------------------------------------------------------------
def time_analysis(df):
    yearly = summarise(df.assign(year=df["Order Date"].dt.year), "year")
    yearly["sales_growth"] = yearly["sales"].pct_change()
    yearly["profit_growth"] = yearly["profit"].pct_change()
    show("BY YEAR", yearly)
    for col in ["sales_growth", "profit_growth"]:
        print(f"{col}: " + ", ".join(
            f"{int(y)} {pct(v)}" for y, v in yearly[col].dropna().items()))

    monthly = (
        df.set_index("Order Date")
        .resample("MS")
        .agg(sales=("Sales", "sum"), profit=("Profit", "sum"),
             lines=("Sales", "size"))
    )
    monthly["margin"] = monthly["profit"] / monthly["sales"]
    monthly["sales_3m_avg"] = monthly["sales"].rolling(3).mean()
    print(
        f"\nMonthly sales: mean {money(monthly['sales'].mean())}, "
        f"median {money(monthly['sales'].median())}, "
        f"highest {monthly['sales'].idxmax():%b %Y} "
        f"({money(monthly['sales'].max())}), "
        f"lowest {monthly['sales'].idxmin():%b %Y} "
        f"({money(monthly['sales'].min())})"
    )
    # Calendar-month pattern, averaged over the four years.
    by_month = df.groupby(df["Order Date"].dt.month)["Sales"].sum() / 4
    print("Average sales by calendar month (4-year average):")
    print(", ".join(f"{pd.Timestamp(2000, m, 1):%b} {money(v)}"
                    for m, v in by_month.items()))
    return yearly, monthly


# --------------------------------------------------------------------------
# 6. Charts — one finding per chart, sentence titles
# --------------------------------------------------------------------------
def chart_discount_bands(bands):
    # The >10% band has only 5 lines; it is reported in the table but
    # left off the chart so it does not distort the comparison.
    plot = bands.drop(index=">10%")
    fig, ax = plt.subplots(figsize=(9, 5))
    colours = [TEAL if m >= 0.10 else AMBER if m >= 0.08 else RUST
               for m in plot["margin"]]
    bars = ax.bar(plot.index, plot["margin"] * 100, color=colours, width=0.62)
    for bar, value in zip(bars, plot["margin"] * 100):
        ax.annotate(f"{value:.1f}%", (bar.get_x() + bar.get_width() / 2, value),
                    ha="center", va="bottom", fontsize=10, fontweight="bold")
    ax.set_ylabel("Margin (profit ÷ sales, %)")
    ax.set_xlabel("Discount band")
    ax.set_ylim(0, 15)
    ax2 = ax.twinx()
    ax2.plot(plot.index, plot["loss_rate"] * 100, color=NAVY, marker="o",
             linewidth=2, label="Share of lines losing money")
    for x, value in enumerate(plot["loss_rate"] * 100):
        ax2.annotate(f"{value:.0f}%", (x, value), textcoords="offset points",
                     xytext=(0, 9), ha="center", fontsize=9, color=NAVY)
    ax2.set_ylabel("Lines losing money (%)", color=NAVY)
    ax2.set_ylim(35, 65)
    ax2.grid(False)
    ax.set_title("Margin falls from 12.6% to 7.5% as discounts rise —\n"
                 "and most heavily discounted lines lose money")
    finish(fig, ax, "01_discount_bands_margin.svg")


def chart_category_discount(df):
    bands = ["0%", ">0–2%", ">2–5%", ">5–8%", ">8–10%"]  # >10%: only 5 lines
    fig, ax = plt.subplots(figsize=(9, 5))
    for cat, sub in df.groupby("Product Category"):
        margins = [
            sub.loc[sub["discount_band"] == b, "Profit"].sum()
            / sub.loc[sub["discount_band"] == b, "Sales"].sum() * 100
            for b in bands
        ]
        ax.plot(bands, margins, marker="o", linewidth=2.5,
                color=CATEGORY_COLOURS[cat], label=cat)
        ax.annotate(f"{margins[-1]:.1f}%", (len(bands) - 1, margins[-1]),
                    textcoords="offset points", xytext=(8, 0),
                    fontsize=10, fontweight="bold",
                    color=CATEGORY_COLOURS[cat])
    ax.axhline(0, color=GREY, linewidth=1)
    ax.set_ylabel("Margin (profit ÷ sales, %)")
    ax.set_xlabel("Discount band")
    ax.set_xlim(-0.2, len(bands) - 0.55)
    ax.legend(frameon=False, loc="center right")
    ax.set_title("Furniture discounted above 5% earns nothing;\n"
                 "Technology still earns 12%+ at the same discount")
    finish(fig, ax, "02_margin_by_category_and_discount.svg")


def chart_subcategories(df, sub):
    cat_of = (df.groupby("Product Sub-Category")["Product Category"]
              .first())
    plot = sub.copy()
    plot["category"] = cat_of
    fig, ax = plt.subplots(figsize=(9, 6.5))
    colours = [CATEGORY_COLOURS[c] for c in plot["category"]]
    bars = ax.barh(plot.index, plot["margin"] * 100, color=colours, height=0.62)
    for bar, value in zip(bars, plot["margin"] * 100):
        x = value + (0.7 if value >= 0 else -0.7)
        ax.annotate(f"{value:.1f}%", (x, bar.get_y() + bar.get_height() / 2),
                    ha="left" if value >= 0 else "right", va="center",
                    fontsize=9)
    ax.axvline(0, color=GREY, linewidth=1)
    ax.axvline(10.2, color=NAVY, linestyle="--", linewidth=1.2)
    ax.annotate("overall margin 10.2%", (10.2, len(plot) - 0.4),
                textcoords="offset points", xytext=(6, 0),
                fontsize=9, color=NAVY)
    ax.set_xlabel("Margin (profit ÷ sales, %)")
    ax.set_xlim(-14, 42)
    handles = [plt.Rectangle((0, 0), 1, 1, color=c)
               for c in CATEGORY_COLOURS.values()]
    ax.legend(handles, CATEGORY_COLOURS.keys(), frameon=False,
              loc="lower right", title="Category")
    ax.set_title("Tables and Bookcases lose money overall, while\n"
                 "Binders, Labels and Envelopes earn 28–35%")
    finish(fig, ax, "03_subcategory_margin.svg")


def chart_monthly_trend(monthly):
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(monthly.index, monthly["sales"] / 1000, color=GREY,
            linewidth=1.2, marker="o", markersize=3,
            label="Monthly sales")
    ax.plot(monthly.index, monthly["sales_3m_avg"] / 1000, color=NAVY,
            linewidth=2.5, label="3-month rolling average")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"${v:,.0f}k"))
    ax.set_ylabel("Sales per month")
    ax.set_xlabel("Order month")
    ax.legend(frameon=False, loc="upper right")
    ax.set_title("Sales never regained their 2009 level —\n"
                 "the 2012 rebound came with thinner margin")
    finish(fig, ax, "04_monthly_sales_trend.svg")


def chart_region_segment(region, segment):
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.8), sharex=True)
    for ax, table, label in [(axes[0], region, "Region"),
                             (axes[1], segment, "Customer segment")]:
        colours = [RUST if m < 0.09 else TEAL if m > 0.11 else AMBER
                   for m in table["margin"]]
        bars = ax.barh(table.index, table["margin"] * 100,
                       color=colours, height=0.58)
        for bar, value in zip(bars, table["margin"] * 100):
            ax.annotate(f"{value:.1f}%",
                        (value + 0.3, bar.get_y() + bar.get_height() / 2),
                        va="center", fontsize=10, fontweight="bold")
        ax.axvline(10.2, color=NAVY, linestyle="--", linewidth=1.2)
        ax.set_xlabel("Margin (%)")
        ax.set_title(label, loc="left", fontsize=11)
        ax.set_xlim(0, 16)
    axes[0].annotate("overall 10.2%", (10.2, len(region) - 0.35),
                     textcoords="offset points", xytext=(5, 0),
                     fontsize=9, color=NAVY)
    fig.suptitle("Region and segment gaps are real but second-order:\n"
                 "South and Small Business lead, West trails",
                 x=0.02, ha="left", fontsize=13, fontweight="bold")
    fig.text(0.01, 0.01, FOOTER, fontsize=8, color=GREY)
    sns.despine(fig=fig)
    fig.tight_layout(rect=[0, 0.05, 1, 0.92])
    fig.savefig(FIGURES / "05_region_segment_margin.svg", bbox_inches="tight")
    plt.close(fig)
    print("  saved figures/05_region_segment_margin.svg")


def main():
    FIGURES.mkdir(exist_ok=True)
    df = load()
    headlines(df)
    bands = discount_analysis(df)
    _cat, sub, region, segment = segment_analysis(df)
    _yearly, monthly = time_analysis(df)

    print("\n" + "=" * 72)
    print("CHARTS")
    print("=" * 72)
    chart_discount_bands(bands)
    chart_category_discount(df)
    chart_subcategories(df, sub)
    chart_monthly_trend(monthly)
    chart_region_segment(region, segment)
    print("\nDone. All numbers above are the source for README.md.")


if __name__ == "__main__":
    main()
