/* Create the RetailSales database and its four schemas.
   stg = raw Kaggle files as loaded, dw = star schema, rpt = views and procedures for reporting, qa = data checks. */
IF DB_ID(N'RetailSales') IS NULL
    CREATE DATABASE RetailSales;
GO
USE RetailSales;
GO
IF SCHEMA_ID(N'stg') IS NULL EXEC (N'CREATE SCHEMA stg');
IF SCHEMA_ID(N'dw')  IS NULL EXEC (N'CREATE SCHEMA dw');
IF SCHEMA_ID(N'rpt') IS NULL EXEC (N'CREATE SCHEMA rpt');
IF SCHEMA_ID(N'qa')  IS NULL EXEC (N'CREATE SCHEMA qa');
GO
