# KPI definitions

One definition per measure, used the same way in SQL Server, Python, the Power BI model and the Excel workbook.

| KPI | Definition | Source |
|---|---|---|
| Sales | Sum of `Weekly_Sales` (returns included as negative values) | `dw.FactSales`, `store_week.csv` |
| Sales, last 52 weeks | Sales in the 52 weeks to 26 Oct 2012 | `rpt.vw_StoreProductivity` |
| Sales per sq ft | Sales, last 52 weeks ÷ store size in square feet | `rpt.vw_StoreProductivity`, `stores.csv` |
| Vs type median | Sales per sq ft ÷ median of stores of the same type − 1 | same |
| YoY growth | Sales 1 Jan – 26 Oct 2012 ÷ sales 1 Jan – 28 Oct 2011 − 1 (43 weeks each) | same |
| Department share | Department sales, last 52 weeks ÷ chain sales, last 52 weeks | `rpt.vw_DeptMix` |
| Holiday lift | Holiday-week sales ÷ average of up to 6 normal weeks either side − 1; normal = not a holiday and not 20 Nov – 31 Dec | `rpt.vw_HolidayLift`, `holiday_lift.csv` |
| Lift interval | Mean store lift ± 1.96 × standard deviation ÷ √(stores) | same |
| Markdown total | Sum of MarkDown1–5, negative values treated as 0, from 11 Nov 2011 | `rpt.vw_StoreWeek` |
| Markdown elasticity | Coefficient of log(1 + markdown/1000) on log(store-week sales), store and week fixed effects, errors clustered by store | `markdown_effect.json` |
| WMAE | Σ w·\|actual − forecast\| ÷ Σ w, with w = 5 in Kaggle holiday weeks, 1 otherwise | `forecast_accuracy.csv` |
| MAPE | Mean of \|actual − forecast\| ÷ actual, weeks with actual > $1,000 | same |
| Forecast range | 80% and 95% ranges from the store's own back-test errors | `forecast_store_next8.csv` |
