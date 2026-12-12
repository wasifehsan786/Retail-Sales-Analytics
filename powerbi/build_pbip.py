"""Generate the Power BI project (PBIP: TMDL semantic model + PBIR report) from the marts.

    python powerbi/build_pbip.py

Writes powerbi/Retail.pbip, powerbi/Retail.SemanticModel and powerbi/Retail.Report.
The model reads the CSV marts from this repository on GitHub, so it refreshes on any machine;
change the MartsUrl parameter to a local folder URL if you prefer.

Report pages: Overview, Stores, Holidays & Markdowns, Forecast, Store Report (also the
drill-through target), plus a hidden store tooltip page.
"""
from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODEL = HERE / "Retail.SemanticModel"
REPORT = HERE / "Retail.Report"
MARTS_URL = "https://raw.githubusercontent.com/wasifehsan786/Retail-Sales-Analytics/main/data/marts/"
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric"

# ============================================================== design system
# one meaning per colour, used the same way on every page
HEADER = "#0E1013"     # header band
INK = "#ECE8E1"        # main text (warm white)
MUTED = "#9BA1AB"      # secondary text
SOFT = "#C9A35A"       # gold text on the header band
GRID = "#343A44"       # borders, gridlines
BG = "#16191E"         # page canvas (charcoal)
CARD = "#21252C"       # panels
CARD_ALT = "#262B33"   # alternate table rows
ACTUAL = "#F0A132"     # actual sales (amber)
LY = "#6E7682"         # last year / comparison
FCST = "#3FB6C6"       # forecast (teal)
BAND = "#2C7A85"       # forecast range
POS = "#56C288"        # better
NEG = "#EE6B5E"        # worse
NEUTRAL = "#5D6470"    # other categories
TYPE_A, TYPE_B, TYPE_C = "#F0A132", "#C0662B", "#8E9AAF"   # store types: amber, copper, slate
HEAT_LO, HEAT_HI = "#9A3F37", "#D7962C"
FONT, SEMI = "Segoe UI", "Segoe UI Semibold"

W, H = 1280, 720
M, G = 24, 12          # outer margin, gutter
HEADER_H = 56
FILTER_Y, FILTER_H = 60, 54
KPI_Y, KPI_H = 120, 90
ROW1_Y = 222
ROW1_H = 226
ROW2_Y = ROW1_Y + ROW1_H + G
BOTTOM = H - 16


def uid(name: str) -> str:
    return uuid.uuid5(uuid.NAMESPACE_URL, "retail-pbip-v2/" + name).hex[:20]


def lineage(name: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "retail-lineage/" + name))


# ============================================================== semantic model (TMDL)
# table: (csv file, [(column, tmdl type, format, summarize)], extra M steps, extra columns)
TABLES = {
    "StoreWeek": ("store_week.csv", [
        ("Store", "int64", "0", "none"), ("Date", "dateTime", "dd mmm yyyy", "none"), ("Year", "int64", "0", "none"),
        ("Week", "int64", "0", "none"), ("Month", "int64", "0", "none"), ("Holiday", "string", None, "none"),
        ("KaggleHolidayFlag", "boolean", None, "none"), ("Type", "string", None, "none"), ("Size", "int64", "#,0", "none"),
        ("Sales", "double", "$#,0", "sum"), ("ReturnRows", "int64", "0", "sum"), ("Temperature", "double", "0.0", "average"),
        ("Fuel_Price", "double", "0.00", "average"), ("CPI", "double", "0.0", "average"), ("Unemployment", "double", "0.0", "average"),
        ("MarkDown1", "double", "$#,0", "sum"), ("MarkDown2", "double", "$#,0", "sum"), ("MarkDown3", "double", "$#,0", "sum"),
        ("MarkDown4", "double", "$#,0", "sum"), ("MarkDown5", "double", "$#,0", "sum"), ("MarkDownTotal", "double", "$#,0", "sum")]),
    "Stores": ("stores.csv", [
        ("Store", "int64", "0", "none"), ("Type", "string", None, "none"), ("Size", "int64", "#,0", "sum"),
        ("Sales52w", "double", "$#,0", "sum"), ("SalesPerSqFt", "double", "$#,0", "average"), ("RankPerSqFt", "int64", "0", "none"),
        ("TypeMedianPerSqFt", "double", "$#,0", "average"), ("VsTypeMedian", "double", "0.0%", "average"),
        ("SalesYTD2012", "double", "$#,0", "sum"), ("SalesYTD2011", "double", "$#,0", "sum"), ("YoYGrowth", "double", "0.0%", "average")]),
    "StoreDept": ("store_dept_52w.csv", [
        ("Store", "int64", "0", "none"), ("Dept", "int64", "0", "none"), ("Sales52w", "double", "$#,0", "sum"),
        ("SalesYTD2012", "double", "$#,0", "sum"), ("SalesYTD2011", "double", "$#,0", "sum"), ("YoYGrowth", "double", "0.0%", "average")]),
    "DeptWeek": ("dept_week.csv", [("Dept", "int64", "0", "none"), ("Date", "dateTime", "dd mmm yyyy", "none"), ("Sales", "double", "$#,0", "sum")]),
    "HolidayLift": ("holiday_lift.csv", [
        ("Holiday", "string", None, "none"), ("Lift", "double", "0%", "average"), ("Stores", "int64", "0", "none"),
        ("ShareOfStoresUp", "double", "0%", "average"), ("Low95", "double", "0%", "average"), ("High95", "double", "0%", "average")]),
    "HolidayDept": ("holiday_lift_dept.csv", [
        ("Dept", "int64", "0", "none"), ("Holiday", "string", None, "none"), ("HolidaySales", "double", "$#,0", "sum"),
        ("BaselineSales", "double", "$#,0", "sum"), ("Lift", "double", "0%", "average")]),
    "StoreForecast": ("forecast_store_next8.csv", [
        ("Store", "int64", "0", "none"), ("Date", "dateTime", "dd mmm yyyy", "none"), ("Forecast", "double", "$#,0", "sum"),
        ("Lo80", "double", "$#,0", "sum"), ("Hi80", "double", "$#,0", "sum"), ("Lo95", "double", "$#,0", "sum"),
        ("Hi95", "double", "$#,0", "sum"), ("Method", "string", None, "none")]),
    "Backtest": ("forecast_backtest_store.csv", [
        ("Level", "string", None, "none"), ("Origin", "dateTime", "dd mmm yyyy", "none"), ("Method", "string", None, "none"),
        ("Date", "dateTime", "dd mmm yyyy", "none"), ("Actual", "double", "$#,0", "sum"), ("Forecast", "double", "$#,0", "sum"),
        ("Store", "int64", "0", "none")]),
}

METHOD_NAMES = ('[naive = "Last week", seasonal_naive = "Same week last year", seasonal_naive_adjusted = "Last year, level-adjusted", '
                'arima_fourier_holidays = "ARIMA + holidays", stl_ets = "STL + ETS (chosen)"]')

# extra columns added in Power Query: table -> [(column, tmdl type, format, M step expression, sort by)]
EXTRA = {
    "Stores": [
        ("Store Label", "string", None, 'Table.AddColumn(#, "Store Label", each "Store " & Text.From([Store]), type text)', "Store"),
        ("Status", "string", None, 'Table.AddColumn(#, "Status", each if [YoYGrowth] < 0 and [VsTypeMedian] < 0 then "Needs attention" '
                                   'else if [YoYGrowth] < 0 then "Declining" else "Growing", type text)', None),
    ],
    "Backtest": [
        ("Method Name", "string", None, f'Table.AddColumn(#, "Method Name", each Record.FieldOrDefault({METHOD_NAMES}, [Method], [Method]), type text)', None),
        ("Weeks Ahead", "int64", "0", 'Table.AddColumn(#, "Weeks Ahead", each Number.IntegerDivide(Duration.Days([Date] - [Origin]), 7), Int64.Type)', None),
        ("Test Period", "string", None, 'Table.AddColumn(#, "Test Period", each Date.ToText(Date.AddDays([Origin], 7), "d MMM", "en-US") & " – " '
                                        '& Date.ToText(Date.AddDays([Origin], 56), "d MMM", "en-US"), type text)', "Origin"),
    ],
}

M_TYPES = {"int64": "Int64.Type", "double": "type number", "string": "type text", "dateTime": "type date", "boolean": "type logical"}

YTD = 'FILTER ( ALL ( Dates ), Dates[Year] = 2012 && Dates[Period] = "Actual" )'
LAST52 = 'FILTER ( ALL ( Dates ), Dates[Window] = "Last 52 weeks" )'
PRIOR52 = 'FILTER ( ALL ( Dates ), Dates[Date] > DATE ( 2010, 10, 29 ) && Dates[Date] <= DATE ( 2011, 10, 28 ) )'
MODEL_M = 'Backtest[Method] = "stl_ets"'
PCT = "+0.0%;-0.0%;0.0%"


def arrow(expr, fmt="0.0%", suffix=""):
    """DAX text: ▲ 2.6% suffix / ▼ 1.2% suffix."""
    return (f'VAR d = {expr} RETURN IF ( ISBLANK ( d ), BLANK (), IF ( d >= 0, "▲ ", "▼ " ) & FORMAT ( ABS ( d ), "{fmt}" ) & "{suffix}" )')


def sign_colour(expr, good_when_up=True):
    up, down = (POS, NEG) if good_when_up else (NEG, POS)
    return f'VAR d = {expr} RETURN IF ( ISBLANK ( d ), "{MUTED}", IF ( d >= 0, "{up}", "{down}" ) )'


