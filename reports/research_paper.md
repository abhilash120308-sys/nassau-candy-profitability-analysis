# Product Line Profitability & Margin Performance Analysis for Nassau Candy Distributor

## Abstract
Wholesale confectionery distribution relies on disciplined unit economics, yet revenue-centric reporting often obscures SKU-level margin erosion, manufacturing cost bottlenecks, and portfolio concentration risk. Using **10,194 validated order lines** (**38,654 units**) from `data/Nassau Candy Distributor.csv` spanning **2024-01-02 to 2025-12-31**, this study evaluates SKU gross margin, divisional performance (`Chocolate`, `Sugar`, `Other`), manufacturing factory economics, and 80/20 profit concentration. Across the portfolio, Nassau Candy Distributor generated **$141,783.63 in Total Sales**, **$48,340.83 in Total Cost**, and **$93,442.80 in Total Gross Profit** (**65.91% Overall Gross Margin**). Profitability is heavily anchored by five Chocolate Wonka Bar SKUs—which drive **92.88% of sales** and **95.06% of profit**—while **Kazookles** (**7.69% gross margin**, **$0.25/unit**) emerges as a clear Margin Trap requiring immediate cost renegotiation or repricing.

---

## 1. Problem Statement & Research Objectives
Moving beyond top-line sales volume, this analysis answers four core operational questions for Nassau Candy Distributor:

1. **Margin Leadership:** Which product lines deliver the highest gross margin (`%`) and profit per unit?
2. **Volume vs. Value (Margin Traps):** Are high-sales products genuinely profitable, or are specific SKUs diluting overall portfolio margins?
3. **Divisional Dynamics:** How do profitability, revenue/profit share, and monthly margin volatility vary across `Chocolate`, `Sugar`, and `Other`?
4. **Intervention & Risk Governance:** Which SKUs and factories represent structural margin or concentration risk and require **Cost Renegotiation**, **Repricing**, or targeted commercial intervention?

---

## 2. Data Validation, Hygiene & Enrichment

### 2.1 Dataset Audit (`data/Nassau Candy Distributor.csv`)
- **Record Coverage:** `10,194` order lines (`38,654` total units sold) from `2024-01-02` to `2025-12-31`.
- **Completeness & Reconciliation:** `0` missing values across all 18 expected columns; `0` zero/negative sales rows; `0` negative cost records; `0` discrepancies between reported `Gross Profit` and `Sales - Cost`.
- **Date Parsing Fix:** Both `Order Date` and `Ship Date` are stored in `DD-MM-YYYY` (`%d-%m-%Y`) format. Default `MM-DD-YYYY` parsing would coerce `6,064` rows to `NaT`; explicit format detection (`_parse_date_series()` in `src/analysis.py`) parses **100% of records** cleanly with zero `NaT` drops.
- **Label Standardization & Division Note:** Hyphen/whitespace normalization in `src/mappings.py` cleanly aligns `Wonka Bar -Scrumdiddlyumptious` to `Wonka Bar - Scrumdiddlyumptious`. Additionally, `Fizzy Lifting Drinks` is labeled `Sugar` in the CSV (versus `Other` in the reference correlation table); preserving the dataset's division classification yields `7` SKUs in `Sugar` and `3` SKUs in `Other`, while still joining `Fizzy Lifting Drinks` to `Sugar Shack`.

### 2.2 Product-to-Factory Mapping (`15 / 15` Matched)
All 15 unique SKUs in the dataset matched cleanly (`0` unmatched products) across the five manufacturing facilities:

| Factory | Latitude | Longitude | Mapped Product Lines | Factory Sales | Factory Gross Profit | Factory Margin (%) |
| :--- | :---: | :---: | :--- | :---: | :---: | :---: |
| **Lot's O' Nuts** | 32.881893 | -111.768036 | Wonka Bar - Nutty Crunch Surprise, Wonka Bar - Fudge Mallows, Wonka Bar - Scrumdiddlyumptious | $76,340.15 | $52,771.05 | **69.13%** |
| **Wicked Choccy's** | 32.076176 | -81.088371 | Wonka Bar - Milk Chocolate, Wonka Bar - Triple Dazzle Caramel | $55,352.75 | $36,053.57 | **65.13%** |
| **Sugar Shack** | 48.119140 | -96.181150 | Laffy Taffy, SweeTARTS, Nerds, Fun Dip, Fizzy Lifting Drinks | $220.98 | $121.23 | **54.86%** |
| **Secret Factory** | 41.446333 | -90.565487 | Everlasting Gobstopper, Lickable Wallpaper, Wonka Gum | $8,587.50 | $4,344.70 | **50.59%** |
| **The Other Factory** | 35.117500 | -89.971107 | Hair Toffee, Kazookles | $1,282.25 | $152.25 | **11.87%** |

