"""Generate the Power BI Project (powerbi/AirtelNigeriaExperience.pbip): semantic model + 6-page report for the Airtel Nigeria analysis.

* Data is embedded in each Power Query (M) expression as base64 raw-deflate CSV, so no file paths are needed.
* model.bim uses compatibilityLevel 1550; report.json is the legacy format with visualContainers, with a base theme and a custom theme.
Open: extract the zip fully, double-click AirtelNigeriaExperience.pbip, click Refresh.  Run:  python build_pbip.py (from src)
"""
import base64
import io
import json
import shutil
import zlib

import pandas as pd

import config as C
from pbi_primitives import Z, agg, col, color, container, lit, mea, slicer, textbox, visual

OUT = C.ROOT / "powerbi"
NAME = "AirtelNigeria_Experience"
AUTHOR = C.AUTHOR
PINK, PLUM, MUT, BG = "#E40000", "#1C1416", "#76686B", "#F6F2F2"
W, H = 1280, 720
PROC = C.ROOT / "data" / "processed"
PUB = C.ROOT / "data" / "public"

THEME = {
    "name": "Airtel Nigeria - Red",
    "dataColors": ["#E40000", "#FF8F8F", "#7C6CF2", "#E59A1D", "#EF5D6A", "#94A3B8", "#B30000", "#C4B5FD"],
    "background": "#FFFFFF", "foreground": "#1C1416", "tableAccent": "#E40000",
    "good": "#16A34A", "neutral": "#E59A1D", "bad": "#EF5D6A", "maximum": "#B30000", "center": "#FF8F8F", "minimum": "#FDE7E7",
    "textClasses": {"label": {"fontFace": "Segoe UI", "fontSize": 10, "color": "#3A3033"},
                    "title": {"fontFace": "Segoe UI Semibold", "fontSize": 12, "color": "#1C1416"},
                    "header": {"fontFace": "Segoe UI Semibold", "fontSize": 12, "color": "#1C1416"},
                    "callout": {"fontFace": "Segoe UI Semibold", "fontSize": 26, "color": "#1C1416"}},
    "visualStyles": {"*": {"*": {"border": [{"show": False}], "dropShadow": [{"show": False}],
                                  "background": [{"show": True, "color": {"solid": {"color": "#FFFFFF"}}, "transparency": 0}]}}},
}


def frames():
    F = pd.read_csv(PROC / "monthly_kpis.csv")
    F["month_date"] = pd.to_datetime(F.month + "-01").dt.date
    keep = ["month_date", "rev_total", "rev_data", "rev_voice", "rev_other", "rev_source", "ebitda", "ebitda_source", "subs", "ncc_lines", "arpu", "data_gb",
            "energy_cost", "diesel_l", "diesel_price", "credits", "compensated_subs", "fine_exposure", "complaints", "fibre_cuts", "outage_rev_lost",
            "repair_cost", "congested_cells", "five_g_sites", "leakage_ngn", "recovered_ngn", "gross_adds", "disconnections", "usd_ngn"]
    F = F[keep].round(2)
    L = pd.read_csv(PROC / "lga_naira_at_risk_2026.csv")
    L = L[["lga_id", "lga", "state", "zone", "metro", "at_risk", "credits", "fines", "outage_loss", "care_cost", "churn_value", "breaches", "breach_days",
           "complaints", "fibre_cuts", "congested_cells", "util_dec", "sites"]].round(2)
    L["metro"] = L.metro.astype(int)
    st = L.groupby("state", as_index=False).agg(at_risk=("at_risk", "sum"), credits=("credits", "sum"), breaches=("breaches", "sum"), complaints=("complaints", "sum"), sites=("sites", "sum"))
    st["location"] = st.state.replace({"FCT": "Federal Capital Territory"}) + ", Nigeria"; st["country"] = "Nigeria"
    B = pd.read_csv(PROC / "qos_breaches_costed.csv")
    B["start"] = pd.to_datetime(B.start_date).dt.date
    B = B[["breach_id", "lga_id", "start", "days", "kpi", "cause_group", "compensable", "affected_subs", "credit_ngn", "fine_exposure_ngn"]]
    B["compensable"] = B.compensable.astype(int)
    CPm = pd.read_csv(PROC / "complaints_weighted.csv").groupby(["month", "lga_id", "category"], as_index=False).w.sum().rename(columns={"w": "complaints"})
    CPm["month_date"] = pd.to_datetime(CPm.month + "-01").dt.date; CPm = CPm.drop(columns="month")
    Q = pd.read_csv(PUB / "airtel_nigeria_quarterly.csv").drop(columns=["source"])
    FX = pd.read_csv(PROC / "fix_catalogue.csv")[["fix", "lga", "state", "cost", "benefit", "payback_months", "roi", "selected", "quarter"]]
    FX["selected"] = FX.selected.astype(int)
    W_ = pd.read_csv(PROC / "breach_warning_next_week.csv")[["lga", "state", "p_breach_next7", "breach28", "util", "security_risk"]]
    SC = pd.read_csv(PROC / "churn_scores_2026_12.csv.gz").sort_values("value_at_risk_12m", ascending=False).head(3000)[["customer_id", "lga_id", "segment", "p_churn", "driver", "offer", "value_at_risk_12m"]]
    NCC = pd.read_csv(PUB / "ncc_complaints.csv").drop(columns=["source"])
    return {"Monthly": (F, ["month_date"]), "LGA": (L, []), "States": (st, []), "Breaches": (B, ["start"]), "Complaints": (CPm, ["month_date"]),
            "ReportedQuarters": (Q, []), "FixPlan": (FX, []), "BreachWatchlist": (W_, []), "SaveList": (SC, []), "NCCComplaints": (NCC, [])}
