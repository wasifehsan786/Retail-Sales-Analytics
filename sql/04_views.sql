/* Reporting views. Each answers one planning question and matches a table in data/marts. */
USE RetailSales;
GO

/* Store x week with markdown spend (negative markdowns treated as zero). */
CREATE OR ALTER VIEW rpt.vw_StoreWeek AS
SELECT f.StoreKey, f.DateKey, d.[Year], d.IsoWeek, d.Holiday, d.KaggleHolidayFlag,
       s.StoreType, s.SizeSqFt,
       SUM(f.WeeklySales)                           AS Sales,
       SUM(CASE WHEN f.IsReturn = 1 THEN 1 ELSE 0 END) AS ReturnRows,
       MAX(w.TemperatureF) AS TemperatureF, MAX(w.FuelPrice) AS FuelPrice, MAX(w.CPI) AS CPI, MAX(w.Unemployment) AS Unemployment,
       MAX(CASE WHEN d.InMarkdownPeriod = 1 THEN
               ISNULL(IIF(w.MarkDown1 > 0, w.MarkDown1, 0), 0) + ISNULL(IIF(w.MarkDown2 > 0, w.MarkDown2, 0), 0)
             + ISNULL(IIF(w.MarkDown3 > 0, w.MarkDown3, 0), 0) + ISNULL(IIF(w.MarkDown4 > 0, w.MarkDown4, 0), 0)
             + ISNULL(IIF(w.MarkDown5 > 0, w.MarkDown5, 0), 0) END) AS MarkDownTotal
FROM dw.FactSales AS f
JOIN dw.DimDate AS d ON d.DateKey = f.DateKey
JOIN dw.DimStore AS s ON s.StoreKey = f.StoreKey
LEFT JOIN dw.FactStoreWeek AS w ON w.StoreKey = f.StoreKey AND w.DateKey = f.DateKey
GROUP BY f.StoreKey, f.DateKey, d.[Year], d.IsoWeek, d.Holiday, d.KaggleHolidayFlag, s.StoreType, s.SizeSqFt;
GO

/* Which stores earn the most per square foot, and which are growing? Last 52 weeks; growth = Jan-Oct 2012 vs same 2011 weeks. */
CREATE OR ALTER VIEW rpt.vw_StoreProductivity AS
WITH bounds AS (
    SELECT MAX(DateKey) AS LastWeek FROM dw.FactSales
), store52 AS (
    SELECT sw.StoreKey, sw.StoreType, sw.SizeSqFt, SUM(sw.Sales) AS Sales52w
    FROM rpt.vw_StoreWeek AS sw CROSS JOIN bounds AS b
    WHERE sw.DateKey > DATEADD(WEEK, -52, b.LastWeek)
    GROUP BY sw.StoreKey, sw.StoreType, sw.SizeSqFt
), growth AS (
    SELECT StoreKey,
           SUM(CASE WHEN DateKey >= '2012-01-01' THEN Sales END)                              AS SalesYTD2012,
           SUM(CASE WHEN DateKey BETWEEN '2011-01-01' AND '2011-10-28' THEN Sales END)          AS SalesYTD2011
    FROM rpt.vw_StoreWeek
    GROUP BY StoreKey
), scored AS (
    SELECT s.*, s.Sales52w / s.SizeSqFt AS SalesPerSqFt
    FROM store52 AS s
)
SELECT sc.StoreKey, sc.StoreType, sc.SizeSqFt, sc.Sales52w, sc.SalesPerSqFt,
       RANK() OVER (ORDER BY sc.SalesPerSqFt DESC)                                         AS RankPerSqFt,
       PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY sc.SalesPerSqFt) OVER (PARTITION BY sc.StoreType) AS TypeMedianPerSqFt,
       g.SalesYTD2012, g.SalesYTD2011,
       g.SalesYTD2012 / NULLIF(g.SalesYTD2011, 0) - 1                                        AS YoYGrowth
FROM scored AS sc
JOIN growth AS g ON g.StoreKey = sc.StoreKey;
GO

/* Department mix: share of the last 52 weeks, rank, running share and growth. */
CREATE OR ALTER VIEW rpt.vw_DeptMix AS
WITH bounds AS (SELECT MAX(DateKey) AS LastWeek FROM dw.FactSales),
dept AS (
    SELECT f.DeptKey,
           SUM(CASE WHEN f.DateKey > DATEADD(WEEK, -52, b.LastWeek) THEN f.WeeklySales END)   AS Sales52w,
           SUM(CASE WHEN f.DateKey >= '2012-01-01' THEN f.WeeklySales END)                      AS SalesYTD2012,
           SUM(CASE WHEN f.DateKey BETWEEN '2011-01-01' AND '2011-10-28' THEN f.WeeklySales END) AS SalesYTD2011
    FROM dw.FactSales AS f CROSS JOIN bounds AS b
    GROUP BY f.DeptKey
)
SELECT DeptKey, Sales52w,
       Sales52w / SUM(Sales52w) OVER ()                                               AS Share,
       RANK() OVER (ORDER BY Sales52w DESC)                                           AS SalesRank,
       SUM(Sales52w) OVER (ORDER BY Sales52w DESC ROWS UNBOUNDED PRECEDING) / SUM(Sales52w) OVER () AS RunningShare,
       SalesYTD2012 / NULLIF(SalesYTD2011, 0) - 1                                      AS YoYGrowth
FROM dept;
GO

/* Holiday lift per store: each holiday week against up to six normal weeks either side
   (no holidays, nothing from 20 Nov to 31 Dec), then averaged across stores with a 95% interval. */
CREATE OR ALTER VIEW rpt.vw_HolidayLiftByStore AS
SELECT h.StoreKey, h.Holiday, h.DateKey, h.Sales,
       base.BaselineSales,
       h.Sales / NULLIF(base.BaselineSales, 0) - 1 AS Lift
FROM rpt.vw_StoreWeek AS h
CROSS APPLY (
    SELECT AVG(b.Sales) AS BaselineSales
    FROM rpt.vw_StoreWeek AS b
    WHERE b.StoreKey = h.StoreKey
      AND b.DateKey BETWEEN DATEADD(WEEK, -6, h.DateKey) AND DATEADD(WEEK, 6, h.DateKey)
      AND b.DateKey <> h.DateKey
      AND b.Holiday = ''
      AND NOT (MONTH(b.DateKey) = 12 AND DAY(b.DateKey) >= 10)
      AND NOT (MONTH(b.DateKey) = 11 AND DAY(b.DateKey) >= 20)
) AS base
WHERE h.Holiday <> '';
GO

CREATE OR ALTER VIEW rpt.vw_HolidayLift AS
WITH per_store AS (
    SELECT Holiday, StoreKey, AVG(Lift) AS Lift
    FROM rpt.vw_HolidayLiftByStore
    GROUP BY Holiday, StoreKey
)
SELECT Holiday,
       AVG(Lift)                                            AS Lift,
       AVG(Lift) - 1.96 * STDEV(Lift) / SQRT(COUNT(*))      AS Low95,
       AVG(Lift) + 1.96 * STDEV(Lift) / SQRT(COUNT(*))      AS High95,
       COUNT(*)                                             AS Stores,
       AVG(CASE WHEN Lift > 0 THEN 1.0 ELSE 0.0 END)        AS ShareOfStoresUp
FROM per_store
GROUP BY Holiday;
GO
