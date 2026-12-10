/* Star schema: three dimensions and two facts.
   dw.FactSales      grain = store x department x week (421,570 rows; negative values are returns)
   dw.FactStoreWeek  grain = store x week (economy and markdown context; markdowns exist from 11 Nov 2011) */
USE RetailSales;
GO
DROP TABLE IF EXISTS dw.FactSales, dw.FactStoreWeek, dw.DimDate, dw.DimStore, dw.DimDept;
GO

CREATE TABLE dw.DimStore (
    StoreKey  INT     NOT NULL PRIMARY KEY,
    StoreType CHAR(1) NOT NULL,
    SizeSqFt  INT     NOT NULL,
    SizeBand  AS (CASE WHEN SizeSqFt >= 150000 THEN 'Large' WHEN SizeSqFt >= 80000 THEN 'Medium' ELSE 'Small' END) PERSISTED
);

CREATE TABLE dw.DimDept (
    DeptKey INT NOT NULL PRIMARY KEY
);

CREATE TABLE dw.DimDate (
    DateKey           DATE        NOT NULL PRIMARY KEY,   -- week ending Friday
    [Year]            SMALLINT    NOT NULL,
    IsoWeek           TINYINT     NOT NULL,
    [Month]           TINYINT     NOT NULL,
    MonthName         VARCHAR(9)  NOT NULL,
    Holiday           VARCHAR(25) NOT NULL,
    KaggleHolidayFlag BIT         NOT NULL,
    InMarkdownPeriod  BIT         NOT NULL
);

CREATE TABLE dw.FactSales (
    StoreKey    INT            NOT NULL REFERENCES dw.DimStore (StoreKey),
    DeptKey     INT            NOT NULL REFERENCES dw.DimDept (DeptKey),
    DateKey     DATE           NOT NULL REFERENCES dw.DimDate (DateKey),
    WeeklySales DECIMAL(12, 2) NOT NULL,
    IsReturn    AS (CAST(CASE WHEN WeeklySales < 0 THEN 1 ELSE 0 END AS BIT)) PERSISTED,
    CONSTRAINT PK_FactSales PRIMARY KEY (StoreKey, DeptKey, DateKey)
);

CREATE TABLE dw.FactStoreWeek (
    StoreKey     INT            NOT NULL REFERENCES dw.DimStore (StoreKey),
    DateKey      DATE           NOT NULL REFERENCES dw.DimDate (DateKey),
    TemperatureF DECIMAL(6, 2)  NULL,
    FuelPrice    DECIMAL(6, 3)  NULL,
    CPI          DECIMAL(12, 7) NULL,
    Unemployment DECIMAL(6, 3)  NULL,
    MarkDown1    DECIMAL(12, 2) NULL,
    MarkDown2    DECIMAL(12, 2) NULL,
    MarkDown3    DECIMAL(12, 2) NULL,
    MarkDown4    DECIMAL(12, 2) NULL,
    MarkDown5    DECIMAL(12, 2) NULL,
    CONSTRAINT PK_FactStoreWeek PRIMARY KEY (StoreKey, DateKey)
);
GO

/* ---- populate ---- */
INSERT dw.DimStore (StoreKey, StoreType, SizeSqFt)
SELECT Store, [Type], Size FROM stg.Stores;

INSERT dw.DimDept (DeptKey)
SELECT DISTINCT Dept FROM stg.Train;

/* Kaggle flags four holiday weeks. Its "Christmas" week is the week after Christmas, so the two
   weeks before Christmas are named separately: that is where demand actually peaks. */
WITH weeks AS (
    SELECT DISTINCT [Date], IsHoliday FROM stg.Features
), named AS (
    SELECT w.[Date],
           CASE
               WHEN w.IsHoliday = 'TRUE' AND MONTH(w.[Date]) = 2  THEN 'Super Bowl'
               WHEN w.IsHoliday = 'TRUE' AND MONTH(w.[Date]) = 9  THEN 'Labor Day'
               WHEN w.IsHoliday = 'TRUE' AND MONTH(w.[Date]) = 11 THEN 'Thanksgiving'
               WHEN w.IsHoliday = 'TRUE' AND MONTH(w.[Date]) = 12 THEN 'Christmas (flagged)'
               WHEN MONTH(w.[Date]) = 12 AND DAY(w.[Date]) BETWEEN 21 AND 27 THEN 'Pre-Christmas'
               WHEN MONTH(w.[Date]) = 12 AND DAY(w.[Date]) BETWEEN 14 AND 20 THEN 'Pre-Christmas minus 1'
               ELSE ''
           END AS Holiday,
           CASE WHEN w.IsHoliday = 'TRUE' THEN 1 ELSE 0 END AS KaggleHolidayFlag
    FROM weeks AS w
)
INSERT dw.DimDate (DateKey, [Year], IsoWeek, [Month], MonthName, Holiday, KaggleHolidayFlag, InMarkdownPeriod)
SELECT [Date], YEAR([Date]), DATEPART(ISO_WEEK, [Date]), MONTH([Date]), DATENAME(MONTH, [Date]),
       Holiday, KaggleHolidayFlag,
       CASE WHEN [Date] >= '2011-11-11' THEN 1 ELSE 0 END
FROM named;

INSERT dw.FactSales (StoreKey, DeptKey, DateKey, WeeklySales)
SELECT Store, Dept, [Date], Weekly_Sales FROM stg.Train;

/* 'NA' becomes NULL; negative markdowns (a handful of data errors) are kept as recorded and clipped in the views. */
INSERT dw.FactStoreWeek (StoreKey, DateKey, TemperatureF, FuelPrice, CPI, Unemployment,
                         MarkDown1, MarkDown2, MarkDown3, MarkDown4, MarkDown5)
SELECT Store, [Date],
       TRY_CAST(NULLIF(Temperature, 'NA') AS DECIMAL(6, 2)),
       TRY_CAST(NULLIF(Fuel_Price, 'NA') AS DECIMAL(6, 3)),
       TRY_CAST(NULLIF(CPI, 'NA') AS DECIMAL(12, 7)),
       TRY_CAST(NULLIF(Unemployment, 'NA') AS DECIMAL(6, 3)),
       TRY_CAST(NULLIF(MarkDown1, 'NA') AS DECIMAL(12, 2)),
       TRY_CAST(NULLIF(MarkDown2, 'NA') AS DECIMAL(12, 2)),
       TRY_CAST(NULLIF(MarkDown3, 'NA') AS DECIMAL(12, 2)),
       TRY_CAST(NULLIF(MarkDown4, 'NA') AS DECIMAL(12, 2)),
       TRY_CAST(NULLIF(MarkDown5, 'NA') AS DECIMAL(12, 2))
FROM stg.Features
WHERE [Date] <= (SELECT MAX([Date]) FROM stg.Train);   -- features run past the sales history; keep the overlap

CREATE NONCLUSTERED COLUMNSTORE INDEX NCCI_FactSales ON dw.FactSales (StoreKey, DeptKey, DateKey, WeeklySales);
GO