---

## 3. Analytical Methodology
- **Gross Margin (%):** `(Gross Profit / Sales) * 100`
- **Profit per Unit:** `Gross Profit / Units`
- **Revenue & Profit Contribution (%):** Share of portfolio `Sales` and `Gross Profit`
- **Margin Volatility (pp):** Sample standard deviation (`ddof=1`) of monthly gross margin (`%`) per product or division across active months.
- **Quadrant & Risk Tagging:** Products are segmented by median sales and the configurable `Margin Threshold (%)` slider (`30%` default) into `High-Profit / High-Margin`, `High-Sales / Low-Margin (Margin Trap)`, `Low-Sales / High-Margin (Niche Performer)`, and `Low-Sales / Low-Profit`, with automated action tags (`Cost Renegotiation`, `Repricing`, `Discontinuation Review`, or `On Target`).
- **Pareto & Over-Dependency:** Independent 80% threshold ranking across products plus top-1 and top-3 profit concentration checks across `Product Name`, `Region`, and `State/Province`.

---

## 4. Empirical Findings & Exploratory Analysis

### 4.1 Portfolio Headline Metrics

| Portfolio Metric | Verified Value | Scope / Context |
| :--- | :---: | :--- |
| **Total Sales** | **$141,783.63** | 10,194 order lines (`38,654` units) |
| **Total Cost** | **$48,340.83** | 34.09% of total revenue |
| **Total Gross Profit** | **$93,442.80** | Verified as `Sales - Cost` |
| **Overall Gross Margin** | **65.91%** | Portfolio-wide weighted margin |
| **80% Revenue & Profit Concentration** | **5 / 15 SKUs (33.3%)** | Top 5 Chocolate Wonka Bars drive 92.88% sales & 95.06% profit |
| **Margin-Risk SKU (at 30% Target)** | **1 / 15 (`Kazookles`)** | 7.69% margin; flagged for `Cost Renegotiation` |

### 4.2 Division Performance & Margin Volatility

| Division | SKUs | Total Sales | Revenue Share | Total Gross Profit | Profit Share | Gross Margin | Profit / Unit | Monthly Volatility |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Chocolate** | 5 | $131,692.90 | 92.88% | $88,824.62 | 95.06% | **67.45%** | $2.38 | **0.24 pp** |
| **Other** | 3 | $9,663.25 | 6.82% | $4,333.45 | 4.64% | **44.84%** | $3.49 | **10.17 pp** |
| **Sugar** | 7 | $427.48 | 0.30% | $284.73 | 0.30% | **66.61%** | $2.08 | **11.08 pp** |

- **Chocolate** acts as the business's earnings engine, combining high scale with near-zero month-to-month margin volatility (**0.24 pp**).
- **Other** suffers a **22.61 pp** margin gap relative to Chocolate (**44.84%** vs. **67.45%**) and elevated volatility (**10.17 pp**) because `Kazookles` pulls down `Lickable Wallpaper` (**50.00%**) and `Wonka Gum` (**52.00%**).
- **Sugar** achieves healthy percentage margins (**66.61%**) but contributes only **$427.48** in total sales (**0.30%** of revenue) across 7 SKUs, resulting in high monthly margin volatility (**11.08 pp**) due to sparse order volume.

### 4.3 Top-Margin vs. Bottom-Margin Product Lines

#### Top-Margin Products
| Product Name | Division | Factory | Total Sales | Total Gross Profit | Gross Margin | Profit / Unit | Profit Share |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| **Everlasting Gobstopper** | Sugar | Secret Factory | $130.00 | $104.00 | **80.00%** | $8.00 | 0.11% |
| **Hair Toffee** | Sugar | The Other Factory | $76.50 | $59.50 | **77.78%** | $3.50 | 0.06% |
| **Wonka Bar - Nutty Crunch Surprise** | Chocolate | Lot's O' Nuts | $23,574.95 | $16,819.95 | **71.35%** | $2.49 | 18.00% |
| **Wonka Bar - Scrumdiddlyumptious** | Chocolate | Lot's O' Nuts | $27,874.80 | $19,357.50 | **69.44%** | $2.50 | **20.72%** |
| **Wonka Bar - Fudge Mallows** | Chocolate | Lot's O' Nuts | $24,890.40 | $16,593.60 | **66.67%** | $2.40 | 17.76% |

