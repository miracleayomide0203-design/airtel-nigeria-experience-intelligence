"""Real, public figures for Airtel Nigeria and the Nigerian market, each with its source. Writes data/public/*.csv.

Nothing in this file is simulated. Where a value is derived (for example Q1 = half-year minus Q2), the 'basis' column says so.
"""
import pandas as pd
from config import ROOT

PUB = ROOT / "data" / "public"
H1FY27 = "https://cdn-webportal.airtelstream.net/website/investor/main/pdf/Q2-2027/Press-release-H127_FINAL.pdf"
Q3FY26 = "https://www.lse.co.uk/rns/3rd-quarter-results-ggxe5f88pcjt857.html"
FY26 = "https://www.lse.co.uk/rns/final-results-9unx42cmt3dbkxn.html"

# Airtel Nigeria mobile services, US$m (Airtel Africa results). FY runs April-March.
QUARTERS = [
    ("H1 FY25", "2024-04", 489, 209, 229, 51, 238, 75, None, None, None, "derived: 9M FY25 minus Q3 FY25 (six months)", Q3FY26),
    # quarter, first month, revenue, voice, data, other, ebitda, capex, customers_m, data_customers_m, arpu_usd, basis, source
    ("Q3 FY25", "2024-10", 249, 106, 115, 28, 122, 28, 52.1, 28.2, 1.7, "reported (prior-year column)", Q3FY26),
    ("Q4 FY25", "2025-01", 307, 133, 139, 35, 162, 64, 53.3, 29.1, 1.9, "reported (prior-year column)", FY26),
    ("Q1 FY26", "2025-04", 332, 134, 165, 33, 185, 39, None, None, None, "derived: H1 FY26 minus Q2 FY26", H1FY27),
    ("Q2 FY26", "2025-07", 365, 134, 192, 39, 208, 35, 53.6, 29.5, 2.3, "reported (prior-year column)", H1FY27),
    ("Q3 FY26", "2025-10", 426, 164, 219, 43, 247, 92, 56.2, 30.5, 2.6, "reported", Q3FY26),
    ("Q4 FY26", "2026-01", 475, 182, 244, 49, 284, 83, 58.3, 31.4, 2.8, "reported", FY26),
    ("Q1 FY27", "2026-04", 498, 191, 263, 44, 292, 127, None, None, None, "derived: H1 FY27 minus Q2 FY27", H1FY27),
    ("Q2 FY27", "2026-07", 510, 179, 281, 50, 294, 50, 61.7, 32.9, 2.8, "reported", H1FY27),
]

# NCC active mobile subscriptions, Airtel (millions)
NCC_AIRTEL = [
    ("2024-03", 63.40, "https://nairametrics.com/?p=488691"), ("2024-04", 62.93, "https://tribuneonlineng.com/telecoms-subscribers-decline-by-43m-in-one-year-report"),
    ("2025-04", 58.59, "https://tribuneonlineng.com/telecoms-subscribers-decline-by-43m-in-one-year-report"),
    ("2025-12", 60.89, "https://compasseyemedia.com/2026/02/05/telecom-subscriptions-hit-179-6m-with-82-9-teledensity-rise-ncc-data/"),
    ("2026-03", 63.60, "https://guardian.ng/?p=2833497"), ("2026-06", 66.12, "https://www.techcrier.com/2026/09/nigerias-telecom-market-is-tilting.html"),
    ("2026-07", 66.76, "https://allafrica.com/stories/202609300212.html"), ("2026-08", 67.42, "https://www.techcrier.com/2026/10/airtel-mtn-and-glo-whos-really-winning.html"),
    ("2026-09", 68.04, "https://leadership.ng/mtns-nigerian-subscribers-hit-104-6m-as-group-eyes-348m-after-telkom-deal/"),
    ("2026-10", 68.88, "https://allafrica.com/stories/202612040335.html"),
]
NCC_MARKET_OCT26 = {"MTN": 106.17, "Airtel": 68.88, "Globacom": 24.34, "T2": 3.57, "source": "https://allafrica.com/stories/202612040335.html"}

COMPLAINTS = [  # period, operator, complaints, resolution_rate, source
    ("2025", "Airtel", 908670, 97.6, "https://www.legit.ng/business-economy/technology/1743888-airtel-mtn-glo-face-1-million-complaints-nigerians-battle-poor-network/"),
    ("2025", "MTN", 768909, 95.8, "same"), ("2025", "Globacom", 366630, 87.1, "same"), ("2025", "T2", 5584, 90.3, "same"),
    ("H1 2026", "Airtel", 228992, 99.38, "https://brandspurng.com/2026/12/13/airtel-complaints-resolution-rate/"),
    ("H1 2026", "MTN", 124405, 96.57, "same"), ("H1 2026", "Globacom", 56810, 99.04, "same"), ("H1 2026", "T2", 3885, 88.57, "same"),
    ("Jan-Oct 2026", "Airtel", 361690, None, "https://technext24.com/d5rd"), ("Jan-Oct 2026", "MTN", 172317, None, "https://technext24.com/d5rd"),
]
NETWORK_QUALITY_JAN_OCT_2026 = {"Airtel": 271896, "MTN": 61715, "source": "https://technext24.com/d5rd"}
DEPLETION_H1_2026 = {"MTN": 12212, "Airtel": 9806, "Globacom": 1373, "T2": 5, "source": "https://allafrica.com/stories/202609300212.html"}
FIBRE_CUTS_2026 = {"2026-06": 10251, "2026-08": 2520, "2026-09": 4868, "2026-10": 5393, "Jan-Sep total": 44678, "Q1": 5934, "source": "https://technext24.com/d5rd"}

