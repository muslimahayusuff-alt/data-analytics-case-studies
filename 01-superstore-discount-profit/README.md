# Are Discounts Buying Profitable Sales? Superstore Discount & Profit Analysis (2009–2012)

**Muslimah Yusuff** · MS Data Analytics, University of Houston–Downtown

A retail business earned a 10.2% margin on $14.9M of sales — yet half of its
order lines lost money. This analysis asks where the profit actually comes
from, and whether discounting is helping or quietly giving margin away.

## Recommendation first

1. **Cap Furniture discounts at 5%** (anything above needs approval) until
   Furniture pricing is reviewed. Furniture discounted above 5% — $2.18M of
   sales — earned **−$6,187 (−0.3% margin)**. The same discount in
   Technology still earns 12.9%, so this is a Furniture problem, not a
   discounting problem in general.
2. **Fix or shrink Tables and Bookcases.** Together they are 18.2% of all
   sales ($2.72M) and lose $132,645 (−4.9% margin). Reprice, renegotiate
   cost, bundle with profitable lines, or exit — but stop growing them at
   current prices.
3. **Do not blanket-cut Technology discounts.** Technology is 40.1% of sales
   and 58.2% of profit at a 14.8% margin; test discount changes there
   instead of assuming they lose money.
4. **Investigate undiscounted losses.** Even at 0% discount, 46.3% of lines
   lose money, so part of the problem sits in base pricing or costs, not in
   promotions. Discount policy alone will not fix it.

## The business brief

- **Decision:** Should discount authority be tightened, and where?
- **Audience:** Category and regional managers setting discount and pricing policy.
- **Questions:** How do discounts relate to profit? Which categories,
  regions, and customer segments drive margin? How have sales and margin
  moved over time?
- **Definition of done:** A discount rule that can be applied per category,
  backed by margin and loss-rate evidence — not a single company-wide cut.

## Data

| | |
|---|---|
| Source | Superstore, a standard retail teaching dataset |
| Grain | One row per order line (a product within an order) |
| Rows | 8,399 order lines across 5,496 orders |
| Period | 1 January 2009 – 30 December 2012 |
| Sales / profit | $14,915,601 sales, $1,521,768 profit (10.2% margin) |
| File | [`data/superstore.csv`](data/superstore.csv) (20 columns) |

Customer name, city, and ZIP code were removed before publishing; the
analysis does not need them. `Product Base Margin` is missing on 63 lines
and is not used, so no rows were dropped. There are no duplicate rows, and
sales are positive on every line.

**Definitions used throughout:** *margin* = total profit ÷ total sales for
the group (never the average of line-level margins, which would overweight
tiny orders); *loss rate* = share of order lines with profit below zero;
*discount* = the discount rate recorded on the line (mean and median both
5.0%; 91.0% of lines carry some discount, and almost all discounts are
10% or less).

## Approach

1. Validated the data first: row and order counts, date range, missing
   values, duplicates, and a reconciliation check that category sales sum
   back to total sales.
2. Grouped lines into discount bands (0%, >0–2%, >2–5%, >5–8%, >8–10%)
   and compared margin and loss rate per band — totals and per-line rates
   side by side, because either one alone misleads.
3. Repeated the discount split **inside each category**, then cut margin by
   sub-category, region, customer segment, and ship mode.
4. Tracked monthly and yearly sales and margin, with a 3-month rolling
   average to separate trend from month-to-month noise.
5. Kept every line in the analysis, including the largest profit and loss
   lines; the only exclusion from charts is the >10% discount band
   (5 lines), which is still reported in the tables.

## Findings

### 1. Discounts above 5% earn roughly a third less margin — but they are not the whole story

| Discount band | Lines | Sales | Margin | Lines losing money |
|---|---:|---:|---:|---:|
| 0% | 756 | $1,493,748 | 12.6% | 46.3% |
| >0–2% | 1,571 | $2,850,300 | 12.2% | 47.6% |
| >2–5% | 2,335 | $4,082,477 | 11.7% | 48.8% |
| >5–8% | 2,209 | $3,983,045 | 8.0% | 53.0% |
| >8–10% | 1,523 | $2,503,763 | 7.5% | 56.0% |

Lines discounted above 5% are 44.5% of all lines (3,737) and $6.49M of
sales at a 7.8% margin, versus 12.1% at or below 5%. The step down happens
right after 5%, not gradually. At the same time, the line-level correlation
between discount rate and profit is weak (−0.04), and 46.3% of
*undiscounted* lines still lose money — so heavy discounting makes a weak
pricing structure worse rather than creating the weakness.

![Margin falls from 12.6% to 7.5% as discounts rise, and most heavily discounted lines lose money](figures/01_discount_bands_margin.svg)

### 2. Furniture is where discounting turns destructive; Technology can afford it