def col_types(df, dates):
    out = []
    for c in df.columns:
        if c in dates: out.append((c, "dateTime", "type date"))
        elif pd.api.types.is_bool_dtype(df[c]): out.append((c, "boolean", "type logical"))
        elif pd.api.types.is_integer_dtype(df[c]): out.append((c, "int64", "Int64.Type"))
        elif pd.api.types.is_float_dtype(df[c]): out.append((c, "double", "type number"))
        else: out.append((c, "string", "type text"))
    return out


def table_def(name, df, dates):
    ct = col_types(df, dates)
    types = ", ".join(f'{{"{c}", {m}}}' for c, _, m in ct)
    buf = io.StringIO(); df.to_csv(buf, index=False)
    co = zlib.compressobj(9, zlib.DEFLATED, -15)
    b64 = base64.b64encode(co.compress(buf.getvalue().encode("utf-8")) + co.flush()).decode()
    m = ["let",
         f'    Source = Csv.Document(Binary.Decompress(Binary.FromText("{b64}", BinaryEncoding.Base64), Compression.Deflate), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
         '    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),',
         f'    Typed = Table.TransformColumnTypes(Promoted, {{{types}}}, "en-US")', "in", "    Typed"]
    cols = []
    for c, t, _ in ct:
        d = dict(name=c, dataType=t, sourceColumn=c, summarizeBy="sum" if t in ("double", "int64") and not c.endswith("_id") and c not in ("rank", "lat", "lon", "height_m") else "none")
        if name == "States" and c == "location": d["dataCategory"] = "Place"
        if name == "States" and c == "country": d["dataCategory"] = "Country"
        if c == "lat": d["dataCategory"] = "Latitude"
        if c == "lon": d["dataCategory"] = "Longitude"
        cols.append(d)
    return dict(name=name, columns=cols, partitions=[dict(name=f"{name}-p", mode="import", source=dict(type="m", expression=m))])


