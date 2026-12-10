# Data

## Source
[Walmart Recruiting - Store Sales Forecasting](https://www.kaggle.com/competitions/walmart-recruiting-store-sales-forecasting/data) (Kaggle).
Weekly sales for 45 stores and 81 departments, 5 Feb 2010 to 26 Oct 2012, with store type and size,
temperature, fuel price, CPI, unemployment and five anonymised markdown (promotion) amounts from November 2011.

The files are subject to the competition rules, so they are **not stored in this repository**.

## Get the files
1. Sign in to Kaggle, open the competition and accept its rules.
2. Download and unzip into `data/raw/`, or use the Kaggle API:
   ```bash
   kaggle competitions download -c walmart-recruiting-store-sales-forecasting -p data/raw
   cd data/raw && unzip -o walmart-recruiting-store-sales-forecasting.zip && unzip -o "*.csv.zip"
   ```
3. Check them and fix the line endings of `stores.csv`:
   ```bash
   cd python && python -m retail.prepare
   ```

## What is in `data/marts/`
Aggregated tables built by `python -m retail.marts` and `Rscript r/forecast.R`; the dashboard and workbook read these.

| File | Grain | Used for |
|---|---|---|
| `store_week.csv` | store × week (6,435 rows) | trends, markdowns, economy |
| `dept_week.csv` | department × week, chain total | department trends |
| `store_dept_52w.csv` | store × department, last 52 weeks + growth | heatmap, drill-through |
| `stores.csv` | store | sales per sq ft, growth |
| `holiday_lift.csv`, `holiday_lift_dept.csv` | holiday (and department) | holiday planning |
| `markdown_effect.json` | model | markdown effect |
| `forecast_*.csv`, `forecast_summary.json` | method × level, store × week | accuracy and the next 8 weeks |
| `findings.json` | — | headline numbers checked by the tests |
