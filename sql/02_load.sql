/* Load the Kaggle CSVs with BULK INSERT.
   Run with sqlcmd and pass the folder the SQL Server service can read, for example:
     sqlcmd -S localhost -E -i sql\run_all.sql -v DataPath="D:\data\raw"
   Run `python -m retail.prepare` first: it checks the files and fixes the old Mac line endings in stores.csv. */
USE RetailSales;
GO
TRUNCATE TABLE stg.Train;
TRUNCATE TABLE stg.Features;
TRUNCATE TABLE stg.Stores;

BULK INSERT stg.Train    FROM '$(DataPath)/train.csv'    WITH (FORMAT = 'CSV', FIRSTROW = 2, ROWTERMINATOR = '0x0a', TABLOCK);
BULK INSERT stg.Features FROM '$(DataPath)/features.csv' WITH (FORMAT = 'CSV', FIRSTROW = 2, ROWTERMINATOR = '0x0a', TABLOCK);
BULK INSERT stg.Stores   FROM '$(DataPath)/stores.csv'   WITH (FORMAT = 'CSV', FIRSTROW = 2, ROWTERMINATOR = '0x0a', TABLOCK);

DECLARE @train INT = (SELECT COUNT(*) FROM stg.Train),
        @features INT = (SELECT COUNT(*) FROM stg.Features),
        @stores INT = (SELECT COUNT(*) FROM stg.Stores);
PRINT CONCAT('stg.Train    rows: ', @train);
PRINT CONCAT('stg.Features rows: ', @features);
PRINT CONCAT('stg.Stores   rows: ', @stores);
GO
