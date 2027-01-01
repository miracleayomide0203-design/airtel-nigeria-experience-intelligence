"""Two-page A4 summary (reports/Airtel_Nigeria_Experience_Summary.pdf), rendered from HTML with headless Chrome."""
import asyncio
import json
import pandas as pd
from playwright.async_api import async_playwright
from config import ROOT, PROC, MODELS, REPORTS, AUTHOR

PUB = ROOT / "data" / "public"
REPO = "https://github.com/miracleayomide0203-design/airtel-nigeria-experience-intelligence"
LIVE = "https://miracleayomide0203-design.github.io/airtel-nigeria-experience-intelligence/"


NAMES = {"Capacity (carrier add / small cells)": "Capacity upgrades", "Solar hybrid + lithium": "Solar hybrid", "Fibre route diversity": "Fibre diversity",
         "Churn save-offers (top 10% scores)": "Churn save-offers", "Billing transparency (usage alerts, renewal opt-in)": "Billing transparency", "Site security upgrade": "Site security"}


def bn(v): return f"\u20a6{v/1e9:,.1f}bn" if abs(v) >= 1e9 else f"\u20a6{v/1e6:,.0f}m"


def bars_svg(labels, a, b, w=520, h=190):
    mx = max(a) * 1.15; n = len(labels); bw = (w - 40) / n
    s = ""
    for i, (l, x, y) in enumerate(zip(labels, a, b)):
        cx = 30 + i * bw
        for k, (v, c) in enumerate([(x, "#e40000"), (y, "#ff8f8f")]):
            hh = v / mx * (h - 40); xx = cx + 6 + k * (bw / 2 - 4)
            s += f'<rect x="{xx:.1f}" y="{h-22-hh:.1f}" width="{bw/2-8:.1f}" height="{hh:.1f}" rx="3" fill="{c}"/><text x="{xx+(bw/2-8)/2:.1f}" y="{h-26-hh:.1f}" font-size="9" text-anchor="middle" fill="#1c1416">{v:.0f}</text>'
        s += f'<text x="{cx+bw/2:.1f}" y="{h-6}" font-size="9" text-anchor="middle" fill="#76686b">{l}</text>'
    return f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}">{s}</svg>'


