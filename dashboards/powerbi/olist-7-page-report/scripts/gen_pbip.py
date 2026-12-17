"""Generate a Power BI Project (.pbip) for the 7-page Olist report.

Usage: python gen_pbip.py <out_dir> <data_dir> <measures.dax> <theme.json> <base_theme.json> <background.png>
"""
import hashlib
import json
import re
import shutil
import sys
import uuid
from pathlib import Path

import pandas as pd

OUT, DATA, DAX, THEME, BASETHEME, BG = map(Path, sys.argv[1:7])
NAME = "Olist Marketplace Report"
SM = OUT / f"{NAME}.SemanticModel"
RP = OUT / f"{NAME}.Report"
DEFAULT_FOLDER = "C:/Projects/EcommerceDataPlatforms/dashboards/powerbi/olist-7-page-report/data"

if SM.exists():
    shutil.rmtree(SM)
if RP.exists():
    shutil.rmtree(RP)


def uid(seed):  # stable lineage tags so regenerating doesn't churn git diffs
    return str(uuid.UUID(hashlib.md5(seed.encode()).hexdigest()))


def hid(seed, n=20):
    return hashlib.md5(seed.encode()).hexdigest()[:n]


def wjson(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def q(name):  # TMDL / DAX quoting of object names
    return name if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name) else "'" + name.replace("'", "''") + "'"


# =============================================================== semantic model
TABLES = ["DimDate", "DimCustomer", "DimState", "DimProduct", "DimSeller",
          "FactOrders", "FactOrderItems", "FactPayments", "FactReviews", "CohortRetention"]
MONEY = {"price", "freight_value", "item_value", "order_value", "product_value", "payment_value", "delivered_value"}
TEXT_FORCE = {"customer_zip", "seller_zip_code_prefix", "rfm_score", "quarter"}
INT_FLOATS = {"R", "F", "M", "item_count", "seller_count", "installments", "review_count", "customer_order_seq",
              "delivered_orders", "photos_qty", "delivery_bucket_sort"}
DATE_FMT = {"cohort_month": "mmm yyyy", "month_start": "mmm yyyy"}
SORT_BY = {("DimDate", "year_month"): "year_month_sort", ("DimDate", "month_name"): "month_num",
           ("DimDate", "weekday_name"): "weekday_num", ("FactOrders", "delivery_bucket"): "delivery_bucket_sort",
           ("DimCustomer", "rfm_segment"): "rfm_segment_sort", ("DimSeller", "seller_tier"): "seller_tier_sort",
           ("DimProduct", "weight_band"): "weight_band_sort", ("FactPayments", "installment_band"): "installment_band_sort"}
SHOW = {  # columns visible in the field list; everything else is hidden
    "DimDate": {"date", "year", "quarter", "year_quarter", "month_name", "year_month", "weekday_name"},
    "DimCustomer": {"customer_city", "customer_state", "rfm_segment", "customer_type", "cohort_month", "lifetime_orders", "recency_days"},
    "DimState": {"state_code", "state_name", "region", "latitude", "longitude"},
    "DimProduct": {"category", "category_group", "weight_band"},
    "DimSeller": {"seller_label", "seller_city", "seller_state", "seller_tier"},
    "FactOrders": {"order_status", "delivery_bucket", "primary_payment_type", "customer_order_type"},
    "FactOrderItems": {"ship_route", "order_status"},
    "FactPayments": {"payment_type", "installment_band"},
    "FactReviews": {"review_score", "sentiment"},
    "CohortRetention": {"cohort_month", "months_since_first"},
}
DESCRIPTIONS = {
    "DimDate": "Calendar, Sep 2016 to Oct 2018. in_analysis_window marks the 20 complete months used by the report filter.",
    "DimCustomer": "One row per person (customer_unique_id), with latest address, RFM segment and cohort month.",
    "DimState": "Brazilian states with region and centroid coordinates.",
    "DimProduct": "Products with English category, category group and weight band.",
    "DimSeller": "Sellers with a lifetime performance tier.",
    "FactOrders": "One row per order: value, payment, delivery timing and review.",
    "FactOrderItems": "One row per item in an order, keyed to product, seller and customer.",
    "FactPayments": "One row per payment line. Filtered by date through FactOrders.",
    "FactReviews": "One row per review. Filtered by date through FactOrders.",
    "CohortRetention": "Share of each monthly cohort ordering again 0-12 months later. Loaded for cohorts Jan 2017 to Feb 2018.",
}


def col_type(table, col, series):
    s = series.dropna().astype(str)
    sample = s.iloc[0] if len(s) else ""
    if col in TEXT_FORCE:
        return "string", "type text"
    if series.dtype == bool or set(s.unique()) <= {"True", "False"} and len(s):
        return "boolean", "type logical"
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", sample):
        return "dateTime", "type date"
    if re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}", sample):
        return "dateTime", "type datetime"
    if col in MONEY:
        return "decimal", "Currency.Type"
    if pd.api.types.is_integer_dtype(series):
        return "int64", "Int64.Type"
    if pd.api.types.is_float_dtype(series):
        if col in INT_FLOATS:
            return "int64", "Int64.Type"
        return "double", "type number"
    return "string", "type text"


