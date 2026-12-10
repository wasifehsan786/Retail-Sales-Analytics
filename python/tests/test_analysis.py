import json

import pandas as pd
import pytest

from retail.analysis import _baseline_weeks, holiday_lift
from retail.data import HOLIDAY_DATES, MARTS, RAW, calendar

HAVE_RAW = (RAW / "train.csv").exists()


def test_flagged_christmas_is_the_week_after_christmas():
    cal = calendar(pd.Series(pd.to_datetime(["2010-12-24", "2010-12-31"])))
    flagged = cal[cal.KaggleHolidayFlag]
    assert list(flagged.Date.dt.strftime("%m-%d")) == ["12-31"]
    assert cal.set_index("Date").Holiday[pd.Timestamp("2010-12-24")] == "Pre-Christmas"


def test_baseline_weeks_skip_holidays_and_the_december_run():
    weeks = set(pd.date_range("2011-10-07", "2012-02-24", freq="W-FRI"))
    base = _baseline_weeks(pd.Timestamp("2011-11-25"), weeks)
    assert base and all(w not in HOLIDAY_DATES for w in base)
    assert not any((w.month == 12 and w.day >= 10) or (w.month == 11 and w.day >= 20) for w in base)


def test_holiday_lift_on_a_toy_store():
    dates = pd.date_range("2011-10-07", "2012-01-27", freq="W-FRI")
    sales = [100.0] * len(dates)
    sw = pd.DataFrame({"Store": 1, "Date": dates, "Sales": sales})
    sw.loc[sw.Date == "2011-11-25", "Sales"] = 150.0
    lift = holiday_lift(sw).set_index("Holiday").Lift
    assert lift["Thanksgiving"] == pytest.approx(0.5)


@pytest.mark.skipif(not HAVE_RAW, reason="Kaggle files not downloaded")
def test_marts_reconcile_with_raw():
    train = pd.read_csv(RAW / "train.csv")
    store_week = pd.read_csv(MARTS / "store_week.csv")
    dept_week = pd.read_csv(MARTS / "dept_week.csv")
    total = train.Weekly_Sales.sum()
    assert store_week.Sales.sum() == pytest.approx(total, rel=1e-9)
    assert dept_week.Sales.sum() == pytest.approx(total, rel=1e-9)
    assert len(store_week) == 45 * 143


def test_headline_numbers():
    f = json.loads((MARTS / "findings.json").read_text())
    assert f["rows"] == 421570 and f["stores"] == 45 and f["weeks"] == 143
    assert f["total_sales"] == pytest.approx(6_737_218_987, rel=1e-6)
    assert f["lift_pre_christmas"] > f["lift_thanksgiving"] > 0.3
    assert f["lift_christmas_flagged"] < 0
    assert f["markdown_low95"] < 0 < f["markdown_high95"]  # no measurable markdown effect
    assert f["per_sqft_median_by_type"]["C"] > f["per_sqft_median_by_type"]["A"]
