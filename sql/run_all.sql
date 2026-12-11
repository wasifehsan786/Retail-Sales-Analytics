/* Build everything in order with sqlcmd (SQLCMD mode in SSMS also works):
     sqlcmd -S localhost -E -i sql\run_all.sql -v DataPath="D:\path\to\data\raw"
   Then: EXEC qa.usp_RunChecks; EXEC rpt.usp_RefreshFindings; EXEC rpt.usp_StoreScorecard @Store = 10; */
:on error exit
SET QUOTED_IDENTIFIER ON;   -- needed for persisted computed columns and the columnstore index
SET ANSI_NULLS ON;
GO
:r 00_create_database.sql
:r 01_staging.sql
:r 02_load.sql
:r 03_model.sql
:r 04_views.sql
:r 05_procedures.sql
:r 06_quality_checks.sql
USE RetailSales;
GO
EXEC qa.usp_RunChecks;
EXEC rpt.usp_RefreshFindings;
SELECT * FROM rpt.Findings ORDER BY Metric;
GO