def fmt_for(table, col, dtype, mtype):
    if dtype == "dateTime":
        if col in DATE_FMT:
            return DATE_FMT[col]
        return "dd mmm yyyy" if mtype == "type date" else "dd mmm yyyy hh:nn"
    if dtype == "decimal":
        return "R$ #,##0.00"
    if col == "retention_rate":
        return "0.00%"
    if dtype == "int64":
        return "0"
    if dtype == "double":
        return "#,##0.00"
    return None


def table_tmdl(t):
    df = pd.read_csv(DATA / f"{t}.csv", low_memory=False)
    lines = [f"/// {DESCRIPTIONS[t]}", f"table {t}", f"\tlineageTag: {uid('t'+t)}"]
    if t == "DimDate":
        lines.append("\tdataCategory: Time")
    lines.append("")
    m_types = []
    for c in df.columns:
        dtype, mtype = col_type(t, c, df[c])
        m_types.append(f'{{"{c}", {mtype}}}')
        lines.append(f"\tcolumn {q(c)}")
        lines.append(f"\t\tdataType: {dtype}")
        f = fmt_for(t, c, dtype, mtype)
        if f:
            lines.append(f"\t\tformatString: {f}")
        if t == "DimDate" and c == "date":
            lines.append("\t\tisKey")
        if c not in SHOW.get(t, set()):
            lines.append("\t\tisHidden")
        lines.append(f"\t\tlineageTag: {uid('c'+t+c)}")
        if c == "latitude":
            lines.append("\t\tdataCategory: Latitude")
        if c == "longitude":
            lines.append("\t\tdataCategory: Longitude")
        if t == "DimState" and c == "state_name":
            lines.append("\t\tdataCategory: StateOrProvince")
        lines.append("\t\tsummarizeBy: none")
        lines.append(f"\t\tsourceColumn: {c}")
        if (t, c) in SORT_BY:
            lines.append(f"\t\tsortByColumn: {q(SORT_BY[(t, c)])}")
        if dtype == "dateTime":
            lines.append("")
            lines.append("\t\tannotation UnderlyingDateTimeDataType = " + ("Date" if mtype == "type date" else "DateTime"))
        lines.append("")
    steps = [
        f'Source = Csv.Document(File.Contents(DataFolder & "/{t}.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv])',
        "Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true])",
        'Blanks = Table.ReplaceValue(Promoted, "", null, Replacer.ReplaceValue, Table.ColumnNames(Promoted))',
        f'Typed = Table.TransformColumnTypes(Blanks, {{{", ".join(m_types)}}}, "en-US")',
    ]
    last = "Typed"
    if t == "CohortRetention":
        steps.append("Window = Table.SelectRows(Typed, each [cohort_month] >= #date(2017, 1, 1) and [cohort_month] <= #date(2018, 2, 1))")
        last = "Window"
    lines += [f"\tpartition {t} = m", "\t\tmode: import", "\t\tsource =", "\t\t\t\tlet"]
    lines += [f"\t\t\t\t\t{s}," for s in steps[:-1]] + [f"\t\t\t\t\t{steps[-1]}", "\t\t\t\tin", f"\t\t\t\t\t{last}", ""]
    return "\n".join(lines) + "\n"


# ---- measures
FOLDERS = {"01 Sales": "01 Sales", "02 Time intelligence": "02 Time intelligence"}
src = DAX.read_text(encoding="utf-8")
body = src.split("DEFINE", 1)[1].split("EVALUATE", 1)[0]
measures, folder = [], "01 Sales"
cur = None
for line in body.split("\n"):
    m = re.match(r"// -+ (\d+\w? .+)$", line.strip())
    if m:
        folder = m.group(1).strip().replace(" (item grain)", "")
        continue
    m = re.match(r"MEASURE '_Measures'\[(.+?)\] =\s*(.*)$", line)
    if m:
        cur = {"name": m.group(1), "folder": folder, "lines": [m.group(2)] if m.group(2).strip() else []}
        measures.append(cur)
        continue
    if cur is not None and line.strip():
        cur["lines"].append(line)

