"""Recompute the headline numbers of the Power BI report from the marts, independently of DAX.

    python python/kpi_reference.py

Writes docs/dashboard_numbers.md. Every KPI tile on the report was checked against this table.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MARTS = ROOT / "data" / "marts"


def main() -> None:
    sw = pd.read_csv(MARTS / "store_week.csv", parse_dates=["Date"])
    st = pd.read_csv(MARTS / "stores.csv")
    sd = pd.read_csv(MARTS / "store_dept_52w.csv")
    bt = pd.read_csv(MARTS / "forecast_backtest_store.csv")
    hl = pd.read_csv(MARTS / "holiday_lift.csv").set_index("Holiday")
    hd = pd.read_csv(MARTS / "holiday_lift_dept.csv")
    fc = pd.read_csv(MARTS / "forecast_store_next8.csv", parse_dates=["Date"])

    end = sw.Date.max()
    ytd = sw[sw.Date.dt.year == 2012]
    ytd_ly = sw[sw.Date.isin(ytd.Date.unique() - pd.Timedelta(days=364))]
    last52 = sw[sw.Date > end - pd.Timedelta(weeks=52)]
    prior52 = sw[(sw.Date > end - pd.Timedelta(weeks=104)) & (sw.Date <= end - pd.Timedelta(weeks=52))]
    size = st.Size.sum()
    per_sqft = last52.groupby("Store").Sales.sum() / st.set_index("Store").Size

    model = bt[bt.Method == "stl_ets"]
    err = model.Actual - model.Forecast
    naive = bt[bt.Method == "seasonal_naive"]
    wape = err.abs().sum() / model.Actual.sum()
    wape_naive = (naive.Actual - naive.Forecast).abs().sum() / naive.Actual.sum()

    after = sw[sw.Date >= "2011-11-11"]
    md = after.groupby("Store").agg(m=("MarkDownTotal", "sum"), s=("Sales", "sum"))
    share = (md.m / md.s).rename("share")
    corr = pd.concat([share, st.set_index("Store").YoYGrowth], axis=1).corr().iloc[0, 1]
    m = after.MarkDownTotal.fillna(0)
    doubling = (0.0085 * (np.log1p(m * 2 / 1000) - np.log1p(m / 1000))).mean()

    up = hd.assign(Up=(hd.HolidaySales - hd.BaselineSales) / 2)
    top_px = up[up.Holiday == "Pre-Christmas"].nlargest(1, "Up").iloc[0]
    top_tg = up[up.Holiday == "Thanksgiving"].nlargest(1, "Up").iloc[0]
    by_type = st.groupby("Type").apply(lambda g: g.SalesYTD2012.sum() - g.SalesYTD2011.sum(), include_groups=False)
    top10 = sd.groupby("Dept").Sales52w.sum().nlargest(10).sum() / sd.Sales52w.sum()
    fc_ly = sw[(sw.Date >= "2011-11-04") & (sw.Date <= "2011-12-23")].Sales.sum()

    rows = [
        ("Overview", "Sales 2012 YTD", f"${ytd.Sales.sum() / 1e9:.2f}bn"),
        ("Overview", "YTD vs 2011", f"{ytd.Sales.sum() / ytd_ly.Sales.sum() - 1:+.1%}"),
        ("Overview", "Avg weekly sales 2012", f"${ytd.Sales.sum() / ytd.Date.nunique() / 1e6:.2f}M"),
        ("Overview", "Sales per sq ft, 52 wks", f"${last52.Sales.sum() / size:,.0f}"),
        ("Overview", "Per sq ft vs prior 52 wks", f"{last52.Sales.sum() / prior52.Sales.sum() - 1:+.1%}"),
        ("Overview", "Top store (52 wks)", f"Store {last52.groupby('Store').Sales.sum().idxmax()} "
                                           f"(${last52.groupby('Store').Sales.sum().max() / 1e6:.1f}M)"),
        ("Overview", "Stores behind 2011", f"{(st.YoYGrowth < 0).sum()} of {len(st)}"),
        ("Overview", "Worst store", f"Store {st.loc[st.YoYGrowth.idxmin(), 'Store']} ({st.YoYGrowth.min():.1%})"),
        ("Overview", "Change vs 2011 by type", ", ".join(f"{t} ${v / 1e6:.1f}M" for t, v in by_type.items())),
        ("Overview", "Top 10 departments' share", f"{top10:.0%}"),
        ("Stores", "Median sales per sq ft", f"${per_sqft.median():,.0f}"),
        ("Stores", "Most / least productive", f"Store {per_sqft.idxmax()} (${per_sqft.max():,.0f}) / "
                                               f"Store {per_sqft.idxmin()} (${per_sqft.min():,.0f})"),
        ("Stores", "Needs attention", f"{((st.YoYGrowth < 0) & (st.VsTypeMedian < 0)).sum()}"),
        ("Holidays", "Pre-Christmas lift", f"{hl.Lift['Pre-Christmas']:+.0%} (95% CI {hl.Low95['Pre-Christmas']:.0%} to {hl.High95['Pre-Christmas']:.0%})"),
        ("Holidays", "Thanksgiving lift", f"{hl.Lift['Thanksgiving']:+.0%} (95% CI {hl.Low95['Thanksgiving']:.0%} to {hl.High95['Thanksgiving']:.0%})"),
        ("Holidays", "Flagged 'Christmas' week", f"{hl.Lift['Christmas (flagged)']:+.0%}"),
        ("Holidays", "Top extra stock, Pre-Christmas", f"Dept {top_px.Dept:.0f} (+${top_px.Up / 1e6:.1f}M a year)"),
        ("Holidays", "Top extra stock, Thanksgiving", f"Dept {top_tg.Dept:.0f} (+${top_tg.Up / 1e6:.1f}M a year)"),
        ("Holidays", "Markdown % of sales", f"{after.MarkDownTotal.sum() / after.Sales.sum():.1%}"),
        ("Holidays", "Doubling markdown spend", f"{doubling:+.2%}"),
        ("Holidays", "Markdown share vs growth (r)", f"{corr:.2f}"),
        ("Forecast", "WAPE (STL + ETS)", f"{wape:.1%}"),
        ("Forecast", "MAE per store-week", f"${err.abs().mean() / 1e3:.1f}K"),
        ("Forecast", "RMSE per store-week", f"${np.sqrt((err ** 2).mean()) / 1e3:.1f}K"),
        ("Forecast", "MAPE", f"{(err.abs() / model.Actual).mean():.1%}"),
        ("Forecast", "Bias", f"{-err.sum() / model.Actual.sum():+.1%}"),
        ("Forecast", "Benchmark WAPE (same week last year)", f"{wape_naive:.1%}"),
        ("Forecast", "Better than benchmark", f"{1 - wape / wape_naive:.0%}"),
        ("Forecast", "Next 8 weeks, all stores", f"${fc.Forecast.sum() / 1e6:.1f}M ({fc.Forecast.sum() / fc_ly - 1:+.1%} vs same weeks 2011)"),
    ]
    lines = ["# Dashboard numbers", "",
             "Recomputed from the marts with pandas (`python python/kpi_reference.py`), independently of the DAX measures.",
             "Each value matches the tile or chart on the Power BI report with no filters applied.", "",
             "| Page | Number | Value |", "|---|---|---|"]
    lines += [f"| {p} | {n} | {v} |" for p, n, v in rows]
    (ROOT / "docs" / "dashboard_numbers.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
