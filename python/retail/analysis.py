"""The four analyses behind the findings: store productivity, growth, holiday lift and markdown effect."""
from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from .data import HOLIDAY_DATES


def last_52_weeks(sw: pd.DataFrame) -> pd.DataFrame:
    end = sw.Date.max()
    return sw[sw.Date > end - pd.Timedelta(weeks=52)]


def store_productivity(sw: pd.DataFrame) -> pd.DataFrame:
    """Sales per square foot over the latest 52 weeks, with year-on-year growth for Jan-Oct."""
    p = (last_52_weeks(sw).groupby(["Store", "Type", "Size"], as_index=False).Sales.sum()
         .rename(columns={"Sales": "Sales52w"}))
    p["SalesPerSqFt"] = p.Sales52w / p.Size
    p["RankPerSqFt"] = p.SalesPerSqFt.rank(ascending=False, method="min").astype(int)
    p["TypeMedianPerSqFt"] = p.groupby("Type").SalesPerSqFt.transform("median")
    p["VsTypeMedian"] = p.SalesPerSqFt / p.TypeMedianPerSqFt - 1
    return p.merge(yoy_growth(sw, "Store"), on="Store")


def yoy_growth(df: pd.DataFrame, by: str, value: str = "Sales") -> pd.DataFrame:
    """Growth of 2012 (Jan to 26 Oct) against the same 43 weeks of 2011."""
    cur = df[(df.Date >= "2012-01-01")].groupby(by)[value].sum()
    prev = df[(df.Date >= "2011-01-01") & (df.Date <= "2011-10-28")].groupby(by)[value].sum()
    return pd.DataFrame({"SalesYTD2012": cur, "SalesYTD2011": prev, "YoYGrowth": (cur / prev - 1).where(prev > 0)}).reset_index()


def _baseline_weeks(date: pd.Timestamp, available: set) -> list:
    """Up to six weeks either side that are not holidays and not in the Thanksgiving-to-New-Year run."""
    weeks = [date + pd.Timedelta(weeks=k) for k in range(-6, 7) if k != 0]
    return [w for w in weeks if w in available and w not in HOLIDAY_DATES
            and not (w.month == 12 and w.day >= 10) and not (w.month == 11 and w.day >= 20)]


def holiday_lift(sw: pd.DataFrame) -> pd.DataFrame:
    """Lift of each holiday week against nearby normal weeks, per store, with a 95% interval across stores."""
    wide = sw.pivot_table(index="Store", columns="Date", values="Sales")
    available = set(wide.columns)
    per_store = []
    for date, name in HOLIDAY_DATES.items():
        if date not in available:
            continue
        base = _baseline_weeks(date, available)
        lift = wide[date] / wide[base].mean(axis=1) - 1
        per_store.append(pd.DataFrame({"Holiday": name, "Date": date, "Store": wide.index, "Lift": lift.values}))
    s = pd.concat(per_store)
    store_avg = s.groupby(["Holiday", "Store"]).Lift.mean()
    out = store_avg.groupby("Holiday").agg(Lift="mean", Sd="std", Stores="count", ShareOfStoresUp=lambda x: (x > 0).mean())
    out["Low95"] = out.Lift - 1.96 * out.Sd / np.sqrt(out.Stores)
    out["High95"] = out.Lift + 1.96 * out.Sd / np.sqrt(out.Stores)
    return out.drop(columns="Sd").reset_index().sort_values("Lift", ascending=False)


def holiday_lift_by_dept(train: pd.DataFrame) -> pd.DataFrame:
    """Chain-wide lift per department for Thanksgiving and the pre-Christmas week."""
    w = train.groupby(["Dept", "Date"]).Weekly_Sales.sum().unstack()
    available = set(w.columns)
    rows = []
    for name in ["Thanksgiving", "Pre-Christmas"]:
        dates = [d for d, n in HOLIDAY_DATES.items() if n == name and d in available]
        hol = w[dates].sum(axis=1)
        base = sum(w[_baseline_weeks(d, available)].mean(axis=1) for d in dates)
        rows.append(pd.DataFrame({"Dept": w.index, "Holiday": name, "HolidaySales": hol.values,
                                  "BaselineSales": base.values, "Lift": (hol / base - 1).values}))
    out = pd.concat(rows)
    return out[out.BaselineSales > 10_000]  # departments with almost no normal-week sales give meaningless ratios


def markdown_effect(sw: pd.DataFrame) -> dict:
    """Does markdown spend move a store's weekly sales? Store and week fixed effects, errors clustered by store."""
    m = sw[sw.MarkDownRecorded].copy()
    m["LogSales"] = np.log(m.Sales)
    m["LogMarkDown"] = np.log1p(m.MarkDownTotal.fillna(0) / 1000)
    results = {}
    for label, data in [("all_weeks", m), ("excluding_holiday_weeks", m[m.Holiday == ""])]:
        fit = smf.ols("LogSales ~ LogMarkDown + C(Store) + C(Date)", data).fit(
            cov_type="cluster", cov_kwds={"groups": data.Store})
        lo, hi = fit.conf_int().loc["LogMarkDown"]
        results[label] = {"elasticity": float(fit.params["LogMarkDown"]), "low95": float(lo), "high95": float(hi),
                          "p_value": float(fit.pvalues["LogMarkDown"]), "store_weeks": int(len(data))}
    results["weeks"] = int(m.Date.nunique())
    results["first_week"] = str(m.Date.min().date())
    results["median_markdown_per_store_week"] = float(m.MarkDownTotal.median())
    return results