HELPERS = [
    ("Orders Not Delivered", 'CALCULATE ( [Total Orders], FactOrders[order_status] <> "delivered" )'),
    ("Item GMV (Top 15 Categories)", "IF ( [Category GMV Rank] <= 15, [Item GMV] )"),
    ("Avg Item Price (200+ Orders)", "IF ( [Item Orders] >= 200, [Avg Item Price] )"),
    ("Item Review Score (200+ Orders)", "IF ( [Item Orders] >= 200, [Item Review Score] )"),
    ("Card Orders Paid", 'CALCULATE ( [Orders Paid], FactPayments[payment_type] = "Credit card" )'),
    ("Champions", 'CALCULATE ( [Segment Customers], DimCustomer[rfm_segment] = "Champions" )'),
    ("At-Risk High-Value Customers", 'CALCULATE ( [Segment Customers], DimCustomer[rfm_segment] = "At risk high-value" )'),
    ("Cohort Retention (Months 1-12)", "IF ( SELECTEDVALUE ( CohortRetention[months_since_first] ) >= 1, [Cohort Retention Rate] )"),
    ("Delivered GMV (Top 12 States)",
     "IF (\n    ISINSCOPE ( DimState[state_name] )\n        && RANKX ( ALLSELECTED ( DimState[state_name] ), [Delivered GMV], , DESC, DENSE ) <= 12,\n    [Delivered GMV]\n)"),
    ("At-Risk GMV Share", 'CALCULATE ( [Tier GMV Share], DimSeller[seller_tier] = "At risk" )'),
    ("Seller Late Ship Rate (30+ Orders)", "IF ( [Seller Orders] >= 30, [Seller Late Ship Rate] )"),
    ("Seller Review Score (30+ Orders)", "IF ( [Seller Orders] >= 30, [Seller Review Score] )"),
    ("Seller GMV (30+ Orders)", "IF ( [Seller Orders] >= 30, [Item GMV] )"),
    ("Top 25 Seller GMV", "IF ( [Seller GMV Rank] <= 25, [Item GMV] )"),
    ("Top 25 Seller Orders", "IF ( [Seller GMV Rank] <= 25, [Seller Orders] )"),
    ("Top 25 Seller Review", "IF ( [Seller GMV Rank] <= 25, [Seller Review Score] )"),
    ("Top 25 Seller Late Ship Rate", "IF ( [Seller GMV Rank] <= 25, [Seller Late Ship Rate] )"),
]
for n, e in HELPERS:
    measures.append({"name": n, "folder": "09 Visual helpers", "lines": e.split("\n")})

PCT = {"Freight Share of GMV", "Freight % of Product Value", "Cancellation Rate", "Category GMV Share", "Item Freight % of Price",
       "Top 10% Seller GMV Share", "Same-State Item Share", "Payment Share", "Credit Card Share", "Repeat Order Share",
       "Repeat Customer Rate", "On-Time Delivery Rate", "Late Delivery Rate", "Review Coverage", "Negative Review Share",
       "Reviews With Comment %", "Segment Customer Share", "Segment Value Share", "Seller Late Ship Rate", "Seller Cancel Rate",
       "Tier GMV Share", "SP Share of GMV", "At-Risk GMV Share", "Seller Late Ship Rate (30+ Orders)", "Top 25 Seller Late Ship Rate"}
PCT2 = {"Cohort Retention Rate", "Month-1 Retention", "Cohort Retention (Months 1-12)"}
SIGNED = {"GMV YoY %", "GMV YTD Growth %", "Orders YoY %"}
MONEY_M = {"Delivered GMV", "Product Sales", "Freight Revenue", "Average Order Value", "GMV per Customer", "GMV PY", "GMV YTD",
           "GMV YTD PY", "GMV 3M Rolling Avg", "Item GMV", "GMV per Seller", "Avg Item Price", "Avg Item Freight", "Payment Value",
           "Avg Payment Value", "Segment Value", "Avg Customer Value", "Item GMV (Top 15 Categories)", "Avg Item Price (200+ Orders)",
           "Delivered GMV (Top 12 States)", "Seller GMV (30+ Orders)", "Top 25 Seller GMV"}
DEC1 = {"Avg Delivery Days", "Avg Days vs Estimate", "Avg Seller Handling Days", "Avg Carrier Transit Days", "Median Approval Hours",
        "Avg Card Installments", "Items per Order", "Item Delivery Days", "Avg Recency Days"}
DEC2 = {"Avg Review Score", "Review Score On Time", "Review Score Late", "Review Penalty for Late", "Item Review Score",
        "Seller Review Score", "Item Review Score (200+ Orders)", "Seller Review Score (30+ Orders)", "Top 25 Seller Review"}
TEXTM = {"CF Review Colour", "CF Late Ship Colour", "Selected Period", "Title GMV Trend", "KPI GMV YoY Label"}


def mfmt(n):
    if n in TEXTM:
        return None
    if n in PCT2:
        return "0.00%"
    if n in PCT:
        return "0.0%"
    if n in SIGNED:
        return "+0.0%;-0.0%;0.0%"
    if n in MONEY_M:
        return "R$ #,##0.00"
    if n in DEC1:
        return "0.0"
    if n in DEC2:
        return "0.00"
    return "#,##0"


