# Methodology

## Calibration to public figures
- **Revenue:** voice, data and other revenue are set equal to Airtel Africa's reported Nigeria mobile-services figures. This covers every quarter from Q3 FY25 to Q2 FY27, plus H1 FY25 as a half-year. Figures are converted to naira at the monthly average NGN/USD rate. Within a quarter, months follow the modelled usage shape. Jan–Mar 2024 and Oct–Dec 2026 are modelled (Oct–Dec 2026 is a nowcast).
- **EBITDA** equals the reported margin in each reported period. Other months use the nearest reported margin, moved by the modelled change in energy-cost share.
- **Customers** follow Airtel's reported base (52.1m Dec 2024 to 61.7m Sep 2026). NCC lines are kept as a separate series (68.88m in Oct 2026). The gap between the two is treated as inactive or second-SIM lines.
- **Complaints** match NCC totals: 908,670 for 2025, 228,992 for H1 2026 and 361,690 for Jan–Oct 2026. Categories are calibrated so depletion is 9,806 in H1 2026 and network quality is 271,896 in Jan–Oct 2026. The monthly split inside each period is modelled.

## Modelled network
- 160 LGA clusters across all 36 states and the FCT, carrying 17,000 sites.
- Daily CSSR and DCR are simulated per LGA. They are hit by events with Nigerian causes and seasonality:
  - fibre cuts from road works and vandalism
  - diesel stock-outs, linked to the NBS diesel price
  - national grid collapses
  - site theft
  - flooding in riverine states
  - busy-hour congestion
- A compensable breach is three or more consecutive days with CSSR below 98% or DCR above 1% (more than 48 hours). These count from November 2025 under the NCC framework.
- Credits = affected subscribers × 30-day average spend / 30 × breach days.
- Fine exposure = ₦5m per breach plus ₦0.5m per day.

## Naira at risk (2026, per LGA)
Naira at risk = airtime credits + QoS fine exposure + revenue lost in outages + complaint-handling cost (₦1,800 per complaint) + 12-month churn value (churn probability × spend × 12 × 52% margin).

## Fix-first plan
- **Fibre route diversity:** reduces fibre-caused loss by 62%.
- **Solar hybrid with lithium:** ₦24m per diesel-only site; cuts power-caused loss by 60% and saves 55% of diesel at ₦1,850 per litre.
- **Capacity:** ₦4.5m per congested cell; cuts congestion loss by 70% and recovers suppressed data revenue.
- **Site security.**
- **Billing transparency.**
- **Churn save-offers.**

Fixes are chosen greedily by payback within a ₦60bn budget. No single programme may take more than 45% of the budget, and no fix may pay back in more than 48 months.

## Limits
- LGA, site and customer detail is modelled and is not Airtel's internal data.
- Model metrics describe performance on the modelled data. They show the method, not field accuracy.
