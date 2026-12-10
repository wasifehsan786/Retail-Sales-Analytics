/* Data quality checks. qa.usp_RunChecks fills qa.CheckResults and fails (THROW) if any check fails,
   so a broken load stops the build. Expected values reconcile with the Python build (data/marts/findings.json). */
USE RetailSales;
GO
CREATE OR ALTER PROCEDURE qa.usp_RunChecks
AS
BEGIN
    SET NOCOUNT ON;
    DROP TABLE IF EXISTS qa.CheckResults;
    CREATE TABLE qa.CheckResults (
        CheckName VARCHAR(80)  NOT NULL,
        Expected  VARCHAR(40)  NOT NULL,
        Actual    VARCHAR(40)  NOT NULL,
        Passed    BIT          NOT NULL
    );

    DECLARE @rows BIGINT = (SELECT COUNT_BIG(*) FROM dw.FactSales);
    DECLARE @stg  BIGINT = (SELECT COUNT_BIG(*) FROM stg.Train);
    DECLARE @total DECIMAL(18, 2) = (SELECT SUM(WeeklySales) FROM dw.FactSales);
    DECLARE @orphans INT = (SELECT COUNT(*) FROM dw.FactSales AS f
                            LEFT JOIN dw.FactStoreWeek AS w ON w.StoreKey = f.StoreKey AND w.DateKey = f.DateKey
                            WHERE w.StoreKey IS NULL);
    DECLARE @dupes INT = (SELECT COUNT(*) FROM (SELECT Store, Dept, [Date] FROM stg.Train
                                                GROUP BY Store, Dept, [Date] HAVING COUNT(*) > 1) AS x);
    DECLARE @md_first DATE = (SELECT MIN(DateKey) FROM dw.FactStoreWeek WHERE MarkDown1 IS NOT NULL);
    DECLARE @neg_md INT = (SELECT COUNT(*) FROM dw.FactStoreWeek
                           WHERE MarkDown1 < 0 OR MarkDown2 < 0 OR MarkDown3 < 0 OR MarkDown4 < 0 OR MarkDown5 < 0);
    DECLARE @flagged_xmas DATE = (SELECT MIN(DateKey) FROM dw.DimDate WHERE Holiday = 'Christmas (flagged)');

    INSERT qa.CheckResults (CheckName, Expected, Actual, Passed) VALUES
      ('Every staged sales row reaches the fact table',   CONCAT(@stg, ''),  CONCAT(@rows, ''), IIF(@rows = @stg, 1, 0)),
      ('Fact rows match the Kaggle file (421,570)',       '421570',          CONCAT(@rows, ''), IIF(@rows = 421570, 1, 0)),
      ('45 stores',                                       '45',  CONCAT((SELECT COUNT(*) FROM dw.DimStore), ''), IIF((SELECT COUNT(*) FROM dw.DimStore) = 45, 1, 0)),
      ('143 sales weeks',                                 '143', CONCAT((SELECT COUNT(DISTINCT DateKey) FROM dw.FactSales), ''),
                                                                 IIF((SELECT COUNT(DISTINCT DateKey) FROM dw.FactSales) = 143, 1, 0)),
      ('No duplicate store-department-week rows',         '0',   CONCAT(@dupes, ''), IIF(@dupes = 0, 1, 0)),
      ('Every sales week has store context',              '0',   CONCAT(@orphans, ''), IIF(@orphans = 0, 1, 0)),
      ('Total sales reconcile with Python (6,737,218,987.11)', '6737218987.11', CONCAT(@total, ''), IIF(@total = 6737218987.11, 1, 0)),
      ('Returns kept, not dropped (1,285 negative rows)', '1285', CONCAT((SELECT SUM(CAST(IsReturn AS INT)) FROM dw.FactSales), ''),
                                                                 IIF((SELECT SUM(CAST(IsReturn AS INT)) FROM dw.FactSales) = 1285, 1, 0)),
      ('Markdowns start on 11 Nov 2011',                  '2011-11-11', CONVERT(VARCHAR(10), @md_first, 23), IIF(@md_first = '2011-11-11', 1, 0)),
      ('Kaggle Christmas flag is the week after Christmas','2010-12-31', CONVERT(VARCHAR(10), @flagged_xmas, 23), IIF(@flagged_xmas = '2010-12-31', 1, 0));

    /* Known source issue, reported but not failing: a few negative markdown values. */
    INSERT qa.CheckResults VALUES ('Known issue: negative markdown rows (clipped to 0 in views)', 'info', CONCAT(@neg_md, ''), 1);

    SELECT * FROM qa.CheckResults;
    IF EXISTS (SELECT 1 FROM qa.CheckResults WHERE Passed = 0)
        THROW 50000, 'Data quality checks failed: see qa.CheckResults.', 1;
END;
GO