mlines = ["/// All report measures. Display folders group them by page.", "table _Measures", f"\tlineageTag: {uid('t_Measures')}", ""]
for m in measures:
    body_lines = [l for l in m["lines"]]
    # normalise indentation: strip the common 4-space indent of the .dax file
    if len(body_lines) == 1:
        mlines.append(f"\tmeasure {q(m['name'])} = {body_lines[0].strip()}")
    else:
        mlines.append(f"\tmeasure {q(m['name'])} =")
        ind = min(len(l) - len(l.lstrip(" ")) for l in body_lines if l.strip())
        for l in body_lines:
            mlines.append("\t\t\t" + l[ind:].rstrip())
    f = mfmt(m["name"])
    if f:
        mlines.append(f"\t\tformatString: {f}")
    mlines.append(f"\t\tdisplayFolder: {m['folder']}")
    mlines.append(f"\t\tlineageTag: {uid('m'+m['name'])}")
    mlines.append("")
mlines += [
    "\tcolumn Placeholder", "\t\tdataType: string", "\t\tisHidden", f"\t\tlineageTag: {uid('c_Measures')}",
    "\t\tsummarizeBy: none", "\t\tisNameInferred", "\t\tsourceColumn: [Placeholder]", "",
    "\tpartition _Measures = calculated", "\t\tmode: import", '\t\tsource = ROW ( "Placeholder", "" )', "",
]
MEASURE_NAMES = {m["name"] for m in measures}

defn = SM / "definition"
(defn / "tables").mkdir(parents=True, exist_ok=True)
for t in TABLES:
    (defn / "tables" / f"{t}.tmdl").write_text(table_tmdl(t), encoding="utf-8")
(defn / "tables" / "_Measures.tmdl").write_text("\n".join(mlines) + "\n", encoding="utf-8")
(defn / "database.tmdl").write_text("database\n\tcompatibilityLevel: 1702\n\n", encoding="utf-8")
(defn / "expressions.tmdl").write_text(
    f'/// Folder that holds the 10 model CSVs. Change it in Transform data > Manage parameters.\n'
    f'expression DataFolder = "{DEFAULT_FOLDER}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n'
    f'\tlineageTag: {uid("DataFolder")}\n\n', encoding="utf-8")
order = ["_Measures"] + TABLES
(defn / "model.tmdl").write_text(
    "model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: en-US\n"
    "\tdataAccessOptions\n\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\n"
    f"annotation PBI_QueryOrder = {json.dumps(TABLES + ['DataFolder'])}\n\n"
    "annotation __PBI_TimeIntelligenceEnabled = 0\n\n"
    "annotation PBI_ProTooling = [\"DevMode\"]\n\n" + "".join(f"ref table {q(t)}\n" for t in order) + "\n",
    encoding="utf-8")
RELS = [("FactOrders", "purchase_date", "DimDate", "date"), ("FactOrderItems", "purchase_date", "DimDate", "date"),
        ("FactOrders", "customer_key", "DimCustomer", "customer_key"), ("FactOrderItems", "customer_key", "DimCustomer", "customer_key"),
        ("DimCustomer", "customer_state", "DimState", "state_code"), ("FactOrderItems", "product_id", "DimProduct", "product_id"),
        ("FactOrderItems", "seller_id", "DimSeller", "seller_id"), ("FactPayments", "order_id", "FactOrders", "order_id"),
        ("FactReviews", "order_id", "FactOrders", "order_id")]
rel_txt = ""
for ft, fc, tt, tc in RELS:
    rel_txt += f"relationship {uid('r'+ft+fc+tt)}\n\tfromColumn: {ft}.{q(fc)}\n\ttoColumn: {tt}.{q(tc)}\n\n"
(defn / "relationships.tmdl").write_text(rel_txt, encoding="utf-8")
wjson(SM / "definition.pbism", {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
    "version": "4.2", "settings": {"qnaEnabled": False}})
wjson(SM / ".platform", {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
    "metadata": {"type": "SemanticModel", "displayName": NAME},
    "config": {"version": "2.0", "logicalId": uid("sm" + NAME)}})


# =============================================================== report helpers
def lit(v):
    return {"expr": {"Literal": {"Value": v}}}


def color(hexv):
    return {"solid": {"color": lit(f"'{hexv}'")}}


def measure_ref(n):
    assert n in MEASURE_NAMES, n
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": n}}


def column_ref(t, c):
    return {"Column": {"Expression": {"SourceRef": {"Entity": t}}, "Property": c}}


def proj(field, native, active=False):
    ent = field[next(iter(field))]["Expression"]["SourceRef"]["Entity"]
    prop = field[next(iter(field))]["Property"]
    p = {"field": field, "queryRef": f"{ent}.{prop}", "nativeQueryRef": native}
    if active:
        p["active"] = True
    return p


def M(n):
    return ("m", n)


def C(t, c):
    return ("c", t, c)


def to_field(x):
    return measure_ref(x[1]) if x[0] == "m" else column_ref(x[1], x[2])


