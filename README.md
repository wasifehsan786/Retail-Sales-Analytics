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
| Dashboard | **Power BI** (PBIP: TMDL + PBIR) | Four pages, drill-through, bookmarks, what-if markdown slider, phone layout |
| Store workbook | **Excel** (Power Query, PivotTable, slicers) | One-page store report for store managers |
| Business analysis | Markdown | Requirements with user stories, KPI definitions, recommendation memo |
| Quality | pytest, testthat, GitHub Actions | Unit tests, SQL Server build in a container, results must match the committed numbers |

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

| Page | Contents |
|---|---|
| Overview | Sales vs last year with weekly trend, sales per sq ft, stores shrinking, weekly sales against last year, top or fastest-growing departments (bookmark toggle), productivity by store type, holiday lift |
| Stores | Store size against sales per sq ft, leaderboard; right-click a store for its **Store Detail** page |
| Holidays & Markdowns | Department lift in the peak weeks, markdown spend against growth, what-if markdown slider |
| Forecast | Next 8 weeks with 80% range, error against "same week last year", back-test |

![Overview](images/powerbi_overview.png)
![Stores](images/powerbi_stores.png)
![Holidays and markdowns](images/powerbi_holidays.png)
![Forecast](images/powerbi_forecast.png)

## Excel store workbook

`excel/Retail_Store_Workbook.xlsx`, for store managers who live in Excel:

- **Store Report**: pick a store number and every tile, chart and list follows: sales, sales per sq ft, rank, growth, weekly sales, the next 8 weeks with an 80% range, top 10 departments, comparison with its store type and the chain holiday lift. Prints on one landscape page.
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
powerbi/      Retail.pbip, generator and schema check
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
