"""Generate the Power BI project (PBIP: TMDL semantic model + PBIR report) from the marts.

    python powerbi/build_pbip.py

Writes powerbi/Retail.pbip, powerbi/Retail.SemanticModel and powerbi/Retail.Report.
The model reads the CSV marts from this repository on GitHub, so it refreshes on any machine;
change the MartsUrl parameter to a local folder URL if you prefer.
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

# ---- design system: light retail theme, one accent, one alert colour ----
INK, MUTED, GRID, BG, CARD = "#1F2A37", "#6B7785", "#E6E9EE", "#F4F6F8", "#FFFFFF"
BLUE, BLUE_LIGHT, AMBER, RED, GREEN = "#1F6FB2", "#9CC3E4", "#E8A33D", "#C8553D", "#3C8D5A"
FONT = "Segoe UI"


def uid(name: str) -> str:
    return uuid.uuid5(uuid.NAMESPACE_URL, "retail-pbip/" + name).hex[:20]


def lineage(name: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "retail-lineage/" + name))


# =====================================================================  semantic model (TMDL)
# table: (csv file, [(column, tmdl type, format, summarize)])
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
    "Accuracy": ("forecast_accuracy.csv", [
        ("Method Name", "string", None, "none"),
        ("Level", "string", None, "none"), ("Method", "string", None, "none"), ("WMAE", "double", "#,0", "sum"),
        ("MAPE", "double", "0.0%", "average"), ("Origins", "int64", "0", "none"), ("Best", "boolean", None, "none"),
        ("VsSeasonalNaive", "double", "0%", "average")]),
}

M_TYPES = {"int64": "Int64.Type", "double": "type number", "string": "type text", "dateTime": "type date", "boolean": "type logical"}

MEASURES = [  # (name, DAX, format, folder, description)
    ("Sales", "SUM ( StoreWeek[Sales] )", "$#,0", "Sales", "Weekly sales in the current filter, returns included."),
    ("Sales LY", "VAR LastYearWeeks = VALUES ( Dates[DateLY] ) RETURN CALCULATE ( [Sales], TREATAS ( LastYearWeeks, Dates[Date] ) )",
     "$#,0", "Sales", "Sales of the same weeks one year (52 weeks) earlier."),
    ("YoY %", "DIVIDE ( [Sales] - [Sales LY], [Sales LY] )", "+0.0%;-0.0%;0.0%", "Sales", "Change against the same weeks last year."),
    ("Avg Weekly Sales", "AVERAGEX ( VALUES ( Dates[Date] ), [Sales] )", "$#,0", "Sales", "Average sales per week in the selection."),
    ("Sales 52w", "SUM ( Stores[Sales52w] )", "$#,0", "Stores", "Sales in the 52 weeks to 26 Oct 2012."),
    ("Sales per Sq Ft", "DIVIDE ( SUM ( Stores[Sales52w] ), SUM ( Stores[Size] ) )", "$#,0", "Stores",
     "Last 52 weeks' sales per square foot of store space."),
    ("Stores Shrinking", "COUNTROWS ( FILTER ( Stores, Stores[YoYGrowth] < 0 ) )", "0", "Stores",
     "Stores whose Jan-Oct 2012 sales were below the same weeks of 2011."),
    ("Store Size", "SUM ( Stores[Size] )", "#,0", "Stores", "Selling space in square feet."),
    ("Store Count", "DISTINCTCOUNT ( Stores[Store] )", "0", "Stores", "Stores in the selection."),
    ("Store YoY", "DIVIDE ( SUM ( Stores[SalesYTD2012] ), SUM ( Stores[SalesYTD2011] ) ) - 1", "+0.0%;-0.0%;0.0%", "Stores",
     "Jan-Oct 2012 against the same weeks of 2011."),
    ("Dept Sales 52w", "SUM ( StoreDept[Sales52w] )", "$#,0", "Departments", "Department sales, last 52 weeks."),
    ("Dept Share", "DIVIDE ( [Dept Sales 52w], CALCULATE ( [Dept Sales 52w], ALL ( Depts ) ) )", "0.0%", "Departments",
     "Share of the selection's sales."),
    ("Dept YoY", "VAR LastYear = SUM ( StoreDept[SalesYTD2011] ) RETURN IF ( LastYear >= 5000000, DIVIDE ( SUM ( StoreDept[SalesYTD2012] ), LastYear ) - 1 )",
     "+0.0%;-0.0%;0.0%", "Departments", "Department growth, Jan-Oct 2012 vs 2011 (departments with at least $5M last year)."),
    ("Holiday Lift", "AVERAGE ( HolidayLift[Lift] )", "+0%;-0%;0%", "Holidays", "Average store lift against nearby normal weeks."),
    ("Dept Holiday Lift", "DIVIDE ( SUM ( HolidayDept[HolidaySales] ), SUM ( HolidayDept[BaselineSales] ) ) - 1", "+0%;-0%;0%",
     "Holidays", "Department lift in the holiday week."),
    ("Markdown", "SUM ( StoreWeek[MarkDownTotal] )", "$#,0", "Markdowns", "Markdown spend (from 11 Nov 2011)."),
    ("Markdown % of Sales", "DIVIDE ( [Markdown], CALCULATE ( [Sales], StoreWeek[Date] >= DATE ( 2011, 11, 11 ) ) )", "0.0%",
     "Markdowns", "Markdown spend relative to sales in the markdown period."),
    ("Markdown Change %", "SELECTEDVALUE ( 'Markdown Change'[Markdown Change], 0 )", "+0%;-0%;0%", "Markdowns",
     "What-if: change in markdown spend."),
    ("Projected Sales Change",
     "VAR Elasticity = 0.0085 VAR Change = [Markdown Change %] "
     "RETURN AVERAGEX ( FILTER ( StoreWeek, StoreWeek[Date] >= DATE ( 2011, 11, 11 ) ), "
     "Elasticity * ( LN ( 1 + StoreWeek[MarkDownTotal] * ( 1 + Change ) / 1000 ) - LN ( 1 + StoreWeek[MarkDownTotal] / 1000 ) ) )",
     "+0.00%;-0.00%;0.00%", "Markdowns",
     "Average store-week sales change from the markdown model (log-log, elasticity 0.0085; its interval includes zero)."),
    ("Forecast", "SUM ( StoreForecast[Forecast] )", "$#,0", "Forecast", "Next 8 weeks, STL + ETS per store."),
    ("Forecast Low 80", "SUM ( StoreForecast[Lo80] )", "$#,0", "Forecast", "Lower end of the 80% range."),
    ("Forecast High 80", "SUM ( StoreForecast[Hi80] )", "$#,0", "Forecast", "Upper end of the 80% range."),
    ("Backtest Actual", "SUM ( Backtest[Actual] )", "$#,0", "Forecast", "Actual sales in the test weeks."),
    ("Backtest Forecast", "SUM ( Backtest[Forecast] )", "$#,0", "Forecast", "Forecast for the test weeks."),
    ("Backtest Error %", "DIVIDE ( SUMX ( Backtest, ABS ( Backtest[Actual] - Backtest[Forecast] ) ), [Backtest Actual] )", "0.0%",
     "Forecast", "Absolute error as a share of actual sales."),
    ("Error vs Seasonal Naive", "AVERAGE ( Accuracy[VsSeasonalNaive] )", "+0%;-0%;0%", "Forecast",
     "WMAE relative to 'same week last year'; negative is better."),
    ("Last Week", "FORMAT ( MAX ( StoreWeek[Date] ), \"d mmm yyyy\" )", None, "Labels", "Latest week in the data."),
]


def tmdl_table(name: str, csv: str, cols) -> str:
    lines = [f"table {name}", f"\tlineageTag: {lineage(name)}", ""]
    for col, typ, fmt, summ in cols:
        q = f"'{col}'" if " " in col else col
        lines += [f"\tcolumn {q}", f"\t\tdataType: {typ}"]
        if fmt:
            lines.append(f"\t\tformatString: {fmt}")
        lines += [f"\t\tlineageTag: {lineage(name + '.' + col)}", f"\t\tsummarizeBy: {summ}", f"\t\tsourceColumn: {col}", ""]
    named = [c for c in cols if c[0] != "Method Name"]
    typed = ", ".join(f'{{"{c}", {M_TYPES[t]}}}' for c, t, _, _ in named)
    lines += [
        f"\tpartition {name} = m", "\t\tmode: import", "\t\tsource =", "\t\t\t\tlet",
        f'\t\t\t\t    Source = Csv.Document(Web.Contents(MartsUrl & "{csv}"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),',
        "\t\t\t\t    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),",
        '\t\t\t\t    Blanks = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),',
        f'\t\t\t\t    Typed = Table.TransformColumnTypes(Blanks, {{{typed}}}, "en-US")',
        "\t\t\t\tin", "\t\t\t\t    Typed", "",
    ]
    if name == "Accuracy":
        names = ('[naive = "Last week", seasonal_naive = "Same week last year", seasonal_naive_adjusted = "Last year, level-adjusted", '
                 'arima_fourier_holidays = "ARIMA + holidays", stl_ets = "STL + ETS"]')
        i = lines.index("\t\t\t\tin")
        lines[i - 1] = lines[i - 1] + ","
        lines.insert(i, f'\t\t\t\t    Named = Table.AddColumn(Typed, "Method Name", each Record.FieldOrDefault({names}, [Method], [Method]), type text)')
        lines[i + 2] = "\t\t\t\t    Named"
    return "\n".join(lines)


def tmdl_dates() -> str:
    cols = [("Date", "dateTime", "dd mmm yyyy"), ("DateLY", "dateTime", "dd mmm yyyy"), ("Year", "int64", "0"),
            ("Month", "int64", "0"), ("MonthName", "string", None), ("Week", "int64", "0"), ("Holiday", "string", None),
            ("Period", "string", None)]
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
        '\t\t\t\t    MN = Table.AddColumn(M, "MonthName", each Date.ToText([Date], "MMM"), type text),',
        '\t\t\t\t    W = Table.AddColumn(MN, "Week", each Date.WeekOfYear([Date]), Int64.Type),',
        '\t\t\t\t    P = Table.AddColumn(W, "Period", each if [Date] > #date(2012, 10, 26) then "Forecast" else "Actual", type text),',
        '\t\t\t\t    Out = Table.TransformColumnTypes(Table.RemoveColumns(P, {"Key", "HKey"}), {{"Date", type date}, {"Holiday", type text}})',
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


def tmdl_whatif() -> str:
    return "\n".join([
        "table 'Markdown Change'", f"\tlineageTag: {lineage('MarkdownChange')}", "",
        "\tcolumn 'Markdown Change'", "\t\tdataType: double", "\t\tisDataTypeInferred", "\t\tformatString: +0%;-0%;0%", f"\t\tlineageTag: {lineage('MarkdownChange.col')}",
        "\t\tsummarizeBy: none", "\t\tsourceColumn: [Value]", "",
        "\tpartition 'Markdown Change' = calculated", "\t\tmode: import",
        "\t\tsource = GENERATESERIES ( -0.5, 1, 0.25 )", "",
        "\tannotation PBI_Id = whatif-markdown", "",
    ])


def tmdl_measures() -> str:
    lines = ["table _Measures", f"\tlineageTag: {lineage('_Measures')}", ""]
    for name, dax, fmt, folder, desc in MEASURES:
        q = f"'{name}'" if any(ch in name for ch in " %") else name
        lines += [f"\t/// {desc}", f"\tmeasure {q} = {dax}"]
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
    ("Backtest", "Store", "Stores", "Store"),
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
    tables = ["_Measures", "Dates", "Depts", "Markdown Change", *TABLES]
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
    (d / "tables" / "Markdown Change.tmdl").write_text(tmdl_whatif())
    (d / "tables" / "_Measures.tmdl").write_text(tmdl_measures())


# =====================================================================  report (PBIR)
def lit(v):
    if isinstance(v, bool):
        return {"expr": {"Literal": {"Value": "true" if v else "false"}}}
    if isinstance(v, (int, float)):
        return {"expr": {"Literal": {"Value": f"{v}D"}}}
    return {"expr": {"Literal": {"Value": f"'{v}'"}}}


def color(hex_):
    return {"solid": {"color": lit(hex_)}}


def col(table, column):
    return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": column}}


def meas(name):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": name}}


def proj(field):
    if "Measure" in field:
        ref = f"_Measures.{field['Measure']['Property']}"
        native = field["Measure"]["Property"]
    else:
        ref = f"{field['Column']['Expression']['SourceRef']['Entity']}.{field['Column']['Property']}"
        native = field["Column"]["Property"]
    return {"field": field, "queryRef": ref, "nativeQueryRef": native}


def title(text, size=11, show=True):
    return {"title": [{"properties": {"show": lit(show), "text": lit(text), "fontSize": lit(size), "fontColor": color(INK),
                                      "fontFamily": lit(f"{FONT} Semibold")}}]}


def cat_filter(name, table, column, value):
    alias = table[0].lower()
    return {"name": "Filter" + uid(name), "ordinal": 0, "howCreated": "User", "field": col(table, column), "type": "Categorical",
            "filter": {"Version": 2, "From": [{"Name": alias, "Entity": table, "Type": 0}],
                       "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": alias}},
                                                                                "Property": column}}],
                                                       "Values": [[{"Literal": {"Value": f"'{value}'"}}]]}}}]}}


class Page:
    def __init__(self, name, display, width=1280, height=720, kind=None, hidden=False):
        self.name, self.display, self.width, self.height, self.kind, self.hidden = name, display, width, height, kind, hidden
        self.visuals = []
        self.filters = []

    def add(self, vtype, x, y, w, h, roles=None, objects=None, container=None, sort=None, name=None, alt=None, filters=None):
        z = len(self.visuals)
        v = {"visualType": vtype}
        if roles:
            v["query"] = {"queryState": {r: {"projections": [proj(f) for f in fs]} for r, fs in roles.items()}}
            if sort:
                v["query"]["sortDefinition"] = {"sort": [{"field": sort[0], "direction": sort[1]}], "isDefaultSort": True}
        if objects:
            v["objects"] = objects
        vc = container or {}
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
        if name == "deptGrowth":
            self.visuals[-1]["isHidden"] = True
        return self

    def text(self, x, y, w, h, runs, align="left"):
        paragraphs = [{"textRuns": [{"value": t, "textStyle": {"fontFamily": f, "fontSize": f"{s}pt", "color": c}}
                                    for t, s, c, f in line], "horizontalTextAlignment": align} for line in runs]
        return self.add("textbox", x, y, w, h, objects={"general": [{"properties": {"paragraphs": paragraphs}}]},
                        container={"background": [{"properties": {"show": lit(False)}}]})

    def card_box(self, x, y, w, h):  # white panel behind visuals
        return self.add("shape", x, y, w, h, objects={
            "shape": [{"properties": {"tileShape": lit("rectangleRounded"), "roundEdge": lit(8)}}],
            "fill": [{"properties": {"fillColor": color(CARD), "show": lit(True)}}],
            "outline": [{"properties": {"show": lit(True), "lineColor": color(GRID), "weight": lit(1)}}]},
            container={"visualHeader": [{"properties": {"show": lit(False)}}]})


def kpi(page, x, y, w, h, label, value, goal=None, trend=None, units=1000000):
    roles = {"Indicator": [meas(value)]}
    if trend:
        roles["TrendLine"] = [trend]
    if goal:
        roles["Goal"] = [meas(goal)]
    page.add("kpi", x, y, w, h, roles, objects={
        "indicator": [{"properties": {"fontSize": lit(22), "displayUnits": lit(units), "precision": lit(1)}}],
        "trendline": [{"properties": {"show": lit(trend is not None)}}],
        "goals": [{"properties": {"showGoal": lit(goal is not None), "showDistance": lit(goal is not None)}}],
        "status": [{"properties": {"goodColor": color(GREEN), "neutralColor": color(AMBER), "badColor": color(RED)}}]},
        container={**title(label, 10), "background": [{"properties": {"show": lit(True), "color": color(CARD)}}],
                   "border": [{"properties": {"show": lit(True), "color": color(GRID), "radius": lit(8)}}]},
        alt=f"{label}: latest week against the same week last year, with weekly trend", filters=[("Dates", "Period", "Actual")])


def chrome(page, heading, sub):
    """Shared page frame: header text, navigation, reset button and slicers."""
    page.text(16, 6, 640, 66, [[(heading, 18, INK, f"{FONT} Semibold")], [(sub, 9, MUTED, FONT)]])
    page.add("pageNavigator", 680, 18, 480, 36, objects={
        "pages": [{"properties": {"showHiddenPages": lit(False)}}],
        "fill": [{"properties": {"fillColor": color(CARD)}, "selector": {"id": "default"}},
                 {"properties": {"fillColor": color(BLUE)}, "selector": {"id": "selected"}}],
        "text": [{"properties": {"fontColor": color(INK), "fontSize": lit(10)}, "selector": {"id": "default"}},
                 {"properties": {"fontColor": color(CARD)}, "selector": {"id": "selected"}}],
        "outline": [{"properties": {"show": lit(True), "lineColor": color(GRID)}, "selector": {"id": "default"}}]},
        container={"title": [{"properties": {"show": lit(False)}}]}, alt="Page navigation")
    page.add("actionButton", 1176, 18, 80, 36, objects={
        "icon": [{"properties": {"shapeType": lit("reset")}, "selector": {"id": "default"}}],
        "text": [{"properties": {"show": lit(True), "text": lit("Reset"), "fontColor": color(BLUE)}, "selector": {"id": "default"}}],
        "outline": [{"properties": {"show": lit(True), "lineColor": color(BLUE)}, "selector": {"id": "default"}}]},
        container={"visualLink": [{"properties": {"show": lit(True), "type": lit("ClearAllSlicers")}}]},
        alt="Reset all slicers")


def slicer(page, x, y, w, h, field, label, style="Dropdown", single=False):
    page.add("slicer", x, y, w, h, {"Values": [field]}, objects={
        "data": [{"properties": {"mode": lit(style)}}],
        "selection": [{"properties": {"selectAllCheckboxEnabled": lit(not single), "singleSelect": lit(single)}}],
        "header": [{"properties": {"show": lit(True), "text": lit(label), "fontColor": color(MUTED), "textSize": lit(9)}}]},
        container={"background": [{"properties": {"show": lit(False)}}]}, alt=f"Filter by {label}")


def overview():
    p = Page("overview", "Overview")
    chrome(p, "Store Sales", "45 Walmart stores · weekly sales Feb 2010 – Oct 2012")
    slicer(p, 24, 76, 180, 52, col("Stores", "Type"), "Store type")
    slicer(p, 216, 76, 180, 52, col("Stores", "Store"), "Store")
    slicer(p, 408, 76, 300, 52, col("Dates", "Date"), "Weeks", style="Between")
    week = col("Dates", "Date")
    kpi(p, 24, 140, 300, 130, "Latest week vs last year", "Sales", "Sales LY", week)
    p.add("card", 336, 140, 300, 130, {"Values": [meas("Avg Weekly Sales")]}, name=uid("overview-7-kpi"), objects={
        "labels": [{"properties": {"fontSize": lit(26), "color": color(BLUE), "labelDisplayUnits": lit(1000000), "labelPrecision": lit(1)}}],
        "categoryLabels": [{"properties": {"show": lit(False)}}]},
        container={**title("Avg weekly sales", 10), "background": [{"properties": {"show": lit(True), "color": color(CARD)}}],
                   "border": [{"properties": {"show": lit(True), "color": color(GRID), "radius": lit(8)}}]}, alt="Average weekly sales")
    for i, (label, m) in enumerate([("Sales per sq ft (52 wks)", "Sales per Sq Ft"), ("Stores shrinking in 2012", "Stores Shrinking")]):
        p.add("card", 648 + i * 312, 140, 300, 130, {"Values": [meas(m)]}, objects={
            "labels": [{"properties": {"fontSize": lit(26), "color": color(BLUE if i == 0 else RED)}}],
            "categoryLabels": [{"properties": {"show": lit(False)}}]},
            container={**title(label, 10), "background": [{"properties": {"show": lit(True), "color": color(CARD)}}],
                       "border": [{"properties": {"show": lit(True), "color": color(GRID), "radius": lit(8)}}]}, alt=label)
    p.add("lineChart", 24, 282, 820, 260, {"Category": [week], "Y": [meas("Sales"), meas("Sales LY")]},
          objects={"dataPoint": [{"properties": {"fill": color(BLUE)}, "selector": {"metadata": "_Measures.Sales"}},
                                 {"properties": {"fill": color(BLUE_LIGHT)}, "selector": {"metadata": "_Measures.Sales LY"}}],
                   "lineStyles": [{"properties": {"strokeWidth": lit(2)}}],
                   "legend": [{"properties": {"show": lit(True), "position": lit("TopRight")}}]},
          container={**title("Thanksgiving and the week before Christmas drive the year", 11),
                     "background": [{"properties": {"show": lit(True), "color": color(CARD)}}]},
          alt="Weekly sales this year against the same weeks last year", filters=[("Dates", "Period", "Actual")])
    p.add("clusteredBarChart", 856, 318, 400, 224, {"Category": [col("Depts", "Dept Label")], "Y": [meas("Dept YoY")]},
          sort=(meas("Dept YoY"), "Descending"), name="deptGrowth",
          objects={"dataPoint": [{"properties": {"fill": color(GREEN)}}], "labels": [{"properties": {"show": lit(True)}}],
                   "valueAxis": [{"properties": {"show": lit(False)}}]},
          container={**title("Fastest-growing departments in 2012", 11),
                     "background": [{"properties": {"show": lit(True), "color": color(CARD)}}]},
          alt="Departments ranked by 2012 growth")
    p.add("bookmarkNavigator", 856, 282, 400, 32, objects={
        "bookmarks": [{"properties": {"bookmarkGroup": lit("deptView")}}],
        "fill": [{"properties": {"fillColor": color(CARD)}, "selector": {"id": "default"}},
                 {"properties": {"fillColor": color(BLUE)}, "selector": {"id": "selected"}}],
        "text": [{"properties": {"fontColor": color(INK), "fontSize": lit(9)}, "selector": {"id": "default"}},
                 {"properties": {"fontColor": color(CARD)}, "selector": {"id": "selected"}}]},
        container={"title": [{"properties": {"show": lit(False)}}]}, name="deptToggle", alt="Switch department view")
    p.add("clusteredBarChart", 856, 318, 400, 224, {"Category": [col("Depts", "Dept Label")], "Y": [meas("Dept Sales 52w")]},
          sort=(meas("Dept Sales 52w"), "Descending"), name="deptTop",
          objects={"dataPoint": [{"properties": {"fill": color(BLUE)}}], "labels": [{"properties": {"show": lit(True)}}],
                   "valueAxis": [{"properties": {"show": lit(False)}}]},
          container={**title("10 of 81 departments make 46% of sales", 11),
                     "background": [{"properties": {"show": lit(True), "color": color(CARD)}}]},
          alt="Top departments by sales, last 52 weeks")
    p.add("clusteredColumnChart", 24, 554, 620, 150, {"Category": [col("Stores", "Type")], "Y": [meas("Sales per Sq Ft")]},
          objects={"dataPoint": [{"properties": {"fill": color(BLUE)}}], "labels": [{"properties": {"show": lit(True)}}]},
          container={**title("Small Type C stores earn the most per square foot", 11),
                     "background": [{"properties": {"show": lit(True), "color": color(CARD)}}]},
          alt="Sales per square foot by store type")
    p.add("clusteredColumnChart", 656, 554, 600, 150, {"Category": [col("HolidayLift", "Holiday")], "Y": [meas("Holiday Lift")]},
          sort=(meas("Holiday Lift"), "Descending"),
          objects={"dataPoint": [{"properties": {"fill": color(AMBER)}}], "labels": [{"properties": {"show": lit(True)}}]},
          container={**title("The real peak is the week before Christmas, not the flagged week", 11),
                     "background": [{"properties": {"show": lit(True), "color": color(CARD)}}]},
          alt="Average sales lift by holiday week")
    return p


def stores_page():
    p = Page("stores", "Stores")
    chrome(p, "Stores", "Size against productivity · last 52 weeks · right-click a store to open its detail page")
    slicer(p, 24, 76, 180, 52, col("Stores", "Type"), "Store type")
    p.add("scatterChart", 24, 140, 620, 560,
          {"Category": [col("Stores", "Store")], "X": [meas("Store Size")],
           "Y": [meas("Sales per Sq Ft")], "Series": [col("Stores", "Type")]},
          objects={"categoryLabels": [{"properties": {"show": lit(True)}}]},
          container={**title("Bigger stores do not earn more per square foot", 11),
                     "background": [{"properties": {"show": lit(True), "color": color(CARD)}}]},
          alt="Store size against sales per square foot, coloured by store type")
    p.add("tableEx", 656, 140, 600, 560,
          {"Values": [col("Stores", "Store"), col("Stores", "Type"), meas("Sales 52w"), meas("Sales per Sq Ft"), meas("Store YoY")]},
          sort=(meas("Sales per Sq Ft"), "Descending"),
          objects={"values": [{"properties": {"fontSize": lit(10)}}]},
          container={**title("Store leaderboard", 11), "background": [{"properties": {"show": lit(True), "color": color(CARD)}}]},
          alt="Stores ranked by sales per square foot with growth")
    return p


def holidays_page():
    p = Page("holidays", "Holidays & Markdowns")
    chrome(p, "Holidays & Markdowns", "Lift against nearby normal weeks · markdowns recorded from Nov 2011")
    p.add("pivotTable", 24, 76, 620, 624,
          {"Rows": [col("Depts", "Dept Label")], "Columns": [col("HolidayDept", "Holiday")], "Values": [meas("Dept Holiday Lift")]},
          objects={"values": [{"properties": {"fontSize": lit(9)}},
                              {"properties": {"backColor": {"solid": {"color": {"expr": {"FillRule": {
                                  "Input": meas("Dept Holiday Lift"),
                                  "FillRule": {"linearGradient3": {
                                      "min": {"color": {"Literal": {"Value": f"'{RED}'"}}},
                                      "mid": {"color": {"Literal": {"Value": "'#FFFFFF'"}}, "value": {"Literal": {"Value": "0D"}}},
                                      "max": {"color": {"Literal": {"Value": f"'{BLUE}'"}}},
                                      "nullColoringStrategy": {"strategy": {"Literal": {"Value": "'asZero'"}}}}}}}}}}},
                               "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}],
                                            "metadata": "_Measures.Dept Holiday Lift"}}],
                   "subTotals": [{"properties": {"rowSubtotals": lit(False), "columnSubtotals": lit(False)}}]},
          container={**title("Which departments need extra stock in the peak weeks", 11),
                     "background": [{"properties": {"show": lit(True), "color": color(CARD)}}]},
          alt="Holiday lift by department for Thanksgiving and the week before Christmas")
    p.add("clusteredBarChart", 656, 76, 600, 250, {"Category": [col("HolidayLift", "Holiday")], "Y": [meas("Holiday Lift")]},
          sort=(meas("Holiday Lift"), "Descending"),
          objects={"dataPoint": [{"properties": {"fill": color(AMBER)}}], "labels": [{"properties": {"show": lit(True)}}],
                   "valueAxis": [{"properties": {"show": lit(False)}}]},
          container={**title("Lift by holiday week (average store)", 11),
                     "background": [{"properties": {"show": lit(True), "color": color(CARD)}}]},
          alt="Average store lift by holiday week")
    p.add("scatterChart", 656, 338, 400, 362,
          {"Category": [col("Stores", "Store")], "X": [meas("Markdown % of Sales")], "Y": [meas("Store YoY")]},
          objects={"dataPoint": [{"properties": {"fill": color(BLUE)}}]},
          container={**title("More markdown, no more growth", 11),
                     "background": [{"properties": {"show": lit(True), "color": color(CARD)}}]},
          alt="Markdown spend as a share of sales against store growth")
    slicer(p, 1068, 338, 188, 90, col("Markdown Change", "Markdown Change"), "Markdown change", style="Dropdown", single=True)
    p.add("card", 1068, 440, 188, 120, {"Values": [meas("Projected Sales Change")]}, objects={
        "labels": [{"properties": {"fontSize": lit(20), "color": color(INK)}}],
        "categoryLabels": [{"properties": {"show": lit(False)}}]},
        container={**title("Projected sales change", 10), "background": [{"properties": {"show": lit(True), "color": color(CARD)}}]},
        alt="Projected sales change for the chosen markdown change")
    p.text(1068, 572, 188, 128, [[("Elasticity 0.008; its 95% range includes zero. Test before cutting or adding spend.", 9, MUTED, FONT)]])
    return p


def forecast_page():
    p = Page("forecast", "Forecast")
    chrome(p, "Forecast", "Next 8 weeks per store · STL + ETS · tested on three 8-week periods in 2012")
    slicer(p, 24, 76, 180, 52, col("Stores", "Store"), "Store")
    p.add("lineChart", 24, 140, 820, 330, {"Category": [col("Dates", "Date")],
                                           "Y": [meas("Forecast"), meas("Forecast Low 80"), meas("Forecast High 80")]},
          objects={"dataPoint": [{"properties": {"fill": color(BLUE)}, "selector": {"metadata": "_Measures.Forecast"}},
                                 {"properties": {"fill": color(BLUE_LIGHT)}, "selector": {"metadata": "_Measures.Forecast Low 80"}},
                                 {"properties": {"fill": color(BLUE_LIGHT)}, "selector": {"metadata": "_Measures.Forecast High 80"}}]},
          container={**title("Next 8 weeks with the 80% range: Thanksgiving and pre-Christmas peaks", 11),
                     "background": [{"properties": {"show": lit(True), "color": color(CARD)}}]},
          alt="Forecast for the next eight weeks with an 80 percent range")
    p.add("clusteredBarChart", 856, 140, 400, 330, {"Category": [col("Accuracy", "Method Name")], "Y": [meas("Error vs Seasonal Naive")]},
          sort=(meas("Error vs Seasonal Naive"), "Ascending"),
          objects={"dataPoint": [{"properties": {"fill": color(GREEN)}}], "labels": [{"properties": {"show": lit(True)}}]},
          container={**title("Store-level error against 'same week last year'", 11),
                     "background": [{"properties": {"show": lit(True), "color": color(CARD)}}]},
          alt="Store-level forecast error by method relative to seasonal naive", filters=[("Accuracy", "Level", "Store")])
    p.add("lineChart", 24, 482, 1232, 222, {"Category": [col("Backtest", "Date")], "Y": [meas("Backtest Actual"), meas("Backtest Forecast")]},
          objects={"dataPoint": [{"properties": {"fill": color(INK)}, "selector": {"metadata": "_Measures.Backtest Actual"}},
                                 {"properties": {"fill": color(BLUE)}, "selector": {"metadata": "_Measures.Backtest Forecast"}}]},
          container={**title("How the method did on the test weeks", 11),
                     "background": [{"properties": {"show": lit(True), "color": color(CARD)}}]},
          alt="Back-test actual sales against forecast")
    p.filters = [{"name": "Filter" + uid("fc-method"), "ordinal": 0, "howCreated": "User", "field": col("Backtest", "Method"), "type": "Categorical",
                  "filter": {"Version": 2, "From": [{"Name": "b", "Entity": "Backtest", "Type": 0}],
                             "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "b"}},
                                                                                     "Property": "Method"}}],
                                                             "Values": [[{"Literal": {"Value": "'stl_ets'"}}]]}}}]}}]
    return p


def store_detail_page():
    p = Page("storedetail", "Store Detail", kind="Drillthrough", hidden=True)
    p.text(16, 6, 900, 66, [[("Store detail", 18, INK, f"{FONT} Semibold")],
                             [("Opened from the Stores page · back arrow returns", 9, MUTED, FONT)]])
    p.add("actionButton", 1176, 18, 80, 36, objects={
        "icon": [{"properties": {"shapeType": lit("back")}, "selector": {"id": "default"}}]},
        container={"visualLink": [{"properties": {"show": lit(True), "type": lit("Back")}}]}, alt="Back")
    for i, (label, m) in enumerate([("Sales, 52 weeks", "Sales 52w"), ("Sales per sq ft", "Sales per Sq Ft"),
                                    ("Growth 2012", "Store YoY"), ("Next 8 weeks", "Forecast")]):
        p.add("card", 24 + i * 312, 76, 300, 110, {"Values": [meas(m)]}, objects={
            "labels": [{"properties": {"fontSize": lit(22), "color": color(BLUE),
                                       "labelDisplayUnits": lit(1000000 if m in ("Sales 52w", "Forecast") else 0),
                                       "labelPrecision": lit(1 if m in ("Sales 52w", "Forecast") else 0)}}],
            "categoryLabels": [{"properties": {"show": lit(False)}}]},
            container={**title(label, 10), "background": [{"properties": {"show": lit(True), "color": color(CARD)}}]}, alt=label)
    p.add("lineChart", 24, 198, 820, 500, {"Category": [col("Dates", "Date")], "Y": [meas("Sales"), meas("Sales LY"), meas("Forecast")]},
          objects={"dataPoint": [{"properties": {"fill": color(BLUE)}, "selector": {"metadata": "_Measures.Sales"}},
                                 {"properties": {"fill": color(BLUE_LIGHT)}, "selector": {"metadata": "_Measures.Sales LY"}},
                                 {"properties": {"fill": color(AMBER)}, "selector": {"metadata": "_Measures.Forecast"}}]},
          container={**title("Sales, last year and forecast", 11), "background": [{"properties": {"show": lit(True), "color": color(CARD)}}]},
          alt="Store weekly sales, last year and forecast")
    p.add("clusteredBarChart", 856, 198, 400, 500, {"Category": [col("Depts", "Dept Label")], "Y": [meas("Dept Sales 52w")]},
          sort=(meas("Dept Sales 52w"), "Descending"),
          objects={"dataPoint": [{"properties": {"fill": color(BLUE)}}], "labels": [{"properties": {"show": lit(True)}}]},
          container={**title("Top departments in this store", 11), "background": [{"properties": {"show": lit(True), "color": color(CARD)}}]},
          alt="Top departments in the store")
    p.filters = [{"name": "Filter" + uid("dt-store"), "ordinal": 0, "field": col("Stores", "Store"), "type": "Categorical", "howCreated": "Drillthrough"}]
    return p


THEME = {
    "name": "Retail Light",
    "dataColors": [BLUE, AMBER, GREEN, RED, BLUE_LIGHT, "#7A8B99", "#B57EDC", "#2BA6A0"],
    "foreground": INK, "foregroundNeutralSecondary": MUTED, "background": CARD, "backgroundLight": BG,
    "tableAccent": BLUE, "good": GREEN, "neutral": AMBER, "bad": RED,
    "textClasses": {
        "title": {"fontFace": f"{FONT} Semibold", "fontSize": 11, "color": INK},
        "label": {"fontFace": FONT, "fontSize": 9, "color": MUTED},
        "callout": {"fontFace": f"{FONT} Semibold", "fontSize": 24, "color": BLUE},
        "header": {"fontFace": f"{FONT} Semibold", "fontSize": 12, "color": INK}},
    "visualStyles": {
        "page": {"*": {"background": [{"color": {"solid": {"color": BG}}, "transparency": 0}],
                       "outspace": [{"color": {"solid": {"color": BG}}}]}},
        "*": {"*": {"border": [{"show": True, "color": {"solid": {"color": GRID}}, "radius": 8}],
                    "background": [{"show": True, "color": {"solid": {"color": CARD}}, "transparency": 0}],
                    "dropShadow": [{"show": False}],
                    "valueAxis": [{"gridlineColor": {"solid": {"color": GRID}}, "labelColor": {"solid": {"color": MUTED}}}],
                    "categoryAxis": [{"labelColor": {"solid": {"color": MUTED}}}]}}},
}


def write_report(pages):
    shutil.rmtree(REPORT, ignore_errors=True)
    d = REPORT / "definition"
    (d / "pages").mkdir(parents=True)
    res = REPORT / "StaticResources" / "RegisteredResources"
    res.mkdir(parents=True)
    (res / "RetailLight.json").write_text(json.dumps(THEME, indent=2))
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
        "themeCollection": {"customTheme": {"name": "RetailLight.json", "reportVersionAtImport": {"visual": "2.13.0", "page": "2.1.0", "report": "3.3.0"},
                                            "type": "RegisteredResources"}},
        "resourcePackages": [{"name": "RegisteredResources", "type": "RegisteredResources",
                              "items": [{"name": "RetailLight.json", "path": "RetailLight.json", "type": "CustomTheme"}]}],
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
        if p.filters:
            page["filterConfig"] = {"filters": p.filters}
        (pd_ / "page.json").write_text(json.dumps(page, indent=2))
        for v in p.visuals:
            vd = pd_ / "visuals" / v["name"]
            vd.mkdir()
            (vd / "visual.json").write_text(json.dumps(v, indent=2))


BOOKMARKS = [("bmDeptTop", "Biggest", "deptGrowth"), ("bmDeptGrowth", "Growing", "deptTop")]

MOBILE = {  # page -> [(visual name or index, x, y, w, h)] on a 360-wide phone canvas
    "overview": [(0, 0, 0, 360, 60), (3, 0, 64, 180, 60), (4, 180, 64, 180, 60), (6, 0, 128, 360, 120), (7, 0, 252, 360, 120),
                 (8, 0, 376, 180, 100), (9, 180, 376, 180, 100), (10, 0, 480, 360, 220), ("deptTop", 0, 704, 360, 260),
                 (14, 0, 968, 360, 180), (15, 0, 1152, 360, 180)],
}


def write_bookmarks(page):
    d = REPORT / "definition" / "bookmarks"
    d.mkdir(parents=True, exist_ok=True)
    group = {"name": "deptView", "displayName": "Departments", "children": [b[0] for b in BOOKMARKS]}
    (d / "bookmarks.json").write_text(json.dumps({
        "$schema": f"{SCHEMA}/item/report/definition/bookmarksMetadata/1.0.0/schema.json", "items": [group]}, indent=2))
    for name, display, hidden in BOOKMARKS:
        (d / f"{name}.bookmark.json").write_text(json.dumps({
            "$schema": f"{SCHEMA}/item/report/definition/bookmark/2.1.0/schema.json",
            "displayName": display, "name": name,
            "options": {"targetVisualNames": ["deptTop", "deptGrowth"], "suppressData": True, "suppressActiveSection": True},
            "explorationState": {"version": "1.3", "activeSection": page.name, "sections": {page.name: {
                "visualContainers": {hidden: {"singleVisual": {"visualType": "clusteredBarChart", "display": {"mode": "hidden"}}}}}}}},
            indent=2))


def write_mobile(pages):
    for p in pages:
        for idx, x, y, w, h in MOBILE.get(p.name, []):
            v = p.visuals[idx] if isinstance(idx, int) else next(v for v in p.visuals if v["name"] == idx)
            (REPORT / "definition" / "pages" / p.name / "visuals" / v["name"] / "mobile.json").write_text(json.dumps({
                "$schema": f"{SCHEMA}/item/report/definition/visualContainerMobileState/2.8.0/schema.json",
                "position": {"x": x, "y": y, "z": 0, "width": w, "height": h}}, indent=2))


def main():
    write_model()
    pages = [overview(), stores_page(), holidays_page(), forecast_page(), store_detail_page()]
    write_report(pages)
    write_bookmarks(pages[0])
    write_mobile(pages)
    (HERE / "Retail.pbip").write_text(json.dumps({
        "$schema": f"{SCHEMA}/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0", "artifacts": [{"report": {"path": "Retail.Report"}}], "settings": {"enableAutoRecovery": True}}, indent=2))
    (HERE / ".gitignore").write_text("**/.pbi/localSettings.json\n**/.pbi/cache.abf\n")
    print("pages:", [p.display for p in pages], "visuals:", sum(len(p.visuals) for p in pages))


if __name__ == "__main__":
    main()