TIMELINE = [
    ("2024-02", "NIN-SIM barring begins; Airtel had 4.9m unverified customers", "https://nairametrics.com/2024/10/29/telcos-lose-64-3-million-subscriptions-to-nin-sim-verification-as-glo-9mobile-shed-massive-weight"),
    ("2025-02", "NCC-approved tariff adjustment (up to 50%)", FY26),
    ("2025-11", "Compensation framework covers failures from Nov 2025", "https://www.mondaq.com/nigeria/telecoms-mobile-cable-communications/1799538/nccs-new-compensation-framework-what-mobile-subscribers-and-operators-need-to-know"),
    ("2026-02", "MTN agrees to buy IHS Towers", "https://allafrica.com/stories/202602180188.html"),
    ("2026-04", "Fuel prices roughly double; 900 MHz renewed for $37m", H1FY27),
    ("2026-05", "Airtel pays first compensation round (Nov 2025-Jan 2026)", "https://guardian.ng/?p=2833497"),
    ("2026-08", "FCCPC conditional approval of MTN-IHS", "https://allafrica.com/stories/202611190027.html"),
    ("2026-11", "House of Reps summons CEOs; Senate airtime-deduction probe", "https://techeconomy.ng/reps-telecom-ceos-poor-network-services"),
    ("2026-12", "NCC declares 4G spectrum exhausted; SA Tribunal approves MTN-IHS", "https://www.businessday.co.za/companies/company-strategy/2026-12-10-mtn-gets-competition-tribunal-nod-for-ihs-deal/"),
]
OTHER = {
    "smartphone_penetration_pct": (56.8, H1FY27), "smartphone_gb_per_month": (16.7, H1FY27), "smartphone_gb_prior": (12.7, H1FY27),
    "arpu_ngn_h1fy27": (3771, "https://technext24.com/news/airtel-nigeria-earns-%E2%82%A63771-from-subscriber-h1/"),
    "arpu_ngn_h1fy26": (2969, "https://technext24.com/news/airtel-nigeria-earns-%E2%82%A63771-from-subscriber-h1/"),
    "revenue_ngn_h1fy27_tn": (1.37, "https://technext24.com/news/airtel-nigeria-earns-%E2%82%A63771-from-subscriber-h1/"),
    "sites": (17000, "https://dailytrust.com/?p=1972576"), "five_g_sites_added_2026": (1000, "https://dailytrust.com/?p=1972576"),
    "five_g_sites_since_dec25_by_aug26": (759, "https://allafrica.com/stories/202608140375.html"),
    "capacity_upgraded_sites_2025": (5032, "https://techeconomy.ng/airtel-accelerates-5g-rollout-expands-to-top-20-nigerian-cities/"),
    "smartcash_customers_m": (4.2, H1FY27), "smartcash_revenue_h1_usd_m": (10, H1FY27), "smartcash_customers_prior_m": (2.0, H1FY27),
    "margin_q1fy27": (58.8, H1FY27), "margin_q2fy27": (57.5, H1FY27), "fx_h1fy27": (1360, H1FY27), "fx_h1fy26": (1553, H1FY27), "fx_q3fy26": (1456, Q3FY26),
    "spectrum_900_renewal_usd_m": (37, H1FY27),
}


def main():
    PUB.mkdir(parents=True, exist_ok=True)
    q = pd.DataFrame(QUARTERS, columns=["quarter", "first_month", "revenue_usd_m", "voice_usd_m", "data_usd_m", "other_usd_m", "ebitda_usd_m", "capex_usd_m",
                                        "customers_m", "data_customers_m", "arpu_usd", "basis", "source"])
    q["ebitda_margin_pct"] = (q.ebitda_usd_m / q.revenue_usd_m * 100).round(1)
    q.loc[q.quarter == "Q1 FY27", "ebitda_margin_pct"] = 58.8
    q.loc[q.quarter == "Q2 FY27", "ebitda_margin_pct"] = 57.5
    q.to_csv(PUB / "airtel_nigeria_quarterly.csv", index=False)
    pd.DataFrame(NCC_AIRTEL, columns=["month", "airtel_lines_m", "source"]).to_csv(PUB / "ncc_airtel_lines.csv", index=False)
    pd.DataFrame(COMPLAINTS, columns=["period", "operator", "complaints", "resolution_pct", "source"]).to_csv(PUB / "ncc_complaints.csv", index=False)
    pd.DataFrame(TIMELINE, columns=["month", "event", "source"]).to_csv(PUB / "timeline.csv", index=False)
    pd.DataFrame([{"metric": k, "value": v[0], "source": v[1]} for k, v in OTHER.items()]
                 + [{"metric": f"ncc_oct26_{k}", "value": v, "source": NCC_MARKET_OCT26["source"]} for k, v in NCC_MARKET_OCT26.items() if k != "source"]
                 + [{"metric": f"network_quality_jan_oct26_{k}", "value": v, "source": NETWORK_QUALITY_JAN_OCT_2026["source"]} for k, v in NETWORK_QUALITY_JAN_OCT_2026.items() if k != "source"]
                 + [{"metric": f"depletion_h1_26_{k}", "value": v, "source": DEPLETION_H1_2026["source"]} for k, v in DEPLETION_H1_2026.items() if k != "source"]
                 + [{"metric": f"fibre_cuts_{k}", "value": v, "source": FIBRE_CUTS_2026["source"]} for k, v in FIBRE_CUTS_2026.items() if k != "source"]
                 ).to_csv(PUB / "public_metrics.csv", index=False)
    print("public data written:", sorted(p.name for p in PUB.iterdir()))


if __name__ == "__main__":
    main()