MEASURES = [
    ("Revenue", "SUM ( Monthly[rev_total] )", "\"₦\"#,0,,,\"bn\""),
    ("Data Revenue", "SUM ( Monthly[rev_data] )", "\"₦\"#,0,,,\"bn\""),
    ("EBITDA", "SUM ( Monthly[ebitda] )", "\"₦\"#,0,,,\"bn\""),
    ("EBITDA Margin", "DIVIDE ( [EBITDA], [Revenue] )", "0.0%"),
    ("ARPU", "AVERAGE ( Monthly[arpu] )", "\"₦\"#,0"),
    ("Airtel Customers", "CALCULATE ( SUM ( Monthly[subs] ), LASTDATE ( Monthly[month_date] ) )", "#,0.0,,\"m\""),
    ("NCC Lines", "CALCULATE ( SUM ( Monthly[ncc_lines] ), LASTDATE ( Monthly[month_date] ) )", "#,0.0,,\"m\""),
    ("Complaints", "SUM ( Complaints[complaints] )", "#,0"),
    ("Network Quality Complaints", "CALCULATE ( [Complaints], Complaints[category] IN { \"Poor voice / no signal\", \"Poor data / slow internet\", \"Call drops\" } )", "#,0"),
    ("Network Quality Share", "DIVIDE ( [Network Quality Complaints], [Complaints] )", "0.0%"),
    ("Airtime Credits", "SUM ( Monthly[credits] )", "\"₦\"#,0.0,,,\"bn\""),
    ("Subscribers Credited", "SUM ( Monthly[compensated_subs] )", "#,0.0,,\"m\""),
    ("LGA Breaches", "COUNTROWS ( Breaches )", "#,0"),
    ("Breach Days", "SUM ( Breaches[days] )", "#,0"),
    ("Fibre Cuts", "SUM ( Monthly[fibre_cuts] )", "#,0"),
    ("Outage Revenue Lost", "SUM ( Monthly[outage_rev_lost] )", "\"₦\"#,0.0,,,\"bn\""),
    ("Energy Cost", "SUM ( Monthly[energy_cost] )", "\"₦\"#,0,,,\"bn\""),
    ("Avg Diesel Price", "AVERAGE ( Monthly[diesel_price] )", "\"₦\"#,0"),
    ("Naira at Risk", "SUM ( LGA[at_risk] )", "\"₦\"#,0.0,,,\"bn\""),
    ("Plan Cost", "CALCULATE ( SUM ( FixPlan[cost] ), FixPlan[selected] = 1 )", "\"₦\"#,0.0,,,\"bn\""),
    ("Plan Benefit", "CALCULATE ( SUM ( FixPlan[benefit] ), FixPlan[selected] = 1 )", "\"₦\"#,0.0,,,\"bn\""),
    ("Plan Payback Months", "DIVIDE ( [Plan Cost], [Plan Benefit] / 12 )", "0.0"),
    ("Leakage", "SUM ( Monthly[leakage_ngn] )", "\"₦\"#,0.0,,,\"bn\""),
]
RELS = [("Monthly", "month_date", "DimDate", "Date"), ("Complaints", "month_date", "DimDate", "Date"), ("Breaches", "start", "DimDate", "Date"),
        ("Complaints", "lga_id", "LGA", "lga_id"), ("Breaches", "lga_id", "LGA", "lga_id"), ("LGA", "state", "States", "state")]
M_ = "_Measures"
PAGES = []


def card(m, title, hero=False):
    o = {"labels": [{"properties": {"color": color("#FFFFFF" if hero else PLUM), "fontSize": lit("24D")}}],
         "categoryLabels": [{"properties": {"show": lit("false")}}]}
    return visual("card", {"Values": [m]}, title, bg="#E40000" if hero else "#FFFFFF", objects=o, title_color="#FDE7E7" if hero else MUT)


def statemap(m, title):
    return visual("map", {"Category": [col("States", "location")], "Size": [m]}, title)


def page(title, visuals, slicers=True):
    vcs = [container(16, 12, 820, 44, textbox([[(title, 22, True, PLUM)]]))]
    if slicers:
        vcs += [container(1088, 10, 176, 60, slicer(col("DimDate", "Year"), "Year"))]
    vcs += [container(*pos, sv) for pos, sv in visuals]
    vcs.append(container(16, 694, 760, 22, textbox([[(AUTHOR, 9, True, PINK), ("  ·  independent analysis, not affiliated with Airtel · public + modelled data", 8, False, MUT)]])))
    PAGES.append((title, vcs))


def cards5(items):
    return [((16 + i * 252, 80, 240, 104), card(m, t, hero=(i == 0))) for i, (m, t) in enumerate(items)]


def tbl(fields, title):
    return visual("tableEx", {"Values": fields}, title, bg="#FFFFFF")