MEASURES = [  # (name, DAX, format, folder, description)
    # ---- sales
    ("Sales", "SUM ( StoreWeek[Sales] )", "$#,0", "1 Sales", "Weekly sales in the current filter, returns included."),
    ("Sales LY", "VAR LastYearWeeks = VALUES ( Dates[DateLY] ) RETURN CALCULATE ( [Sales], TREATAS ( LastYearWeeks, Dates[Date] ) )",
     "$#,0", "1 Sales", "Sales of the same weeks one year (52 weeks) earlier."),
    ("Sales YoY %", "DIVIDE ( [Sales] - [Sales LY], [Sales LY] )", PCT, "1 Sales", "Change against the same weeks last year."),
    ("Sales YTD", f"CALCULATE ( [Sales], {YTD} )", "$#,0", "1 Sales", "Sales from 6 Jan to 26 Oct 2012 (43 weeks)."),
    ("KPI Sales YTD", 'FORMAT ( [Sales YTD] / 1e9, "$0.00" ) & " billion"', None, "7 KPI text", "2012 year-to-date sales in billions."),
    ("KPI Sales 52w", 'VAR v = [Sales 52w] RETURN IF ( v >= 1e9, FORMAT ( v / 1e9, "$0.00" ) & " billion", FORMAT ( v / 1e6, "$0.0" ) & "M" )', None, "7 KPI text", "Last 52 weeks' sales, short form."),
    ("Sales YTD LY", f"CALCULATE ( [Sales LY], {YTD} )", "$#,0", "1 Sales", "The same 43 weeks of 2011."),
    ("Sales YTD YoY %", "DIVIDE ( [Sales YTD] - [Sales YTD LY], [Sales YTD LY] )", PCT, "1 Sales", "2012 year to date against the same weeks of 2011."),
    ("Weeks YTD", f"CALCULATE ( COUNTROWS ( Dates ), {YTD} )", "0", "1 Sales", "Weeks in 2012 with actual data."),
    ("Avg Weekly Sales YTD", "DIVIDE ( [Sales YTD], [Weeks YTD] )", "$#,0", "1 Sales", "Average weekly sales in 2012 so far."),
    ("Avg Weekly Sales", "AVERAGEX ( VALUES ( Dates[Date] ), [Sales] )", "$#,0.0,,\\M", "1 Sales", "Average weekly sales in the selection."),
    ("Avg Weekly Sales $M", "DIVIDE ( [Avg Weekly Sales], 1e6 )", "#,0.0", "1 Sales", "Average weekly sales in $ millions."),
    ("Sales 52w $M", "DIVIDE ( [Sales 52w], 1e6 )", "\\$#,0.0\\M", "1 Sales", "Last 52 weeks' sales in $ millions."),
    ("Sales 52w", f"CALCULATE ( [Sales], {LAST52} )", "$#,0", "1 Sales", "Sales in the 52 weeks to 26 Oct 2012."),
    ("Sales Prior 52w", f"CALCULATE ( [Sales], {PRIOR52} )", "$#,0", "1 Sales", "Sales in the 52 weeks before that."),
    ("Sales Change vs 2011", "SUM ( StoreDept[SalesYTD2012] ) - SUM ( StoreDept[SalesYTD2011] )", "$#,0", "1 Sales",
     "Jan-Oct 2012 sales minus the same weeks of 2011."),
    ("Selection", 'VAR Stores_ = COUNTROWS ( VALUES ( Stores[Store] ) ) RETURN '
                  'IF ( Stores_ = 1, "Store " & SELECTEDVALUE ( Stores[Store] ), '
                  'IF ( ISFILTERED ( Stores[Type] ) && HASONEVALUE ( Stores[Type] ), "Type " & SELECTEDVALUE ( Stores[Type] ) & " stores (" & Stores_ & ")", '
                  'IF ( Stores_ = 45, "all 45 stores", Stores_ & " stores" ) ) )', None, "9 Labels", "What the filters currently show."),
    # ---- stores
    ("Store Count", "COUNTROWS ( Stores )", "0", "2 Stores", "Stores in the selection."),
    ("Store Size", "SUM ( Stores[Size] )", "#,0", "2 Stores", "Selling space in square feet."),
    ("Sales per Sq Ft", "DIVIDE ( [Sales 52w], [Store Size] )", "$#,0", "2 Stores", "Last 52 weeks' sales per square foot."),
    ("Sales per Sq Ft Prior", "DIVIDE ( [Sales Prior 52w], [Store Size] )", "$#,0", "2 Stores", "The 52 weeks before, per square foot."),
    ("Sales per Sq Ft YoY %", "DIVIDE ( [Sales per Sq Ft], [Sales per Sq Ft Prior] ) - 1", PCT, "2 Stores", "Against the previous 52 weeks."),
    ("Median Sales per Sq Ft", "MEDIANX ( Stores, [Sales per Sq Ft] )", "$#,0", "2 Stores", "Median store in the selection."),
    ("Vs Type Median", "DIVIDE ( [Sales per Sq Ft], AVERAGE ( Stores[TypeMedianPerSqFt] ) ) - 1", "+0%;-0%;0%", "2 Stores",
     "Sales per sq ft against the median store of the same type."),
    ("Store YoY", "DIVIDE ( SUM ( Stores[SalesYTD2012] ), SUM ( Stores[SalesYTD2011] ) ) - 1", PCT, "2 Stores",
     "Jan-Oct 2012 against the same weeks of 2011."),
    ("Stores Behind", "COUNTROWS ( FILTER ( Stores, Stores[YoYGrowth] < 0 ) )", "0", "2 Stores", "Stores selling less than in 2011."),
    ("Stores Growing", "COUNTROWS ( FILTER ( Stores, Stores[YoYGrowth] >= 0 ) )", "0", "2 Stores", "Stores selling more than in 2011."),
    ("Stores Needing Attention", 'COUNTROWS ( FILTER ( Stores, Stores[Status] = "Needs attention" ) ) + 0', "0", "2 Stores",
     "Behind 2011 and below the median sales per sq ft of their type."),
    ("Rank per Sq Ft", "IF ( HASONEVALUE ( Stores[Store] ), RANKX ( ALLSELECTED ( Stores ), [Sales per Sq Ft] ) )", "0", "2 Stores",
     "Rank by sales per sq ft within the selection."),
    ("Store Type", "SELECTEDVALUE ( Stores[Type] )", None, "2 Stores", "Store type."),
    ("Status Label", 'VAR s = SELECTEDVALUE ( Stores[Status] ) RETURN IF ( NOT ISBLANK ( s ), "● " & s )', None, "2 Stores", "Store status."),
    ("Status Colour", f'SWITCH ( SELECTEDVALUE ( Stores[Status] ), "Needs attention", "{NEG}", "Declining", "{FCST}", "{POS}" )',
     None, "8 Colours", "Status colour."),
    # ---- KPI tiles: text
    ("KPI YTD Delta", arrow("[Sales YTD YoY %]", suffix=" vs 2011"), None, "7 KPI text", "Year-to-date change."),
    ("KPI YTD Colour", sign_colour("[Sales YTD YoY %]"), None, "8 Colours", ""),
    ("KPI Sq Ft Delta", arrow("[Sales per Sq Ft YoY %]", suffix=" vs prior 52 wks"), None, "7 KPI text", ""),
    ("KPI Sq Ft Colour", sign_colour("[Sales per Sq Ft YoY %]"), None, "8 Colours", ""),
    ("KPI Top Store", 'VAR t = TOPN ( 1, VALUES ( Stores[Store] ), [Sales 52w], DESC ) RETURN "Store " & MAXX ( t, Stores[Store] )',
     None, "7 KPI text", "Store with the highest sales in the last 52 weeks."),
    ("KPI Top Store Detail", 'VAR t = TOPN ( 1, VALUES ( Stores[Store] ), [Sales 52w], DESC ) '
                             'RETURN FORMAT ( MAXX ( t, [Sales 52w] ) / 1e6, "$0.0" ) & "M in 52 wks"', None, "7 KPI text", ""),
    ("KPI Behind", '[Stores Behind] & " of " & [Store Count]', None, "7 KPI text", "Stores behind 2011."),
    ("KPI Behind Detail", 'VAR t = TOPN ( 1, Stores, Stores[YoYGrowth], ASC ) RETURN IF ( MINX ( t, Stores[YoYGrowth] ) < 0, '
                          '"Worst: Store " & MAXX ( t, Stores[Store] ) & " " & FORMAT ( MINX ( t, Stores[YoYGrowth] ), "0.0%" ), "None behind" )',
     None, "7 KPI text", ""),
    ("KPI Best Sq Ft", 'VAR t = TOPN ( 1, VALUES ( Stores[Store] ), [Sales per Sq Ft], DESC ) RETURN "Store " & MAXX ( t, Stores[Store] )', None, "7 KPI text", ""),
    ("KPI Best Sq Ft Detail", 'VAR t = TOPN ( 1, VALUES ( Stores[Store] ), [Sales per Sq Ft], DESC ) RETURN FORMAT ( MAXX ( t, [Sales per Sq Ft] ), "$#,0" ) & " per sq ft"', None, "7 KPI text", ""),
    ("KPI Low Sq Ft", 'VAR t = TOPN ( 1, VALUES ( Stores[Store] ), [Sales per Sq Ft], ASC ) RETURN "Store " & MAXX ( t, Stores[Store] )', None, "7 KPI text", ""),
    ("KPI Low Sq Ft Detail", 'VAR t = TOPN ( 1, VALUES ( Stores[Store] ), [Sales per Sq Ft], ASC ) RETURN FORMAT ( MAXX ( t, [Sales per Sq Ft] ), "$#,0" ) & " per sq ft"', None, "7 KPI text", ""),
    ("KPI Growing", '[Stores Growing] & " / " & [Stores Behind]', None, "7 KPI text", "Stores growing / behind 2011."),
    ("KPI Spread", 'VAR hi = MAXX ( Stores, [Sales per Sq Ft] ) VAR lo = MINX ( Stores, [Sales per Sq Ft] ) RETURN "Best is " & FORMAT ( DIVIDE ( hi, lo ), "0.0" ) & "× the lowest"', None, "7 KPI text", ""),
    ("KPI Attention Detail", '"Behind 2011 & below type"', None, "7 KPI text", ""),
    ("KPI Median Detail", '"Median store, last 52 wks"', None, "7 KPI text", ""),
    ("KPI Count Detail", '"Feb 2010 – Oct 2012"', None, "7 KPI text", ""),
    ("KPI Growing Detail", '"Growing / behind 2011"', None, "7 KPI text", ""),
    # ---- departments
    ("Dept Sales 52w", "SUM ( StoreDept[Sales52w] )", "$#,0", "3 Departments", "Department sales, last 52 weeks."),
    ("Dept Share", "DIVIDE ( [Dept Sales 52w], CALCULATE ( [Dept Sales 52w], ALLSELECTED ( Depts ) ) )", "0.0%", "3 Departments", "Share of sales."),
    ("Dept Top 8 Sales", "VAR r = RANKX ( ALLSELECTED ( Depts ), [Dept Sales 52w] ) RETURN IF ( r <= 8, [Dept Sales 52w] )", "$#,0",
     "3 Departments", "Sales of the eight biggest departments in the selection."),
    ("Dept Top 8 Share", "VAR t = TOPN ( 8, ALLSELECTED ( Depts ), [Dept Sales 52w], DESC ) RETURN DIVIDE ( SUMX ( t, [Dept Sales 52w] ), CALCULATE ( [Dept Sales 52w], ALLSELECTED ( Depts ) ) )",
     "0%", "3 Departments", "Share of sales made by the eight biggest departments."),
    ("Dept Movers", "VAR ch = [Sales Change vs 2011] VAR t = FILTER ( ALLSELECTED ( Depts ), NOT ISBLANK ( [Sales Change vs 2011] ) ) "
                    "VAR up = RANKX ( t, [Sales Change vs 2011], , DESC ) VAR down = RANKX ( t, [Sales Change vs 2011], , ASC ) "
                    "RETURN IF ( NOT ISBLANK ( ch ) && ( up <= 5 || down <= 5 ), ch )", "$#,0", "3 Departments",
     "The five departments that gained most and the five that lost most against 2011 (Jan-Oct)."),
    ("Dept Movers Colour", sign_colour("[Sales Change vs 2011]"), None, "8 Colours", ""),
    ("Dept Weekly Avg", "AVERAGEX ( VALUES ( Dates[Date] ), CALCULATE ( SUM ( DeptWeek[Sales] ) ) )", "$#,0", "3 Departments", "Average weekly department sales."),
    ("Seasonal Index", "VAR r = RANKX ( ALL ( Depts ), CALCULATE ( SUM ( DeptWeek[Sales] ), ALL ( Dates ) ) ) "
                       "VAR base = CALCULATE ( [Dept Weekly Avg], ALL ( Dates ) ) RETURN IF ( r <= 8, DIVIDE ( [Dept Weekly Avg], base ) - 1 )",
     "+0%;-0%;0%", "3 Departments", "Average week in the month against the department's average week (eight biggest departments, Feb 2010 - Oct 2012)."),
    # ---- holidays and markdowns
    ("Holiday Lift", "AVERAGE ( HolidayLift[Lift] )", "+0%;-0%;0%", "4 Holidays", "Average store's sales in the holiday week against nearby normal weeks."),
    ("Lift Low 95", "AVERAGE ( HolidayLift[Low95] )", "+0%;-0%;0%", "4 Holidays", "Lower end of the 95% interval."),
    ("Lift High 95", "AVERAGE ( HolidayLift[High95] )", "+0%;-0%;0%", "4 Holidays", "Upper end of the 95% interval."),
    ("Stores Up Share", "AVERAGE ( HolidayLift[ShareOfStoresUp] )", "0%", "4 Holidays", "Share of stores that sold more than normal."),
    ("Holiday Lift Colour", sign_colour("[Holiday Lift]"), None, "8 Colours", ""),
    ("Lift Pre-Christmas", 'CALCULATE ( [Holiday Lift], HolidayLift[Holiday] = "Pre-Christmas" )', "+0%;-0%;0%", "4 Holidays", "Week before Christmas."),
    ("Lift Thanksgiving", 'CALCULATE ( [Holiday Lift], HolidayLift[Holiday] = "Thanksgiving" )', "+0%;-0%;0%", "4 Holidays", "Thanksgiving week."),
    ("Lift Christmas Flagged", 'CALCULATE ( [Holiday Lift], HolidayLift[Holiday] = "Christmas (flagged)" )', "+0%;-0%;0%", "4 Holidays",
     "The week Kaggle flags as Christmas (the week after)."),
    ("KPI Pre-Christmas Detail", 'CALCULATE ( "95% CI " & FORMAT ( [Lift Low 95], "0%" ) & " to " & FORMAT ( [Lift High 95], "0%" ), HolidayLift[Holiday] = "Pre-Christmas" )', None, "7 KPI text", ""),
    ("KPI Thanksgiving Detail", 'CALCULATE ( "95% CI " & FORMAT ( [Lift Low 95], "0%" ) & " to " & FORMAT ( [Lift High 95], "0%" ), HolidayLift[Holiday] = "Thanksgiving" )', None, "7 KPI text", ""),
    ("KPI Stores Up", 'CALCULATE ( [Stores Up Share], HolidayLift[Holiday] = "Pre-Christmas" )', "0%", "7 KPI text", ""),
    ("KPI Stores Up Detail", '"of stores beat a normal week"', None, "7 KPI text", ""),
    ("KPI Flagged Detail", '"the week after Christmas"', None, "7 KPI text", ""),
    ("Holiday Uplift per Year", "( SUM ( HolidayDept[HolidaySales] ) - SUM ( HolidayDept[BaselineSales] ) ) / 2", "$#,0", "4 Holidays",
     "Extra chain-wide sales in the holiday week against a normal week, average of 2010 and 2011."),
    ("Extra Stock Top 5", "VAR r = RANKX ( ALLSELECTED ( Depts ), [Holiday Uplift per Year] ) RETURN IF ( r <= 5 && [Holiday Uplift per Year] > 0, [Holiday Uplift per Year] )",
     "$#,0", "4 Holidays", "The five departments with the most extra holiday demand."),
    ("Dept Holiday Lift", "DIVIDE ( SUM ( HolidayDept[HolidaySales] ), SUM ( HolidayDept[BaselineSales] ) ) - 1", "+0%;-0%;0%", "4 Holidays",
     "Department sales in the holiday week against a normal week."),
    ("Holiday Choice", 'IF ( HASONEVALUE ( HolidayDept[Holiday] ), SELECTEDVALUE ( HolidayDept[Holiday] ), "both peaks" )', None, "9 Labels", ""),
    ("Markdown", "SUM ( StoreWeek[MarkDownTotal] )", "$#,0", "5 Markdowns", "Markdown spend (recorded from 11 Nov 2011)."),
    ("Markdown % of Sales", "DIVIDE ( [Markdown], CALCULATE ( [Sales], StoreWeek[Date] >= DATE ( 2011, 11, 11 ) ) )", "0.0%",
     "5 Markdowns", "Markdown spend relative to sales in the markdown period."),
    ("Markdown Change %", "SELECTEDVALUE ( 'Markdown Change'[Markdown Change], 1 )", "+0%;-0%;0%", "5 Markdowns", "What-if: change in markdown spend (+100% until a value is picked)."),
    ("Projected Sales Change",
     "VAR Elasticity = 0.0085 VAR Change = [Markdown Change %] "
     "RETURN AVERAGEX ( FILTER ( StoreWeek, StoreWeek[Date] >= DATE ( 2011, 11, 11 ) ), "
     "Elasticity * ( LN ( 1 + StoreWeek[MarkDownTotal] * ( 1 + Change ) / 1000 ) - LN ( 1 + StoreWeek[MarkDownTotal] / 1000 ) ) )",
     "+0.00%;-0.00%;0.00%", "5 Markdowns",
     "Average store-week sales change from the fixed-effects markdown model (elasticity 0.0085; 95% interval -0.003 to 0.020)."),
    ("Doubling Markdown Effect",
     "AVERAGEX ( FILTER ( StoreWeek, StoreWeek[Date] >= DATE ( 2011, 11, 11 ) ), "
     "0.0085 * ( LN ( 1 + StoreWeek[MarkDownTotal] * 2 / 1000 ) - LN ( 1 + StoreWeek[MarkDownTotal] / 1000 ) ) )",
     "+0.0%;-0.0%;0.0%", "5 Markdowns", "Modelled sales change if markdown spend doubled."),
    ("KPI What-if Detail", '"if markdowns change " & FORMAT ( [Markdown Change %], "+0%;-0%;0%" )', None, "7 KPI text", ""),
    ("KPI Markdown Detail", '"of sales, Nov 2011 – Oct 2012"', None, "7 KPI text", ""),
    ("Markdown Growth Correlation",
     'VAR T = ADDCOLUMNS ( Stores, "@x", [Markdown % of Sales], "@y", Stores[YoYGrowth] ) '
     "VAR mx = AVERAGEX ( T, [@x] ) VAR my = AVERAGEX ( T, [@y] ) "
     "RETURN DIVIDE ( SUMX ( T, ( [@x] - mx ) * ( [@y] - my ) ), SQRT ( SUMX ( T, ( [@x] - mx ) ^ 2 ) ) * SQRT ( SUMX ( T, ( [@y] - my ) ^ 2 ) ) )",
     "0.00", "5 Markdowns", "Correlation across stores between markdown share and 2012 growth."),
    # ---- forecast (store level, out-of-sample back-test)
    ("Forecast", "SUM ( StoreForecast[Forecast] )", "$#,0", "6 Forecast", "Next 8 weeks, STL + ETS per store."),
    ("Forecast Low 80", "IF ( HASONEVALUE ( Stores[Store] ), SUM ( StoreForecast[Lo80] ) )", "$#,0", "6 Forecast", "80% range, one store at a time."),
    ("Forecast High 80", "IF ( HASONEVALUE ( Stores[Store] ), SUM ( StoreForecast[Hi80] ) )", "$#,0", "6 Forecast", "80% range, one store at a time."),
    ("Forecast Low 95", "IF ( HASONEVALUE ( Stores[Store] ), SUM ( StoreForecast[Lo95] ) )", "$#,0", "6 Forecast", "95% range, one store at a time."),
    ("Forecast High 95", "IF ( HASONEVALUE ( Stores[Store] ), SUM ( StoreForecast[Hi95] ) )", "$#,0", "6 Forecast", "95% range, one store at a time."),
    ("Actual Sales", 'CALCULATE ( [Sales], Dates[Period] = "Actual" )', "$#,0", "6 Forecast", "Actual weekly sales."),
    ("Forecast LY", 'CALCULATE ( [Sales LY], FILTER ( ALL ( Dates ), Dates[Period] = "Forecast" ) )', "$#,0", "6 Forecast",
     "Sales in the same 8 weeks of 2011."),
    ("Forecast vs LY %", "DIVIDE ( [Forecast], [Forecast LY] ) - 1", PCT, "6 Forecast", "Next 8 weeks against the same weeks of 2011."),
    ("BT Actual", "SUM ( Backtest[Actual] )", "$#,0", "6 Forecast", "Actual sales in the test weeks."),
    ("BT Forecast", "SUM ( Backtest[Forecast] )", "$#,0", "6 Forecast", "Forecast made before the test weeks."),
    ("MAE", "AVERAGEX ( Backtest, ABS ( Backtest[Actual] - Backtest[Forecast] ) )", "$#,0", "6 Forecast",
     "Mean absolute error per store-week."),
    ("RMSE", "SQRT ( AVERAGEX ( Backtest, ( Backtest[Actual] - Backtest[Forecast] ) ^ 2 ) )", "$#,0", "6 Forecast",
     "Root mean squared error per store-week; punishes big misses."),
    ("WAPE", "DIVIDE ( SUMX ( Backtest, ABS ( Backtest[Actual] - Backtest[Forecast] ) ), [BT Actual] )", "0.0%", "6 Forecast",
     "Total absolute error as a share of actual sales."),
    ("MAPE", "AVERAGEX ( Backtest, DIVIDE ( ABS ( Backtest[Actual] - Backtest[Forecast] ), Backtest[Actual] ) )", "0.0%", "6 Forecast",
     "Average absolute % error per store-week (store sales are never near zero)."),
    ("Bias", "DIVIDE ( [BT Forecast] - [BT Actual], [BT Actual] )", PCT, "6 Forecast", "Positive = forecasts too high."),
    ("Model WAPE", f"CALCULATE ( [WAPE], {MODEL_M} )", "0.0%", "6 Forecast", "WAPE of the chosen method (STL + ETS)."),
    ("Model MAE", f"CALCULATE ( [MAE], {MODEL_M} )", "$#,0", "6 Forecast", "MAE of the chosen method."),
    ("Model RMSE", f"CALCULATE ( [RMSE], {MODEL_M} )", "$#,0", "6 Forecast", "RMSE of the chosen method."),
    ("Model MAPE", f"CALCULATE ( [MAPE], {MODEL_M} )", "0.0%", "6 Forecast", "MAPE of the chosen method."),
    ("Model Bias", f"CALCULATE ( [Bias], {MODEL_M} )", PCT, "6 Forecast", "Bias of the chosen method."),
    ("Model BT Forecast", f"CALCULATE ( [BT Forecast], {MODEL_M} )", "$#,0", "6 Forecast", "Out-of-sample forecast, chosen method."),
    ("Model BT Actual", f"CALCULATE ( [BT Actual], {MODEL_M} )", "$#,0", "6 Forecast", "Actual sales in the test weeks."),
    ("Naive WAPE", 'CALCULATE ( [WAPE], Backtest[Method] = "seasonal_naive" )', "0.0%", "6 Forecast", "WAPE of 'same week last year'."),
    ("Model vs Naive", "DIVIDE ( [Model WAPE], [Naive WAPE] ) - 1", "+0%;-0%;0%", "6 Forecast",
     "Chosen method's WAPE against 'same week last year'; negative is better."),
    ("Method Colour", f'IF ( SELECTEDVALUE ( Backtest[Method] ) = "stl_ets", "{FCST}", "{NEUTRAL}" )', None, "8 Colours", ""),
    ("KPI WAPE Detail", 'VAR d = [Model vs Naive] RETURN FORMAT ( ABS ( d ), "0%" ) & IF ( d <= 0, " better", " worse" ) & " than benchmark"', None, "7 KPI text", ""),
    ("KPI WAPE Colour", sign_colour("[Model vs Naive]", good_when_up=False), None, "8 Colours", ""),
    ("KPI MAE Detail", '"per store-week"', None, "7 KPI text", ""),
    ("KPI RMSE Detail", '"weights big misses"', None, "7 KPI text", ""),
    ("KPI MAPE Detail", '"average % miss"', None, "7 KPI text", ""),
    ("KPI Bias Detail", 'IF ( [Model Bias] > 0, "forecasts run high", "forecasts run low" )', None, "7 KPI text", ""),
    ("KPI Naive Detail", '"same week last year"', None, "7 KPI text", ""),
    # ---- store report
    ("Store Title", 'IF ( HASONEVALUE ( Stores[Store] ), "Store " & SELECTEDVALUE ( Stores[Store] ), "All stores" )', None, "9 Labels", ""),
    ("Store Subtitle", 'IF ( HASONEVALUE ( Stores[Store] ), "Type " & SELECTEDVALUE ( Stores[Type] ) & " · " & FORMAT ( [Store Size], "#,0" ) & " sq ft", "Pick a store above" )', None, "9 Labels", ""),
    ("Rank Overall", "IF ( HASONEVALUE ( Stores[Store] ), RANKX ( ALL ( Stores ), [Sales per Sq Ft] ) )", "0", "2 Stores",
     "Rank by sales per sq ft among all 45 stores."),
    ("Rank in Type", "IF ( HASONEVALUE ( Stores[Store] ), VAR t = SELECTEDVALUE ( Stores[Type] ) RETURN RANKX ( FILTER ( ALL ( Stores ), Stores[Type] = t ), [Sales per Sq Ft] ) )",
     "0", "2 Stores", "Rank by sales per sq ft within the store's type."),
    ("KPI Rank", 'IF ( HASONEVALUE ( Stores[Store] ), "#" & [Rank Overall] & " of 45", "–" )', None, "7 KPI text", ""),
    ("KPI Rank Detail", 'IF ( HASONEVALUE ( Stores[Store] ), VAR t = SELECTEDVALUE ( Stores[Type] ) RETURN "#" & [Rank in Type] & " of " & '
                        'CALCULATE ( COUNTROWS ( Stores ), ALL ( Stores ), Stores[Type] = t ) & " in Type " & t, "by sales per sq ft" )', None, "7 KPI text", ""),
    ("KPI Store YoY Delta", arrow("[Store YoY]", suffix=" vs 2011 (Jan–Oct)"), None, "7 KPI text", ""),
    ("KPI Store YoY Colour", sign_colour("[Store YoY]"), None, "8 Colours", ""),
    ("KPI Vs Median Delta", arrow("[Vs Type Median]", fmt="0%", suffix=" vs type median"), None, "7 KPI text", ""),
    ("KPI Vs Median Colour", sign_colour("[Vs Type Median]"), None, "8 Colours", ""),
    ("KPI Forecast Delta", arrow("[Forecast vs LY %]", suffix=" vs same weeks 2011"), None, "7 KPI text", ""),
    ("KPI Forecast Colour", sign_colour("[Forecast vs LY %]"), None, "8 Colours", ""),
    # ---- dynamic titles
    ("Title Trend", '"Weekly sales, last 52 weeks vs the year before · " & [Selection]', None, "9 Labels", ""),
    ("Title Forecast", 'IF ( HASONEVALUE ( Stores[Store] ), "Store " & SELECTEDVALUE ( Stores[Store] ) & ": actual, tested forecast and next 8 weeks with 80% / 95% ranges", '
                       '"All stores: actual, tested forecast and next 8 weeks · pick one store to see its ranges" )', None, "9 Labels", ""),
    ("Title Store Trend", '[Store Title] & " · weekly sales, last year and next 8 weeks (80% range)"', None, "9 Labels", ""),
    ("Title Top Depts", '"Top 8 departments = " & FORMAT ( [Dept Top 8 Share], "0%" ) & " of sales"', None, "9 Labels", ""),
    ("Title Extra Stock", '"$M above a normal week · " & [Holiday Choice]', None, "9 Labels", ""),
    ("Title Markdown", '"Markdown share vs 2012 growth by store (r = " & FORMAT ( [Markdown Growth Correlation], "0.00" ) & ")"', None, "9 Labels", ""),
    # ---- insights
    ("Insight Overview",
     'VAR k = SELECTEDVALUE ( Insights[Key] ) '
     'VAR g = [Sales YTD YoY %] '
     'VAR tt = TOPN ( 1, VALUES ( Stores[Type] ), [Sales Change vs 2011], DESC ) '
     'VAR w = TOPN ( 1, Stores, Stores[YoYGrowth], ASC ) '
     'RETURN SWITCH ( k, '
     '1, "Sales " & IF ( g >= 0, "up ", "down " ) & FORMAT ( ABS ( g ), "0.0%" ) & " on 2011 (Jan–Oct); Type " & MAXX ( tt, Stores[Type] ) & " added most (" & FORMAT ( MAXX ( tt, [Sales Change vs 2011] ) / 1e6, "$0.0" ) & "M).", '
     '2, [Stores Behind] & " of " & [Store Count] & " stores behind 2011; Store " & MAXX ( w, Stores[Store] ) & " fell most (" & FORMAT ( MINX ( w, Stores[YoYGrowth] ), "0.0%" ) & ").", '
     '3, "Pre-Christmas week lifts sales " & FORMAT ( [Lift Pre-Christmas], "0%" ) & ", Thanksgiving " & FORMAT ( [Lift Thanksgiving], "0%" ) & ": staff and stock for both.", '
     '4, "Forecasts miss by " & FORMAT ( [Model WAPE], "0.0%" ) & " on unseen weeks, " & FORMAT ( ABS ( [Model vs Naive] ), "0%" ) & " less than last year\'s week." )',
     None, "9 Labels", "Key findings, written from the numbers in the current filter."),
    ("Insight Holidays",
     'VAR k = SELECTEDVALUE ( Insights[Key] ) '
     'VAR px = TOPN ( 1, CALCULATETABLE ( VALUES ( Depts[Dept] ), HolidayDept[Holiday] = "Pre-Christmas" ), CALCULATE ( [Holiday Uplift per Year], HolidayDept[Holiday] = "Pre-Christmas" ), DESC ) '
     'VAR tg = TOPN ( 1, CALCULATETABLE ( VALUES ( Depts[Dept] ), HolidayDept[Holiday] = "Thanksgiving" ), CALCULATE ( [Holiday Uplift per Year], HolidayDept[Holiday] = "Thanksgiving" ), DESC ) '
     'RETURN SWITCH ( k, '
     '1, "Pre-Christmas: stock up Dept " & MAXX ( px, Depts[Dept] ) & " most (+" & FORMAT ( MAXX ( px, CALCULATE ( [Holiday Uplift per Year], HolidayDept[Holiday] = "Pre-Christmas" ) ) / 1e6, "$0.0" ) & "M vs a normal week).", '
     '2, "Thanksgiving: Dept " & MAXX ( tg, Depts[Dept] ) & " leads (+" & FORMAT ( MAXX ( tg, CALCULATE ( [Holiday Uplift per Year], HolidayDept[Holiday] = "Thanksgiving" ) ) / 1e6, "$0.0" ) & "M); " & FORMAT ( CALCULATE ( [Stores Up Share], HolidayLift[Holiday] = "Thanksgiving" ), "0%" ) & " of stores beat a normal week.", '
     '3, "Doubling markdowns adds only " & FORMAT ( [Doubling Markdown Effect], "+0.0%" ) & " sales (not significant).", '
     '4, "More markdown did not mean more growth (r = " & FORMAT ( [Markdown Growth Correlation], "0.00" ) & ")." )',
     None, "9 Labels", "Holiday and markdown findings, written from the numbers."),
    ("Last Week", 'FORMAT ( CALCULATE ( MAX ( StoreWeek[Date] ), ALL ( StoreWeek ) ), "d mmm yyyy" )', None, "9 Labels", "Latest week in the data."),
]