| Category | Lines | Sales share | Profit share | Margin | Lines losing money |
|---|---:|---:|---:|---:|---:|
| Furniture | 1,724 | 34.7% | 7.7% | 2.3% | 53.5% |
| Office Supplies | 4,610 | 25.2% | 34.0% | 13.8% | 53.4% |
| Technology | 2,065 | 40.1% | 58.2% | 14.8% | 42.7% |

Furniture takes over a third of sales and returns almost nothing: $117,433
of profit on $5,178,591 of sales. Split by discount, Furniture above 5%
earns −0.3% while Technology above 5% earns 12.9% and Office Supplies
10.2%. A single company-wide discount cap would punish the healthiest
category to fix the weakest one.

![Furniture discounted above 5% earns nothing; Technology still earns 12%+ at the same discount](figures/02_margin_by_category_and_discount.svg)

Inside Furniture, two sub-categories drive the damage: **Tables** (−5.2%
margin, −$99,063 on $1,896,008 of sales, 71.5% of lines losing money) and
**Bookcases** (−4.1%, −$33,582). At the other end, Binders and Binder
Accessories earn a 30.1% margin and contribute 20.2% of all profit from
6.9% of sales — small, repeat-purchase consumables quietly subsidise the
big-ticket lines.

![Tables and Bookcases lose money overall, while Binders, Labels and Envelopes earn 28–35%](figures/03_subcategory_margin.svg)

### 3. Sales fell after 2009 and the 2012 rebound bought thinner margin

Sales dropped from $4,209,139 in 2009 to $3,436,817 in 2011, then recovered
8.2% in 2012 to $3,719,964 — still 11.6% below 2009. Profit did not follow
the recovery: 2012 profit fell 10.4% to $341,902 and margin narrowed to
9.2%, the weakest of the four years. Growth in 2012 was bought, not earned.
Seasonally, December (average $366,872) and January ($361,231) are the
strongest months and June ($257,715) the weakest, which matters for
inventory and staffing plans.

![Sales never regained their 2009 level — the 2012 rebound came with thinner margin](figures/04_monthly_sales_trend.svg)

### Supporting cuts: region, segment, and a ship-mode red herring

Region and segment gaps are real but smaller than the category gap. The
South earns the best regional margin (13.4%) on the smallest sales base,
while the West trails at 8.2%. Small Business is the most profitable
segment (11.3%); Corporate is the largest (36.9% of sales) at 10.9%, and
Home Office trails at 8.9%.

![Region and segment gaps are real but second-order: South and Small Business lead, West trails](figures/05_region_segment_margin.svg)

One slice that looks like an operations problem is not: Delivery Truck
carries 41.7% of sales at only a 4.3% margin, versus 14.7% for Regular
Air. But 66.7% of Delivery Truck sales are Furniture — the truck is
carrying the weak category, not causing the weakness. Overall, 4,264 of
8,399 lines (50.8%) lose money, losing $1,102,503 in total, while
profitable lines earn $2,624,271; the business survives on fewer, bigger
wins, which is exactly why per-line loss rate and dollar margin have to be
read together.

## Limitations

- **Observational data.** Discounts were not randomly assigned; they may
  have been given to move slow products or win large deals. The 5%
  threshold is where margin steps down in this data, not proof that
  capping discounts would recover the full gap — it should be tested.
- **No cost breakdown.** The data records profit per line but not how
  product cost, shipping, or overheads were allocated, so the undiscounted
  losses cannot be decomposed further here.
- **Teaching dataset, 2009–2012.** Superstore is a standard practice
  dataset, not a live company's books; the methods and decision logic
  transfer, the specific percentages would need re-measuring on current data.
- **No customer or returns view.** Repeat purchase, returns, and marketing
  spend are absent, so a discount that looks unprofitable on one line could
  still pay back through retention — that question needs customer-level data.

## Reproducibility

```bash
pip install -r requirements.txt
python analysis.py
```

`analysis.py` reads `data/superstore.csv`, prints every table and number
quoted above, and regenerates all five charts in `figures/`. Python with
pandas, NumPy, Matplotlib, and Seaborn only.

## Skills demonstrated

- Exploratory data analysis framed as a business decision, not a chart dump
- Margin and loss-rate metrics with explicit definitions, totals checked
  against per-line rates
- Grouped aggregation and segmentation (discount bands × category, region,
  segment, sub-category) with reconciliation checks
- Time-series aggregation: monthly trend, rolling average, seasonality,
  year-on-year growth
- Data cleaning and privacy judgement: identifier columns removed,
  missing values documented, no silent row drops
- Stakeholder communication: recommendation first, one finding per chart,
  sentence titles, honest limitations

---

*Developed from graduate coursework in Python for Data Analytics and
extended into a standalone case study. Portfolio structure inspired by
[Karina Samsonova's data career writing](https://karina-datascientist.beehiiv.com/authors/karina-samsonova).*
