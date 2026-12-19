# Retail Store Sales & Markdown Planning

![build](https://github.com/wasifehsan786/Retail-Sales-Analytics/actions/workflows/ci.yml/badge.svg)

Weekly sales for **45 Walmart stores and 81 departments**, from February 2010 to October 2012 (421,570 store-department-week rows, $6.74B). The project answers four planning questions for a regional retail team:

1. Which stores earn the most from their floor space, and which are shrinking?
2. How much does each holiday really lift sales, and in which departments?
3. Do markdowns (promotional price cuts) pay for themselves?
4. How well can sales be forecast 8 weeks ahead, by store and by department?

| Layer | Tools | What it does |
|---|---|---|
| Warehouse | **SQL Server (T-SQL)** | Staging, star schema with a columnstore index, reporting views, stored procedures, data checks |
| Analysis | **Python** (pandas, statsmodels) | Sales per sq ft, growth, holiday lift with 95% intervals, markdown effect with fixed effects |
| Forecasting | **R** (`forecast`) | Five methods, rolling back-test on three 8-week periods, weighted error (WMAE) as in the competition |
| Dashboard | **Power BI** (PBIP: TMDL + PBIR) | Five pages, 130+ DAX measures, drill-through store report, report-page tooltip, decomposition tree, bookmarks, dynamic titles and findings, what-if markdown slider |
| Store workbook | **Excel** (Power Query, PivotTable, slicers) | One-page store report for store managers |
| Business analysis | Markdown | Requirements with user stories, KPI definitions, recommendation memo |
| Quality | pytest, testthat, GitHub Actions | Unit tests, SQL Server build in a container, results must match the committed numbers |

## What is new compared with the Kaggle notebooks

Most public notebooks on this data stop at a forecast score. This project uses the same files to answer planning decisions instead:

- It finds that the week Kaggle labels "Christmas" is the week *after* Christmas, and measures the real peak (the week before, +69%).
- It tests whether markdowns pay, with fixed effects and confidence intervals, instead of assuming they do.
- It models the data in a SQL Server warehouse with procedures and data checks, then reconciles Python and SQL results.
- It turns the forecast into a store-level plan with a back-test, a Power BI report and an Excel workbook for store managers.

Every push runs the full build in GitHub Actions, including the SQL Server warehouse (load, star schema, views, procedures, data checks) and its reconciliation with Python: see the [build runs](https://github.com/wasifehsan786/Retail-Sales-Analytics/actions/workflows/ci.yml).

## Findings

| Question | Answer |
|---|---|
| Store productivity | Small **Type C stores earn $624 per sq ft**, Type B $453, Type A $365 (medians, last 52 weeks). The best store (43) earns 3.3 times the worst (9). |
| Growth | The chain grew **2.6%** in Jan–Oct 2012 against the same weeks of 2011, but **8 of 45 stores shrank**; store 36 fell 17.5%. |
| Holidays | The real peak is the **week before Christmas: +69%** (95% CI 59–79%) against nearby normal weeks. Thanksgiving week adds +40%. The week Kaggle flags as "Christmas" is the week *after* Christmas and is **3% below** normal. Super Bowl +7%, Labor Day +3.5%. |
| Departments | Holiday demand is narrow: 21 of 72 departments sell *less* in Thanksgiving week, while the top two (depts 6 and 72) sell about five times their normal level. |
| Markdowns | Doubling markdown spend is linked to a **0.6% sales change** (elasticity 0.0085, 95% CI −0.003 to 0.020). The effect cannot be told apart from zero, so markdown budgets should be tested, not assumed to work. |
| Concentration | 10 of 81 departments make 46% of sales; 29 departments make 80%. |
| Forecasting | **STL + ETS** wins at every level. Against "same week last year" it cuts weighted error by 25% (chain), 37% (store) and 25% (store × department). Average error: 1.9% chain, 3.3% store, 12.1% store × department. |
| Next 8 weeks | $460.6M forecast for 2 Nov – 21 Dec 2012, with Thanksgiving week at $67M and the week before Christmas at $80M. |

The full reasoning and actions are in the [recommendation memo](docs/recommendation_memo.md).

## Power BI dashboard

`powerbi/Retail.pbip`: open in Power BI Desktop and press Refresh. The model reads the CSV marts straight from this repository, so it works on any machine.

| Page | Question it answers | What is on it |
|---|---|---|
| Overview | How is the business doing? | KPI strip (2012 YTD sales, average week, sales per sq ft, top store, stores behind 2011, forecast error), last 52 weeks against the year before, waterfall of growth by store type, top departments / biggest movers (toggle), seasonality heatmap, findings written by DAX from the current filter |
| Stores | Which stores need attention? | Size against productivity (map), ranking against the type median, decomposition tree of the change vs 2011 (type › store › department), leaderboard with status; hover a store for its tooltip card, right-click to drill through |
| Holidays & Markdowns | Which weeks and departments need extra stock, and do markdowns pay? | Lift by holiday with 95% intervals, departments needing the most extra stock, seasonal demand heatmap, markdown share against growth, what-if markdown change |
| Forecast | How far can the forecast be trusted? | WAPE, MAE, RMSE, MAPE, bias and the benchmark from a rolling out-of-sample back-test (3 × 8 unseen weeks), actual vs tested forecast vs next 8 weeks with 80% / 95% ranges, error by method, by weeks ahead, by test period and by store |
| Store Report | Where does one store stand? | Store picker (or drill-through), sales, productivity against its type, rank, next 8 weeks against the same weeks of 2011, history with forecast range, department mix and movers, back-test for the store |

Design: a charcoal dark theme with one colour per meaning on every page (amber = actual, grey = last year, teal = forecast, green / red = better / worse, amber / copper / slate for the three store types), Segoe UI with a fixed type scale (18 pt page titles, 12 pt visual titles, 22 pt KPI values, 10 pt labels), a 12-column grid with 24 px margins, and the same header, filter bar and KPI strip on every page. Every headline number is recomputed independently in [docs/dashboard_numbers.md](docs/dashboard_numbers.md).

![Overview](images/powerbi_overview.png)
![Stores](images/powerbi_stores.png)
![Holidays and markdowns](images/powerbi_holidays.png)
![Forecast](images/powerbi_forecast.png)
![Store report](images/powerbi_store_report.png)

## Excel store workbook

`excel/Retail_Store_Workbook.xlsx`, for store managers who live in Excel:

- **Store Report**: pick a store number and every tile, chart and list follows: six KPI tiles with comparisons (sales and growth, sales per sq ft against its type, rank overall and within its type, average week, next 8 weeks against the same weeks of 2011, status), the last 52 weeks against the year before joined to the 8-week forecast and its 80% range, top 10 departments, department detail, the Thanksgiving and pre-Christmas forecasts and the chain holiday lift. Same colours as the Power BI report; prints on one landscape page.
- **Pivot**: sales by store and year with slicers for store type, holiday week and year.
- **Data**: five Power Query connections to the CSV marts in this repository (Data → Refresh All).

`excel/build_workbook.bas` is the macro that builds the workbook from a blank file.

![Excel store report](images/excel_store_report.png)

## Repository layout

```
sql/          T-SQL: database, staging, BULK INSERT load, star schema, views, procedures, data checks (run_all.sql)
python/       retail/ package: data loading, analysis, marts; tests/
r/            forecast.R (back-test and next 8 weeks), tests/
data/         raw/ (not committed, see data/README.md) and marts/ (results used by Power BI and Excel)
powerbi/      Retail.pbip (TMDL model + PBIR report)
excel/        store manager workbook and the macro that builds it
docs/         requirements, KPI definitions, recommendation memo
images/       dashboard screenshots
```

## How to run

The raw data is the [Walmart Recruiting – Store Sales Forecasting](https://www.kaggle.com/competitions/walmart-recruiting-store-sales-forecasting) competition data. Its rules do not allow sharing the files, so download them yourself (see [data/README.md](data/README.md)).

```bash
# 1. data
kaggle competitions download -c walmart-recruiting-store-sales-forecasting -p data/raw
cd data/raw && unzip walmart-recruiting-store-sales-forecasting.zip && for z in *.csv.zip; do unzip -o "$z"; done && cd ../..
pip install -r python/requirements.txt
cd python && python -m retail.prepare && cd ..

# 2. SQL Server warehouse (SQL Server 2019+ and sqlcmd)
sqlcmd -S localhost -E -b -I -i sql/run_all.sql -v DataPath="<full path to data/raw>"

# 3. Python analysis and marts
cd python && python -m retail.marts && pytest -q && cd ..

# 4. R forecasting
Rscript r/packages.R && Rscript r/forecast.R
```

GitHub Actions runs the Python and R tests on every push. With the repository secrets `KAGGLE_USERNAME` and `KAGGLE_KEY` set, it also builds the SQL Server warehouse in a container, rebuilds the marts and checks they match the committed results.

## Author

**Wasif Ehsan**, Data and Business Analyst · [LinkedIn](https://www.linkedin.com/in/wasif-ehsan/) · wasifehsan2864@gmail.com