def tmdl_column(table, col, typ, fmt, summ, source=None, sort=None, hidden=False):
    q = f"'{col}'" if any(ch in col for ch in " -") else col
    lines = [f"\tcolumn {q}", f"\t\tdataType: {typ}"]
    if fmt:
        lines.append(f"\t\tformatString: {fmt}")
    if hidden:
        lines.append("\t\tisHidden")
    lines += [f"\t\tlineageTag: {lineage(table + '.' + col)}", f"\t\tsummarizeBy: {summ}", f"\t\tsourceColumn: {source or col}"]
    if sort:
        lines.append(f"\t\tsortByColumn: {sort}")
    return lines + [""]


def tmdl_table(name: str, csv: str, cols) -> str:
    lines = [f"table {name}", f"\tlineageTag: {lineage(name)}", ""]
    for c, typ, fmt, summ in cols:
        lines += tmdl_column(name, c, typ, fmt, summ)
    extra = EXTRA.get(name, [])
    for c, typ, fmt, _, sort in extra:
        lines += tmdl_column(name, c, typ, fmt, "none", sort=sort)
    typed = ", ".join(f'{{"{c}", {M_TYPES[t]}}}' for c, t, _, _ in cols)
    steps = [
        f'Source = Csv.Document(Web.Contents(MartsUrl & "{csv}"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv])',
        "Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true])",
        'Blanks = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers))',
        f'Typed = Table.TransformColumnTypes(Blanks, {{{typed}}}, "en-US")',
    ]
    prev = "Typed"
    for i, (_, _, _, expr, _) in enumerate(extra):
        steps.append(f"Add{i} = " + expr.replace("(#,", f"({prev},", 1))
        prev = f"Add{i}"
    lines += [f"\tpartition {name} = m", "\t\tmode: import", "\t\tsource =", "\t\t\t\tlet"]
    lines += [f"\t\t\t\t    {s}{',' if i < len(steps) - 1 else ''}" for i, s in enumerate(steps)]
    lines += ["\t\t\t\tin", f"\t\t\t\t    {prev}", ""]
    return "\n".join(lines)