- **Wonka Bar - Scrumdiddlyumptious** is the portfolio's #1 profit anchor, generating **$19,357.50** (**20.72%** of total gross profit) at **69.44%** margin.
- **Everlasting Gobstopper** (**80.00%**) and **Hair Toffee** (**77.78%**) exhibit the highest percentage margins and strong unit profits (**$8.00** and **$3.50/unit**), yet together produce only **$206.50** in sales—making them high-margin niche candidates for expansion.

#### Bottom-Margin Products & Flagged Margin Risk
| Product Name | Division | Factory | Total Sales | Total Gross Profit | Gross Margin | Profit / Unit | Diagnostic Status |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :--- |
| **Kazookles** | Other | The Other Factory | $1,205.75 | $92.75 | **7.69%** | $0.25 | **Margin Trap — Cost Renegotiation** |
| **Fun Dip** | Sugar | Sugar Shack | $12.00 | $4.80 | **40.00%** | $0.60 | Low-Sales / High-Margin (Niche) |
| **Nerds** | Sugar | Sugar Shack | $15.00 | $7.00 | **46.67%** | $0.70 | Low-Sales / High-Margin (Niche) |
| **SweeTARTS** | Sugar | Sugar Shack | $61.50 | $28.70 | **46.67%** | $0.70 | Low-Sales / High-Margin (Niche) |
| **Lickable Wallpaper** | Other | Secret Factory | $7,860.00 | $3,930.00 | **50.00%** | $10.00 | High-Profit / High-Margin |

- **Kazookles** is the sole SKU below the 30% margin threshold (**7.69%**, **$0.25/unit**). Despite generating **$1,205.75** in revenue (above the portfolio median SKU sales), it yields only **$92.75** in gross profit and drags **The Other Factory** down to an **11.87%** factory gross margin.

### 4.4 Pareto (80/20) Concentration & Regional Dependency
- **SKU Pareto:** Just **5 of 15 products (33.3%)**—all five Chocolate Wonka Bar lines—account for **92.88% of total sales** and **95.06% of total gross profit**, while the **top 3 SKUs** alone generate **59.30% of profit** (*Moderate* product concentration).
- **Regional Concentration (*High* Risk):** The **top 3 regions** account for **84.27% of total gross profit**—led by **Pacific** (**32.63%**, `$30,485.94`), **Atlantic** (**28.87%**, `$26,973.70`), and **Interior** (**22.78%**, `$21,282.49`), with **Gulf** trailing at **15.73%** (`$14,700.67`). Regional margins remain tightly clustered between **65.47%** (`Atlantic`) and **66.43%** (`Interior`).

---

## 5. Strategic Recommendations

1. **Renegotiate Costs or Reprice `Kazookles` at `The Other Factory`:**
   Prioritize supplier/COGS renegotiation and list-price restructuring for `Kazookles` (**7.69%** margin, **$0.25/unit**). Because `Kazookles` represents 94% of `The Other Factory`'s revenue (`$1,205.75` of `$1,282.25`), restoring its margin toward the 40%–50% range directly lifts `The Other Factory` from **11.87%** and eliminates the portfolio's primary Margin Trap.
2. **Protect Core Chocolate Wonka Bar Supply Chain & De-Risk Concentration:**
   Safeguard production capacity, raw-material contracts, and delivery SLAs at **Lot's O' Nuts** (**69.13%** margin, `$52,771.05` profit) and **Wicked Choccy's** (**65.13%** margin, `$36,053.57` profit), which jointly underpin **95.06%** of company profit. Simultaneously, develop growth initiatives in **Gulf** (`15.73%` profit share) and non-Chocolate categories to reduce single-division (**95.06%**) and top-3-region (**84.27%**) dependency.
3. **Scale High-Margin, Low-Volume `Sugar` SKUs via Bundling & Targeted Promotion:**
   **Everlasting Gobstopper** (**80.00%** margin, **$8.00/unit**, `$130.00` sales) and **Hair Toffee** (**77.78%** margin, **$3.50/unit**, `$76.50` sales) deliver exceptional unit economics but negligible volume, driving `Sugar` division's **11.08 pp** volatility. Bundle these SKUs with high-velocity Wonka Bar orders (`Scrumdiddlyumptious`, `Triple Dazzle Caramel`, `Milk Chocolate`) and run targeted account promotions to convert dormant unit-margin strength into material profit dollars.
