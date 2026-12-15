# Power BI report

`Retail.pbip` is a Power BI project (TMDL semantic model + PBIR report), so every table, relationship, DAX measure, page and visual is a readable text file under version control.

| Page | What it answers |
|---|---|
| Overview | How is the business doing? 2012 sales against 2011, last 52 weeks against the year before, where the growth came from, top departments and biggest movers (bookmark toggle), seasonality, key findings |
| Stores | Which stores need attention? Size against sales per sq ft, ranking against the type median, decomposition tree of the change vs 2011, leaderboard with status |
| Holidays & Markdowns | Which weeks and departments need extra stock, and do markdowns pay? Holiday lift with 95% ranges, extra demand by department, seasonal demand heatmap, markdown share against growth, what-if markdown change |
| Forecast | How far can the forecast be trusted? WAPE, MAE, RMSE, MAPE and bias from an out-of-sample back-test, error by method, weeks ahead, test period and store |
| Store Report | Where does one store stand? Picker or drill-through, rank, productivity against its type, history with the next 8 weeks and 80% range |

Interactivity: page navigator, reset and back buttons, bookmark toggles, drill-through to Store Report, report-page tooltip for stores, dynamic titles and findings written by DAX, what-if parameter.

Model: star schema with a weekly date table (`Dates`, with a 52-week-back key for like-for-like comparisons), store, department, forecast and back-test tables, and 136 measures organised in display folders (Sales, Stores, Departments, Holidays, Markdowns, Forecast, KPI text, Colours, Labels).

**Open:** Power BI Desktop → File → Open → `Retail.pbip`, then Refresh. The model reads the CSV marts from this repository on GitHub (parameter `MartsUrl`); point it at a local `data/marts/` folder URL to work offline.