def tmdl_dates() -> str:
    cols = [("Date", "dateTime", "dd mmm yyyy"), ("DateLY", "dateTime", "dd mmm yyyy"), ("Year", "int64", "0"),
            ("Month", "int64", "0"), ("MonthName", "string", None), ("Week", "int64", "0"), ("Holiday", "string", None),
            ("Period", "string", None), ("Window", "string", None)]
    lines = ["table Dates", f"\tlineageTag: {lineage('Dates')}", "\tdataCategory: Time", ""]
    for c, t, f in cols:
        lines += [f"\tcolumn {c}", f"\t\tdataType: {t}"]
        if c == "Date":
            lines.append("\t\tisKey")
        if f:
            lines.append(f"\t\tformatString: {f}")
        lines += [f"\t\tlineageTag: {lineage('Dates.' + c)}", "\t\tsummarizeBy: none", f"\t\tsourceColumn: {c}"]
        if c == "MonthName":
            lines.append("\t\tsortByColumn: Month")
        lines.append("")
    holidays = ('{{"2010-02-12","Super Bowl"},{"2011-02-11","Super Bowl"},{"2012-02-10","Super Bowl"},'
                '{"2010-09-10","Labor Day"},{"2011-09-09","Labor Day"},{"2012-09-07","Labor Day"},'
                '{"2010-11-26","Thanksgiving"},{"2011-11-25","Thanksgiving"},{"2012-11-23","Thanksgiving"},'
                '{"2010-12-24","Pre-Christmas"},{"2011-12-23","Pre-Christmas"},{"2012-12-21","Pre-Christmas"},'
                '{"2010-12-31","Christmas (flagged)"},{"2011-12-30","Christmas (flagged)"},{"2012-12-28","Christmas (flagged)"}}')
    lines += [
        "\tpartition Dates = m", "\t\tmode: import", "\t\tsource =", "\t\t\t\tlet",
        "\t\t\t\t    Fridays = List.Dates(#date(2010, 2, 5), 151, #duration(7, 0, 0, 0)),",
        '\t\t\t\t    Base = Table.FromList(Fridays, Splitter.SplitByNothing(), {"Date"}),',
        f"\t\t\t\t    HolidayList = Table.FromRows({holidays}, {{\"HKey\", \"Holiday\"}}),",
        '\t\t\t\t    WithKey = Table.AddColumn(Base, "Key", each Date.ToText([Date], "yyyy-MM-dd")),',
        '\t\t\t\t    Joined = Table.Join(WithKey, "Key", HolidayList, "HKey", JoinKind.LeftOuter),',
        '\t\t\t\t    Filled = Table.ReplaceValue(Joined, null, "", Replacer.ReplaceValue, {"Holiday"}),',
        '\t\t\t\t    LY = Table.AddColumn(Filled, "DateLY", each Date.AddDays([Date], -364), type date),',
        '\t\t\t\t    Y = Table.AddColumn(LY, "Year", each Date.Year([Date]), Int64.Type),',
        '\t\t\t\t    M = Table.AddColumn(Y, "Month", each Date.Month([Date]), Int64.Type),',
        '\t\t\t\t    MN = Table.AddColumn(M, "MonthName", each Date.ToText([Date], "MMM", "en-US"), type text),',
        '\t\t\t\t    W = Table.AddColumn(MN, "Week", each Date.WeekOfYear([Date]), Int64.Type),',
        '\t\t\t\t    P = Table.AddColumn(W, "Period", each if [Date] > #date(2012, 10, 26) then "Forecast" else "Actual", type text),',
        '\t\t\t\t    Win = Table.AddColumn(P, "Window", each if [Date] > #date(2012, 10, 26) then "Next 8 weeks" '
        'else if [Date] > #date(2011, 10, 28) then "Last 52 weeks" else "Earlier", type text),',
        '\t\t\t\t    Out = Table.TransformColumnTypes(Table.RemoveColumns(Win, {"Key", "HKey"}), {{"Date", type date}, {"Holiday", type text}})',
        "\t\t\t\tin", "\t\t\t\t    Out", "",
    ]
    return "\n".join(lines)


def tmdl_depts() -> str:
    return "\n".join([
        "table Depts", f"\tlineageTag: {lineage('Depts')}", "",
        "\tcolumn Dept", "\t\tdataType: int64", "\t\tformatString: 0", f"\t\tlineageTag: {lineage('Depts.Dept')}",
        "\t\tsummarizeBy: none", "\t\tsourceColumn: Dept", "",
        "\tcolumn 'Dept Label'", "\t\tdataType: string", f"\t\tlineageTag: {lineage('Depts.Label')}",
        "\t\tsummarizeBy: none", "\t\tsourceColumn: Dept Label", "\t\tsortByColumn: Dept", "",
        "\tpartition Depts = m", "\t\tmode: import", "\t\tsource =", "\t\t\t\tlet",
        '\t\t\t\t    Source = Csv.Document(Web.Contents(MartsUrl & "store_dept_52w.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),',
        "\t\t\t\t    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),",
        '\t\t\t\t    Dept = Table.Distinct(Table.TransformColumnTypes(Table.SelectColumns(Headers, {"Dept"}), {{"Dept", Int64.Type}})),',
        '\t\t\t\t    Label = Table.AddColumn(Dept, "Dept Label", each "Dept " & Text.From([Dept]), type text)',
        "\t\t\t\tin", "\t\t\t\t    Label", "",
    ])


def tmdl_calculated(name, columns, dax, annotation=None) -> str:
    q = f"'{name}'" if " " in name else name
    lines = [f"table {q}", f"\tlineageTag: {lineage(name)}", ""]
    for c, typ, fmt, src in columns:
        cq = f"'{c}'" if " " in c else c
        lines += [f"\tcolumn {cq}", f"\t\tdataType: {typ}", "\t\tisDataTypeInferred"]
        if fmt:
            lines.append(f"\t\tformatString: {fmt}")
        lines += [f"\t\tlineageTag: {lineage(name + '.' + c)}", "\t\tsummarizeBy: none", f"\t\tsourceColumn: {src}", ""]
    lines += [f"\tpartition {q} = calculated", "\t\tmode: import", f"\t\tsource = {dax}", ""]
    if annotation:
        lines += [f"\tannotation PBI_Id = {annotation}", ""]
    return "\n".join(lines)


def tmdl_measures() -> str:
    lines = ["table _Measures", f"\tlineageTag: {lineage('_Measures')}", ""]
    for name, dax, fmt, folder, desc in MEASURES:
        q = f"'{name}'" if any(ch in name for ch in " %-") else name
        if desc:
            lines.append(f"\t/// {desc}")
        lines.append(f"\tmeasure {q} = {dax}")
        if fmt:
            lines.append(f"\t\tformatString: {fmt}")
        lines += [f"\t\tdisplayFolder: {folder}", f"\t\tlineageTag: {lineage('m.' + name)}", ""]
    lines += ["\tpartition _Measures = m", "\t\tmode: import", "\t\tsource =", "\t\t\t\tlet",
              '\t\t\t\t    Source = #table({"Placeholder"}, {})', "\t\t\t\tin", "\t\t\t\t    Source", "",
              "\tcolumn Placeholder", "\t\tdataType: string", "\t\tisHidden", f"\t\tlineageTag: {lineage('_Measures.p')}",
              "\t\tsummarizeBy: none", "\t\tsourceColumn: Placeholder", ""]
    return "\n".join(lines)


RELATIONSHIPS = [  # many side -> one side
    ("StoreWeek", "Store", "Stores", "Store"), ("StoreWeek", "Date", "Dates", "Date"),
    ("StoreDept", "Store", "Stores", "Store"), ("StoreDept", "Dept", "Depts", "Dept"),
    ("DeptWeek", "Dept", "Depts", "Dept"), ("DeptWeek", "Date", "Dates", "Date"),
    ("HolidayDept", "Dept", "Depts", "Dept"),
    ("StoreForecast", "Store", "Stores", "Store"), ("StoreForecast", "Date", "Dates", "Date"),
    ("Backtest", "Store", "Stores", "Store"), ("Backtest", "Date", "Dates", "Date"),
]


def write_model():
    shutil.rmtree(MODEL, ignore_errors=True)
    (MODEL / "definition" / "tables").mkdir(parents=True)
    (MODEL / "definition.pbism").write_text(json.dumps({"$schema": f"{SCHEMA}/item/semanticModel/definitionProperties/1.0.0/schema.json", "version": "4.2", "settings": {}}, indent=2))
    (MODEL / ".platform").write_text(json.dumps({
        "$schema": f"{SCHEMA}/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "SemanticModel", "displayName": "Retail"},
        "config": {"version": "2.0", "logicalId": str(uuid.uuid5(uuid.NAMESPACE_URL, "retail-model"))}}, indent=2))
    d = MODEL / "definition"
    (d / "database.tmdl").write_text("database\n\tcompatibilityLevel: 1567\n\n")
    tables = ["_Measures", "Dates", "Depts", "Markdown Change", "Insights", *TABLES]
    refs = "\n".join(f"ref table '{t}'" if " " in t else f"ref table {t}" for t in tables)
    (d / "model.tmdl").write_text(
        "model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: en-US\n"
        "\tdataAccessOptions\n\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\n" + refs + "\n\n")
    (d / "expressions.tmdl").write_text(
        f'expression MartsUrl = "{MARTS_URL}" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]\n'
        f"\tlineageTag: {lineage('MartsUrl')}\n\n\tannotation PBI_ResultType = Text\n\n")
    rel = []
    for i, (ft, fc, tt, tc) in enumerate(RELATIONSHIPS):
        rel += [f"relationship {lineage('rel' + str(i))}", f"\tfromColumn: {ft}.{fc}", f"\ttoColumn: {tt}.{tc}", ""]
    (d / "relationships.tmdl").write_text("\n".join(rel))
    for name, (csv, cols) in TABLES.items():
        (d / "tables" / f"{name}.tmdl").write_text(tmdl_table(name, csv, cols))
    (d / "tables" / "Dates.tmdl").write_text(tmdl_dates())
    (d / "tables" / "Depts.tmdl").write_text(tmdl_depts())
    (d / "tables" / "Markdown Change.tmdl").write_text(tmdl_calculated(
        "Markdown Change", [("Markdown Change", "double", "+0%;-0%;0%", "[Value]")], "GENERATESERIES ( -0.5, 1, 0.25 )", "whatif-markdown"))
    (d / "tables" / "Insights.tmdl").write_text(tmdl_calculated(
        "Insights", [("Key", "int64", "0", "[Key]")], 'SELECTCOLUMNS ( GENERATESERIES ( 1, 4, 1 ), "Key", [Value] )'))
    (d / "tables" / "_Measures.tmdl").write_text(tmdl_measures())