def query(roles, sort=None):
    qs, seen = {}, {}
    for role, items in roles.items():
        projs = []
        for it in items:
            f = to_field(it)
            nm = f[next(iter(f))]["Property"]
            seen[nm] = seen.get(nm, 0) + 1
            native = nm if seen[nm] == 1 else f"{nm}{seen[nm]}"
            is_col = it[0] == "c"
            active = is_col and (role in ("Category", "Rows", "Columns") or (role == "Values" and len(items) == 1))
            projs.append(proj(f, native, active=active))
        qs[role] = {"projections": projs}
    out = {"queryState": qs}
    if sort:
        out["sortDefinition"] = {"sort": [{"field": to_field(s), "direction": d} for s, d in sort]}
    return out


def container(title=None, bg=True, border=True, radius=10, pad=10):
    o = {
        "title": [{"properties": {"show": lit("true" if title else "false"), **({"text": lit(f"'{title}'"),
                  "fontColor": color("#1B2B29"), "fontSize": lit("12D")} if title else {})}}],
        "background": [{"properties": {"show": lit("true" if bg else "false"), "color": color("#FFFFFF"), "transparency": lit("0D")}}],
        "border": [{"properties": {"show": lit("true" if border else "false"), "color": color("#DCE3DF"), "radius": lit(f"{radius}D")}}],
        "visualHeader": [{"properties": {"show": lit("false")}}],
        "padding": [{"properties": {k: lit(f"{pad}D") for k in ("top", "bottom", "left", "right")}}],
    }
    return o


AXIS = {
    "categoryAxis": [{"properties": {"labelColor": color("#5E6B68"), "showAxisTitle": lit("false"), "gridlineShow": lit("false")}}],
    "valueAxis": [{"properties": {"labelColor": color("#5E6B68"), "showAxisTitle": lit("false"), "gridlineColor": color("#E6ECE8")}}],
}


def labels_on(unit=None):
    p = {"show": lit("true"), "color": color("#1B2B29")}
    if unit:
        p["labelDisplayUnits"] = lit(f"{unit}D")
    return {"labels": [{"properties": p}]}


class Page:
    def __init__(self, key, display, subtitle):
        self.key, self.display, self.subtitle = key, display, subtitle
        self.name = hid("page" + key)
        self.visuals = []
        self.z = 1000

    def add(self, vtype, x, y, w, h, query_=None, objects=None, cont=None, sync=None, key=None):
        name = hid(f"{self.key}-{key or len(self.visuals)}")
        v = {"visualType": vtype}
        if query_:
            v["query"] = query_
        if objects:
            v["objects"] = objects
        v["visualContainerObjects"] = cont if cont is not None else container()
        if sync:
            v["syncGroup"] = {"groupName": sync, "fieldChanges": True, "filterChanges": True}
        self.visuals.append({
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.9.0/schema.json",
            "name": name, "position": {"x": x, "y": y, "z": self.z, "height": h, "width": w, "tabOrder": self.z}, "visual": v})
        self.z += 1000
        return self

    # ---- building blocks
    def header(self, slicers=True):
        paras = [
            {"textRuns": [{"value": self.display, "textStyle": {"fontFamily": "Georgia", "fontSize": "26px", "color": "#F1F5F2"}}], "horizontalTextAlignment": "left"},
            {"textRuns": [{"value": self.subtitle, "textStyle": {"fontFamily": "Segoe UI", "fontSize": "11px", "color": "#A7C1BA"}}], "horizontalTextAlignment": "left"},
        ]
        self.add("textbox", 24, 14, 780, 78, objects={"general": [{"properties": {"paragraphs": paras}}]},
                 cont=container(bg=False, border=False, pad=0), key="title")
        if slicers:
            sl_cont = container(border=False, radius=8, pad=6)
            sl_cont["background"][0]["properties"]["transparency"] = lit("8D")
            self.add("slicer", 850, 16, 200, 72, query({"Values": [C("DimDate", "date")]}),
                     {"data": [{"properties": {"mode": lit("'Between'")}}],
                      "header": [{"properties": {"show": lit("true"), "text": lit("'Purchase date'"), "fontColor": color("#5E6B68")}}]},
                     sl_cont, sync="PurchaseDate", key="slicer-date")
            self.add("slicer", 1062, 16, 194, 72, query({"Values": [C("DimState", "state_name")]}),
                     {"data": [{"properties": {"mode": lit("'Dropdown'")}}],
                      "header": [{"properties": {"show": lit("true"), "text": lit("'Customer state'"), "fontColor": color("#5E6B68")}}]},
                     sl_cont, sync="CustomerState", key="slicer-state")
        return self

    def kpis(self, names):
        objs = {
            "outline": [{"properties": {"show": lit("false")}, "selector": {"id": "default"}}],
            "value": [{"properties": {"fontSize": lit("24D"), "fontFamily": lit("'Georgia'"), "fontColor": color("#1B2B29")}, "selector": {"id": "default"}}],
            "label": [{"properties": {"show": lit("true"), "fontSize": lit("10D"), "fontColor": color("#5E6B68")}, "selector": {"id": "default"}}],
            "cardCalloutArea": [{"properties": {"show": lit("true"), "paddingUniform": lit("10D"), "backgroundFillColor": color("#FFFFFF"), "backgroundTransparency": lit("0D")}}],
        }
        return self.add("cardVisual", 24, 116, 1232, 96, query({"Data": [M(n) for n in names]}), objs, container(radius=14, pad=6), key="kpis")

    def bar(self, x, y, w, h, title, cat, meas, sort_desc=True, vtype="clusteredBarChart", legend=False, unit=None, key=None):
        sort = [(meas[0], "Descending")] if sort_desc else [(cat, "Ascending")]
        objs = {**AXIS, **labels_on(unit), "legend": [{"properties": {"show": lit("true" if legend else "false"), "position": lit("'Top'"), "labelColor": color("#5E6B68")}}]}
        return self.add(vtype, x, y, w, h, query({"Category": [cat], "Y": meas}, sort), objs, container(title), key=key)

    def line(self, x, y, w, h, title, cat, meas, key=None):
        objs = {**AXIS, "legend": [{"properties": {"show": lit("true" if len(meas) > 1 else "false"), "position": lit("'Top'"), "labelColor": color("#5E6B68")}}]}
        return self.add("lineChart", x, y, w, h, query({"Category": [cat], "Y": meas}, [(cat, "Ascending")]), objs, container(title), key=key)

    def table(self, x, y, w, h, title, cols, sort, key=None):
        objs = {"columnHeaders": [{"properties": {"fontColor": color("#5E6B68"), "backColor": color("#FFFFFF")}}],
                "values": [{"properties": {"fontColorPrimary": color("#1B2B29"), "backColorPrimary": color("#FFFFFF"), "backColorSecondary": color("#FFFFFF")}}]}
        return self.add("tableEx", x, y, w, h, query({"Values": cols}, sort), objs, container(title), key=key)


