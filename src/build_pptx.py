"""Board deck (reports/Airtel_Nigeria_Experience_Board_Deck.pptx) with native, editable charts."""
import json
import pandas as pd
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION, XL_TICK_LABEL_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt
from config import ROOT, PROC, MODELS, REPORTS, AUTHOR

PUB = ROOT / "data" / "public"
TEAL, DEEP, INK, MUTE, LIGHT, RED, VIO, AMB, BG = (RGBColor(*x) for x in [(228, 0, 0), (140, 0, 0), (28, 20, 22), (118, 104, 107), (253, 231, 231), (71, 85, 105), (124, 108, 242), (229, 154, 29), (246, 242, 242)])
WHITE = RGBColor(255, 255, 255)
HF, BF = "Calibri", "Calibri"
prs = Presentation(); prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BL = prs.slide_layouts[6]
N = [0]


def tb(s, x, y, w, h, text, size=14, bold=False, color=INK, align=PP_ALIGN.LEFT, font=BF, anchor=MSO_ANCHOR.TOP):
    t = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tf = t.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0); tf.margin_top = tf.margin_bottom = Inches(0); tf.vertical_anchor = anchor
    for i, line in enumerate(text if isinstance(text, list) else [text]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run(); r.text = line; r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = color; r.font.name = font
        p.space_after = Pt(6)
    return t


def box(s, x, y, w, h, fill=WHITE, line=None, rad=True):
    sh = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if rad else MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid(); sh.fill.fore_color.rgb = fill
    if line: sh.line.color.rgb = line; sh.line.width = Pt(.75)
    else: sh.line.fill.background()
    if rad: sh.adjustments[0] = .08
    sh.shadow.inherit = False
    return sh


def slide(title, src=None, dark=False):
    N[0] += 1
    s = prs.slides.add_slide(BL)
    bg = s.background.fill; bg.solid(); bg.fore_color.rgb = DEEP if dark else BG
    if title:
        tb(s, .6, .42, 12.1, .8, title, 28, True, WHITE if dark else INK, font=HF)
    tb(s, .6, 7.02, 7, .3, AUTHOR, 10, True, LIGHT if dark else TEAL)
    tb(s, 7.2, 7.02, 5.55, .3, (src + "   " if src else "") + str(N[0]), 9, False, LIGHT if dark else MUTE, PP_ALIGN.RIGHT)
    return s


def stat(s, x, y, w, big, lab, color=TEAL, fill=WHITE, h=1.25):
    box(s, x, y, w, h, fill)
    tb(s, x + .25, y + .16, w - .5, .6, big, 28, True, color, font=HF)
    tb(s, x + .25, y + .78, w - .5, .45, lab, 12, False, MUTE)


def chart(s, kind, x, y, w, h, cats, series, colors=None, labels=True, fmt='#,##0', legend=False, title=None):
    cd = CategoryChartData(); cd.categories = cats
    for n, v in series: cd.add_series(n, v)
    gf = s.shapes.add_chart(kind, Inches(x), Inches(y), Inches(w), Inches(h), cd); ch = gf.chart
    ch.font.size = Pt(11); ch.font.name = BF; ch.font.color.rgb = MUTE
    ch.has_legend = legend
    if legend: ch.legend.position = XL_LEGEND_POSITION.BOTTOM; ch.legend.include_in_layout = False; ch.legend.font.size = Pt(11)
    if title: ch.has_title = True; ch.chart_title.text_frame.text = title; ch.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(13); ch.chart_title.text_frame.paragraphs[0].runs[0].font.bold = True
    else: ch.has_title = False
    colors = colors or [TEAL, VIO, AMB, RED, MUTE]
    if kind in (XL_CHART_TYPE.DOUGHNUT, XL_CHART_TYPE.PIE):
        for i, pt in enumerate(ch.plots[0].series[0].points):
            pt.format.fill.solid(); pt.format.fill.fore_color.rgb = colors[i % len(colors)]
        pl = ch.plots[0]; pl.has_data_labels = True; pl.data_labels.number_format = '0%'; pl.data_labels.number_format_is_linked = False
        pl.data_labels.show_percentage = True; pl.data_labels.show_value = False; pl.data_labels.font.size = Pt(11); pl.data_labels.font.color.rgb = WHITE; pl.data_labels.font.bold = True
        ch.has_legend = True; ch.legend.position = XL_LEGEND_POSITION.RIGHT; ch.legend.include_in_layout = False; ch.legend.font.size = Pt(11)
        return ch
    for i, se in enumerate(ch.plots[0].series):
        c = colors[i % len(colors)]
        if kind in (XL_CHART_TYPE.LINE, XL_CHART_TYPE.LINE_MARKERS):
            se.format.line.color.rgb = c; se.format.line.width = Pt(2.5); se.smooth = False
        else:
            se.format.fill.solid(); se.format.fill.fore_color.rgb = c
    if kind not in (XL_CHART_TYPE.LINE, XL_CHART_TYPE.LINE_MARKERS):
        ch.plots[0].gap_width = 60
    if labels:
        pl = ch.plots[0]; pl.has_data_labels = True; dl = pl.data_labels; dl.number_format = fmt; dl.number_format_is_linked = False; dl.font.size = Pt(10); dl.font.color.rgb = INK
        if kind in (XL_CHART_TYPE.COLUMN_CLUSTERED, XL_CHART_TYPE.BAR_CLUSTERED): dl.position = XL_LABEL_POSITION.OUTSIDE_END
        if kind in (XL_CHART_TYPE.LINE, XL_CHART_TYPE.LINE_MARKERS): dl.position = XL_LABEL_POSITION.ABOVE
    va = ch.value_axis; va.has_major_gridlines = True; va.major_gridlines.format.line.color.rgb = RGBColor(236, 226, 226); va.format.line.fill.background()
    va.tick_labels.font.size = Pt(10); va.tick_labels.number_format = fmt; va.tick_labels.number_format_is_linked = False
    ca = ch.category_axis; ca.tick_labels.font.size = Pt(10); ca.format.line.color.rgb = RGBColor(222, 208, 208); ca.tick_label_position = XL_TICK_LABEL_POSITION.LOW
    return ch


def table(s, x, y, w, rows, cols_w, head_fill=TEAL, size=11):
    t = s.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(.36 * len(rows))).table
    for j, cw in enumerate(cols_w): t.columns[j].width = Inches(cw)
    for i, r in enumerate(rows):
        for j, v in enumerate(r):
            c = t.cell(i, j); c.text = str(v); p = c.text_frame.paragraphs[0]; p.runs[0].font.size = Pt(size); p.runs[0].font.name = BF
            sv = str(v).strip()
            num = j > 0 and i > 0 and (sv[:1].isdigit() or sv[:1] in '\u20a6$-' ) and len(sv) < 14
            p.alignment = PP_ALIGN.RIGHT if num else PP_ALIGN.LEFT
            c.margin_left = c.margin_right = Inches(.08); c.margin_top = c.margin_bottom = Inches(.03)
            c.fill.solid(); c.fill.fore_color.rgb = head_fill if i == 0 else (WHITE if i % 2 else RGBColor(251, 246, 246))
            p.runs[0].font.color.rgb = WHITE if i == 0 else INK; p.runs[0].font.bold = i == 0
    return t