# ============================================================== report (PBIR) helpers
def lit(v):
    if isinstance(v, bool):
        return {"expr": {"Literal": {"Value": "true" if v else "false"}}}
    if isinstance(v, (int, float)):
        return {"expr": {"Literal": {"Value": f"{v}D"}}}
    return {"expr": {"Literal": {"Value": f"'{v}'"}}}


def col(table, column):
    return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": column}}


def meas(name):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": name}}


def color(value):
    """A fixed hex colour, or a measure that returns one."""
    if isinstance(value, dict):
        return {"solid": {"color": {"expr": value}}}
    return {"solid": {"color": lit(value)}}


def text_value(value):
    return {"expr": value} if isinstance(value, dict) else lit(value)


def ref(field):
    if "Measure" in field:
        return f"_Measures.{field['Measure']['Property']}"
    return f"{field['Column']['Expression']['SourceRef']['Entity']}.{field['Column']['Property']}"


def proj(field, name=None):
    native = field["Measure"]["Property"] if "Measure" in field else field["Column"]["Property"]
    p = {"field": field, "queryRef": ref(field), "nativeQueryRef": native}
    if name:
        p["displayName"] = name
    return p


ALL_ROWS = {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}


def by_measure_fill(m):
    """Colour each bar by a measure that returns a hex code."""
    return {"properties": {"fill": color(meas(m))}, "selector": ALL_ROWS}


def panel(title_text=None, subtitle=None, tooltip_page=None, show_title=True):
    """Shared container style: white rounded panel with a readable title."""
    c = {
        "background": [{"properties": {"show": lit(True), "color": color(CARD), "transparency": lit(0)}}],
        "border": [{"properties": {"show": lit(True), "color": color(GRID), "radius": lit(10), "width": lit(1)}}],
        "dropShadow": [{"properties": {"show": lit(False)}}],
        "padding": [{"properties": {"top": lit(6), "bottom": lit(6), "left": lit(10), "right": lit(10)}}],
        "visualHeader": [{"properties": {"show": lit(True)}}],
    }
    if title_text is not None and show_title:
        c["title"] = [{"properties": {"show": lit(True), "text": text_value(title_text), "fontSize": lit(12),
                                      "fontColor": color(INK), "fontFamily": lit(SEMI), "alignment": lit("left")}}]
    else:
        c["title"] = [{"properties": {"show": lit(False)}}]
    if subtitle:
        c["subTitle"] = [{"properties": {"show": lit(True), "text": text_value(subtitle), "fontSize": lit(10),
                                         "fontColor": color(MUTED), "fontFamily": lit(FONT), "alignment": lit("left")}}]
    if tooltip_page:
        c["visualTooltip"] = [{"properties": {"show": lit(True), "type": lit("ReportPage"), "section": lit(tooltip_page)}}]
    return c


def bare():
    return {"background": [{"properties": {"show": lit(False)}}], "border": [{"properties": {"show": lit(False)}}],
            "title": [{"properties": {"show": lit(False)}}], "visualHeader": [{"properties": {"show": lit(False)}}],
            "dropShadow": [{"properties": {"show": lit(False)}}],
            "padding": [{"properties": {"top": lit(0), "bottom": lit(0), "left": lit(0), "right": lit(0)}}]}


def axes(cat=True, val=True, val_units=None, cat_title=None, val_title=None, gridlines=True):
    o = {"categoryAxis": [{"properties": {"show": lit(cat), "fontSize": lit(10), "labelColor": color(MUTED),
                                          "showAxisTitle": lit(cat_title is not None), "maxMarginFactor": lit(45), "innerPadding": lit(18),
                                          "gridlineShow": lit(False), "gridlineColor": color(GRID)}}],
         "valueAxis": [{"properties": {"show": lit(val), "fontSize": lit(10), "labelColor": color(MUTED),
                                       "showAxisTitle": lit(val_title is not None), "gridlineShow": lit(gridlines),
                                       "gridlineColor": color(GRID)}}]}
    if cat_title:
        o["categoryAxis"][0]["properties"].update({"titleText": lit(cat_title), "titleFontSize": lit(10), "titleColor": color(MUTED)})
    if val_title:
        o["valueAxis"][0]["properties"].update({"titleText": lit(val_title), "titleFontSize": lit(10), "titleColor": color(MUTED)})
    if val_units:
        o["valueAxis"][0]["properties"]["labelDisplayUnits"] = lit(val_units)
    return o


def labels(units=None, precision=None, show=True, size=10, colour=INK):
    p = {"show": lit(show), "fontSize": lit(size), "color": color(colour)}
    if units is not None:
        p["labelDisplayUnits"] = lit(units)
    if precision is not None:
        p["labelPrecision"] = lit(precision)
    return {"labels": [{"properties": p}]}


def legend(show=True, pos="Top"):
    return {"legend": [{"properties": {"show": lit(show), "position": lit(pos), "fontSize": lit(10), "labelColor": color(MUTED)}}]}


def cat_filter(name, table, column, values, how="User"):
    alias = table[0].lower()
    values = values if isinstance(values, list) else [values]
    return {"name": "Filter" + uid(name), "howCreated": how, "field": col(table, column), "type": "Categorical",
            "filter": {"Version": 2, "From": [{"Name": alias, "Entity": table, "Type": 0}],
                       "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": alias}},
                                                                                "Property": column}}],
                                                       "Values": [[{"Literal": {"Value": f"{v}L" if isinstance(v, int) else f"'{v}'"}}] for v in values]}}}]}}


def series_style(measure, colour, width=2, style=None, marker=False):
    p = [{"properties": {"fill": color(colour)}, "selector": {"metadata": f"_Measures.{measure}"}}]
    ls = {"strokeWidth": lit(width), "showMarker": lit(marker)}
    if style:
        ls["lineStyle"] = lit(style)
    return p, [{"properties": ls, "selector": {"metadata": f"_Measures.{measure}"}}]


def line_objects(series, units=1000000, show_legend=True):
    dp, ls = [], []
    for s in series:
        a, b = series_style(*s)
        dp += a
        ls += b
    o = {"dataPoint": dp, "lineStyles": ls}
    o.update(axes(val_units=units))
    o.update(legend(show_legend))
    return o


# ============================================================== page model
class Page:
    def __init__(self, name, display, width=W, height=H, kind=None, hidden=False):
        self.name, self.display, self.width, self.height, self.kind, self.hidden = name, display, width, height, kind, hidden
        self.visuals = []
        self.filters = []

    def add(self, vtype, x, y, w, h, roles=None, objects=None, container=None, sort=None, name=None, alt=None,
            filters=None, hidden=False, names=None):
        z = len(self.visuals)
        v = {"visualType": vtype}
        if roles:
            names = names or {}
            v["query"] = {"queryState": {r: {"projections": [proj(f, names.get(ref(f))) for f in fs]} for r, fs in roles.items()}}
            if sort:
                v["query"]["sortDefinition"] = {"sort": [{"field": sort[0], "direction": sort[1]}], "isDefaultSort": True}
        if objects:
            v["objects"] = objects
        vc = container if container is not None else {}
        if alt:
            vc.setdefault("general", [{"properties": {"altText": lit(alt)}}])
        if vc:
            v["visualContainerObjects"] = vc
        self.visuals.append({
            "$schema": f"{SCHEMA}/item/report/definition/visualContainer/2.13.0/schema.json",
            "name": name or uid(f"{self.name}-{z}-{vtype}"),
            "position": {"x": x, "y": y, "z": z * 1000, "width": w, "height": h, "tabOrder": z * 1000},
            "visual": v})
        if filters:
            self.visuals[-1]["filterConfig"] = {"filters": [cat_filter(f"{self.name}-{z}-{i}", *f) for i, f in enumerate(filters)]}
        if hidden:
            self.visuals[-1]["isHidden"] = True
        return self.visuals[-1]["name"]

    def text(self, x, y, w, h, runs, align="left"):
        paragraphs = [{"textRuns": [{"value": t, "textStyle": {"fontFamily": f, "fontSize": f"{s}pt", "color": c}}
                                    for t, s, c, f in line], "horizontalTextAlignment": align} for line in runs]
        return self.add("textbox", x, y, w, h, objects={"general": [{"properties": {"paragraphs": paragraphs}}]}, container=bare())

    def box(self, x, y, w, h, fill=CARD, line=GRID, radius=10):
        """Plain panel: an empty textbox whose container gives the fill, border and rounded corners."""
        return self.add("textbox", x, y, w, h, objects={"general": [{"properties": {"paragraphs": [{"textRuns": [{"value": ""}]}]}}]},
                        container={"background": [{"properties": {"show": lit(True), "color": color(fill), "transparency": lit(0)}}],
                                   "border": [{"properties": {"show": lit(line is not None), "color": color(line or fill), "radius": lit(radius)}}],
                                   "title": [{"properties": {"show": lit(False)}}],
                                   "visualHeader": [{"properties": {"show": lit(False)}}],
                                   "dropShadow": [{"properties": {"show": lit(False)}}]})

    def card(self, x, y, w, h, m, size=24, colour=INK, units=None, precision=None, font=SEMI, alt=None):
        p = {"fontSize": lit(size), "color": color(meas(colour) if colour.startswith("KPI") or colour.endswith("Colour") else colour),
             "fontFamily": lit(font)}
        if units is not None:
            p["labelDisplayUnits"] = lit(units)
        if precision is not None:
            p["labelPrecision"] = lit(precision)
        return self.add("card", x, y, w, h, {"Values": [meas(m)]}, objects={
            "labels": [{"properties": p}], "categoryLabels": [{"properties": {"show": lit(False)}}]},
            container=bare(), alt=alt)


def kpi(page, i, n, label, value, detail, detail_colour=MUTED, units=None, precision=None, value_colour=INK):
    """KPI tile: label, big value, comparison line. Tiles share the KPI row evenly."""
    w = (W - 2 * M - (n - 1) * G) / n
    x = round(M + i * (w + G))
    w = round(w)
    page.box(x, KPI_Y, w, KPI_H)
    page.text(x + 12, KPI_Y + 8, w - 24, 20, [[(label.upper(), 9, MUTED, SEMI)]])
    page.card(x + 4, KPI_Y + 26, w - 8, 38, value, size=22, colour=value_colour, units=units, precision=precision, alt=label)
    page.card(x + 4, KPI_Y + 60, w - 8, 28, detail, size=10, colour=detail_colour, font=FONT, alt=f"{label}: comparison")


def header(page, title, subtitle, back=False):
    page.box(0, 0, W, HEADER_H, fill=HEADER, line=None, radius=0)
    page.text(M, 0, 420, 38, [[(title, 18, INK, SEMI)]])
    page.text(M, 32, 420, 24, [[(subtitle, 9, SOFT, FONT)]])
    page.add("pageNavigator", 396, 12, 764, 32, objects={
        "pages": [{"properties": {"showHiddenPages": lit(False)}}],
        "fill": [{"properties": {"fillColor": color(HEADER)}, "selector": {"id": "default"}},
                 {"properties": {"fillColor": color(ACTUAL)}, "selector": {"id": "selected"}},
                 {"properties": {"fillColor": color("#1D2128")}, "selector": {"id": "hover"}}],
        "text": [{"properties": {"fontColor": color(SOFT), "fontSize": lit(9), "fontFamily": lit(SEMI)}, "selector": {"id": "default"}},
                 {"properties": {"fontColor": color(HEADER)}, "selector": {"id": "selected"}},
                 {"properties": {"fontColor": color(INK)}, "selector": {"id": "hover"}}],
        "outline": [{"properties": {"show": lit(False)}, "selector": {"id": "default"}}],
        "shape": [{"properties": {"tileShape": lit("rectangleRounded"), "roundEdge": lit(6)}, "selector": {"id": "default"}}]},
        container=bare(), alt="Page navigation")
    kind, label = ("back", "Back") if back else ("reset", "Reset")
    page.add("actionButton", 1172, 12, 84, 32, objects={
        "icon": [{"properties": {"show": lit(back), "shapeType": lit(kind), "lineColor": color(SOFT), "iconPlacement": lit("left")}, "selector": {"id": "default"}}],
        "text": [{"properties": {"show": lit(True), "text": lit(label), "fontColor": color(SOFT), "fontSize": lit(10), "fontFamily": lit(SEMI), "horizontalAlignment": lit("center")}, "selector": {"id": "default"}}],
        "fill": [{"properties": {"show": lit(False)}, "selector": {"id": "default"}}],
        "outline": [{"properties": {"show": lit(True), "lineColor": color(SOFT), "weight": lit(1)}, "selector": {"id": "default"}}],
        "shape": [{"properties": {"tileShape": lit("rectangleRounded"), "roundEdge": lit(6)}, "selector": {"id": "default"}}]},
        container={**bare(), "visualLink": [{"properties": {"show": lit(True), "type": lit("Back" if back else "ClearAllSlicers")}}]},
        alt="Go back" if back else "Clear all filters")