# =============================================================== the 7 pages
pages = []

p = Page("exec", "Executive overview", "Marketplace size, growth and fulfilment health. Delivered orders, Jan 2017 to Aug 2018.").header()
p.kpis(["Delivered GMV", "Delivered Orders", "Unique Customers", "Average Order Value", "On-Time Delivery Rate"])
p.line(24, 224, 1232, 236, "Delivered GMV by month (R$)", C("DimDate", "year_month"), [M("Delivered GMV"), M("GMV 3M Rolling Avg")], key="trend")
p.bar(24, 472, 608, 236, "GMV by category group (R$)", C("DimProduct", "category_group"), [M("Item GMV")], unit=1000000, key="groups")
p.bar(648, 472, 608, 236, "Orders not delivered, by status", C("FactOrders", "order_status"), [M("Orders Not Delivered")], key="status")
pages.append(p)

p = Page("products", "Products and sellers", "Which categories drive GMV, and how concentrated is supply?").header()
p.kpis(["Item GMV", "Items Sold", "Avg Item Price", "Active Sellers", "Top 10% Seller GMV Share"])
p.bar(24, 224, 608, 484, "Top 15 categories by GMV (R$)", C("DimProduct", "category"), [M("Item GMV (Top 15 Categories)")], unit=1000, key="topcats")
p.add("scatterChart", 648, 224, 608, 290,
      query({"Category": [C("DimProduct", "category")], "X": [M("Avg Item Price (200+ Orders)")],
             "Y": [M("Item Review Score (200+ Orders)")], "Size": [M("Item GMV")]}),
      {**AXIS, "categoryLabels": [{"properties": {"show": lit("false")}}]},
      container("Average price vs review score, categories with 200+ orders"), key="scatter")
p.bar(648, 526, 608, 182, "Freight as % of item price, by weight", C("DimProduct", "weight_band"), [M("Item Freight % of Price")],
      sort_desc=False, vtype="clusteredColumnChart", key="weight")
pages.append(p)

p = Page("customers", "Customers and payments", "How customers pay, and whether they come back.").header()
p.kpis(["Payment Value", "Credit Card Share", "Avg Card Installments", "Repeat Customer Rate", "GMV per Customer"])
p.bar(24, 224, 400, 236, "Payment value by method (R$)", C("FactPayments", "payment_type"), [M("Payment Value")], unit=1000000, key="pay")
p.bar(440, 224, 816, 236, "Card orders by installment plan", C("FactPayments", "installment_band"), [M("Card Orders Paid")],
      sort_desc=False, vtype="clusteredColumnChart", key="inst")
p.bar(24, 472, 1232, 236, "New vs repeat orders by month", C("DimDate", "year_month"), [M("New Customer Orders"), M("Repeat Customer Orders")],
      sort_desc=False, vtype="columnChart", legend=True, key="newrep")
pages.append(p)