def build_pages():
    Z[0] = 0; PAGES.clear()
    page("Overview", cards5([(mea(M_, "Revenue"), "Revenue"), (mea(M_, "EBITDA Margin"), "EBITDA margin"), (mea(M_, "NCC Lines"), "NCC lines"),
                             (mea(M_, "ARPU"), "ARPU / month"), (mea(M_, "Naira at Risk"), "Naira at risk, 2026")]) + [
        ((16, 196, 820, 244), visual("areaChart", {"Category": [col("DimDate", "Month")], "Y": [mea(M_, "Revenue")]}, "Revenue by month")),
        ((848, 196, 416, 244), visual("donutChart", {"Category": [col("Complaints", "category")], "Y": [mea(M_, "Complaints")]}, "Complaint categories")),
        ((16, 452, 620, 236), tbl([col("ReportedQuarters", "quarter"), agg("ReportedQuarters", "revenue_usd_m", "sum"), agg("ReportedQuarters", "data_usd_m", "sum"),
                                   agg("ReportedQuarters", "ebitda_usd_m", "sum"), agg("ReportedQuarters", "ebitda_margin_pct", "avg"), agg("ReportedQuarters", "capex_usd_m", "sum")], "Reported quarters, US$m (Airtel Africa filings)")),
        ((648, 452, 616, 236), tbl([col("LGA", "lga"), col("LGA", "state"), agg("LGA", "at_risk", "sum"), agg("LGA", "breaches", "sum"), agg("LGA", "complaints", "sum")], "LGAs by naira at risk"))])
    page("Complaints", cards5([(mea(M_, "Complaints"), "Complaints"), (mea(M_, "Network Quality Share"), "Network-quality share"), (mea(M_, "Network Quality Complaints"), "Network-quality complaints"),
                               (mea(M_, "Breach Days"), "LGA breach days"), (mea(M_, "Subscribers Credited"), "Subscribers credited")]) + [
        ((16, 196, 820, 244), visual("columnChart", {"Category": [col("DimDate", "Month")], "Y": [mea(M_, "Complaints")]}, "Complaints by month (NCC totals, modelled split)")),
        ((848, 196, 416, 244), visual("clusteredBarChart", {"Category": [col("NCCComplaints", "operator")], "Y": [agg("NCCComplaints", "complaints", "sum")]}, "NCC complaints by operator")),
        ((16, 452, 1248, 236), tbl([col("LGA", "lga"), col("LGA", "state"), agg("LGA", "complaints", "sum"), agg("LGA", "breach_days", "sum"), agg("LGA", "care_cost", "sum")], "Complaints by LGA"))])
    page("Compensation & Network", cards5([(mea(M_, "Airtime Credits"), "Airtime credits"), (mea(M_, "LGA Breaches"), "LGA breaches (48h+)"), (mea(M_, "Fibre Cuts"), "Fibre cuts"),
                                           (mea(M_, "Outage Revenue Lost"), "Revenue lost in outages"), (mea(M_, "Subscribers Credited"), "Subscribers credited")]) + [
        ((16, 196, 520, 492), statemap(mea(M_, "Airtime Credits"), "Airtime credits by state")),
        ((548, 196, 716, 244), visual("clusteredBarChart", {"Category": [col("Breaches", "cause_group")], "Y": [mea(M_, "Breach Days")]}, "Breach days by cause")),
        ((548, 452, 716, 236), tbl([col("BreachWatchlist", "lga"), col("BreachWatchlist", "state"), agg("BreachWatchlist", "p_breach_next7", "max"), agg("BreachWatchlist", "breach28", "sum")], "Next-week breach watchlist"))])
    page("Energy & Capacity", cards5([(mea(M_, "Energy Cost"), "Energy cost"), (mea(M_, "Avg Diesel Price"), "Diesel price (NBS)"), (mea(M_, "EBITDA Margin"), "EBITDA margin"),
                                      (mea(M_, "Data Revenue"), "Data revenue"), (mea(M_, "Leakage"), "Fraud leakage")]) + [
        ((16, 196, 620, 492), visual("lineChart", {"Category": [col("DimDate", "Month")], "Y": [mea(M_, "Avg Diesel Price")]}, "Diesel price, ₦ per litre")),
        ((648, 196, 616, 244), visual("columnChart", {"Category": [col("DimDate", "Month")], "Y": [mea(M_, "Energy Cost")]}, "Energy cost by month")),
        ((648, 452, 616, 236), tbl([col("LGA", "lga"), col("LGA", "state"), agg("LGA", "congested_cells", "sum"), agg("LGA", "util_dec", "avg")], "Congested cells by LGA, Dec 2026"))])
    page("Churn Save-list", [
        ((16, 80, 1248, 608), tbl([col("SaveList", "customer_id"), col("SaveList", "segment"), col("SaveList", "driver"), col("SaveList", "offer"),
                                   agg("SaveList", "p_churn", "max"), agg("SaveList", "value_at_risk_12m", "sum")], "Highest value at risk (model scored Dec 2026)"))], slicers=False)
    page("Fix-first Plan", cards5([(mea(M_, "Plan Cost"), "Plan budget used"), (mea(M_, "Plan Benefit"), "Revenue protected a year"), (mea(M_, "Plan Payback Months"), "Payback (months)"),
                                   (mea(M_, "Naira at Risk"), "Naira at risk, 2026"), (mea(M_, "Airtime Credits"), "Airtime credits")]) + [
        ((16, 196, 520, 492), visual("donutChart", {"Category": [col("FixPlan", "fix")], "Y": [mea(M_, "Plan Cost")]}, "Spend by fix")),
        ((548, 196, 716, 492), tbl([col("FixPlan", "fix"), col("FixPlan", "lga"), col("FixPlan", "state"), agg("FixPlan", "cost", "sum"), agg("FixPlan", "benefit", "sum"),
                                    agg("FixPlan", "payback_months", "min"), col("FixPlan", "quarter")], "Fix list, fastest payback first"))], slicers=False)


