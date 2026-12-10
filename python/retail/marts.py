"""Build the tables the dashboard and workbook read, plus findings.json with the headline numbers.

Run from the repository root:  python -m python.retail.marts   (or: cd python && python -m retail.marts)
"""
from __future__ import annotations

import json

import pandas as pd

from .analysis import holiday_lift, holiday_lift_by_dept, markdown_effect, store_productivity, yoy_growth
from .data import MARKDOWNS, MARTS, load_raw, store_week


def build() -> dict:
    MARTS.mkdir(parents=True, exist_ok=True)
    train, _, _ = load_raw()
    sw = store_week()

    cols = ["Store", "Date", "Year", "Week", "Month", "Holiday", "KaggleHolidayFlag", "Type", "Size", "Sales",
            "ReturnRows", "Temperature", "Fuel_Price", "CPI", "Unemployment", *MARKDOWNS, "MarkDownTotal"]
    sw[cols].to_csv(MARTS / "store_week.csv", index=False, float_format="%.2f")

    dept_week = train.groupby(["Dept", "Date"], as_index=False).Weekly_Sales.sum().rename(columns={"Weekly_Sales": "Sales"})
    dept_week.to_csv(MARTS / "dept_week.csv", index=False, float_format="%.2f")

    end = train.Date.max()
    sd = train[train.Date > end - pd.Timedelta(weeks=52)].groupby(["Store", "Dept"], as_index=False).Weekly_Sales.sum()
    sd = sd.rename(columns={"Weekly_Sales": "Sales52w"}).merge(
        yoy_growth(train.rename(columns={"Weekly_Sales": "Sales"}).assign(Key=lambda d: d.Store * 1000 + d.Dept), "Key")
        .assign(Store=lambda d: d.Key // 1000, Dept=lambda d: d.Key % 1000).drop(columns="Key"),
        on=["Store", "Dept"], how="left")
    sd.to_csv(MARTS / "store_dept_52w.csv", index=False, float_format="%.4f")

    prod = store_productivity(sw)
    prod.to_csv(MARTS / "stores.csv", index=False, float_format="%.4f")
    lift = holiday_lift(sw)
    lift.to_csv(MARTS / "holiday_lift.csv", index=False, float_format="%.4f")
    holiday_lift_by_dept(train).to_csv(MARTS / "holiday_lift_dept.csv", index=False, float_format="%.4f")
    md = markdown_effect(sw)
    (MARTS / "markdown_effect.json").write_text(json.dumps(md, indent=2))

    by_type = prod.groupby("Type").SalesPerSqFt.median()
    chain = yoy_growth(sw.assign(All=1), "All").iloc[0]
    L = lift.set_index("Holiday").Lift
    findings = {
        "rows": int(len(train)), "stores": int(train.Store.nunique()), "departments": int(train.Dept.nunique()),
        "weeks": int(train.Date.nunique()), "first_week": str(train.Date.min().date()), "last_week": str(end.date()),
        "total_sales": float(train.Weekly_Sales.sum()), "return_rows": int((train.Weekly_Sales < 0).sum()),
        "sales_52w": float(prod.Sales52w.sum()),
        "per_sqft_median_by_type": {k: float(v) for k, v in by_type.items()},
        "per_sqft_best_store": int(prod.loc[prod.SalesPerSqFt.idxmax(), "Store"]),
        "per_sqft_worst_store": int(prod.loc[prod.SalesPerSqFt.idxmin(), "Store"]),
        "per_sqft_spread": float(prod.SalesPerSqFt.max() / prod.SalesPerSqFt.min()),
        "chain_yoy_growth": float(chain.YoYGrowth),
        "stores_shrinking": int((prod.YoYGrowth < 0).sum()),
        "worst_store_growth": float(prod.YoYGrowth.min()),
        "lift_pre_christmas": float(L["Pre-Christmas"]), "lift_thanksgiving": float(L["Thanksgiving"]),
        "lift_christmas_flagged": float(L["Christmas (flagged)"]), "lift_super_bowl": float(L["Super Bowl"]),
        "lift_labor_day": float(L["Labor Day"]),
        "markdown_elasticity": md["all_weeks"]["elasticity"],
        "markdown_low95": md["all_weeks"]["low95"], "markdown_high95": md["all_weeks"]["high95"],
    }
    (MARTS / "findings.json").write_text(json.dumps(findings, indent=2))
    return findings


if __name__ == "__main__":
    for k, v in build().items():
        print(f"{k:28} {v}")