p = Page("delivery", "Delivery and reviews", "How fast and reliable delivery is, and what it does to reviews.").header()
p.kpis(["Avg Delivery Days", "On-Time Delivery Rate", "Late Orders", "Avg Review Score", "Review Penalty for Late"])
p.add("barChart", 24, 224, 1232, 96, query({"Y": [M("Avg Seller Handling Days"), M("Avg Carrier Transit Days")]}),
      {**AXIS, **labels_on(), "legend": [{"properties": {"show": lit("true"), "position": lit("'TopLeft'"), "labelColor": color("#5E6B68")}}]},
      container("Where the days go after approval"), key="legs")
p.bar(24, 332, 400, 376, "Average review score by delivery time", C("FactOrders", "delivery_bucket"), [M("Avg Review Score")],
      sort_desc=False, vtype="clusteredColumnChart", key="bucket")
p.line(440, 332, 400, 376, "On-time delivery rate by month", C("DimDate", "year_month"), [M("On-Time Delivery Rate")], key="ontime")
p.bar(856, 332, 400, 376, "Reviews by star rating", C("FactReviews", "review_score"), [M("Reviews")],
      sort_desc=False, vtype="clusteredColumnChart", key="stars")
pages.append(p)

p = Page("segments", "Customer segments", "Who holds the value, and does anyone come back? Lifetime figures: the date range does not change them.").header(slicers=False)
p.kpis(["Segment Customers", "Avg Customer Value", "Month-1 Retention", "Champions", "At-Risk High-Value Customers"])
p.bar(24, 224, 608, 484, "Share of value vs share of customers, by RFM segment", C("DimCustomer", "rfm_segment"),
      [M("Segment Value Share"), M("Segment Customer Share")], sort_desc=False, legend=True, key="seg")
cohort_q = query({"Rows": [C("CohortRetention", "cohort_month")], "Columns": [C("CohortRetention", "months_since_first")],
                  "Values": [M("Cohort Retention (Months 1-12)")]})
cohort_objs = {
    "columnHeaders": [{"properties": {"fontColor": color("#5E6B68"), "backColor": color("#FFFFFF")}}],
    "values": [{"properties": {"backColor": {"solid": {"color": {"expr": {"FillRule": {
        "Input": measure_ref("Cohort Retention (Months 1-12)"),
        "FillRule": {"linearGradient2": {"min": {"color": {"Literal": {"Value": "'#FFFFFF'"}}},
                                         "max": {"color": {"Literal": {"Value": "'#00856A'"}}},
                                         "nullColoringStrategy": {"strategy": {"Literal": {"Value": "'noColor'"}}}}}}}}}}},
        "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": "_Measures.Cohort Retention (Months 1-12)"}}],
    "subTotals": [{"properties": {"rowSubtotals": lit("false"), "columnSubtotals": lit("false")}}],
}
p.add("pivotTable", 648, 224, 608, 484, cohort_q, cohort_objs,
      container("Cohort retention: % of each month's new customers who order again"), key="cohort")
pages.append(p)

p = Page("geography", "Geography", "Where demand sits, and what distance costs in freight and days.").header()
p.kpis(["States Served", "SP Share of GMV", "Freight % of Product Value", "Same-State Item Share", "Avg Delivery Days"])
p.bar(24, 224, 608, 290, "GMV by customer state, top 12 (R$)", C("DimState", "state_name"), [M("Delivered GMV (Top 12 States)")], unit=1000, key="states")
p.bar(648, 224, 608, 290, "Average delivery days, same state vs cross state", C("FactOrderItems", "ship_route"), [M("Item Delivery Days")],
      sort_desc=False, key="route")
p.table(24, 526, 1232, 182, "State scorecard",
        [C("DimState", "state_name"), C("DimState", "region"), M("Delivered GMV"), M("Avg Delivery Days"), M("On-Time Delivery Rate"),
         M("Freight % of Product Value"), M("Avg Review Score")], [(M("Delivered GMV"), "Descending")], key="scorecard")
pages.append(p)

p = Page("sellers", "Seller scorecard", "Who to grow, who to coach. Tier is a lifetime label; the measures follow the slicers.").header()
p.kpis(["Active Sellers", "GMV per Seller", "Seller Late Ship Rate", "Seller Review Score", "At-Risk GMV Share"])
p.bar(24, 224, 400, 290, "GMV share by seller tier", C("DimSeller", "seller_tier"), [M("Tier GMV Share")], sort_desc=False, key="tiers")
tier_colors = {"Top performer": "#00856A", "Solid": "#A9B5B1", "At risk": "#D99A00"}
scatter_objs = {**AXIS, "dataPoint": [
    {"properties": {"fill": color(c)}, "selector": {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0,
        "Left": column_ref("DimSeller", "seller_tier"), "Right": {"Literal": {"Value": f"'{t}'"}}}}}]}}
    for t, c in tier_colors.items()],
    "legend": [{"properties": {"show": lit("true"), "position": lit("'Top'"), "labelColor": color("#5E6B68")}}]}