def main():
    Q = pd.read_csv(PUB / "airtel_nigeria_quarterly.csv"); Qq = Q[~Q.quarter.str.startswith("H1")]
    LR = pd.read_csv(PROC / "lga_naira_at_risk_2026.csv").sort_values("at_risk", ascending=False)
    FX = pd.read_csv(PROC / "fix_catalogue.csv"); sel = FX[FX.selected]
    PL = json.load(open(PROC / "plan.json")); MET = json.load(open(MODELS / "model_metrics.json"))
    F = pd.read_csv(PROC / "monthly_kpis.csv").set_index("month"); m26 = [f"2026-{k:02d}" for k in range(1, 13)]
    top = "".join(f"<tr><td>{r.lga}</td><td>{r.state}</td><td class=n>{bn(r.at_risk)}</td><td class=n>{bn(r.credits)}</td><td class=n>{int(r.breaches)}</td></tr>" for r in LR.head(8).itertuples())
    sb = pd.Series(PL["spend_by_fix"]).sort_values(ascending=False)
    spend = "".join(f"<tr><td>{NAMES.get(k, k)}</td><td class=n>{bn(v)}</td></tr>" for k, v in sb.items())
    fixes = "".join(f"<tr><td>{NAMES.get(r.fix, r.fix)}</td><td>{r.lga}</td><td class=n>{bn(r.cost)}</td><td class=n>{r.payback_months:.0f} mo</td></tr>" for r in sel.sort_values('payback_months').head(7).itertuples())
    scen = "".join(f"<tr><td>{x['scenario']}</td><td class=n style='color:{'#b30000' if x['ebitda_ngn']>0 else '#334155'}'>{bn(x['ebitda_ngn'])}</td></tr>" for x in PL["scenarios"])
    c, bw_, sbx = MET["churn"], MET["breach_warning"], MET["simbox"]
    html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@page{{size:A4;margin:0}}*{{box-sizing:border-box;margin:0;padding:0}}body{{font-family:Inter,Arial,sans-serif;color:#1c1416;font-size:10.5pt}}
.pg{{width:210mm;height:297mm;padding:13mm 13mm 11mm;position:relative;background:#f7f2f2;page-break-after:always;overflow:hidden}}
.k{{font-size:8.5pt;letter-spacing:.12em;text-transform:uppercase;color:#e40000;font-weight:700}}h1{{font-size:19pt;line-height:1.15;margin:4mm 0 2mm;letter-spacing:-.3px}}
h2{{font-size:12pt;margin:0 0 2mm}}.sub{{color:#76686b;font-size:10pt;margin-bottom:5mm}}.g{{display:grid;gap:4mm}}.g4{{grid-template-columns:repeat(4,1fr)}}.g2{{grid-template-columns:1fr 1fr}}
.c{{background:#fff;border-radius:4mm;padding:3.4mm;border:1px solid #eee2e2}}.s b{{display:block;font-size:17pt;color:#e40000;letter-spacing:-.3px}}.s.r b{{color:#8c0000}}.s span{{font-size:8.5pt;color:#76686b}}
table{{width:100%;border-collapse:collapse;font-size:9pt}}th{{text-align:left;color:#76686b;font-weight:600;border-bottom:1px solid #eadada;padding:1.4mm 1mm}}td{{padding:1.3mm 1mm;border-bottom:1px solid #f3eded}}.n{{text-align:right}}
p,li{{line-height:1.45}}ul{{padding-left:4mm}}li{{margin-bottom:1.3mm}}.tag{{display:inline-block;font-size:7pt;font-weight:700;padding:.6mm 1.4mm;border-radius:1.2mm;background:#def7e6;color:#137a3b;margin-left:2mm;vertical-align:middle}}.tag.m{{background:#eef1f1;color:#76686b}}
.ft{{position:absolute;left:13mm;right:13mm;bottom:7mm;display:flex;justify-content:space-between;font-size:8pt;color:#76686b}}.ft b{{color:#e40000}}a{{color:#b30000}}
</style></head><body>
<div class="pg"><div class="k">Independent analysis of Airtel Nigeria \u00b7 data to Dec 2026</div>
<h1>Airtel Nigeria is winning on money and losing on experience</h1><div class="sub">Reported figures from Airtel Africa and NCC; LGA, site and customer detail modelled to match those totals.</div>
<div class="g g4"><div class="c s"><b>$1,008m</b><span>revenue Apr\u2013Sep 2026, +26.6% cc</span></div><div class="c s"><b>58.2%</b><span>EBITDA margin, H1 FY27</span></div>
<div class="c s r"><b>55.4%</b><span>of telecom complaints on 34% of lines, H1 2026</span></div><div class="c s r"><b>75%</b><span>of Airtel complaints are network quality (Jan\u2013Oct 2026)</span></div></div>
<div class="g g2" style="margin-top:4mm"><div class="c"><h2>Revenue and EBITDA by quarter, US$m<span class="tag">Public</span></h2>{bars_svg([q.replace(' FY', "'") for q in Qq.quarter], list(Qq.revenue_usd_m), list(Qq.ebitda_usd_m), 330, 180)}
<p style="font-size:8.5pt;color:#76686b">Dark: revenue. Light: EBITDA. Margin rose from 49.0% to 57.5%; fuel cut it 130 bps between Q1 and Q2 FY27.</p></div>
<div class="c"><h2>Complaints, H1 2026 (NCC)<span class="tag">Public</span></h2><table><tr><th>Operator</th><th class=n>Complaints</th><th class=n>Per 1,000 lines</th><th class=n>Resolved</th></tr>
<tr><td><b>Airtel</b></td><td class=n><b>228,992</b></td><td class=n><b>3.43</b></td><td class=n>99.38%</td></tr><tr><td>MTN</td><td class=n>124,405</td><td class=n>1.26</td><td class=n>96.57%</td></tr>
<tr><td>Globacom</td><td class=n>56,810</td><td class=n>2.40</td><td class=n>99.04%</td></tr><tr><td>T2</td><td class=n>3,885</td><td class=n>1.10</td><td class=n>88.57%</td></tr></table>
<p style="margin-top:3mm;font-size:9pt">Airtel resolves complaints best but receives 2.7\u00d7 MTN's rate per line. The volume comes from the network.</p></div></div>
<div class="g g2" style="margin-top:4mm"><div class="c"><h2>Where it hurts: naira at risk, 2026<span class="tag m">Modelled</span></h2><table><tr><th>LGA</th><th>State</th><th class=n>At risk</th><th class=n>Credits</th><th class=n>Breaches</th></tr>{top}</table>
<p style="margin-top:2mm;font-size:8.5pt;color:#76686b">Total {bn(PL['at_risk_total'])}: airtime credits, QoS fines, outage revenue, care cost and 12-month churn value.</p></div>
<div class="c"><h2>What Airtel is facing</h2><ul style="font-size:9.2pt">
<li><b>Automatic compensation</b> by LGA since April 2026; modelled credits {bn(F.loc[m26,'credits'].sum())} in 2026.</li>
<li><b>Political pressure:</b> House of Reps summoned CEOs (Nov 2026); Senate probe into airtime deductions.</li>
<li><b>Fuel shock:</b> diesel peaked at \u20a63,277/L in May 2026 (NBS).</li><li><b>Towers:</b> MTN is buying IHS, which hosts most Airtel sites (FCCPC conditional, Aug 2026).</li>
<li><b>Capacity:</b> 16.7 GB per smartphone user; NCC declared 4G spectrum exhausted, Dec 2026.</li><li><b>Fibre:</b> 44,678 industry cuts, Jan\u2013Sep 2026.</li></ul></div></div>
<div class="ft"><span><b>{AUTHOR}</b> \u00b7 independent analysis, not affiliated with Airtel</span><span>1 / 2</span></div></div>
<div class="pg"><div class="k">The fix-first plan</div><h1>{bn(PL['budget'])} protects {bn(PL['selected_benefit'])} a year, with a {PL['payback_months']}-month payback</h1>
<div class="sub">{PL['selected_fixes']} fixes across {PL['lgas_covered']} LGAs, chosen by payback with a 45% cap per programme.<span class="tag m">Modelled</span></div>
<div class="g g2"><div class="c"><h2>Spend by fix</h2><table>{spend}</table></div><div class="c"><h2>Fastest paybacks</h2><table><tr><th>Fix</th><th>LGA</th><th class=n>Cost</th><th class=n>Payback</th></tr>{fixes}</table></div></div>
<div class="g g2" style="margin-top:4mm"><div class="c"><h2>Scenarios: annual EBITDA effect</h2><table>{scen}</table></div>
<div class="c"><h2>Models, tested on held-out data</h2><table><tr><th>Model</th><th class=n>Result</th></tr><tr><td>60-day churn (gradient boosting)</td><td class=n>AUC {c['auc']:.2f}, top-10% lift {c['top_decile_lift']}\u00d7</td></tr>
<tr><td>LGA breach early warning</td><td class=n>AUC {bw_['auc']:.2f}</td></tr><tr><td>SIM-box detector (isolation forest)</td><td class=n>precision {sbx['precision_at_k']:.2f}</td></tr>
<tr><td>Data-depletion audit</td><td class=n>{100*MET['depletion_audit']['billing_fault_share']:.0f}% billing faults</td></tr></table></div></div>
<div class="c" style="margin-top:4mm"><h2>First 90 days</h2><ul style="font-size:9pt"><li><b>Days 1\u201330:</b> load real network KPIs and billing by LGA; check the breach watchlist against live alarms.</li>
<li><b>Days 31\u201360:</b> start the top fixes by payback; run save-offers on the top 10% churn scores; switch on usage alerts and renewal opt-in.</li>
<li><b>Days 61\u201390:</b> publish an LGA experience scorecard before each NCC and National Assembly session; lock diesel-index terms in tower renewals.</li></ul></div>
<div class="c" style="margin-top:4mm"><h2>Method and links</h2><p style="font-size:9pt">Public: Airtel Africa results (FY26, 9M FY26, H1 FY27), NCC subscriber and complaint statistics, NBS diesel prices, regulatory announcements. Modelled: 160 LGA clusters, 17,000 sites, 80,000-customer panel weighted to Airtel's base, calibrated so revenue, EBITDA, lines and complaints match the public totals.
With Airtel's own data the same pipeline runs unchanged.</p><p style="margin-top:2mm;font-size:9pt">Live dashboard: <a href="{LIVE}">{LIVE}</a><br>Code and data: <a href="{REPO}">{REPO}</a></p></div>
<div class="ft"><span><b>{AUTHOR}</b> \u00b7 independent analysis, not affiliated with Airtel</span><span>2 / 2</span></div></div></body></html>"""
    tmp = REPORTS / "_summary.html"; tmp.write_text(html)

    async def go():
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path="/usr/bin/google-chrome"); pg = await b.new_page()
            await pg.goto(f"file://{tmp}"); await pg.pdf(path=str(REPORTS / "Airtel_Nigeria_Experience_Summary.pdf"), format="A4", print_background=True)
            await b.close()
    asyncio.run(go()); tmp.unlink(); print("pdf written")


if __name__ == "__main__":
    main()