def slicer(page, x, w, field, label, single=False):
    page.add("slicer", x, FILTER_Y, w, FILTER_H, {"Values": [field]}, objects={
        "data": [{"properties": {"mode": lit("Dropdown")}}],
        "selection": [{"properties": {"selectAllCheckboxEnabled": lit(not single), "singleSelect": lit(single)}}],
        "header": [{"properties": {"show": lit(True), "text": lit(label), "fontColor": color(MUTED), "textSize": lit(10),
                                   "fontFamily": lit(SEMI)}}],
        "items": [{"properties": {"fontColor": color(INK), "textSize": lit(10), "background": color(CARD)}}]},
        container={**bare()}, alt=f"Filter by {label.lower()}")


def note(page, x, w, text):
    page.text(x, FILTER_Y + 14, w, 28, [[(text, 9, MUTED, FONT)]], align="right")


def insights(page, x, y, w, h, measure, title):
    page.add("tableEx", x, y, w, h, {"Values": [col("Insights", "Key"), meas(measure)]},
             names={"Insights.Key": "#", f"_Measures.{measure}": "Finding"},
             sort=(col("Insights", "Key"), "Ascending"),
             objects={"values": [{"properties": {"fontSize": lit(10), "fontColor": color(INK), "wordWrap": lit(True),
                                                 "backColorPrimary": color(CARD), "backColorSecondary": color(CARD)}},
                                 {"properties": {"fontColor": color(FCST), "fontFamily": lit(SEMI)}, "selector": {"metadata": "Insights.Key"}}],
                      "columnHeaders": [{"properties": {"fontSize": lit(9), "fontColor": color(MUTED), "backColor": color(CARD),
                                                        "outline": lit("None")}}],
                      "grid": [{"properties": {"gridHorizontal": lit(True), "gridHorizontalColor": color(GRID), "gridVertical": lit(False),
                                               "outlineColor": color(CARD), "rowPadding": lit(3)}}],
                      "total": [{"properties": {"totals": lit(False)}}],
                      "columnWidth": [{"properties": {"value": lit(22)}, "selector": {"metadata": "Insights.Key"}},
                                      {"properties": {"value": lit(w - 64)}, "selector": {"metadata": f"_Measures.{measure}"}}]},
             container=panel(title), alt=title)


# ============================================================== pages
def overview():
    p = Page("overview", "Overview")
    header(p, "Walmart Store Sales", "45 stores · weekly sales Feb 2010 – Oct 2012 · forecast to Dec 2012")
    slicer(p, M, 180, col("Stores", "Type"), "Store type")
    slicer(p, M + 192, 180, col("Stores", "Store Label"), "Store")
    note(p, 760, 496, "Year to date = 6 Jan – 26 Oct 2012, compared with the same weeks of 2011")
    kpi(p, 0, 6, "Sales 2012 YTD", "KPI Sales YTD", "KPI YTD Delta", "KPI YTD Colour")
    kpi(p, 1, 6, "Avg weekly sales", "Avg Weekly Sales YTD", "KPI YTD Delta", "KPI YTD Colour", units=1000000, precision=2)
    kpi(p, 2, 6, "Sales per sq ft", "Sales per Sq Ft", "KPI Sq Ft Delta", "KPI Sq Ft Colour")
    kpi(p, 3, 6, "Top store", "KPI Top Store", "KPI Top Store Detail")
    kpi(p, 4, 6, "Stores behind 2011", "KPI Behind", "KPI Behind Detail", NEG, value_colour=NEG)
    kpi(p, 5, 6, "Forecast error (WAPE)", "Model WAPE", "KPI WAPE Detail", "KPI WAPE Colour")
    p.add("lineChart", M, ROW1_Y, 806, ROW1_H, {"Category": [col("Dates", "Date")], "Y": [meas("Sales"), meas("Sales LY")]},
          names={"_Measures.Sales": "This year", "_Measures.Sales LY": "Year before"},
          objects=line_objects([("Sales", ACTUAL, 2.5), ("Sales LY", LY, 2, "dashed")]),
          container=panel(meas("Title Trend"), "Peaks: Thanksgiving and the week before Christmas"),
          alt="Weekly sales for the last 52 weeks against the same weeks a year earlier",
          filters=[("Dates", "Window", "Last 52 weeks")])
    p.add("waterfallChart", 842, ROW1_Y, 414, ROW1_H, {"Category": [col("Stores", "Type")], "Y": [meas("Sales Change vs 2011")]},
          names={"_Measures.Sales Change vs 2011": "Change vs 2011"},
          objects={**axes(val_units=1000000), **labels(units=1000000, precision=1),
                   "sentimentColors": [{"properties": {"increaseFill": color(POS), "decreaseFill": color(NEG), "totalFill": color(ACTUAL)}}],
                   **legend(False)},
          container=panel("Where the 2012 growth came from, by store type", "Jan–Oct 2012 vs the same weeks of 2011"),
          alt="Waterfall of the change in sales against 2011 by store type")
    y2, h2 = ROW2_Y, BOTTOM - ROW2_Y
    top = p.add("clusteredBarChart", M, y2, 360, h2, {"Category": [col("Depts", "Dept Label")], "Y": [meas("Dept Top 8 Sales")]},
                names={"_Measures.Dept Top 8 Sales": "Sales, 52 wks"}, sort=(meas("Dept Top 8 Sales"), "Descending"), name="deptTop",
                objects={**axes(val=False), **labels(units=1000000, precision=0),
                         "dataPoint": [{"properties": {"fill": color(ACTUAL)}}]},
                container=panel(meas("Title Top Depts")), alt="Eight biggest departments by sales")
    p.add("clusteredBarChart", M, y2, 360, h2, {"Category": [col("Depts", "Dept Label")], "Y": [meas("Dept Movers")]},
          names={"_Measures.Dept Movers": "Change vs 2011"}, sort=(meas("Dept Movers"), "Descending"), name="deptMovers",
          hidden=True,
          objects={**axes(val=False), **labels(units=1000000, precision=1), "dataPoint": [by_measure_fill("Dept Movers Colour")]},
          container=panel("Biggest gains and losses vs 2011 (Jan–Oct)"), alt="Five departments that gained and lost the most")
    p.add("bookmarkNavigator", M + 360 - 156, y2 + 6, 148, 26, objects=toggle_style("deptView"), container=bare(),
          name="deptToggle", alt="Switch the department view")
    p.add("pivotTable", M + 360 + G, y2, 470, h2, {"Rows": [col("Dates", "Year")], "Columns": [col("Dates", "MonthName")],
                                           "Values": [meas("Avg Weekly Sales $M")]},
          names={"_Measures.Avg Weekly Sales $M": "Avg week", "Dates.Year": "Year"},
          objects={**heat("Avg Weekly Sales $M", CARD, "#C98A26", mid=None, size=9),
                   "subTotals": [{"properties": {"rowSubtotals": lit(False), "columnSubtotals": lit(False)}}]},
          container=panel("Seasonality: average weekly sales by month ($M)", "Nov–Dec 2012 still to come"),
          alt="Heatmap of average weekly sales by month and year", filters=[("Dates", "Period", "Actual")])
    insights(p, M + 360 + G + 470 + G, y2, W - M - (M + 360 + G + 470 + G), h2, "Insight Overview", "What the numbers say")
    return p


def toggle_style(group):
    return {"bookmarks": [{"properties": {"bookmarkGroup": lit(group)}}],
            "fill": [{"properties": {"fillColor": color(CARD_ALT)}, "selector": {"id": "default"}},
                     {"properties": {"fillColor": color(ACTUAL)}, "selector": {"id": "selected"}}],
            "text": [{"properties": {"fontColor": color(INK), "fontSize": lit(9), "fontFamily": lit(SEMI)}, "selector": {"id": "default"}},
                     {"properties": {"fontColor": color(HEADER)}, "selector": {"id": "selected"}}],
            "outline": [{"properties": {"show": lit(False)}, "selector": {"id": "default"}}],
            "shape": [{"properties": {"tileShape": lit("rectangleRounded"), "roundEdge": lit(5)}, "selector": {"id": "default"}}]}


def heat(m, lo, hi, mid=0, size=10, span=None, padding=3):
    rule = {"min": {"color": {"Literal": {"Value": f"'{lo}'"}}}, "max": {"color": {"Literal": {"Value": f"'{hi}'"}}},
            "nullColoringStrategy": {"strategy": {"Literal": {"Value": "'asZero'"}}}}
    kind = "linearGradient2"
    if mid is not None:
        rule["mid"] = {"color": {"Literal": {"Value": f"'{CARD}'"}}, "value": {"Literal": {"Value": f"{mid}D"}}}
        kind = "linearGradient3"
    if span:
        rule["min"]["value"] = {"Literal": {"Value": f"{-span}D"}}
        rule["max"]["value"] = {"Literal": {"Value": f"{span}D"}}
    return {"values": [{"properties": {"fontSize": lit(size), "fontColor": color(INK)}},
                       {"properties": {"backColor": {"solid": {"color": {"expr": {"FillRule": {"Input": meas(m), "FillRule": {kind: rule}}}}}}},
                        "selector": {**ALL_ROWS, "metadata": f"_Measures.{m}"}}],
            "columnHeaders": [{"properties": {"fontSize": lit(size), "fontColor": color(MUTED), "backColor": color(CARD)}}],
            "rowHeaders": [{"properties": {"fontSize": lit(size), "fontColor": color(INK), "backColor": color(CARD)}}],
            "grid": [{"properties": {"gridVertical": lit(True), "gridVerticalColor": color(CARD), "gridHorizontal": lit(True),
                                     "gridHorizontalColor": color(CARD), "rowPadding": lit(padding)}}]}


def table_style(size=10):
    return {"values": [{"properties": {"fontSize": lit(size), "fontColor": color(INK), "backColorPrimary": color(CARD),
                                       "backColorSecondary": color(CARD_ALT)}}],
            "columnHeaders": [{"properties": {"fontSize": lit(size), "fontColor": color(MUTED), "fontFamily": lit(SEMI),
                                              "backColor": color(CARD), "wordWrap": lit(True)}}],
            "rowHeaders": [{"properties": {"fontSize": lit(size), "fontColor": color(INK), "backColor": color(CARD)}}],
            "grid": [{"properties": {"gridHorizontal": lit(True), "gridHorizontalColor": color(GRID), "gridVertical": lit(False),
                                     "rowPadding": lit(4)}}],
            "subTotals": [{"properties": {"rowSubtotals": lit(False), "columnSubtotals": lit(False)}}]}


def font_by(m_value, m_colour):
    return {"properties": {"fontColor": color(meas(m_colour))}, "selector": {**ALL_ROWS, "metadata": f"_Measures.{m_value}"}}