p.add("scatterChart", 440, 224, 816, 290,
      query({"Category": [C("DimSeller", "seller_label")], "Series": [C("DimSeller", "seller_tier")],
             "X": [M("Seller Late Ship Rate (30+ Orders)")], "Y": [M("Seller Review Score (30+ Orders)")], "Size": [M("Seller GMV (30+ Orders)")]}),
      scatter_objs, container("Review score vs late shipping, sellers with 30+ orders"), key="sellerscatter")
p.table(24, 526, 1232, 182, "Top 25 sellers by GMV",
        [C("DimSeller", "seller_label"), C("DimSeller", "seller_state"), C("DimSeller", "seller_tier"), M("Top 25 Seller GMV"),
         M("Top 25 Seller Orders"), M("Top 25 Seller Review"), M("Top 25 Seller Late Ship Rate")],
        [(M("Top 25 Seller GMV"), "Descending")], key="topsellers")
pages.append(p)

# =============================================================== write report
BG_NAME = "olist-page-background-" + hid("bg", 8) + ".png"
THEME_NAME = "OlistMarketplace-" + hid("theme", 8) + ".json"
rdef = RP / "definition"
for pg in pages:
    pdir = rdef / "pages" / pg.name
    wjson(pdir / "page.json", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json",
        "name": pg.name, "displayName": pg.display, "displayOption": "FitToPage", "height": 720, "width": 1280,
        "objects": {
            "background": [{"properties": {
                "image": {"image": {"name": lit("'olist-page-background.png'"),
                                    "url": {"expr": {"ResourcePackageItem": {"PackageName": "RegisteredResources", "PackageType": 1, "ItemName": BG_NAME}}},
                                    "scaling": lit("'Fit'")}},
                "color": color("#EEF2EF"), "transparency": lit("0D")}}],
            "outspace": [{"properties": {"color": color("#EEF2EF"), "transparency": lit("0D")}}],
        }})
    for v in pg.visuals:
        wjson(pdir / "visuals" / v["name"] / "visual.json", v)
wjson(rdef / "pages" / "pages.json", {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json",
    "pageOrder": [pg.name for pg in pages], "activePageName": pages[0].name})
wjson(rdef / "version.json", {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
rv = {"visual": "2.6.0", "report": "3.1.0", "page": "2.3.0"}
report = {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.3.0/schema.json",
    "themeCollection": {
        "baseTheme": {"name": "CY26SU08", "reportVersionAtImport": rv, "type": "SharedResources"},
        "customTheme": {"name": THEME_NAME, "reportVersionAtImport": rv, "type": "RegisteredResources"}},
    "filterConfig": {"filters": [{
        "name": hid("filter-window"), "displayName": "Analysis window (Jan 2017 to Aug 2018)",
        "field": column_ref("DimDate", "in_analysis_window"), "type": "Categorical",
        "filter": {"Version": 2, "From": [{"Name": "d", "Entity": "DimDate", "Type": 0}],
                   "Where": [{"Condition": {"In": {
                       "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": "in_analysis_window"}}],
                       "Values": [[{"Literal": {"Value": "true"}}]]}}}]},
        "howCreated": "User"}]},
    "resourcePackages": [
        {"name": "SharedResources", "type": "SharedResources",
         "items": [{"name": "CY26SU08", "path": "BaseThemes/CY26SU08.json", "type": "BaseTheme"}]},
        {"name": "RegisteredResources", "type": "RegisteredResources",
         "items": [{"name": THEME_NAME, "path": THEME_NAME, "type": "CustomTheme"},
                   {"name": BG_NAME, "path": BG_NAME, "type": "Image"}]}],
    "settings": {"useEnhancedTooltips": True},
}
wjson(rdef / "report.json", report)
sr = RP / "StaticResources"
(sr / "SharedResources" / "BaseThemes").mkdir(parents=True, exist_ok=True)
shutil.copy(BASETHEME, sr / "SharedResources" / "BaseThemes" / "CY26SU08.json")
(sr / "RegisteredResources").mkdir(parents=True, exist_ok=True)
shutil.copy(THEME, sr / "RegisteredResources" / THEME_NAME)
shutil.copy(BG, sr / "RegisteredResources" / BG_NAME)
wjson(RP / "definition.pbir", {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
    "version": "4.0", "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}})
wjson(RP / ".platform", {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
    "metadata": {"type": "Report", "displayName": NAME}, "config": {"version": "2.0", "logicalId": uid("rp" + NAME)}})
wjson(OUT / f"{NAME}.pbip", {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
    "version": "1.0", "artifacts": [{"report": {"path": f"{NAME}.Report"}}], "settings": {"enableAutoRecovery": True}})
gi = OUT / ".gitignore"
if not gi.exists():
    gi.write_text("**/.pbi/localSettings.json\n**/.pbi/cache.abf\n", encoding="utf-8")
print(f"measures: {len(measures)}  pages: {len(pages)}  visuals: {sum(len(p.visuals) for p in pages)}")
