# Data model and flow

## How the data moves

```mermaid
flowchart LR
    K[Kaggle files<br/>train, features, stores] --> P[prepare.py<br/>hash check, line endings]
    P --> S[(SQL Server<br/>stg → dw → rpt)]
    P --> Y[Python analysis<br/>marts + findings]
    Y --> M[data/marts CSV]
    M --> R[R forecasting<br/>back-test, next 8 weeks]
    R --> M
    S -. reconciled in CI .-> M
    M --> PBI[Power BI<br/>Retail.pbip]
    M --> X[Excel<br/>Power Query]
```

## SQL Server warehouse (dw schema)

```mermaid
erDiagram
    DimStore ||--o{ FactSales : "StoreKey"
    DimDept  ||--o{ FactSales : "DeptKey"
    DimDate  ||--o{ FactSales : "DateKey"
    DimStore ||--o{ FactStoreWeek : "StoreKey"
    DimDate  ||--o{ FactStoreWeek : "DateKey"

    DimStore {
        int StoreKey PK
        char StoreType
        int SizeSqFt
        varchar SizeBand "computed"
    }
    DimDept {
        int DeptKey PK
    }
    DimDate {
        date DateKey PK "week ending Friday"
        smallint Year
        tinyint IsoWeek
        varchar Holiday "Pre-Christmas, Thanksgiving, ..."
        bit KaggleHolidayFlag
        bit InMarkdownPeriod
    }
    FactSales {
        int StoreKey FK
        int DeptKey FK
        date DateKey FK
        decimal WeeklySales
        bit IsReturn "computed"
    }
    FactStoreWeek {
        int StoreKey FK
        date DateKey FK
        decimal TemperatureF
        decimal FuelPrice
        decimal CPI
        decimal Unemployment
        decimal MarkDown1_5
    }
```

`FactSales` has 421,570 rows (store × department × week) with a clustered primary key and a nonclustered columnstore index. `rpt` views (store-week, productivity, department mix, holiday lift) and stored procedures (store scorecard, top departments, refresh findings) sit on top; `qa.usp_RunChecks` stops the build if row counts, totals or keys drift.

## Power BI model

Star schema in `powerbi/Retail.SemanticModel`: `Stores`, `Depts` and `Dates` filter the store-week, store-department, department-week, forecast and back-test tables. All 27 measures live in one `_Measures` table, each with a description and display folder. `Markdown Change` is a what-if parameter table.