def stores_page():
    p = Page("stores", "Stores")
    header(p, "Store Performance", "45 stores · productivity and growth, last 52 weeks")
    slicer(p, M, 180, col("Stores", "Type"), "Store type")
    slicer(p, M + 192, 180, col("Stores", "Status"), "Status")
    note(p, 760, 496, "Right-click a store and choose Drill through › Store Report")
    kpi(p, 0, 6, "Stores", "Store Count", "KPI Count Detail")
    kpi(p, 1, 6, "Median sales per sq ft", "Median Sales per Sq Ft", "KPI Median Detail")
    kpi(p, 2, 6, "Most productive", "KPI Best Sq Ft", "KPI Best Sq Ft Detail", POS)
    kpi(p, 3, 6, "Least productive", "KPI Low Sq Ft", "KPI Low Sq Ft Detail", NEG)
    kpi(p, 4, 6, "Growing / behind", "KPI Growing", "KPI Spread")
    kpi(p, 5, 6, "Need attention", "Stores Needing Attention", "KPI Attention Detail", NEG, value_colour=NEG)
    hh = BOTTOM - ROW1_Y
    store = col("Stores", "Store Label")
    p.add("scatterChart", M, ROW1_Y, 610, hh,
          {"Category": [store], "X": [meas("Store Size")], "Y": [meas("Sales per Sq Ft")], "Series": [col("Stores", "Type")]},
          names={"_Measures.Store Size": "Store size (sq ft)", "_Measures.Sales per Sq Ft": "Sales per sq ft"},
          objects={**axes(cat_title="Store size (sq ft)", val_title="Sales per sq ft, 52 wks"), **legend(True),
                   "categoryLabels": [{"properties": {"show": lit(True), "fontSize": lit(9), "color": color(MUTED)}}],
                   "bubbles": [{"properties": {"bubbleSize": lit(4)}}]},
          container=panel("Bigger stores do not sell more per square foot", "Each dot is a store · hover for details",
                          tooltip_page="storetip"),
          name="storeMap", alt="Store size against sales per square foot, coloured by store type")
    p.add("clusteredBarChart", M, ROW1_Y, 610, hh, {"Category": [store], "Y": [meas("Vs Type Median")]},
          names={"_Measures.Vs Type Median": "Vs type median"}, sort=(meas("Vs Type Median"), "Descending"),
          objects={**axes(val=False), **labels(), "dataPoint": [by_measure_fill("KPI Vs Median Colour")]},
          container=panel("Sales per sq ft against the median store of the same type", "Green = above its type, red = below",
                          tooltip_page="storetip"),
          name="storeRank", hidden=True, alt="Stores ranked by sales per square foot against their type median")
    p.add("decompositionTreeVisual", M, ROW1_Y, 610, hh,
          {"Analyze": [meas("Sales Change vs 2011")], "ExplainBy": [col("Stores", "Type"), store, col("Depts", "Dept Label")]},
          names={"_Measures.Sales Change vs 2011": "Change vs 2011"},
          container=panel("What drives the change vs 2011", "Type › store › department · click + to go deeper"),
          name="storeDrivers", hidden=True, alt="Decomposition tree of the change in sales against 2011",
          objects={"tree": [{"properties": {"effectiveBarsPerLevel": lit(5)}}]})
    drivers = p.visuals[-1]["visual"]
    for i, prj in enumerate(drivers["query"]["queryState"]["ExplainBy"]["projections"]):
        prj["active"] = i == 0
    drivers["expansionStates"] = [{"roles": ["ExplainBy"], "levels": [
        {"queryRefs": ["Stores.Type"], "isCollapsed": True, "isPinned": True},
        {"queryRefs": ["Stores.Store Label"], "isCollapsed": True},
        {"queryRefs": ["Depts.Dept Label"], "isCollapsed": True}], "root": {}}]
    p.add("bookmarkNavigator", M + 610 - 236, ROW1_Y + 8, 228, 26, objects=toggle_style("storeView"), container=bare(),
          name="storeToggle", alt="Switch the store view")
    p.add("pivotTable", 646, ROW1_Y, 610, hh,
          {"Rows": [store], "Values": [meas("Rank per Sq Ft"), meas("Store Type"), meas("Sales 52w $M"), meas("Sales per Sq Ft"),
                                       meas("Vs Type Median"), meas("Store YoY"), meas("Status Label")]},
          names={"Stores.Store Label": "Store", "_Measures.Rank per Sq Ft": "Rank", "_Measures.Store Type": "Type",
                 "_Measures.Sales 52w $M": "Sales, 52 wks", "_Measures.Sales per Sq Ft": "Per sq ft",
                 "_Measures.Vs Type Median": "Vs type", "_Measures.Store YoY": "vs 2011", "_Measures.Status Label": "Status"},
          sort=(meas("Sales per Sq Ft"), "Descending"),
          objects={**table_style(10),
                   "values": table_style(10)["values"] + [font_by("Vs Type Median", "KPI Vs Median Colour"),
                                                          font_by("Store YoY", "KPI Store YoY Colour"),
                                                          font_by("Status Label", "Status Colour")]},
          container=panel("Store leaderboard · ranked by sales per sq ft", tooltip_page="storetip"),
          alt="Store leaderboard with productivity, growth and status")
    return p


def holidays_page():
    p = Page("holidays", "Holidays & Markdowns")
    header(p, "Holidays & Markdowns", "Holiday lift vs normal weeks · markdowns from Nov 2011")
    slicer(p, M, 200, col("HolidayDept", "Holiday"), "Holiday (extra stock chart)")
    slicer(p, M + 212, 200, col("Markdown Change", "Markdown Change"), "What-if: markdown change", single=True)
    kpi(p, 0, 6, "Pre-Christmas lift", "Lift Pre-Christmas", "KPI Pre-Christmas Detail", value_colour=POS)
    kpi(p, 1, 6, "Thanksgiving lift", "Lift Thanksgiving", "KPI Thanksgiving Detail", value_colour=POS)
    kpi(p, 2, 6, "Stores up, Pre-Christmas", "KPI Stores Up", "KPI Stores Up Detail")
    kpi(p, 3, 6, "'Christmas' week (flagged)", "Lift Christmas Flagged", "KPI Flagged Detail", value_colour=NEG)
    kpi(p, 4, 6, "Markdown spend", "Markdown % of Sales", "KPI Markdown Detail")
    kpi(p, 5, 6, "What-if sales change", "Projected Sales Change", "KPI What-if Detail")
    h1 = 214
    p.add("clusteredBarChart", M, ROW1_Y, 360, h1, {"Category": [col("HolidayLift", "Holiday")], "Y": [meas("Holiday Lift")],
                                                     "Tooltips": [meas("Lift Low 95"), meas("Lift High 95"), meas("Stores Up Share")]},
          names={"_Measures.Holiday Lift": "Lift", "_Measures.Lift Low 95": "95% low", "_Measures.Lift High 95": "95% high",
                 "_Measures.Stores Up Share": "Stores above normal"},
          sort=(meas("Holiday Lift"), "Descending"),
          objects={**axes(val=False), **labels(), "dataPoint": [by_measure_fill("Holiday Lift Colour")]},
          container=panel("Sales lift by holiday week"),
          alt="Average sales lift for each holiday week")
    p.add("clusteredBarChart", M + 360 + G, ROW1_Y, 380, h1, {"Category": [col("Depts", "Dept Label")], "Y": [meas("Extra Stock Top 5")],
                                                       "Tooltips": [meas("Dept Holiday Lift")]},
          names={"_Measures.Extra Stock Top 5": "Extra sales per year", "_Measures.Dept Holiday Lift": "Lift vs normal week"},
          sort=(meas("Extra Stock Top 5"), "Descending"),
          objects={**axes(val=False), **labels(units=1000000, precision=1), "dataPoint": [{"properties": {"fill": color(ACTUAL)}}]},
          container=panel("Departments that need the most extra stock", meas("Title Extra Stock")),
          alt="Ten departments with the most extra holiday demand")
    insights(p, M + 360 + G + 380 + G, ROW1_Y, W - M - (M + 360 + G + 380 + G), h1, "Insight Holidays", "What it means for stock and promotions")
    y2, h2 = ROW1_Y + h1 + G, BOTTOM - (ROW1_Y + h1 + G)
    p.add("pivotTable", M, y2, 640, h2, {"Rows": [col("Depts", "Dept Label")], "Columns": [col("Dates", "MonthName")],
                                         "Values": [meas("Seasonal Index")]},
          names={"Depts.Dept Label": "Department"},
          objects={**heat("Seasonal Index", HEAT_LO, HEAT_HI, mid=0, size=9, span=0.3, padding=1),
                   "subTotals": [{"properties": {"rowSubtotals": lit(False), "columnSubtotals": lit(False)}}]},
          container=panel("Seasonal demand: eight biggest departments vs their normal week",
                          "Gold = busier, red = quieter · scale capped at ±30%"),
          alt="Heatmap of seasonal demand by department and month")
    p.add("scatterChart", M + 640 + G, y2, W - M - (M + 640 + G), h2,
          {"Category": [col("Stores", "Store Label")], "X": [meas("Markdown % of Sales")], "Y": [meas("Store YoY")],
           "Series": [col("Stores", "Type")], "Tooltips": [meas("Markdown")]},
          names={"_Measures.Markdown % of Sales": "Markdown % of sales", "_Measures.Store YoY": "Growth vs 2011"},
          objects={**axes(cat_title="Markdown % of sales", val_title="Growth vs 2011"), **legend(True),
                   "bubbles": [{"properties": {"bubbleSize": lit(3)}}]},
          container=panel(meas("Title Markdown"), tooltip_page="storetip"),
          alt="Markdown share of sales against store growth")
    return p


def forecast_page():
    p = Page("forecast", "Forecast")
    header(p, "Forecast Accuracy", "STL + ETS per store · tested on 24 unseen weeks")
    slicer(p, M, 180, col("Stores", "Store Label"), "Store")
    slicer(p, M + 192, 180, col("Stores", "Type"), "Store type")
    note(p, 760, 496, "Errors are out-of-sample: each forecast was made before its test weeks")
    kpi(p, 0, 6, "WAPE", "Model WAPE", "KPI WAPE Detail", "KPI WAPE Colour")
    kpi(p, 1, 6, "MAE", "Model MAE", "KPI MAE Detail", units=1000, precision=1)
    kpi(p, 2, 6, "RMSE", "Model RMSE", "KPI RMSE Detail", units=1000, precision=1)
    kpi(p, 3, 6, "MAPE", "Model MAPE", "KPI MAPE Detail")
    kpi(p, 4, 6, "Bias", "Model Bias", "KPI Bias Detail")
    kpi(p, 5, 6, "Benchmark WAPE", "Naive WAPE", "KPI Naive Detail")
    main = [("Actual Sales", ACTUAL, 2.5), ("Model BT Forecast", FCST, 2, "dashed"), ("Forecast", FCST, 2.5),
            ("Forecast High 95", BAND, 1, "dotted"), ("Forecast High 80", BAND, 1.5), ("Forecast Low 80", BAND, 1.5),
            ("Forecast Low 95", BAND, 1, "dotted")]
    p.add("lineChart", M, ROW1_Y, 806, ROW1_H, {"Category": [col("Dates", "Date")], "Y": [meas(s[0]) for s in main]},
          names={"_Measures.Actual Sales": "Actual", "_Measures.Model BT Forecast": "Tested forecast", "_Measures.Forecast": "Next 8 weeks",
                 "_Measures.Forecast High 95": "95% high", "_Measures.Forecast High 80": "80% high",
                 "_Measures.Forecast Low 80": "80% low", "_Measures.Forecast Low 95": "95% low"},
          objects=line_objects(main), container=panel(meas("Title Forecast")),
          alt="Actual sales, out-of-sample forecast and next eight weeks with ranges", filters=[("Dates", "Year", 2012)])
    p.add("clusteredBarChart", 842, ROW1_Y, 414, ROW1_H, {"Category": [col("Backtest", "Method Name")], "Y": [meas("WAPE")]},
          names={"_Measures.WAPE": "WAPE"}, sort=(meas("WAPE"), "Ascending"),
          objects={**axes(val=False), **labels(), "dataPoint": [by_measure_fill("Method Colour")]},
          container=panel("WAPE by method on the same test weeks", "Lower is better · teal = chosen method"),
          alt="Forecast error by method")
    y2, h2, w3 = ROW2_Y, BOTTOM - ROW2_Y, 397
    p.add("clusteredColumnChart", M, y2, w3, h2, {"Category": [col("Backtest", "Weeks Ahead")], "Y": [meas("Model WAPE")]},
          names={"_Measures.Model WAPE": "WAPE"},
          objects={**axes(cat_title="Weeks ahead", val=False),
                   **{"categoryAxis": [{"properties": {"axisType": lit("Categorical"), "fontSize": lit(10), "labelColor": color(MUTED),
                                                        "showAxisTitle": lit(True), "titleText": lit("Weeks ahead"), "titleFontSize": lit(10)}}]}, **labels(), "dataPoint": [{"properties": {"fill": color(FCST)}}]},
          container=panel("Error by weeks ahead", "WAPE of the chosen method"), alt="Forecast error by forecast horizon")
    p.add("clusteredColumnChart", M + w3 + G, y2, w3, h2, {"Category": [col("Backtest", "Test Period")],
                                                         "Y": [meas("Model WAPE"), meas("Naive WAPE")]},
          names={"_Measures.Model WAPE": "STL + ETS", "_Measures.Naive WAPE": "Same week last year"},
          objects={**axes(val=False), **labels(), **legend(True),
                   "dataPoint": [{"properties": {"fill": color(FCST)}, "selector": {"metadata": "_Measures.Model WAPE"}},
                                 {"properties": {"fill": color(LY)}, "selector": {"metadata": "_Measures.Naive WAPE"}}]},
          container=panel("Error by test period vs the benchmark"), alt="Forecast error by test period")
    p.add("pivotTable", 842, y2, 414, h2, {"Rows": [col("Stores", "Store Label")], "Values": [meas("Model WAPE"), meas("Model Bias"), meas("Model MAE")]},
          names={"Stores.Store Label": "Store", "_Measures.Model WAPE": "WAPE", "_Measures.Model Bias": "Bias", "_Measures.Model MAE": "MAE"},
          sort=(meas("Model WAPE"), "Descending"),
          objects={**table_style(10),
                   "values": table_style(10)["values"] + heat("Model WAPE", CARD, "#9A3F37", mid=None)["values"][1:]},
          container=panel("Where the forecast is weakest", "Stores ranked by WAPE", tooltip_page="storetip"),
          alt="Stores ranked by forecast error")
    return p


