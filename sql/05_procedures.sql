/* Stored procedures used by planners and by the build. */
USE RetailSales;
GO

/* One store on one page: KPIs, the last 13 weeks and its top departments.
   EXEC rpt.usp_StoreScorecard @Store = 10; */
CREATE OR ALTER PROCEDURE rpt.usp_StoreScorecard
    @Store INT,
    @TopDepartments INT = 5
AS
BEGIN
    SET NOCOUNT ON;
    IF NOT EXISTS (SELECT 1 FROM dw.DimStore WHERE StoreKey = @Store)
        THROW 50001, 'Unknown store.', 1;

    SELECT StoreKey, StoreType, SizeSqFt, Sales52w, SalesPerSqFt, RankPerSqFt,
           SalesPerSqFt / TypeMedianPerSqFt - 1 AS VsTypeMedian, YoYGrowth
    FROM rpt.vw_StoreProductivity
    WHERE StoreKey = @Store;

    SELECT TOP (13) DateKey, Sales, Holiday, MarkDownTotal
    FROM rpt.vw_StoreWeek
    WHERE StoreKey = @Store
    ORDER BY DateKey DESC;

    WITH d AS (
        SELECT DeptKey, SUM(WeeklySales) AS Sales52w
        FROM dw.FactSales
        WHERE StoreKey = @Store
          AND DateKey > DATEADD(WEEK, -52, (SELECT MAX(DateKey) FROM dw.FactSales))
        GROUP BY DeptKey
    )
    SELECT TOP (@TopDepartments) DeptKey, Sales52w, Sales52w / SUM(Sales52w) OVER () AS ShareOfStore
    FROM d
    ORDER BY Sales52w DESC;
END;
GO

/* Departments ranked chain-wide or for one store. EXEC rpt.usp_TopDepartments @TopN = 10; */
CREATE OR ALTER PROCEDURE rpt.usp_TopDepartments
    @Store INT = NULL,
    @TopN  INT = 10
AS
BEGIN
    SET NOCOUNT ON;
    SELECT TOP (@TopN) f.DeptKey, SUM(f.WeeklySales) AS Sales,
           SUM(f.WeeklySales) / SUM(SUM(f.WeeklySales)) OVER () AS Share
    FROM dw.FactSales AS f
    WHERE @Store IS NULL OR f.StoreKey = @Store
    GROUP BY f.DeptKey
    ORDER BY Sales DESC;
END;
GO

/* Headline numbers in one table, the same figures as data/marts/findings.json. */
CREATE OR ALTER PROCEDURE rpt.usp_RefreshFindings
AS
BEGIN
    SET NOCOUNT ON;
    DROP TABLE IF EXISTS rpt.Findings;
    CREATE TABLE rpt.Findings (Metric VARCHAR(40) NOT NULL PRIMARY KEY, [Value] FLOAT NOT NULL);

    INSERT rpt.Findings (Metric, [Value])
    SELECT 'rows', COUNT_BIG(*) FROM dw.FactSales
    UNION ALL SELECT 'stores', COUNT(*) FROM dw.DimStore
    UNION ALL SELECT 'weeks', COUNT(DISTINCT DateKey) FROM dw.FactSales
    UNION ALL SELECT 'total_sales', SUM(WeeklySales) FROM dw.FactSales
    UNION ALL SELECT 'return_rows', SUM(CAST(IsReturn AS INT)) FROM dw.FactSales
    UNION ALL SELECT 'sales_52w', SUM(Sales52w) FROM rpt.vw_StoreProductivity
    UNION ALL SELECT 'chain_yoy_growth', SUM(SalesYTD2012) / SUM(SalesYTD2011) - 1 FROM rpt.vw_StoreProductivity
    UNION ALL SELECT 'stores_shrinking', SUM(CASE WHEN YoYGrowth < 0 THEN 1 ELSE 0 END) FROM rpt.vw_StoreProductivity
    UNION ALL SELECT 'lift_pre_christmas', Lift FROM rpt.vw_HolidayLift WHERE Holiday = 'Pre-Christmas'
    UNION ALL SELECT 'lift_thanksgiving', Lift FROM rpt.vw_HolidayLift WHERE Holiday = 'Thanksgiving'
    UNION ALL SELECT 'lift_christmas_flagged', Lift FROM rpt.vw_HolidayLift WHERE Holiday = 'Christmas (flagged)';
END;
GO