def bn(v): return f"\u20a6{v/1e9:,.1f}bn" if abs(v) >= 1e9 else f"\u20a6{v/1e6:,.0f}m"


def main():
    F = pd.read_csv(PROC / "monthly_kpis.csv").set_index("month")
    Q = pd.read_csv(PUB / "airtel_nigeria_quarterly.csv"); Qq = Q[~Q.quarter.str.startswith("H1")]
    LR = pd.read_csv(PROC / "lga_naira_at_risk_2026.csv").sort_values("at_risk", ascending=False)
    B = pd.read_csv(PROC / "qos_breaches_costed.csv"); B26 = B[B.month.str[:4] == "2026"]
    FX = pd.read_csv(PROC / "fix_catalogue.csv"); sel = FX[FX.selected]
    PL = json.load(open(PROC / "plan.json")); MET = json.load(open(MODELS / "model_metrics.json"))
    W = pd.read_csv(PROC / "breach_warning_next_week.csv").sort_values("p_breach_next7", ascending=False)
    m26 = [f"2026-{k:02d}" for k in range(1, 13)]; MN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    # 1 title
    s = slide(None, dark=True)
    tb(s, .8, 1.5, 11.5, .5, "INDEPENDENT ANALYSIS  \u00b7  PREPARED FOR AIRTEL NIGERIA LEADERSHIP", 14, True, RGBColor(255, 200, 200))
    tb(s, .8, 2.1, 11.5, 2.0, ["Airtel Nigeria is winning on money", "and losing on experience"], 44, True, WHITE, font=HF)
    tb(s, .8, 4.35, 11, .9, "Where complaints, compensation and churn come from, what they cost in naira, and a \u20a660bn fix-first plan that pays back in about 15 months", 18, False, LIGHT)
    tb(s, .8, 5.7, 11, .4, "Public data: Airtel Africa results, NCC, NBS  \u00b7  LGA, site and customer detail modelled to match public totals  \u00b7  Not affiliated with Airtel", 12, False, RGBColor(255, 200, 200))
    # 2 answer
    s = slide("The answer on one page", "Public: Airtel Africa H1 FY27, NCC. Modelled: naira at risk, plan")
    stat(s, .6, 1.45, 2.9, "$1,008m", "revenue Apr\u2013Sep 2026, +26.6% cc")
    stat(s, 3.7, 1.45, 2.9, "58.2%", "EBITDA margin, H1 FY27")
    stat(s, 6.8, 1.45, 2.9, "55.4%", "of all telecom complaints, H1 2026", DEEP)
    stat(s, 9.9, 1.45, 2.85, "75%", "of Airtel complaints are network quality", DEEP)
    box(s, .6, 2.95, 12.15, 3.8)
    tb(s, .95, 3.2, 11.5, 3.4, [
        "1.  The problem is in the network, not the call centre. Airtel resolves 99.38% of complaints, but it gets 3.4 complaints per 1,000 lines, against 1.3 at MTN.",
        f"2.  Poor experience now costs cash. Modelled naira at risk in 2026 is {bn(PL['at_risk_total'])}: airtime credits, QoS fines, outage revenue, care cost and churn.",
        "3.  Two shocks sit on top: fuel prices roughly doubled from April 2026 (margin fell 130 bps), and MTN is buying IHS Towers, Airtel's main tower host.",
        f"4.  Spend {bn(PL['budget'])} where it protects the most revenue: capacity in congested LGAs, solar hybrid, fibre diversity, save-offers and billing transparency. It protects {bn(PL['selected_benefit'])} a year, with a {PL['payback_months']}-month payback."], 15, False, INK)
    # 3 money
    s = slide("Money is strong: revenue up 105% in two years, margin near 58%", "Public: Airtel Africa results, Nigeria mobile services, US$m")
    ch = chart(s, XL_CHART_TYPE.COLUMN_CLUSTERED, .6, 1.35, 7.6, 5.4, [q.replace(" FY", " '") for q in Qq.quarter], [("Revenue (US$m)", list(Qq.revenue_usd_m)), ("EBITDA (US$m)", list(Qq.ebitda_usd_m))], [TEAL, RGBColor(255, 143, 143)], legend=True)
    stat(s, 8.6, 1.35, 4.15, "49.0% \u2192 57.5%", "EBITDA margin, Q3 FY25 to Q2 FY27")
    stat(s, 8.6, 2.8, 4.15, "\u20a63,771", "ARPU Apr\u2013Sep 2026, up 28.7%")
    stat(s, 8.6, 4.25, 4.15, "$177m", "capex H1 FY27, up 140%")
    tb(s, 8.6, 5.75, 4.1, 1.0, "The 2025 tariff adjustment has now lapped. Growth from here must come from usage, not price.", 13, False, MUTE)
    # 4 complaints share
    s = slide("Experience is weak: 55% of complaints on 34% of lines", "Public: NCC via TechEconomy / Brand Spur, H1 2026")
    chart(s, XL_CHART_TYPE.BAR_CLUSTERED, .6, 1.35, 6.4, 5.4, ["T2", "Globacom", "MTN", "Airtel"], [("Complaints per 1,000 lines, H1 2026", [1.10, 2.40, 1.26, 3.43])], [TEAL], fmt='0.00', title="Complaints per 1,000 lines, H1 2026")
    table(s, 7.4, 1.45, 5.35, [["Operator", "Complaints", "Share", "Resolved"], ["Airtel", "228,992", "55.4%", "99.38%"], ["MTN", "124,405", "30.1%", "96.57%"], ["Globacom", "56,810", "13.7%", "99.04%"], ["T2", "3,885", "0.9%", "88.57%"]], [1.6, 1.35, 1.1, 1.3])
    tb(s, 7.4, 3.7, 5.3, 2.8, ["Jan\u2013Oct 2026: 361,690 Airtel complaints, 271,896 (75%) about network quality.", "2025: 908,670 complaints, 38.4% of the industry.", "Resolution is best in class. Volume is the problem."], 14, False, INK)
    # 5 compensation
    cr = F.loc[m26, "credits"] / 1e9
    s = slide(f"Automatic compensation is now a direct cost: about {bn(F.loc[m26,'credits'].sum())} in 2026", "Modelled LGA breaches; rules and rounds public (NCC)")
    chart(s, XL_CHART_TYPE.COLUMN_CLUSTERED, .6, 1.35, 7.6, 5.4, MN, [("Airtime credits, \u20a6bn", [round(v, 2) for v in cr])], [TEAL], fmt='0.0', title="Airtime credits by month, 2026 (\u20a6bn, modelled)")
    box(s, 8.6, 1.35, 4.15, 5.4)
    tb(s, 8.9, 1.6, 3.6, 5.0, ["How it triggers", "CSSR below 98% or dropped calls above 1% in an LGA for over 48 hours.", "Credit = the subscriber's 30-day average spend, paid automatically.",
                             f"2026 (modelled): {int(len(B26))} LGA breaches, {F.loc[m26,'compensated_subs'].sum()/1e6:,.1f}m subscriber credits.", "Fines are separate: \u20a65m per violation plus \u20a6500k a day."], 13, False, INK)
    # 6 where it hurts
    top = LR.head(10)
    s = slide("Ten LGAs carry a fifth of the naira at risk", "Modelled: credits + fines + outage revenue + care cost + churn value, 2026")
    table(s, .6, 1.4, 7.9, [["LGA", "State", "At risk", "Credits", "Outage loss", "Breaches"]] + [[r.lga, r.state, bn(r.at_risk), bn(r.credits), bn(r.outage_loss), f"{int(r.breaches)}"] for r in top.itertuples()], [2.0, 1.2, 1.2, 1.2, 1.3, 1.0], size=11)
    st = LR.groupby("state").at_risk.sum().sort_values(ascending=False).head(8)
    chart(s, XL_CHART_TYPE.BAR_CLUSTERED, 8.8, 1.35, 3.95, 5.4, list(st.index[::-1]), [("\u20a6bn", [round(v / 1e9, 1) for v in st.values[::-1]])], [TEAL], fmt='0.0', title="Top states, \u20a6bn")
    # 7 root causes
    cg = B26.groupby("cause_group").days.sum().sort_values(ascending=False)
    s = slide("Power and fibre cause most breaches, so the fix is physical", "Breach causes modelled; industry fibre cuts public (NCC)")
    chart(s, XL_CHART_TYPE.DOUGHNUT, .6, 1.35, 6.0, 5.3, list(cg.index), [("Breach days", list(cg.values))], [TEAL, VIO, AMB, RED, MUTE], title="Breach days by cause, 2026 (modelled)")
    stat(s, 7.0, 1.45, 5.75, "44,678", "industry fibre cuts, Jan\u2013Sep 2026 (NCC), about 165 a day")
    stat(s, 7.0, 2.9, 5.75, "10,251", "fibre cuts in June 2026 alone, the year's peak")
    stat(s, 7.0, 4.35, 5.75, f"{F.loc[m26,'mttr_h'].mean():.1f} h", "modelled mean time to restore an Airtel fibre cut")
    # 8 fuel & towers
    s = slide("Fuel doubled and the tower host is being bought by the rival", "Public: NBS diesel prices, Airtel H1 FY27, FCCPC, SA Competition Tribunal")
    chart(s, XL_CHART_TYPE.LINE_MARKERS, .6, 1.35, 7.4, 5.4, MN, [("Diesel \u20a6/litre, 2026", [round(v) for v in F.loc[m26, "diesel_price"]])], [RED], fmt='#,##0', title="Diesel price, \u20a6 per litre, 2026")
    box(s, 8.4, 1.35, 4.35, 5.4)
    tb(s, 8.7, 1.6, 3.8, 5.0, ["Margin: 58.8% in Q1 FY27 to 57.5% in Q2 after fuel roughly doubled.", "MTN\u2013IHS ($6.2bn): agreed Feb 2026; FCCPC conditional approval Aug 2026; SA Tribunal Dec 2026.",
                             "Risk: lease terms, renewals and 5G upgrade sequencing on towers owned by the main competitor.", f"Modelled: each +20% on diesel costs about {bn(-PL['scenarios'][0]['ebitda_ngn'])} a year."], 13, False, INK)
    # 9 capacity
    s = slide("Demand is outgrowing 4G: congested cells rising into a spectrum ceiling", "Public: Airtel (17,000+ sites, 1,000+ 5G sites in 2026), NCC. Modelled: utilisation")
    chart(s, XL_CHART_TYPE.LINE_MARKERS, .6, 1.35, 7.4, 5.4, MN, [("Congested cells", [int(v) for v in F.loc[m26, "congested_cells"]]), ("5G sites", [int(v) for v in F.loc[m26, "five_g_sites"]])], [RED, TEAL], legend=True, title="Congested cells and 5G sites, 2026 (modelled)")
    stat(s, 8.4, 1.35, 4.35, "16.7 GB", "per smartphone user a month, up from 12.7 GB")
    stat(s, 8.4, 2.8, 4.35, "Dec 2026", "NCC declares 4G spectrum exhausted")
    stat(s, 8.4, 4.25, 4.35, "25%", "of top-20-city sites targeted for 5G")
    # 10 churn
    c = MET["churn"]
    s = slide(f"Silent churn: a model finds half of next month's leavers in 10% of the base", "Modelled: 60-day churn model, held-out month Sep 2026")
    stat(s, .6, 1.45, 2.9, f"{c['auc']:.2f}", "AUC on held-out month")
    stat(s, 3.7, 1.45, 2.9, f"{c['top_decile_lift']}\u00d7", "lift in the top 10% of scores")
    stat(s, 6.8, 1.45, 2.9, f"{100*c['top_decile_capture']:.0f}%", "of churners caught in the top 10%")
    stat(s, 9.9, 1.45, 2.85, "7.2m", "NCC lines not counted as Airtel customers (public)")
    imp = c["importance"]; ki = list(imp.items())[:6]
    chart(s, XL_CHART_TYPE.BAR_CLUSTERED, .6, 2.95, 6.6, 3.8, [k.replace("_", " ") for k, _ in ki][::-1], [("AUC drop if removed", [round(v, 3) for _, v in ki][::-1])], [TEAL], fmt='0.000', title="What predicts churn (permutation importance)")
    tb(s, 7.6, 3.1, 5.1, 3.5, ["The strongest signal is a fall in spend and recharges against the customer's own 3-month average.", "Each customer on the save-list gets an offer matched to their driver: priority fix notice, micro-bundle, loyalty data, usage audit or care call-back.",
                             "Dual-SIM users leave by moving spend, not by porting. Only 8,702 numbers ported industry-wide in H1 2026."], 13, False, INK)
    # 11 plan
    sb = pd.Series(PL["spend_by_fix"]).sort_values(ascending=False)
    s = slide(f"Fix-first plan: {bn(PL['budget'])} protects {bn(PL['selected_benefit'])} a year", "Modelled: greedy optimiser by payback, 45% cap per programme, 48-month payback limit")
    chart(s, XL_CHART_TYPE.BAR_CLUSTERED, .6, 1.35, 6.2, 5.4, [k.split(" (")[0] for k in sb.index][::-1], [("\u20a6bn", [round(v / 1e9, 1) for v in sb.values][::-1])], [TEAL], fmt='0.0', title="Spend by fix, \u20a6bn")
    t10 = sel.sort_values("payback_months").head(9)
    table(s, 7.1, 1.4, 5.65, [["Fix", "LGA", "Cost", "Payback"]] + [[r.fix.split(" (")[0], r.lga, bn(r.cost), f"{r.payback_months:.0f} mo"] for r in t10.itertuples()], [2.1, 1.65, 1.0, .9], size=10)
    # 12 scenarios + 90 days
    sc = PL["scenarios"]
    s = slide("What moves EBITDA, and the first 90 days", "Modelled scenarios vs 2026 run-rate")
    chart(s, XL_CHART_TYPE.BAR_CLUSTERED, .6, 1.35, 6.4, 5.4, [x["scenario"].split(" (")[0] for x in sc][::-1], [("\u20a6bn", [round(x["ebitda_ngn"] / 1e9, 1) for x in sc][::-1])], [TEAL], fmt='0.0', title="Annual EBITDA effect, \u20a6bn")
    box(s, 7.4, 1.35, 5.35, 5.4)
    tb(s, 7.7, 1.6, 4.8, 5.0, ["Days 1\u201330: load real network KPIs and billing by LGA; validate the breach watchlist against live alarms.",
                             f"Days 31\u201360: start the top {min(20, len(sel))} fixes by payback; run save-offers on the top 10% churn scores.",
                             "Days 61\u201390: publish an LGA experience scorecard before each NCC and National Assembly session; lock diesel-index terms in tower renewals.",
                             f"Watchlist now: {int((W.p_breach_next7 >= .1).sum())} LGAs with 10%+ breach risk next week, led by {W.iloc[0].lga}."], 13, False, INK)
    # 13 method
    s = slide("How this was built, and what is real", "Repository and live dashboard links in README")
    table(s, .6, 1.4, 12.15, [["Layer", "Source", "Status"], ["Revenue, EBITDA, capex, customers, ARPU", "Airtel Africa results (FY26, 9M FY26, H1 FY27)", "Public"],
                              ["Lines and complaints by operator", "NCC (via TechEconomy, Technext, Legit, AllAfrica)", "Public"], ["Diesel price", "NBS price watch; market trackers after May 2026", "Public"],
                              ["LGA KPIs, breaches, credits, outages", "Modelled, matched to NCC rules and industry totals", "Modelled"], ["Customers, churn, save-list", "Modelled panel of 80,000 customers, weighted to Airtel's base", "Modelled"],
                              ["Models", f"Churn AUC {c['auc']:.2f}; breach warning AUC {MET['breach_warning']['auc']:.2f}; SIM-box precision {MET['simbox']['precision_at_k']:.2f}", "Tested on held-out data"]], [3.6, 6.6, 1.95], size=12)
    tb(s, .6, 4.5, 12, 1.8, ["Independent analysis by " + AUTHOR + ". Not affiliated with or endorsed by Airtel.", "With Airtel's CDR, network KPI and billing data, the same pipeline runs unchanged and the modelled layers become real."], 14, False, INK)
    out = REPORTS / "Airtel_Nigeria_Experience_Board_Deck.pptx"
    prs.save(out); print("deck:", out.name, N[0], "slides")


if __name__ == "__main__":
    main()