def store_report_page():
    p = Page("storereport", "Store Report", kind="Drillthrough")
    header(p, "Store Report", "One store: history, position and the next 8 weeks", back=True)
    slicer(p, M, 180, col("Stores", "Store Label"), "Store", single=True)
    note(p, 760, 496, "Opened by drill-through? The store is already set; Back returns")
    kpi(p, 0, 6, "Store", "Store Title", "Store Subtitle")
    kpi(p, 1, 6, "Sales, last 52 weeks", "KPI Sales 52w", "KPI Store YoY Delta", "KPI Store YoY Colour")
    kpi(p, 2, 6, "Sales per sq ft", "Sales per Sq Ft", "KPI Vs Median Delta", "KPI Vs Median Colour")
    kpi(p, 3, 6, "Rank (sales per sq ft)", "KPI Rank", "KPI Rank Detail")
    kpi(p, 4, 6, "Next 8 weeks forecast", "Forecast", "KPI Forecast Delta", "KPI Forecast Colour", units=0, precision=1)
    kpi(p, 5, 6, "Forecast error (WAPE)", "Model WAPE", "KPI WAPE Detail", "KPI WAPE Colour")
    series = [("Actual Sales", ACTUAL, 2.5), ("Sales LY", LY, 1.5, "dashed"), ("Forecast", FCST, 2.5),
              ("Forecast High 80", BAND, 1.5), ("Forecast Low 80", BAND, 1.5)]
    p.add("lineChart", M, ROW1_Y, 806, ROW1_H, {"Category": [col("Dates", "Date")], "Y": [meas(s[0]) for s in series]},
          names={"_Measures.Actual Sales": "Actual", "_Measures.Sales LY": "Year before", "_Measures.Forecast": "Forecast",
                 "_Measures.Forecast High 80": "80% high", "_Measures.Forecast Low 80": "80% low"},
          objects=line_objects(series), container=panel(meas("Title Store Trend")),
          alt="Store weekly sales, last year and forecast", filters=[("Dates", "Window", ["Last 52 weeks", "Next 8 weeks"])])
    p.add("clusteredBarChart", 842, ROW1_Y, 414, BOTTOM - ROW1_Y, {"Category": [col("Depts", "Dept Label")], "Y": [meas("Dept Top 8 Sales")],
                                                                   "Tooltips": [meas("Dept Share")]},
          names={"_Measures.Dept Top 8 Sales": "Sales, 52 wks", "_Measures.Dept Share": "Share of store"},
          sort=(meas("Dept Top 8 Sales"), "Descending"),
          objects={**axes(val=False), **labels(units=0, precision=1), "dataPoint": [{"properties": {"fill": color(ACTUAL)}}]},
          container=panel(meas("Title Top Depts"), "Last 52 weeks"), alt="Eight biggest departments in the store")
    y2, h2, w3 = ROW2_Y, BOTTOM - ROW2_Y, 397
    p.add("clusteredBarChart", M, y2, w3, h2, {"Category": [col("Depts", "Dept Label")], "Y": [meas("Dept Movers")]},
          names={"_Measures.Dept Movers": "Change vs 2011"}, sort=(meas("Dept Movers"), "Descending"),
          objects={**axes(val=False), **labels(units=0, precision=1), "dataPoint": [by_measure_fill("Dept Movers Colour")]},
          container=panel("Departments gaining and losing vs 2011 (Jan–Oct)"), alt="Departments with the biggest change against 2011")
    bt = [("Model BT Actual", ACTUAL, 2), ("Model BT Forecast", FCST, 2, "dashed")]
    p.add("lineChart", M + w3 + G, y2, w3, h2, {"Category": [col("Dates", "Date")], "Y": [meas(s[0]) for s in bt]},
          names={"_Measures.Model BT Actual": "Actual", "_Measures.Model BT Forecast": "Forecast"},
          objects={**line_objects(bt), "categoryAxis": [{"properties": {"show": lit(True), "fontSize": lit(8), "labelColor": color(MUTED),
                                                                         "showAxisTitle": lit(False), "gridlineShow": lit(False)}}]},
          container=panel("Back-test: forecast vs actual, May – Oct 2012"),
          alt="Back-test forecast against actual sales for the store")
    p.filters = [{"name": "Filter" + uid("dt-store"), "field": col("Stores", "Store Label"), "type": "Categorical", "howCreated": "Drillthrough"}]
    return p


def store_tooltip_page():
    p = Page("storetip", "Store tooltip", width=320, height=240, kind="Tooltip", hidden=True)
    p.box(0, 0, 320, 240)
    p.card(8, 6, 200, 34, "Store Title", size=16, colour=INK)
    p.card(170, 10, 142, 26, "Store Subtitle", size=9, colour=MUTED, font=FONT)
    for i, (label, m, units, cm) in enumerate([("Sales, 52 wks", "Sales 52w", 1000000, None), ("Per sq ft", "Sales per Sq Ft", None, None),
                                               ("vs 2011", "Store YoY", None, "KPI Store YoY Colour")]):
        x = 8 + i * 104
        p.text(x, 44, 100, 20, [[(label.upper(), 8, MUTED, SEMI)]], align="center")
        p.card(x, 60, 100, 32, m, size=15, colour=cm or ACTUAL, units=units, precision=1 if units else None)
    p.add("lineChart", 4, 98, 312, 138, {"Category": [col("Dates", "Date")], "Y": [meas("Sales"), meas("Sales LY")]},
          names={"_Measures.Sales": "Last 52 weeks", "_Measures.Sales LY": "Year before"},
          objects={**line_objects([("Sales", ACTUAL, 2), ("Sales LY", LY, 1.5, "dashed")]), **axes(cat=False, val=False), **legend(True)},
          container=bare(), filters=[("Dates", "Window", "Last 52 weeks")])
    return p


THEME = {
    "name": "Retail Executive",
    "dataColors": [TYPE_A, TYPE_B, TYPE_C, FCST, POS, NEG, NEUTRAL, LY],
    "foreground": INK, "foregroundNeutralSecondary": MUTED, "foregroundNeutralTertiary": LY, "background": CARD,
    "backgroundLight": BG, "backgroundNeutral": GRID, "tableAccent": ACTUAL, "good": POS, "neutral": FCST, "bad": NEG,
    "maximum": ACTUAL, "center": CARD, "minimum": NEG,
    "textClasses": {
        "title": {"fontFace": SEMI, "fontSize": 12, "color": INK},
        "header": {"fontFace": SEMI, "fontSize": 12, "color": INK},
        "label": {"fontFace": FONT, "fontSize": 10, "color": MUTED},
        "callout": {"fontFace": SEMI, "fontSize": 24, "color": INK},
        "largeTitle": {"fontFace": SEMI, "fontSize": 18, "color": INK}},
    "visualStyles": {
        "page": {"*": {"background": [{"color": {"solid": {"color": BG}}, "transparency": 0}],
                       "outspace": [{"color": {"solid": {"color": BG}}, "transparency": 0}]}},
        "*": {"*": {"border": [{"show": True, "color": {"solid": {"color": GRID}}, "radius": 10}],
                    "background": [{"show": True, "color": {"solid": {"color": CARD}}, "transparency": 0}],
                    "dropShadow": [{"show": False}],
                    "title": [{"fontSize": 12, "fontFamily": SEMI, "fontColor": {"solid": {"color": INK}}}],
                    "categoryAxis": [{"fontSize": 10, "labelColor": {"solid": {"color": MUTED}}}],
                    "valueAxis": [{"fontSize": 10, "labelColor": {"solid": {"color": MUTED}},
                                   "gridlineColor": {"solid": {"color": GRID}}, "gridlineStyle": "dotted"}],
                    "legend": [{"fontSize": 10, "labelColor": {"solid": {"color": MUTED}}}],
                    "labels": [{"fontSize": 10}]}},
        "slicer": {"*": {"items": [{"background": {"solid": {"color": CARD}}, "fontColor": {"solid": {"color": INK}}}],
                         "header": [{"fontColor": {"solid": {"color": MUTED}}}]}},
        "tooltipStyle": {"*": {"tooltip": [{"titleFontColor": {"solid": {"color": MUTED}}, "valueFontColor": {"solid": {"color": INK}},
                                            "fontSize": 10, "background": {"solid": {"color": CARD}}}]}}},
}


def write_report(pages):
    shutil.rmtree(REPORT, ignore_errors=True)
    d = REPORT / "definition"
    (d / "pages").mkdir(parents=True)
    res = REPORT / "StaticResources" / "RegisteredResources"
    res.mkdir(parents=True)
    (res / "RetailExecutive.json").write_text(json.dumps(THEME, indent=2))
    (REPORT / "definition.pbir").write_text(json.dumps({
        "$schema": f"{SCHEMA}/item/report/definitionProperties/2.0.0/schema.json",
        "version": "4.0", "datasetReference": {"byPath": {"path": "../Retail.SemanticModel"}}}, indent=2))
    (REPORT / ".platform").write_text(json.dumps({
        "$schema": f"{SCHEMA}/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "Report", "displayName": "Retail"},
        "config": {"version": "2.0", "logicalId": str(uuid.uuid5(uuid.NAMESPACE_URL, "retail-report"))}}, indent=2))
    (d / "version.json").write_text(json.dumps({
        "$schema": f"{SCHEMA}/item/report/definition/versionMetadata/1.0.0/schema.json", "version": "2.0.0"}, indent=2))
    (d / "report.json").write_text(json.dumps({
        "$schema": f"{SCHEMA}/item/report/definition/report/3.3.0/schema.json",
        "themeCollection": {"customTheme": {"name": "RetailExecutive.json", "reportVersionAtImport": {"visual": "2.13.0", "page": "2.1.0", "report": "3.3.0"},
                                            "type": "RegisteredResources"}},
        "resourcePackages": [{"name": "RegisteredResources", "type": "RegisteredResources",
                              "items": [{"name": "RetailExecutive.json", "path": "RetailExecutive.json", "type": "CustomTheme"}]}],
        "settings": {"useStylableVisualContainerHeader": True, "defaultDrillFilterOtherVisuals": True,
                     "allowChangeFilterTypes": True, "useEnhancedTooltips": True}}, indent=2))
    (d / "pages" / "pages.json").write_text(json.dumps({
        "$schema": f"{SCHEMA}/item/report/definition/pagesMetadata/1.1.0/schema.json",
        "pageOrder": [p.name for p in pages], "activePageName": pages[0].name}, indent=2))
    for p in pages:
        pd_ = d / "pages" / p.name
        (pd_ / "visuals").mkdir(parents=True)
        page = {"$schema": f"{SCHEMA}/item/report/definition/page/2.1.0/schema.json",
                "name": p.name, "displayName": p.display, "displayOption": "FitToPage",
                "height": p.height, "width": p.width}
        if p.hidden:
            page["visibility"] = "HiddenInViewMode"
        if p.kind == "Drillthrough":
            page["type"] = "Drillthrough"
            f0 = p.filters[0]
            page["pageBinding"] = {"name": uid("binding-" + p.name), "type": "Drillthrough", "parameters": [
                {"name": "Param_" + f0["name"], "boundFilter": f0["name"], "fieldExpr": f0["field"]}]}
        if p.kind == "Tooltip":
            page["type"] = "Tooltip"
            page["pageBinding"] = {"name": uid("binding-" + p.name), "type": "Tooltip", "parameters": []}
        if p.filters:
            page["filterConfig"] = {"filters": p.filters}
        (pd_ / "page.json").write_text(json.dumps(page, indent=2, ensure_ascii=False))
        for v in p.visuals:
            vd = pd_ / "visuals" / v["name"]
            vd.mkdir()
            (vd / "visual.json").write_text(json.dumps(v, indent=2, ensure_ascii=False))


# bookmark groups: group -> (display, page, [(bookmark, label, visible visual)], [all visuals])
BOOKMARKS = {
    "deptView": ("Departments", "overview", [("bmDeptTop", "Biggest", "deptTop"), ("bmDeptMovers", "Movers", "deptMovers")]),
    "storeView": ("Stores", "stores", [("bmStoreMap", "Map", "storeMap"), ("bmStoreRank", "Ranking", "storeRank"),
                                       ("bmStoreDrivers", "Drivers", "storeDrivers")]),
}


def write_bookmarks(pages):
    d = REPORT / "definition" / "bookmarks"
    d.mkdir(parents=True, exist_ok=True)
    types = {v["name"]: v["visual"]["visualType"] for p in pages for v in p.visuals}
    groups = []
    for group, (display, page, items) in BOOKMARKS.items():
        groups.append({"name": group, "displayName": display, "children": [b[0] for b in items]})
        targets = [b[2] for b in items]
        for name, label, show in items:
            hidden = {t: {"singleVisual": {"visualType": types[t], "display": {"mode": "hidden"}}} for t in targets if t != show}
            (d / f"{name}.bookmark.json").write_text(json.dumps({
                "$schema": f"{SCHEMA}/item/report/definition/bookmark/2.1.0/schema.json",
                "displayName": label, "name": name,
                "options": {"targetVisualNames": targets, "suppressData": True, "suppressActiveSection": True},
                "explorationState": {"version": "1.3", "activeSection": page, "sections": {page: {"visualContainers": hidden}}}},
                indent=2))
    (d / "bookmarks.json").write_text(json.dumps({
        "$schema": f"{SCHEMA}/item/report/definition/bookmarksMetadata/1.0.0/schema.json", "items": groups}, indent=2))


def main():
    write_model()
    pages = [overview(), stores_page(), holidays_page(), forecast_page(), store_report_page(), store_tooltip_page()]
    write_report(pages)
    write_bookmarks(pages)
    (HERE / "Retail.pbip").write_text(json.dumps({
        "$schema": f"{SCHEMA}/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0", "artifacts": [{"report": {"path": "Retail.Report"}}], "settings": {"enableAutoRecovery": True}}, indent=2))
    (HERE / ".gitignore").write_text("**/.pbi/localSettings.json\n**/.pbi/cache.abf\n")
    print("pages:", [p.display for p in pages], "visuals:", sum(len(p.visuals) for p in pages), "measures:", len(MEASURES))


if __name__ == "__main__":
    main()
