"""Build docs/data.js for the AirtelNigeriaExperience dashboard: every card carries its source tag (Public or Modelled)."""
import json
import numpy as np
import pandas as pd
from config import ROOT, PROC, RAW, MODELS, DOCS, MONTHS, AUTHOR, CARE_COST_PER_COMPLAINT

PUB = ROOT / "data" / "public"
YEARS = ["2026", "2025", "2024"]
MN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def r(x, n=0):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), n)


def run(o=None, mr=None, pl=None):
    F = pd.read_csv(PROC / "monthly_kpis.csv").set_index("month")
    B = pd.read_csv(PROC / "qos_breaches_costed.csv")
    E = pd.read_csv(PROC / "network_events_costed.csv.gz")
    U = pd.read_csv(PROC / "lga_month_capacity.csv")
    CP = pd.read_csv(PROC / "complaints_weighted.csv")
    L = pd.read_csv(RAW / "lgas.csv")
    S = pd.read_csv(RAW / "sites.csv")
    C = pd.read_csv(RAW / "customers.csv.gz")
    LR = pd.read_csv(PROC / "lga_naira_at_risk_2026.csv")
    FX = pd.read_csv(PROC / "fix_catalogue.csv")
    PLAN = json.load(open(PROC / "plan.json"))
    MET = json.load(open(MODELS / "model_metrics.json"))
    SC = pd.read_csv(PROC / "churn_scores_2026_12.csv.gz")
    WARN = pd.read_csv(PROC / "breach_warning_next_week.csv")
    SB = pd.read_csv(PROC / "simbox_top_lines.csv")
    Q = pd.read_csv(PUB / "airtel_nigeria_quarterly.csv")
    NCC = pd.read_csv(PUB / "ncc_airtel_lines.csv")
    TL = pd.read_csv(PUB / "timeline.csv")
    EN = pd.read_csv(RAW / "site_month_energy.csv.gz")
    P = pd.read_csv(PROC / "customer_month_enriched.csv.gz", usecols=["customer_id", "month", "device", "segment", "w", "spend_ngn", "rev_data"])
    lname = L.set_index("lga_id")
    B["year"] = B.month.str[:4]; E["year"] = E.month.str[:4]; CP["year"] = CP.month.str[:4]
    E["cg"] = E.cause.map(lambda c: "Fibre cut" if c.startswith("Fibre") else "Power" if c.startswith("Power") else "Vandalism / theft" if "vandal" in c.lower() else c)

    def ms(y):
        return [f"{y}-{m:02d}" for m in range(1, 13)]

    def yv(col, y, how="sum"):
        s = F.loc[ms(y), col]
        return float(s.sum() if how == "sum" else s.mean() if how == "mean" else s.iloc[-1])

    def kpi(label, icon, col=None, how="sum", fmt="ngn", good="up", src="Modelled", fn=None):
        out = {}
        for y in YEARS:
            py = str(int(y) - 1)
            if fn:
                v, p = fn(y), (fn(py) if py in YEARS else None)
            else:
                v = yv(col, y, how); p = yv(col, py, how) if py in YEARS else None
            out[y] = {"v": r(v, 4), "p": r(p, 4) if p is not None else None}
        return {"label": label, "icon": icon, "fmt": fmt, "good": good, "src": src, "y": out}

    def series(col, scale=1.0, n=1):
        return {y: [r(F.loc[m, col] * scale, n) for m in ms(y)] for y in YEARS}

    def src_rev(y):
        s = F.loc[ms(y), "rev_source"]
        return "Public \u00b7 Airtel filings" if (s == "Airtel filings").all() else ("Public + modelled" if (s == "Airtel filings").any() else "Modelled")

    def lga_year(y):
        b = B[B.year == y]; e = E[E.year == y]; c = CP[CP.year == y]
        t = pd.DataFrame(index=L.lga_id)
        t["credits"] = b.groupby("lga_id").credit_ngn.sum(); t["fines"] = b.groupby("lga_id").fine_exposure_ngn.sum()
        t["breaches"] = b.groupby("lga_id").size(); t["breach_days"] = b.groupby("lga_id").days.sum()
        t["outage"] = e.groupby("lga_id").revenue_lost_ngn.sum(); t["cuts"] = e[e.cg == "Fibre cut"].groupby("lga_id").size()
        t["complaints"] = c.groupby("lga_id").w.sum()
        t = t.fillna(0)
        t["care"] = t.complaints * CARE_COST_PER_COMPLAINT
        t["cost"] = t.credits + t.fines + t.outage + t.care
        subs = P[P.month == f"{y}-12"].merge(C[["customer_id", "lga_id"]], on="customer_id").groupby("lga_id").w.sum()
        t["subs"] = subs.reindex(t.index).fillna(1)
        t["per10k"] = t.complaints / t.subs * 1e4
        t = t.join(lname[["lga", "state"]])
        return t

    LY = {y: lga_year(y) for y in YEARS}
    F["complaints"] = F.complaints.round()
    F["cost_poor_exp"] = F.credits + F.fine_exposure + F.outage_rev_lost + F.care_cost
    F["nq_complaints"] = CP[CP.category.isin(["Poor voice / no signal", "Poor data / slow internet", "Call drops"])].groupby("month").w.sum().reindex(F.index).fillna(0).round()
    F["dep_complaints"] = CP[CP.category == "Data depletion"].groupby("month").w.sum().reindex(F.index).fillna(0).round()
    F["breach_days"] = B.groupby("month").days.sum().reindex(F.index).fillna(0)
    F["lgas_breach"] = B.groupby("month").lga_id.nunique().reindex(F.index).fillna(0)
    K = pd.read_csv(RAW / "lga_daily_kpi.csv.gz")
    K["run"] = (K.breach_day != K.groupby("lga_id").breach_day.shift()).cumsum()
    runs = K[K.breach_day].groupby(["lga_id", "run"]).agg(start=("date", "min"), n=("date", "size")).reset_index()
    runs["month"] = runs.start.str[:7]
    F["short_runs"] = runs[runs.n < 3].groupby("month").size().reindex(F.index).fillna(0)
    F["long_runs"] = runs[runs.n >= 3].groupby("month").size().reindex(F.index).fillna(0)
    F["impacting"] = E[E.service_impacting].groupby("month").size().reindex(F.index).fillna(0)
    F["cuts_fast"] = E[(E.cg == "Fibre cut") & (E.hours_to_restore <= 24)].groupby("month").size().reindex(F.index).fillna(0)
    F["cuts_slow"] = E[(E.cg == "Fibre cut") & (E.hours_to_restore > 24)].groupby("month").size().reindex(F.index).fillna(0)
    CP["fast"] = CP.resolution_days <= 3
    F["res_fast"] = CP[CP.fast].groupby("month").w.sum().reindex(F.index).fillna(0)
    F["res_slow"] = CP[~CP.fast].groupby("month").w.sum().reindex(F.index).fillna(0)
    F["fiveg_added"] = F.five_g_sites.diff().fillna(F.five_g_sites.iloc[0])
    F["cong_new"] = F.congested_cells.diff().fillna(0)
    F.loc[F.index[-1], ["disconnections", "churn_rate"]] = np.nan  # final month has no look-ahead
    Uy = U.copy(); Uy["year"] = Uy.month.str[:4]
    def no_yoy(k):
        for y in k["y"]:
            k["y"][y]["p"] = None
        return k
    D = {"author": AUTHOR, "years": YEARS, "months": MN, "pages": []}

    def donut(items, center=None):
        items = [(k, float(v)) for k, v in items if v and v > 0]
        tot = sum(v for _, v in items)
        return [{"n": k, "v": r(v, 2), "s": r(100 * v / tot, 1)} for k, v in items]

    def per_year(fn):
        return {y: fn(y) for y in YEARS}

    # ----------------------------------------------------------------- 1 Overview
    qd = Q.copy()
    qd["yoy"] = None
    prev = {"Q3 FY26": "Q3 FY25", "Q4 FY26": "Q4 FY25", "Q1 FY27": "Q1 FY26", "Q2 FY27": "Q2 FY26"}
    qi = qd.set_index("quarter")
    score = [{"n": q, "sub": qi.loc[q, "first_month"], "v": r(qi.loc[q, "revenue_usd_m"]), "d": r(100 * (qi.loc[q, "revenue_usd_m"] / qi.loc[p, "revenue_usd_m"] - 1), 1),
              "m": r(qi.loc[q, "ebitda_margin_pct"], 1)} for q, p in list(prev.items())[::-1]]
    dec = F.loc["2026-10"]
    pages = []
    pages.append({"id": "overview", "title": "Overview", "icon": "home", "kpis": [
        kpi("Revenue", "wallet", "rev_total", src="Public + modelled Oct\u2013Dec 2026 nowcast"),
        kpi("EBITDA margin", "trend", fn=lambda y: F.loc[ms(y), "ebitda"].sum() / F.loc[ms(y), "rev_total"].sum() * 100, fmt="pct", src="Public + modelled Oct\u2013Dec 2026 nowcast"),
        kpi("NCC lines (latest)", "users", fn=lambda y: F.loc["2026-10" if y == "2026" else f"{y}-12", "ncc_lines"], fmt="num", src="Public \u00b7 NCC"),
        kpi("ARPU / month", "coin", "arpu", how="mean", src="Public + modelled"),
        kpi("Poor-experience cost", "alert", "cost_poor_exp", good="down")],
        "area": {"title": "Revenue by month", "opts": [{"n": "Revenue", "d": series("rev_total", 1e-9, 1), "fmt": "bn"},
                                                       {"n": "EBITDA", "d": series("ebitda", 1e-9, 1), "fmt": "bn"},
                                                       {"n": "ARPU", "d": series("arpu", 1, 0), "fmt": "ngn0", "agg": "mean"}], "src": "Public + modelled Oct\u2013Dec 2026 nowcast"},
        "donut": {"title": "Revenue mix", "d": per_year(lambda y: donut([("Data", yv("rev_data", y)), ("Voice", yv("rev_voice", y)), ("Other", yv("rev_other", y))])), "fmt": "ngn", "src": "Public \u00b7 Airtel filings"},
        "list": {"title": "LGAs: cost of poor experience", "sl": "Breaches", "cols": ["LGA", "State", "Cost", "Breaches"], "fmt": ["s", "s", "ngn", "n"],
                 "d": per_year(lambda y: [[x.lga, x.state, r(x.cost), r(x.breaches)] for x in LY[y].sort_values("cost", ascending=False).itertuples()]), "src": "Modelled"},
        "hero": [{"t": "Lines vs active customers", "big": "7.2m", "sub": "NCC lines not counted as Airtel customers", "kv": [["NCC lines (Oct-26)", "68.88m"], ["Airtel customers (Sep-26)", "61.7m"]], "src": "Public"},
                 {"t": "Complaint share vs line share", "big": "55.4%", "sub": "of all telecom complaints, H1 2026", "kv": [["Share of lines", "33.9%"], ["Resolution rate", "99.38%"]], "src": "Public \u00b7 NCC"},
                 {"t": "Fix-first plan", "big": f"\u20a6{PLAN['selected_benefit']/1e9:,.1f}bn", "sub": "revenue protected a year", "kv": [["Budget", f"\u20a6{PLAN['budget']/1e9:,.0f}bn"], ["Payback", f"{PLAN['payback_months']} months"]], "src": "Modelled"}],
        "dlist": {"title": "Quarterly scorecard (US$m)", "d": score, "fmt": "usd", "src": "Public \u00b7 Airtel filings"},
        "bars": {"title": "Customer flow", "pos": "Gross adds", "neg": "Disconnections", "d": per_year(lambda y: {"p": [r(F.loc[m, "gross_adds"] / 1e6, 2) for m in ms(y)], "n": [r(-F.loc[m, "disconnections"] / 1e6, 2) for m in ms(y)]}),
                 "big": per_year(lambda y: r((F.loc[ms(y), "gross_adds"].sum() - F.loc[ms(y), "disconnections"].sum()) / 1e6, 2)), "fmt": "m", "src": "Modelled"}})

    # ----------------------------------------------------------------- 2 Complaints
    cat_mix = lambda y: donut(CP[CP.year == y].groupby("category").w.sum().sort_values(ascending=False).items())
    res = {"2024": None, "2025": 97.6, "2026": 99.38}
    pages.append({"id": "complaints", "title": "Complaints & experience", "icon": "chat", "kpis": [
        no_yoy(kpi("Complaints", "chat", "complaints", fmt="num", good="down", src="Public \u00b7 NCC totals")),
        kpi("Network-quality share", "signal", fn=lambda y: F.loc[ms(y), "nq_complaints"].sum() / F.loc[ms(y), "complaints"].sum() * 100, fmt="pct", good="down", src="Public + modelled"),
        no_yoy(kpi("Data depletion cases", "drop", "dep_complaints", fmt="num", good="down", src="Public + modelled")),
        kpi("Resolution rate", "check", fn=lambda y: res.get(y) or np.nan, fmt="pct", src="Public \u00b7 NCC"),
        no_yoy(kpi("Per 10,000 customers", "users", fn=lambda y: F.loc[ms(y), "complaints"].sum() / F.loc[f"{y}-12", "subs"] * 1e4, fmt="dec", good="down", src="Public + modelled"))],
        "area": {"title": "Complaints by month", "opts": [{"n": "All complaints", "d": series("complaints", 1, 0), "fmt": "num"},
                                                          {"n": "Network quality", "d": series("nq_complaints", 1, 0), "fmt": "num"},
                                                          {"n": "Data depletion", "d": series("dep_complaints", 1, 0), "fmt": "num"}], "src": "NCC totals, modelled split"},
        "donut": {"title": "Complaint categories", "d": per_year(cat_mix), "fmt": "num", "src": "Modelled"},
        "list": {"title": "LGAs: complaints per 10k customers", "sl": "Breach days", "cols": ["LGA", "State", "Per 10k", "Breach days"], "fmt": ["s", "s", "dec", "n"],
                 "d": per_year(lambda y: [[x.lga, x.state, r(x.per10k, 1), r(x.breach_days)] for x in LY[y].sort_values("per10k", ascending=False).itertuples()]), "src": "Modelled"},
        "hero": [{"t": "H1 2026 complaints", "big": "228,992", "sub": "55.4% of the industry on 34% of lines", "kv": [["MTN", "124,405"], ["Globacom", "56,810"]], "src": "Public \u00b7 NCC"},
                 {"t": "Network quality, Jan\u2013Oct 2026", "big": "75.2%", "sub": "271,896 of 361,690 complaints", "kv": [["MTN network-quality", "61,715"], ["Airtel network-quality", "271,896"]], "src": "Public \u00b7 NCC"},
                 {"t": "Full year 2025", "big": "908,670", "sub": "38.4% of 2,364,675 industry complaints", "kv": [["Resolution", "97.6%"], ["MTN", "768,909"]], "src": "Public \u00b7 NCC"}],
        "dlist": {"title": "Complaints per 1,000 lines, H1 2026", "d": [{"n": "Airtel", "sub": "228,992 complaints", "v": 3.43, "d": 99.38}, {"n": "Globacom", "sub": "56,810 complaints", "v": 2.40, "d": 99.04},
                                                                       {"n": "MTN", "sub": "124,405 complaints", "v": 1.26, "d": 96.57}, {"n": "T2", "sub": "3,885 complaints", "v": 1.10, "d": 88.57}], "fmt": "dec2", "dlab": "resolved %", "src": "Public \u00b7 NCC"},
        "bars": {"title": "Resolved within 72 hours", "pos": "Within 72h", "neg": "Over 72h", "d": per_year(lambda y: {"p": [r(F.loc[m, "res_fast"] / 1e3, 1) for m in ms(y)], "n": [r(-F.loc[m, "res_slow"] / 1e3, 1) for m in ms(y)]}),
                 "big": per_year(lambda y: r(100 * F.loc[ms(y), "res_fast"].sum() / F.loc[ms(y), "complaints"].sum(), 1)), "fmt": "k", "bigfmt": "pct", "src": "Modelled"}})

    # ----------------------------------------------------------------- 3 Compensation
    st_credit = B[B.year == "2026"].groupby("state").credit_ngn.sum()
    W = WARN.sort_values("p_breach_next7", ascending=False)
    pages.append({"id": "compensation", "title": "Compensation exposure", "icon": "shield", "kpis": [
        kpi("Airtime credits", "wallet", "credits", good="down"),
        kpi("Subscribers credited", "users", "compensated_subs", fmt="num", good="down"),
        kpi("LGA breaches (48h+)", "alert", fn=lambda y: float((B.year == y).sum()), fmt="num", good="down"),
        kpi("Breach days", "clock", "breach_days", fmt="num", good="down"),
        kpi("QoS fine exposure", "gavel", "fine_exposure", good="down")],
        "area": {"title": "Breach days by month", "opts": [{"n": "Breach days", "d": series("breach_days", 1, 0), "fmt": "num"},
                                                           {"n": "Airtime credits", "d": series("credits", 1e-9, 2), "fmt": "bn"},
                                                           {"n": "Subscribers credited", "d": series("compensated_subs", 1e-6, 2), "fmt": "m"}], "src": "Modelled"},
        "donut": {"title": "Breach cause", "d": per_year(lambda y: donut(B[B.year == y].groupby("cause_group").days.sum().sort_values(ascending=False).items())), "fmt": "days", "src": "Modelled"},
        "list": {"title": "Next-week breach watchlist", "sl": "28-day breach days", "cols": ["LGA", "State", "Risk", "Breach days 28d"], "fmt": ["s", "s", "pct", "n"],
                 "d": {y: [[x.lga, x.state, r(100 * x.p_breach_next7, 1), r(x.breach28)] for x in W.itertuples()] for y in YEARS}, "src": "Modelled \u00b7 early-warning model"},
        "map": {"title": "Airtime credits by state, 2026", "d": {k: r(v) for k, v in st_credit.items()}, "fmt": "ngn", "src": "Modelled"},
        "dlist": {"title": "Compensation rules and rounds", "d": [{"n": "Trigger", "sub": "CSSR < 98% or DCR > 1%", "txt": "48h+ in an LGA"}, {"n": "Credit basis", "sub": "30-day average spend", "txt": "Automatic"},
                                                                  {"n": "Round 1 paid", "sub": "Failures Nov 2025 \u2013 Jan 2026", "txt": "May 2026"}, {"n": "Round 2 paid", "sub": "Failures Feb \u2013 Apr 2026", "txt": "Paid, 2026"},
                                                                  {"n": "Industry total", "sub": "Nov 2025 \u2013 Sep 2026", "txt": "75m credited"}], "src": "Public \u00b7 NCC"},
        "bars": {"title": "Degradations fixed inside 48 hours", "pos": "Fixed < 48h", "neg": "Ran past 48h", "d": per_year(lambda y: {"p": [r(F.loc[m, "short_runs"]) for m in ms(y)], "n": [r(-F.loc[m, "long_runs"]) for m in ms(y)]}),
                 "big": per_year(lambda y: r(100 * F.loc[ms(y), "short_runs"].sum() / max(F.loc[ms(y), ["short_runs", "long_runs"]].sum().sum(), 1), 1)), "fmt": "n", "bigfmt": "pct", "src": "Modelled"}})

    # ----------------------------------------------------------------- 4 Network & fibre
    rt = E[E.cg == "Fibre cut"]
    pages.append({"id": "network", "title": "Network & fibre", "icon": "network", "kpis": [
        kpi("Fibre cuts", "cut", "fibre_cuts", fmt="num", good="down"),
        kpi("Service-impacting outages", "alert", "impacting", fmt="num", good="down"),
        kpi("Mean time to restore", "clock", "mttr_h", how="mean", fmt="h", good="down"),
        kpi("Revenue lost in outages", "wallet", "outage_rev_lost", good="down"),
        kpi("Repair cost", "tool", "repair_cost", good="down")],
        "area": {"title": "Fibre cuts by month", "opts": [{"n": "Fibre cuts", "d": series("fibre_cuts", 1, 0), "fmt": "num"},
                                                          {"n": "Impacting outages", "d": series("impacting", 1, 0), "fmt": "num"},
                                                          {"n": "Hours to restore", "d": series("mttr_h", 1, 1), "fmt": "h", "agg": "mean"}], "src": "Modelled"},
        "donut": {"title": "Outage causes", "d": per_year(lambda y: donut(E[(E.year == y) & E.service_impacting].groupby("cg").size().sort_values(ascending=False).items())), "fmt": "num", "src": "Modelled"},
        "list": {"title": "Worst fibre routes", "sl": "Avg h", "cols": ["Route", "State", "Cuts", "Avg hours"], "fmt": ["s", "s", "n", "dec"],
                 "d": per_year(lambda y: [[k[0], k[1], r(v.n), r(v.h, 1)] for k, v in rt[rt.year == y].groupby(["route", "state"]).agg(n=("event_id", "size"), h=("hours_to_restore", "mean")).sort_values("n", ascending=False).iterrows()]), "src": "Modelled"},
        "hero": [{"t": "Industry fibre cuts, Jan\u2013Sep 2026", "big": "44,678", "sub": "about 165 a day across all operators", "kv": [["June (peak)", "10,251"], ["October", "5,393"]], "src": "Public \u00b7 NCC"},
                 {"t": "Main causes, industry", "big": "17,462", "sub": "degradation cuts (Jan\u2013Sep 2026)", "kv": [["Vandalism", "9,283"], ["Connection issues", "9,008"]], "src": "Public \u00b7 NCC"},
                 {"t": "Major outages, Q1 2026", "big": "577", "sub": "industry outages on NCC portal", "kv": [["Airtel", "42"], ["MTN", "234"]], "src": "Public \u00b7 NCC"}],
        "dlist": {"title": "Hours to restore by cause", "d": [{"n": k, "sub": f"{int(v.n):,} events", "v": r(v.h, 1), "d": None} for k, v in E[E.year == "2026"].groupby("cg").agg(n=("event_id", "size"), h=("hours_to_restore", "median")).sort_values("h", ascending=False).iterrows()], "fmt": "h", "src": "Modelled"},
        "bars": {"title": "Fibre cuts restored", "pos": "Within 24h", "neg": "Over 24h", "d": per_year(lambda y: {"p": [r(F.loc[m, "cuts_fast"]) for m in ms(y)], "n": [r(-F.loc[m, "cuts_slow"]) for m in ms(y)]}),
                 "big": per_year(lambda y: r(100 * F.loc[ms(y), "cuts_fast"].sum() / max(F.loc[ms(y), "fibre_cuts"].sum(), 1), 1)), "fmt": "n", "bigfmt": "pct", "src": "Modelled"}})

    # ----------------------------------------------------------------- 5 Revenue & ARPU
    seg_rev = lambda y: donut(P[P.month.str[:4] == y].assign(v=lambda x: x.spend_ngn * x.w).groupby("segment").v.sum().sort_values(ascending=False).items())
    Qq = Q[~Q.quarter.str.startswith("H1")]
    qrows = [[q.quarter, q.first_month, r(q.revenue_usd_m), r(q.data_usd_m), r(q.ebitda_margin_pct, 1)] for q in Q.iloc[::-1].itertuples()]
    el = MET["elasticity"]
    pages.append({"id": "revenue", "title": "Revenue & ARPU", "icon": "chart", "kpis": [
        kpi("Data revenue", "wifi", "rev_data", src="Public + modelled Oct\u2013Dec 2026 nowcast"),
        kpi("Voice revenue", "phone", "rev_voice", src="Public + modelled Oct\u2013Dec 2026 nowcast"),
        kpi("ARPU / month", "coin", "arpu", how="mean", src="Public + modelled"),
        kpi("GB per data user", "wifi", "gb_per_user", how="mean", fmt="gb"),
        kpi("Revenue per GB", "tag", "price_per_gb", how="mean", fmt="ngn0", good="down")],
        "area": {"title": "ARPU by month", "opts": [{"n": "ARPU", "d": series("arpu", 1, 0), "fmt": "ngn0", "agg": "mean"},
                                                    {"n": "Data revenue", "d": series("rev_data", 1e-9, 1), "fmt": "bn"},
                                                    {"n": "GB per data user", "d": series("gb_per_user", 1, 2), "fmt": "gb", "agg": "mean"}], "src": "Public + modelled"},
        "donut": {"title": "Spend by segment", "d": per_year(seg_rev), "fmt": "ngn", "src": "Modelled"},
        "list": {"title": "Reported quarters (US$m)", "sl": "Data", "cols": ["Quarter", "From", "Revenue", "Data", "Margin"], "fmt": ["s", "s", "n", "n", "pct"], "d": {y: qrows for y in YEARS}, "src": "Public \u00b7 Airtel filings"},
        "hero": [{"t": "Revenue, Apr\u2013Sep 2026", "big": "\u20a61.37tn", "sub": "up 45% year on year", "kv": [["In US$", "$1,008m"], ["Constant currency", "+26.6%"]], "src": "Public \u00b7 Airtel filings"},
                 {"t": "ARPU, Apr\u2013Sep 2026", "big": "\u20a63,771", "sub": "up 28.7% from \u20a62,969", "kv": [["US$ ARPU", "$2.8"], ["Smartphone usage", "16.7 GB/month"]], "src": "Public \u00b7 Airtel filings"},
                 {"t": "Data revenue, Apr\u2013Sep 2026", "big": "\u20a6732.6bn", "sub": "up 52.7% year on year", "kv": [["Data customers", "32.9m"], ["Smartphone share", "56.8%"]], "src": "Public \u00b7 Airtel filings"}],
        "dlist": {"title": "Price elasticity of data use", "d": [{"n": k, "sub": "usage change per 1% price rise", "v": v, "d": None} for k, v in sorted(el.items(), key=lambda kv: kv[1])], "fmt": "el", "src": "Modelled"},
        "bars": {"title": "EBITDA vs operating cost by quarter (US$m)", "pos": "EBITDA", "neg": "Operating cost", "labels": [q.replace(" FY", "'") for q in Qq.quarter], "d": {y: {"p": [r(x) for x in Qq.ebitda_usd_m], "n": [r(-(a - b)) for a, b in zip(Qq.revenue_usd_m, Qq.ebitda_usd_m)]} for y in YEARS},
                 "big": {y: "58.2%" for y in YEARS}, "bigfmt": "raw", "fmt": "n", "src": "Public \u00b7 Airtel filings"}})

    # ----------------------------------------------------------------- 6 Churn
    top = SC.sort_values("value_at_risk_12m", ascending=False)
    w_dec = F.loc["2026-12", "subs"] / len(SC)
    off = SC[SC.p_churn >= SC.p_churn.quantile(.9)].groupby("driver").agg(n=("customer_id", "size"), v=("value_at_risk_12m", "sum"))
    pages.append({"id": "churn", "title": "Churn & save-list", "icon": "users", "kpis": [
        kpi("Monthly churn", "exit", "churn_rate", how="mean", fmt="pct100", good="down"),
        kpi("Disconnections", "users", "disconnections", fmt="num", good="down"),
        kpi("Net customer adds", "plus", fn=lambda y: F.loc[ms(y), "gross_adds"].fillna(0).sum() - F.loc[ms(y), "disconnections"].sum(), fmt="num"),
        kpi("NCC lines minus customers", "layers", fn=lambda y: F.loc[f"{y}-12", "ncc_lines"] - F.loc[f"{y}-12", "subs"], fmt="num", good="down", src="Public + modelled"),
        kpi("12-month value at risk", "alert", fn=lambda y: SC.value_at_risk_12m.sum() * w_dec if y == "2026" else np.nan, good="down")],
        "area": {"title": "Churn rate by month", "opts": [{"n": "Churn rate", "d": {y: [r(100 * F.loc[m, "churn_rate"], 2) for m in ms(y)] for y in YEARS}, "fmt": "pct", "agg": "mean"},
                                                          {"n": "Disconnections", "d": series("disconnections", 1e-6, 2), "fmt": "m"}], "src": "Modelled"},
        "donut": {"title": "Why customers leave", "d": per_year(lambda y: donut(C[C.churned].churn_reason.value_counts().items())), "fmt": "num", "src": "Modelled"},
        "list": {"title": "Save-list: highest value at risk", "sl": "", "cols": ["Customer", "LGA", "Churn risk", "Offer"], "fmt": ["s", "s", "pct", "s"],
                 "d": {y: [[x.customer_id.replace("C0", "AN-"), lname.lga.get(x.lga_id, ""), r(100 * x.p_churn, 1), x.offer] for x in top.head(300).itertuples()] for y in YEARS}, "src": "Modelled \u00b7 churn model"},
        "hero": [{"t": "Churn model", "big": f"{MET['churn']['top_decile_lift']}\u00d7", "sub": "top-decile lift on held-out month", "kv": [["AUC", f"{MET['churn']['auc']:.2f}"], ["Churners caught in top 10%", f"{100*MET['churn']['top_decile_capture']:.0f}%"]], "src": "Modelled"},
                 {"t": "Silent churn", "big": "7.2m", "sub": "NCC lines Airtel does not count as customers", "kv": [["NCC lines", "68.88m"], ["Customers", "61.7m"]], "src": "Public"},
                 {"t": "Save-offer programme", "big": f"\u20a6{FX[FX.fix.str.startswith('Churn')].benefit.iloc[0]/1e9:,.1f}bn", "sub": "value kept a year", "kv": [["Cost", f"\u20a6{FX[FX.fix.str.startswith('Churn')].cost.iloc[0]/1e9:,.2f}bn"], ["Payback", f"{FX[FX.fix.str.startswith('Churn')].payback_months.iloc[0]} months"]], "src": "Modelled"}],
        "dlist": {"title": "Offers for the top 10% risk", "d": [{"n": k, "sub": f"{int(v.n * w_dec):,} customers", "v": r(v.v * w_dec), "d": None} for k, v in off.sort_values("v", ascending=False).iterrows()], "fmt": "ngn", "src": "Modelled"},
        "bars": {"title": "Gross adds vs disconnections", "pos": "Gross adds", "neg": "Disconnections", "d": pages[0]["bars"]["d"], "big": pages[0]["bars"]["big"], "fmt": "m", "src": "Modelled"}})

    # ----------------------------------------------------------------- 7 Capacity & 5G
    dev = lambda y: donut(P[P.month == f"{y}-12"].groupby("device").w.sum().items())
    up = U[U.month == "2026-12"].sort_values("congested_cells", ascending=False)
    s5 = S[S.five_g_month.notna()].groupby("state").size().sort_values(ascending=False).head(5)
    pages.append({"id": "capacity", "title": "Capacity & 5G", "icon": "signal", "kpis": [
        kpi("5G sites", "tower", "five_g_sites", how="last", fmt="num"),
        kpi("Congested cells", "alert", "congested_cells", how="last", fmt="num", good="down"),
        kpi("Busy-hour utilisation", "gauge", "avg_util", how="mean", fmt="pct100", good="down"),
        kpi("5G device users", "phone", "five_g_users", how="last", fmt="num"),
        kpi("Data traffic", "wifi", "data_gb", fmt="pb")],
        "area": {"title": "Congested cells by month", "opts": [{"n": "Congested cells", "d": series("congested_cells", 1, 0), "fmt": "num", "agg": "last"},
                                                               {"n": "5G sites", "d": series("five_g_sites", 1, 0), "fmt": "num", "agg": "last"},
                                                               {"n": "Utilisation", "d": {y: [r(100 * F.loc[m, "avg_util"], 1) for m in ms(y)] for y in YEARS}, "fmt": "pct", "agg": "mean"}], "src": "Modelled"},
        "donut": {"title": "Devices on the network", "d": per_year(dev), "fmt": "num", "src": "Modelled"},
        "list": {"title": "LGAs to upgrade first", "sl": "Util.", "cols": ["LGA", "State", "Congested cells", "Utilisation"], "fmt": ["s", "s", "n", "pct"],
                 "d": per_year(lambda y: [[x.lga, x.state, r(x.congested_cells), r(100 * x.busy_hour_util, 1)] for x in U[U.month == f"{y}-12"].sort_values("congested_cells", ascending=False).itertuples()]), "src": "Modelled"},
        "hero": [{"t": "Network footprint", "big": "17,000+", "sub": "sites, 99% 4G-enabled", "kv": [["Capacity upgrades 2025", "5,032 sites"], ["4G spectrum added", "10 MHz (+20%)"]], "src": "Public \u00b7 Airtel"},
                 {"t": "5G rollout 2026", "big": "1,000+", "sub": "5G sites added in 2026", "kv": [["Dec 2025 \u2013 Aug 2026", "759 sites"], ["Target", "25% of top-20-city sites"]], "src": "Public \u00b7 Airtel"},
                 {"t": "Spectrum ceiling", "big": "Dec 2026", "sub": "NCC declares 4G spectrum exhausted", "kv": [["900 MHz renewal", "$37m, 10 years"], ["Smartphone usage", "16.7 GB/month"]], "src": "Public"}],
        "dlist": {"title": "5G sites by state (modelled)", "d": [{"n": k, "sub": "sites on 5G", "v": int(v), "d": None} for k, v in s5.items()], "fmt": "n", "src": "Modelled"},
        "bars": {"title": "5G sites added vs newly congested cells", "pos": "5G sites added", "neg": "New congested cells", "d": per_year(lambda y: {"p": [r(F.loc[m, "fiveg_added"]) for m in ms(y)], "n": [r(-max(F.loc[m, "cong_new"], 0)) for m in ms(y)]}),
                 "big": per_year(lambda y: r(F.loc[ms(y), "fiveg_added"].sum())), "fmt": "n", "bigfmt": "n", "src": "Modelled"}})

    # ----------------------------------------------------------------- 8 Energy & towers
    ENs = EN.merge(S[["site_id", "lga_id", "towerco"]], on="site_id")
    ENs["year"] = ENs.month.str[:4]
    en_lga = lambda y: ENs[ENs.year == y].groupby("lga_id").agg(c=("energy_cost_ngn", "sum"), n=("site_id", "nunique")).assign(ps=lambda x: x.c / x.n).join(lname[["lga", "state"]]).sort_values("ps", ascending=False)
    tw = S.towerco.value_counts()
    Fy = F.copy()
    pages.append({"id": "energy", "title": "Energy & towers", "icon": "bolt", "kpis": [
        kpi("Energy cost", "bolt", "energy_cost", good="down"),
        kpi("Diesel litres", "drop", "diesel_l", fmt="num", good="down"),
        kpi("Diesel price (NBS)", "tag", "diesel_price", how="mean", fmt="ngn0", good="down", src="Public \u00b7 NBS"),
        kpi("Energy cost per GB", "wifi", "energy_per_gb", how="mean", fmt="ngn0", good="down"),
        kpi("Solar-hybrid sites", "sun", "solar_sites", how="last", fmt="num")],
        "area": {"title": "Energy cost by month", "opts": [{"n": "Energy cost", "d": series("energy_cost", 1e-9, 2), "fmt": "bn"},
                                                           {"n": "Diesel price", "d": series("diesel_price", 1, 0), "fmt": "ngn0", "agg": "mean"},
                                                           {"n": "Diesel litres", "d": series("diesel_l", 1e-6, 2), "fmt": "m"}], "src": "NBS price, modelled volumes"},
        "donut": {"title": "Energy by source (kWh)", "d": per_year(lambda y: donut([("Diesel", yv("load_kwh", y) - yv("grid_kwh", y) - yv("solar_kwh", y)), ("Grid", yv("grid_kwh", y)), ("Solar", yv("solar_kwh", y))])), "fmt": "kwh", "src": "Modelled"},
        "list": {"title": "Costliest LGAs: energy per site", "sl": "Sites", "cols": ["LGA", "State", "Per site", "Sites"], "fmt": ["s", "s", "ngn", "n"],
                 "d": per_year(lambda y: [[x.lga, x.state, r(x.ps), r(x.n)] for x in en_lga(y).itertuples()]), "src": "Modelled"},
        "hero": [{"t": "Fuel shock", "big": "-130 bps", "sub": "margin, Q1 to Q2 FY27, after fuel doubled", "kv": [["Q1 FY27", "58.8%"], ["Q2 FY27", "57.5%"]], "src": "Public \u00b7 Airtel filings"},
                 {"t": "MTN is buying IHS", "big": "$6.2bn", "sub": "deal value; IHS hosts most Airtel towers", "kv": [["FCCPC", "Conditional, Aug 2026"], ["SA Tribunal", "Approved, Dec 2026"]], "src": "Public"},
                 {"t": "Diesel peak", "big": "\u20a63,277", "sub": "per litre, May 2026 (NBS)", "kv": [["Jan 2026", "\u20a61,362"], ["Dec 2026", "\u20a61,850"]], "src": "Public \u00b7 NBS"}],
        "dlist": {"title": "Tower hosting (modelled)", "d": [{"n": k, "sub": "share of sites", "v": r(100 * v / len(S), 1), "d": None} for k, v in tw.items()], "fmt": "pct", "src": "Modelled"},
        "bars": {"title": "Energy cost vs last year", "pos": "Saving", "neg": "Increase", "d": {y: ({"p": [r(max(0, (F.loc[f"{int(y)-1}-{k:02d}", "energy_cost"] - F.loc[f"{y}-{k:02d}", "energy_cost"]) / 1e9), 2) for k in range(1, 13)],
                                                                                              "n": [r(min(0, (F.loc[f"{int(y)-1}-{k:02d}", "energy_cost"] - F.loc[f"{y}-{k:02d}", "energy_cost"]) / 1e9), 2) for k in range(1, 13)]} if y != "2024" else {"p": [0] * 12, "n": [0] * 12}) for y in YEARS},
                 "big": {y: r((F.loc[ms(y), "energy_cost"].sum() - (F.loc[ms(str(int(y) - 1)), "energy_cost"].sum() if y != "2024" else F.loc[ms(y), "energy_cost"].sum())) / 1e9, 1) for y in YEARS}, "fmt": "bn", "bigfmt": "bn", "src": "Modelled"}})

    # ----------------------------------------------------------------- 9 SmartCash & fraud
    sbl = SB.copy()
    pages.append({"id": "fraud", "title": "SmartCash & fraud", "icon": "lock", "kpis": [
        kpi("SmartCash customers", "users", fn=lambda y: {"2026": 4.2e6, "2025": 2.0e6}.get(y, np.nan), fmt="num", src="Public \u00b7 Airtel filings"),
        kpi("SIM-box lines caught", "lock", "simbox_lines_caught", fmt="num"),
        kpi("Revenue leakage", "drop", "leakage_ngn", good="down"),
        kpi("Recovered", "check", "recovered_ngn"),
        kpi("SIM-swap alerts", "alert", "sim_swap_alerts", fmt="num")],
        "area": {"title": "Leakage by month", "opts": [{"n": "Leakage", "d": series("leakage_ngn", 1e-6, 0), "fmt": "mn"},
                                                       {"n": "SIM-box lines caught", "d": series("simbox_lines_caught", 1, 0), "fmt": "num"},
                                                       {"n": "SIM-swap alerts", "d": series("sim_swap_alerts", 1, 0), "fmt": "num"}], "src": "Modelled"},
        "donut": {"title": "Fraud cases by type", "d": per_year(lambda y: donut([("SIM-box / call masking", yv("simbox_lines_caught", y)), ("SIM-swap confirmed", yv("sim_swap_confirmed_fraud", y))])), "fmt": "num", "src": "Modelled"},
        "list": {"title": "Lines flagged by the detector", "sl": "Score", "cols": ["Line", "Calls/day", "Incoming", "Score"], "fmt": ["s", "n", "pct", "dec2"],
                 "d": {y: [[x.line_id.replace("L", "ANL-"), r(x.out_calls_day), r(100 * x.incoming_ratio, 1), r(x.anomaly, 2)] for x in sbl.itertuples()] for y in YEARS}, "src": "Modelled \u00b7 isolation forest"},
        "hero": [{"t": "SmartCash PSB", "big": "4.2m", "sub": "customers, up 110.9%", "kv": [["Revenue Apr\u2013Sep 2026", "$10m"], ["Prior year", "$4m"]], "src": "Public \u00b7 Airtel filings"},
                 {"t": "SIM-box detector", "big": f"{100*MET['simbox']['precision_at_k']:.0f}%", "sub": "precision on the top-ranked lines", "kv": [["Recall (flagged)", f"{100*MET['simbox']['flag_recall']:.0f}%"], ["Lines scored", f"{MET['simbox']['lines_scored']:,}"]], "src": "Modelled"},
                 {"t": "TIRMS", "big": "Apr 2026", "sub": "CBN\u2013NCC SIM-fraud platform launched", "kv": [["Call masking", "Resurgence, Sep 2026"], ["Penalty", "\u20a65m + jail (SI 41)"]], "src": "Public"}],
        "dlist": {"title": "Mobile money scale", "d": [{"n": "SmartCash customers", "sub": "Sep 2026", "v": 4.2, "d": 110.9}, {"n": "SmartCash revenue", "sub": "Apr\u2013Sep 2026, US$m", "v": 10, "d": 141.7},
                                                       {"n": "Airtel lines (NCC)", "sub": "Oct 2026", "v": 68.88, "d": None}, {"n": "Lines without SmartCash", "sub": "distribution headroom", "v": 64.7, "d": None}], "fmt": "dec", "dlab": "growth %", "src": "Public"},
        "bars": {"title": "Leakage vs recovered", "pos": "Recovered", "neg": "Leakage", "d": per_year(lambda y: {"p": [r(F.loc[m, "recovered_ngn"] / 1e6) for m in ms(y)], "n": [r(-F.loc[m, "leakage_ngn"] / 1e6) for m in ms(y)]}),
                 "big": per_year(lambda y: r(100 * F.loc[ms(y), "recovered_ngn"].sum() / F.loc[ms(y), "leakage_ngn"].sum(), 1)), "fmt": "mn", "bigfmt": "pct", "src": "Modelled"}})

    # ----------------------------------------------------------------- 10 Fix-first plan
    NAMES = {"Capacity (carrier add / small cells)": "Capacity upgrades", "Solar hybrid + lithium": "Solar hybrid", "Fibre route diversity": "Fibre diversity",
             "Churn save-offers (top 10% scores)": "Churn save-offers", "Billing transparency (usage alerts, renewal opt-in)": "Billing transparency", "Site security upgrade": "Site security"}
    FX["fix"] = FX.fix.map(NAMES).fillna(FX.fix)
    PLAN["spend_by_fix"] = {NAMES.get(k, k): v for k, v in PLAN["spend_by_fix"].items()}
    sel = FX[FX.selected]
    ramp = PLAN["ramp"]
    scen = PLAN["scenarios"]
    pages.append({"id": "plan", "title": "Fix-first plan", "icon": "target", "kpis": [
        {"label": "Budget", "icon": "wallet", "fmt": "ngn", "good": "up", "src": "Modelled", "y": {y: {"v": PLAN["budget"], "p": None} for y in YEARS}},
        {"label": "Revenue protected / year", "icon": "shield", "fmt": "ngn", "good": "up", "src": "Modelled", "y": {y: {"v": PLAN["selected_benefit"], "p": None} for y in YEARS}},
        {"label": "Payback", "icon": "clock", "fmt": "mo", "good": "down", "src": "Modelled", "y": {y: {"v": PLAN["payback_months"], "p": None} for y in YEARS}},
        {"label": "LGAs covered", "icon": "pin", "fmt": "num", "good": "up", "src": "Modelled", "y": {y: {"v": PLAN["lgas_covered"], "p": None} for y in YEARS}},
        {"label": "Naira at risk, 2026", "icon": "alert", "fmt": "ngn", "good": "down", "src": "Modelled", "y": {y: {"v": PLAN["at_risk_total"], "p": None} for y in YEARS}}],
        "area": {"title": "Protected revenue by quarter, 2027", "labels": [x["quarter"] for x in ramp], "opts": [{"n": "Protected", "d": {y: [r(x["protected"] / 1e9, 2) for x in ramp] for y in YEARS}, "fmt": "bn"},
                                                                                                               {"n": "Spend", "d": {y: [r(x["spend"] / 1e9, 2) for x in ramp] for y in YEARS}, "fmt": "bn"}], "src": "Modelled"},
        "donut": {"title": "Spend by fix", "d": {y: donut(PLAN["spend_by_fix"].items()) for y in YEARS}, "fmt": "ngn", "src": "Modelled"},
        "list": {"title": "Fix list, fastest payback first", "sl": "Payback mo", "cols": ["Fix", "LGA", "Cost", "Payback (mo)"], "fmt": ["s", "s", "ngn", "dec"],
                 "d": {y: [[x.fix, x.lga, r(x.cost), r(x.payback_months, 1)] for x in sel.itertuples()] for y in YEARS}, "src": "Modelled \u00b7 optimiser"},
        "hero": [{"t": "Plan in one line", "big": f"\u20a6{PLAN['budget']/1e9:,.0f}bn \u2192 \u20a6{PLAN['selected_benefit']/1e9:,.1f}bn", "sub": "spend now, protected every year", "kv": [["Fixes", f"{PLAN['selected_fixes']}"], ["Payback", f"{PLAN['payback_months']} months"]], "src": "Modelled"},
                 {"t": "Biggest single lever", "big": "Capacity", "sub": "carrier adds and small cells in congested LGAs", "kv": [["Spend", f"\u20a6{PLAN['spend_by_fix'].get('Capacity upgrades', 0)/1e9:,.1f}bn"], ["Then", "Solar hybrid"]], "src": "Modelled"},
                 {"t": "Before the CEO hearing", "big": f"{len(W[W.p_breach_next7 >= .1])}", "sub": "LGAs with 10%+ breach risk next week", "kv": [["Model AUC", f"{MET['breach_warning']['auc']:.2f}"], ["Top-10 precision", f"{100*MET['breach_warning']['precision_top10_per_week']:.1f}%"]], "src": "Modelled"}],
        "dlist": {"title": "Scenarios: annual EBITDA effect", "d": [{"n": x["scenario"], "sub": "vs 2026 run-rate", "v": r(x["ebitda_ngn"]), "d": None} for x in scen], "fmt": "ngn", "src": "Modelled"},
        "bars": {"title": "Scenario impact (\u20a6bn)", "pos": "Gain", "neg": "Loss", "labels": ["Diesel +20%", "Diesel spike", "Lending pause", "Credits x2", "Fix plan"],
                 "d": {y: {"p": [r(max(0, x["ebitda_ngn"]) / 1e9, 1) for x in scen], "n": [r(min(0, x["ebitda_ngn"]) / 1e9, 1) for x in scen]} for y in YEARS},
                 "big": {y: r(PLAN["selected_benefit"] / 1e9, 1) for y in YEARS}, "fmt": "bn", "bigfmt": "bn", "src": "Modelled"}})
    D["pages"] = pages
    # search index and notifications
    lr = LR.set_index("lga_id")
    D["lgas"] = [{"id": i, "lga": x.lga, "state": x.state, "risk": r(x.at_risk), "credits": r(x.credits), "outage": r(x.outage_loss), "churn": r(x.churn_value), "complaints": r(x.complaints),
                  "breaches": r(x.breaches), "cuts": r(x.fibre_cuts), "util": r(100 * x.util_dec, 1), "cong": r(x.congested_cells), "sites": r(x.sites),
                  "p7": r(100 * W.set_index("lga_id").p_breach_next7.get(i, 0), 1)} for i, x in lr.iterrows()]
    D["alerts"] = [{"lga": x.lga, "state": x.state, "p": r(100 * x.p_breach_next7, 1)} for x in W.head(8).itertuples()]
    D["states"] = {k: r(v) for k, v in st_credit.items()}
    D["updated"] = "Data to Dec 2026 \u00b7 reported quarters to Sep 2026"
    js = "window.D=" + json.dumps(D, separators=(",", ":"), default=lambda v: None if v is None else float(v)) + ";"
    DOCS.mkdir(exist_ok=True)
    (DOCS / "data.js").write_text(js)
    geo = json.load(open(ROOT / "data" / "geo" / "nigeria_states.json"))
    (DOCS / "geo.js").write_text("window.G=" + json.dumps(geo, separators=(",", ":")) + ";")
    print("data.js", len(js) // 1024, "KB")
    return D


if __name__ == "__main__":
    run()
