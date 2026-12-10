# Requirements: Store Sales & Markdown Planning

| | |
|---|---|
| Owner | Regional merchandising planning |
| Prepared by | Wasif Ehsan, Data and Business Analyst |
| Version | 1.0 · December 2026 |
| Data | Walmart weekly sales, 45 stores × 81 departments, Feb 2010 – Oct 2012 |

## 1. Background
Planners set stock, staffing and promotions store by store each week. Today they use last year's sales and a
holiday calendar that, in the source data, marks the week *after* Christmas as the Christmas week. Markdown budgets
are spent every week without evidence of what they return.

## 2. Objectives
1. Show which stores and departments earn the most for the space they use, and which are shrinking.
2. Quantify the sales lift of each holiday week, per department, so stock and staff match demand.
3. Test whether markdown spend raises sales.
4. Forecast weekly sales 8 weeks ahead per store, with a stated accuracy, to replace "same week last year".

## 3. Scope
**In:** weekly sales, store type and size, holidays, markdowns, economy (temperature, fuel, CPI, unemployment).
**Out:** margin and cost (not in the data), daily or product-level sales, customer data.

## 4. Stakeholders
| Role | Needs | Uses |
|---|---|---|
| Regional planner | Weekly targets, holiday stock plan | Dashboard, forecast page |
| Store manager | Own store vs peers, top departments | Excel store pack, drill-through |
| Merchandising lead | Markdown budget decisions | Markdown page, memo |
| Finance | Reconciled totals | SQL Server views, checks |

## 5. User stories and acceptance criteria
| # | User story | Acceptance criteria |
|---|---|---|
| US1 | As a **regional planner**, I want sales per square foot by store, so that I compare stores of different sizes fairly. | Last 52 weeks; ranked 1–45; each store shown against its type median; matches `rpt.vw_StoreProductivity` to the cent. |
| US2 | As a **regional planner**, I want to see which stores are shrinking, so that I can review them first. | Growth = Jan–Oct 2012 vs the same 43 weeks of 2011; shrinking stores highlighted; count shown as a KPI. |
| US3 | As a **planner**, I want the lift of each holiday week with an interval, so that I size stock and staff for it. | Lift vs up to 6 normal weeks each side; 95% interval across stores; the two weeks before Christmas shown separately from Kaggle's flagged week. |
| US4 | As a **department buyer**, I want the holiday lift per department, so that I know which departments need extra stock. | Thanksgiving and pre-Christmas lift for every department with normal-week sales over $10k. |
| US5 | As a **merchandising lead**, I want to know if markdowns raise sales, so that I can set the markdown budget. | Store and week effects controlled; elasticity with 95% interval; result also shown without holiday weeks; limits stated. |
| US6 | As a **planner**, I want an 8-week forecast per store with a range, so that I can set targets. | Method chosen on three back-tested 8-week periods; accuracy (WMAE, MAPE) shown next to the forecast; 80% and 95% ranges. |
| US7 | As a **store manager**, I want a one-page view of my store, so that I can prepare my weekly review. | Drill-through page and Excel store pack: KPIs, 13-week trend, top departments, holiday plan. |
| US8 | As **finance**, I want the numbers reconciled, so that I can trust the dashboard. | SQL Server checks pass (row counts, totals, returns, keys); Python marts equal the SQL totals; CI runs them on every change. |

## 6. Non-functional requirements
- Reproducible from the original Kaggle files in one command per layer (SQL, Python, R).
- Every number on the dashboard traceable to a view or a mart file.
- Dashboard readable on a phone; no page needs more than one click to filter.
- Free tools only: SQL Server Developer/Express, Python, R, Power BI Desktop, Excel.

## 7. Assumptions and limits
- Markdowns are recorded only from 11 Nov 2011 and are anonymised; their cost and margin are unknown.
- Sales are departmental totals; returns appear as negative weeks and are kept.
- Store 36 is labelled Type A but is one of the smallest stores; labels are used as given.
- The forecast was tested on May–October periods; holiday weeks in the forward forecast carry more risk than the test error shows.
