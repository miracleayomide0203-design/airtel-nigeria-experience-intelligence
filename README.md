# Airtel Nigeria · Experience & Value Intelligence

**Live dashboard:** https://miracleayomide0203-design.github.io/airtel-nigeria-experience-intelligence/
**Author:** Olumuyiwa Ayomide Olorunfemi

An independent analysis of what is hurting Airtel Nigeria in 2026, and where the next naira should go. It is not affiliated with or endorsed by Airtel.

## The finding

Airtel Nigeria is winning on money and losing on experience.

- **Revenue** was $1,008m in Apr–Sep 2026 (+26.6% constant currency), with a 58.2% EBITDA margin (Airtel Africa H1 FY27).
- **Complaints:** Airtel logged 55.4% of all telecom complaints in H1 2026 on about 34% of lines. That is 3.43 complaints per 1,000 lines, against 1.26 at MTN (NCC).
- **Network quality** accounts for 75% of Airtel's complaints (271,896 of 361,690, Jan–Oct 2026).
- **Poor experience now costs cash.** Since April 2026 it triggers automatic airtime compensation by LGA. Modelled naira at risk in 2026 is **₦98.7bn**.
- **Two shocks sit on top.** Fuel prices roughly doubled from April 2026 and cut margin 130 bps. MTN is also buying IHS Towers, Airtel's main tower host.
- **The plan:** ₦60.0bn of fixes protects **₦48.7bn a year**, with a **14.8-month payback** across 77 LGAs.

## What is real and what is modelled

| Layer | Source | Status |
|---|---|---|
| Quarterly revenue, voice, data, EBITDA, capex, customers, ARPU | Airtel Africa results: FY26, 9M FY26, H1 FY27 | Public |
| Active lines, complaints by operator, depletion, network-quality complaints | NCC (via AllAfrica, Technext, TechEconomy, Brand Spur, Legit) | Public |
| Diesel price | NBS price watch; market trackers after May 2026 | Public |
| Sites (17,000+), 5G rollout, spectrum, SmartCash, MTN–IHS timeline | Airtel statements, Airtel Africa results, FCCPC, SA Competition Tribunal | Public |
| LGA network KPIs, QoS breaches, credits, outages, fibre routes | Modelled, matched to NCC rules and industry totals | Modelled |
| Customer panel (80,000), churn, save-list, fraud lines, site energy | Modelled, weighted to Airtel's customer base | Modelled |

Calibration is checked by tests:

- Revenue and EBITDA reproduce every reported quarter exactly.
- Customer counts match the filings.
- Complaint totals match NCC for 2025, H1 2026 and Jan–Oct 2026, including depletion (9,806) and network quality (271,896).

Every card on the dashboard is tagged **Public**, **Public + model** or **Modelled**. If Airtel's own CDR, network KPI and billing data is loaded, the same pipeline runs unchanged.

## Dashboard (10 pages)

1. Overview
2. Complaints & experience
3. Compensation exposure (the only map, because credits are set by geography)
4. Network & fibre
5. Revenue & ARPU
6. Churn & save-list
7. Capacity & 5G
8. Energy & towers
9. SmartCash & fraud
10. Fix-first plan

Each page has:

- five KPI cards with change vs the prior year
- a monthly trend with a metric switch
- a mix donut
- a ranked list with View All
- a headline card
- a detail list
- a diverging bar chart

LGA search and a next-week breach watchlist (the bell) work on every page.

## Models

| Model | Method | Held-out result |
|---|---|---|
| 60-day silent churn | Gradient boosting on spend, recharge and usage trends, experience, tenure, dual-SIM | AUC 0.79, top-decile lift 5.03×, 50% of churners in top 10% |
| LGA breach early warning | Gradient boosting on 7/28/180-day KPIs, open events, diesel, utilisation | AUC 0.69, top-10 weekly precision 8.8% vs 2.9% base |
| SIM-box detection | Isolation forest on call profiles | Precision 0.87 on top-ranked lines |
| Data-depletion audit | Billed vs metered usage, 10% tolerance | 40% of cases are billing faults, the rest genuine usage |
| Price elasticity | Log-log regression by segment with trend | Rural value -0.486, business -0.178 |
| Fix optimiser | Greedy by payback, ₦60bn budget, 45% cap per programme | 106 fixes, 14.8-month payback |

## Deliverables

- `docs/`: the live dashboard (HTML/SVG, no framework) and its data
- `reports/Airtel_Nigeria_Experience_Board_Deck.pptx`: 13-slide board deck with native, editable charts
- `reports/Airtel_Nigeria_Experience_Summary.pdf`: two-page summary
- `powerbi/Airtel Nigeria Experience & Value Intelligence.pbip`: Power BI project with 12 tables, 23 DAX measures and 6 pages. Read `powerbi/OPEN_ME_FIRST.md`, extract the zip fully and click Refresh.
- `sql/kpi_queries.sql`: SQLite queries; results are in `reports/sql/`
- `reports/linkedin_pngs/`: 4:5 images of every page
- `data/public/`: every public figure, each with its source URL

The dashboard is a hand-built web page, not Power BI. The Power BI project is a separate file.

## Run it

```bash
pip install -r requirements.txt
python run.py          # data -> analytics -> models -> plan -> SQL -> dashboard -> deck -> PDF -> Power BI -> tests
```

## Sources

See `docs/sources.md`.
