# Nassau Candy Distributor — Product Line Profitability & Margin Performance Analysis

An end-to-end Python analytics pipeline and interactive Streamlit web application built to move beyond raw sales volume and uncover SKU-level gross margins, margin traps, divisional volatility, 80/20 profit concentration, and factory/regional dependency risks.

---

## Project Structure

```text
├── app.py                        # Main Streamlit dashboard application
├── requirements.txt              # Python dependencies
├── README.md                     # Setup, usage, and deployment instructions
├── data/
│   └── Nassau Candy Distributor.csv  # Default input dataset (or override via sidebar)
├── src/
│   ├── __init__.py
│   ├── mappings.py               # Hardcoded factory coordinates & product-factory joins
│   └── analysis.py               # Data cleaning, KPIs, Pareto, and diagnostic engine
└── reports/
    ├── research_paper.md         # Methodology, EDA structure, insights template & strategy
    └── executive_summary.md      # Stakeholder-ready executive brief
```

---

## Key Capabilities

- **Automated Data Cleaning & Validation (`src/analysis.py`):**
  - Parses `Order Date` and `Ship Date` to `datetime`, strips currency formatting, verifies `Gross Profit = Sales - Cost`, filters zero-sales/invalid records, and safely handles missing `Units`.
  - Normalizes product names (whitespace and hyphen variations such as `Wonka Bar -Scrumdiddlyumptious`) before joining factory and coordinate reference tables (`src/mappings.py`).
- **Comprehensive Margin KPIs & Diagnostics:**
  - Computes `Gross Margin (%)`, `Profit per Unit`, `Revenue Contribution (%)`, `Profit Contribution (%)`, and monthly `Margin Volatility`.
  - Classifies SKUs into profitability quadrants (`High-Profit / High-Margin`, `High-Sales / Low-Margin (Margin Trap)`, `Low-Sales / High-Margin`, `Low-Sales / Low-Profit`).
  - Assigns actionable risk flags: **Repricing**, **Cost Renegotiation**, or **Discontinuation Review**, with CSV export.
- **Interactive Streamlit Dashboard (`app.py`):**
  - **Global Sidebar Filters:** Order Date range, Division multiselect, adjustable Margin Threshold slider (`%`), Product Search bar, and optional CSV/Excel file uploader.
  - **4 Analytical Modules:**
    1. *Executive Overview* (KPI cards, margin leaderboard, revenue vs. profit contribution)
    2. *Division Performance* (grouped revenue/profit bars, box/violin margin distribution, monthly margin trend & volatility)
    3. *Cost vs. Margin Diagnostics* (interactive Cost vs. Sales bubble scatter with Break-Even and Target Margin lines, plus exportable risk table)
    4. *Pareto & Geographic Footprint* (dual-axis 80/20 Pareto chart, Product/Region/State over-dependency table, US factory map & regional profit bars)

---

## Local Setup & Installation

### 1. Create and Activate a Virtual Environment (Recommended)
```bash
python -m venv .venv
# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Dataset
The application automatically loads `data/Nassau Candy Distributor.csv` by default.
You can also upload a custom CSV/Excel file at runtime via the **Override Dataset (Optional CSV / Excel)** control in the sidebar.

### 4. Run the Streamlit App
```bash
streamlit run app.py
```
The dashboard will open in your default browser at `http://localhost:8501`.

---

## Deploying to Streamlit Community Cloud

1. Push this repository (including `app.py`, `src/`, `requirements.txt`, and `data/Nassau Candy Distributor.csv` if non-confidential) to a GitHub repository.
2. Sign in to [Streamlit Community Cloud](https://share.streamlit.io/).
3. Click **New app**, select your repository and branch, and set **Main file path** to `app.py`.
4. Click **Deploy**. Streamlit Cloud will automatically install packages from `requirements.txt` and launch the dashboard.
   - *Note:* If you omit `data/Nassau Candy Distributor.csv` from Git for privacy, users can upload their dataset securely at runtime using the sidebar file uploader override.
