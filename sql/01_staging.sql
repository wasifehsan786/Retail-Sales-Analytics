/* Staging tables mirror the three Kaggle files column for column.
   Markdown columns arrive as text because the file writes missing values as 'NA'. */
USE RetailSales;
GO
DROP TABLE IF EXISTS stg.Train, stg.Features, stg.Stores;
GO
CREATE TABLE stg.Train (
    Store        INT            NOT NULL,
    Dept         INT            NOT NULL,
    [Date]       DATE           NOT NULL,
    Weekly_Sales DECIMAL(12, 2) NOT NULL,
    IsHoliday    VARCHAR(5)     NOT NULL
);
CREATE TABLE stg.Features (
    Store        INT          NOT NULL,
    [Date]       DATE         NOT NULL,
    Temperature  VARCHAR(20)  NULL,
    Fuel_Price   VARCHAR(20)  NULL,
    MarkDown1    VARCHAR(20)  NULL,
    MarkDown2    VARCHAR(20)  NULL,
    MarkDown3    VARCHAR(20)  NULL,
    MarkDown4    VARCHAR(20)  NULL,
    MarkDown5    VARCHAR(20)  NULL,
    CPI          VARCHAR(20)  NULL,
    Unemployment VARCHAR(20)  NULL,
    IsHoliday    VARCHAR(5)   NOT NULL
);
CREATE TABLE stg.Stores (
    Store INT     NOT NULL,
    [Type] CHAR(1) NOT NULL,
    Size  INT     NOT NULL
);
GO
