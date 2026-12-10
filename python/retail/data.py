"""Load the original Walmart files and build the weekly tables every other module uses."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
MARTS = ROOT / "data" / "marts"
MARKDOWNS = [f"MarkDown{i}" for i in range(1, 6)]

# Week-ending Fridays. Kaggle flags four holiday weeks; the flagged "Christmas" week is the week
# after Christmas, so the two weeks before it are tagged separately to show where demand really peaks.
HOLIDAYS = {
    "2010-02-12": "Super Bowl", "2011-02-11": "Super Bowl", "2012-02-10": "Super Bowl",
    "2010-09-10": "Labor Day", "2011-09-09": "Labor Day", "2012-09-07": "Labor Day",
    "2010-11-26": "Thanksgiving", "2011-11-25": "Thanksgiving",
    "2010-12-31": "Christmas (flagged)", "2011-12-30": "Christmas (flagged)",
    "2010-12-24": "Pre-Christmas", "2011-12-23": "Pre-Christmas",
    "2010-12-17": "Pre-Christmas minus 1", "2011-12-16": "Pre-Christmas minus 1",
}
HOLIDAY_DATES = {pd.Timestamp(d): name for d, name in HOLIDAYS.items()}


def _read(name: str, **kwargs) -> pd.DataFrame:
    path = RAW / name
    if not path.exists():
        raise FileNotFoundError(f"{path} is missing. See data/README.md for how to download the Kaggle files.")
    return pd.read_csv(path, **kwargs)


def load_raw() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """train (store x dept x week), features (store x week), stores (45 rows)."""
    train = _read("train.csv", parse_dates=["Date"])
    features = _read("features.csv", parse_dates=["Date"], na_values=["NA"])
    stores = _read("stores.csv")  # the Kaggle file uses old Mac line endings; pandas reads both
    return train, features, stores


def calendar(dates: pd.Series) -> pd.DataFrame:
    """One row per week ending date with year, ISO week and holiday name."""
    d = pd.DataFrame({"Date": sorted(pd.Series(dates).unique())})
    d["Year"] = d.Date.dt.year
    d["Week"] = d.Date.dt.isocalendar().week.astype(int)
    d["Month"] = d.Date.dt.month
    d["Holiday"] = d.Date.map(HOLIDAY_DATES).fillna("")
    d["KaggleHolidayFlag"] = d.Holiday.isin(["Super Bowl", "Labor Day", "Thanksgiving", "Christmas (flagged)"])
    return d


def store_week() -> pd.DataFrame:
    """Store x week: sales, returns, store attributes, economy and markdowns (markdowns exist from Nov 2011)."""
    train, features, stores = load_raw()
    sales = (train.assign(ReturnRows=train.Weekly_Sales < 0)
             .groupby(["Store", "Date"], as_index=False)
             .agg(Sales=("Weekly_Sales", "sum"), Departments=("Dept", "nunique"), ReturnRows=("ReturnRows", "sum")))
    out = (sales.merge(features.drop(columns="IsHoliday"), on=["Store", "Date"], how="left")
                .merge(stores, on="Store").merge(calendar(sales.Date), on="Date"))
    md = out[MARKDOWNS].clip(lower=0)
    out["MarkDownTotal"] = md.sum(axis=1, min_count=1)
    out["MarkDownRecorded"] = out.Date >= pd.Timestamp("2011-11-11")
    return out