def main():
    for p in (OUT / f"{NAME}.SemanticModel", OUT / f"{NAME}.Report"):
        if p.exists(): shutil.rmtree(p)
    OUT.mkdir(exist_ok=True)
    fr = frames()
    tables = [table_def(n, df, dts) for n, (df, dts) in fr.items()]
    tables.append(dict(name="DimDate", dataCategory="Time", columns=[
        dict(name="Date", dataType="dateTime", isNameInferred=True, sourceColumn="[Date]", type="calculatedTableColumn", formatString="yyyy-mm-dd"),
        dict(name="Month", dataType="string", isNameInferred=True, sourceColumn="[Month]", type="calculatedTableColumn"),
        dict(name="Year", dataType="string", isNameInferred=True, sourceColumn="[Year]", type="calculatedTableColumn")],
        partitions=[dict(name="DimDate-p", mode="import", source=dict(type="calculated", expression=
            'ADDCOLUMNS ( CALENDAR ( DATE ( 2024, 1, 1 ), DATE ( 2026, 12, 31 ) ), "Month", FORMAT ( [Date], "YYYY-MM" ), "Year", FORMAT ( [Date], "YYYY" ) )'))]))
    tables.append(dict(name="_Measures", columns=[dict(name="Value", dataType="string", isNameInferred=True, sourceColumn="[Value]", type="calculatedTableColumn", isHidden=True)],
                       partitions=[dict(name="Measures-p", mode="import", source=dict(type="calculated", expression='{ "" }'))],
                       measures=[dict(name=n, expression=e, formatString=f) for n, e, f in MEASURES]))
    rels = [dict(name=f"r{i}", fromTable=a, fromColumn=b, toTable=c, toColumn=d) for i, (a, b, c, d) in enumerate(RELS)]
    model = {"compatibilityLevel": 1550, "model": {"culture": "en-US", "defaultPowerBIDataSourceVersion": "powerBI_V3",
             "dataAccessOptions": {"legacyRedirects": True, "returnErrorValuesAsNull": True}, "tables": tables, "relationships": rels,
             "annotations": [{"name": "__PBI_TimeIntelligenceEnabled", "value": "0"}]}}
    sm = OUT / f"{NAME}.SemanticModel"; sm.mkdir(parents=True)
    (sm / "definition.pbism").write_text(json.dumps({"version": "1.0", "settings": {}}, indent=2))
    (sm / "model.bim").write_text(json.dumps(model, indent=1, ensure_ascii=False))
    build_pages()
    rp = OUT / f"{NAME}.Report"
    (rp / "StaticResources" / "SharedResources" / "BaseThemes").mkdir(parents=True)
    (rp / "StaticResources" / "RegisteredResources").mkdir(parents=True)
    (rp / "StaticResources" / "SharedResources" / "BaseThemes" / "CY24SU10.json").write_text(json.dumps(dict(THEME, name="CY24SU10"), indent=2))
    (rp / "StaticResources" / "RegisteredResources" / "AirtelNigeria_Theme.json").write_text(json.dumps(THEME, indent=2))
    (OUT / "AirtelNigeria_Theme.json").write_text(json.dumps(THEME, indent=2))
    (rp / "definition.pbir").write_text(json.dumps({"version": "1.0", "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}, "byConnection": None}}, indent=2))
    sections = [{"name": f"ReportSection{i:02d}", "displayName": t, "displayOption": 1, "width": W, "height": H,
                 "config": json.dumps({"objects": {"background": [{"properties": {"color": color(BG), "transparency": lit("0D")}}],
                                                   "outspace": [{"properties": {"color": color(BG)}}]}}),
                 "filters": "[]", "ordinal": i, "visualContainers": v} for i, (t, v) in enumerate(PAGES)]
    cfg = {"version": "5.61", "themeCollection": {"baseTheme": {"name": "CY24SU10", "version": "5.61", "type": 2},
                                                  "customTheme": {"name": "AirtelNigeria_Theme.json", "version": "5.61", "type": 1}},
           "activeSectionIndex": 0, "defaultDrillFilterOtherVisuals": True,
           "settings": {"useNewFilterPaneExperience": True, "allowChangeFilterTypes": True, "useStylableVisualContainerHeader": True, "exportDataMode": 1, "useEnhancedTooltips": True}}
    report = {"config": json.dumps(cfg), "layoutOptimization": 0, "resourcePackages": [
        {"resourcePackage": {"name": "SharedResources", "type": 2, "disabled": False, "items": [{"type": 202, "path": "BaseThemes/CY24SU10.json", "name": "CY24SU10"}]}},
        {"resourcePackage": {"name": "RegisteredResources", "type": 1, "disabled": False, "items": [{"type": 201, "path": "AirtelNigeria_Theme.json", "name": "AirtelNigeria_Theme.json"}]}}],
        "sections": sections}
    (rp / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
    (OUT / f"{NAME}.pbip").write_text(json.dumps({"version": "1.0", "artifacts": [{"report": {"path": f"{NAME}.Report"}}], "settings": {"enableAutoRecovery": True}}, indent=2))
    (OUT / "measures.dax").write_text("\n\n".join(f"{n} =\n{e}" for n, e, _ in MEASURES) + "\n")
    (OUT / "OPEN_ME_FIRST.md").write_text(f"""# Open the Airtel Nigeria Experience Power BI project

1. Download the repository as a zip and **extract all files** (opening from inside the zip fails).
2. Open Power BI Desktop (2024 or later) and double-click `{NAME}.pbip`.
3. Click **Refresh** on the Home ribbon. The data is embedded in each query, so no file paths or credentials are needed.
4. The state bubble maps need map visuals switched on: File → Options and settings → Options → Security → "Use Map and Filled Map visuals".

The model holds {len(tables)} tables, {len(rels)} relationships and {len(MEASURES)} DAX measures (also in `measures.dax`).
Independent analysis of Airtel Nigeria, not affiliated with Airtel. Reported quarters and NCC figures are public; LGA, site and customer detail is modelled to match public totals. Built by {AUTHOR}.
""")
    print("pbip:", len(tables), "tables,", len(rels), "relationships,", len(MEASURES), "measures,", len(sections), "pages,",
          sum(len(v) for _, v in PAGES), "visuals | model.bim", round((sm / "model.bim").stat().st_size / 1e6, 1), "MB")


if __name__ == "__main__":
    main()
