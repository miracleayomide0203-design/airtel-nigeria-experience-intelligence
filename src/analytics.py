"""Core analytics: weights, P&L, compensation exposure, outages, complaints, energy, capacity, naira at risk. Writes data/processed."""
import json
import numpy as np
import pandas as pd
from scipy.stats import norm
from config import RAW, PROC, ROOT, MONTHS, QOS_FINE, QOS_FINE_DAY, CARE_COST_PER_COMPLAINT, COMP_START
PUB = ROOT / "data" / "public"

MS = [str(m) for m in MONTHS]


def load():
    d = {}
    for n in ["macro_monthly", "lgas", "sites", "qos_breaches", "fraud_monthly", "lga_month_utilisation", "data_depletion_cases"]:
        d[n] = pd.read_csv(RAW / f"{n}.csv")
    for n in ["customers", "customer_month", "complaints", "network_events", "lga_daily_kpi", "site_month_energy", "line_call_profiles"]:
        d[n] = pd.read_csv(RAW / f"{n}.csv.gz")
    return d


def run(d=None):
    d = d or load()
    PROC.mkdir(parents=True, exist_ok=True)
    M, L, S, P, C = d["macro_monthly"], d["lgas"], d["sites"], d["customer_month"], d["customers"]
    P = P.merge(C[["customer_id", "lga_id", "segment", "dual_sim"]], on="customer_id")
    # ---- weights: sample -> reported subscriber base
    act = P.groupby("month").size()
    w = (M.set_index("month").subs_target_m * 1e6 / act).rename("w")
    P["w"] = P.month.map(w)
    # complaints: sample oversamples complaints so patterns are visible; totals scale to NCC-reported levels
    # (Kairo ~12.5% of lines x 413,587 complaints in H1 2026 across four MNOs)
    CP = d["complaints"]
    # complaints: sample counts scaled to NCC totals for Airtel (2025: 908,670; H1 2026: 228,992; Jan-Oct 2026: 361,690)
    n25 = CP.month.str[:4].eq("2025").sum(); nh1 = CP.month.between("2026-01", "2026-06").sum(); nq = CP.month.between("2026-07", "2026-10").sum()
    f25, fh1, fq = 908670 / n25, 228992 / nh1, (361690 - 228992) / nq
    CP["w"] = np.where(CP.month < "2026-01", f25, np.where(CP.month <= "2026-06", fh1, fq))
    # category calibration for 2026 to NCC: Airtel depletion 9,806 in H1; network quality 271,896 of 361,690 in Jan-Oct
    NQ = ["Poor voice / no signal", "Poor data / slow internet", "Call drops"]
    grp = np.where(CP.category == "Data depletion", "dep", np.where(CP.category.isin(NQ), "nq", "oth"))
    tg = {"h1": {"tot": 228992, "dep": 9806, "nq": 228992 * 271896 / 361690}, "q3": {"tot": 132698, "dep": 9806 / 6 * 4, "nq": 271896 - 228992 * 271896 / 361690}}
    for per, lo, hi in [("h1", "2026-01", "2026-06"), ("q3", "2026-07", "2026-10"), ("nd", "2026-11", "2026-12")]:
        t = tg["q3"] if per == "nd" else tg[per]
        scale = 1.0 if per != "nd" else 1.0
        inper = CP.month.between(lo, hi)
        ref = CP.month.between("2026-07", "2026-10") if per == "nd" else inper
        for gname in ["dep", "nq", "oth"]:
            target = t[gname] if gname != "oth" else t["tot"] - t["dep"] - t["nq"]
            n_ref = ((grp == gname) & ref).sum()
            CP.loc[inper & (grp == gname), "w"] = target / max(n_ref, 1)
    CP["w_source"] = np.where(CP.month < "2025-01", "Modelled", np.where(CP.month <= "2026-10", "NCC total, modelled split", "Modelled"))
    cw = fq
    # ---- revenue split per customer-month (model shape), later calibrated to Airtel's reported quarters
    Mx = M.set_index("month")
    P["pgb"] = P.month.map(Mx.price_per_gb_raw); P["pmin"] = P.month.map(Mx.price_per_min_raw)
    raw_d = P.data_gb * P.pgb; raw_v = P.voice_min * P.pmin
    tot = raw_d + raw_v + 95
    P["rev_data"] = P.spend_ngn * raw_d / tot
    P["rev_voice"] = P.spend_ngn * raw_v / tot
    P["rev_other"] = P.spend_ngn * 95 / tot + P.lending_fee_ngn
    g = P.assign(**{c: P[c] * P.w for c in ["spend_ngn", "rev_data", "rev_voice", "rev_other", "lending_fee_ngn", "data_gb", "voice_min"]}).groupby("month")
    F = g[["spend_ngn", "rev_data", "rev_voice", "rev_other", "lending_fee_ngn", "data_gb", "voice_min"]].sum()
    F["subs"] = Mx.subs_target_m * 1e6
    F["ncc_lines"] = Mx.ncc_lines_m * 1e6
    F["usd_ngn"] = Mx.usd_ngn
    F["data_users"] = P[P.data_gb > .5].groupby("month").w.sum()
    i = np.arange(len(MS))
    Q = pd.read_csv(PUB / "airtel_nigeria_quarterly.csv")
    F["rev_source"] = "Modelled"
    tgt_ebitda = pd.Series(np.nan, index=F.index)
    for _, q in Q.iterrows():
        n = 6 if q.quarter.startswith("H1") else 3
        ms = [str(pd.Period(q.first_month, "M") + k) for k in range(n)]
        for col, v in [("rev_voice", q.voice_usd_m), ("rev_data", q.data_usd_m), ("rev_other", q.other_usd_m)]:
            shape = F.loc[ms, col] / F.loc[ms, "usd_ngn"]
            F.loc[ms, col] = shape / shape.sum() * v * 1e6 * F.loc[ms, "usd_ngn"]
        tot_ngn = (F.loc[ms, ["rev_voice", "rev_data", "rev_other"]].sum(axis=1))
        tgt_ebitda[ms] = tot_ngn * q.ebitda_usd_m / q.revenue_usd_m
        F.loc[ms, "rev_source"] = "Airtel filings"
    # months without a reported period: keep modelled shape, scaled for continuity with the nearest reported period
    raw = g[["rev_voice", "rev_data", "rev_other"]].sum()
    for col in ["rev_voice", "rev_data", "rev_other"]:
        ratio = F[col] / raw[col]
        f_pre = ratio.loc["2024-04":"2024-06"].mean(); f_post = ratio.loc["2026-07":"2026-09"].mean()
        F.loc[:"2024-03", col] = raw.loc[:"2024-03", col] * f_pre
        F.loc["2026-10":, col] = raw.loc["2026-10":, col] * f_post
    F["rev_total"] = F[["rev_data", "rev_voice", "rev_other"]].sum(axis=1)
    F["arpu"] = F.rev_total / F.subs
    F["gb_per_user"] = F.data_gb / F.data_users
    F["price_per_gb"] = F.rev_data / F.data_gb
    F["rev_usd_m"] = F.rev_total / F.usd_ngn / 1e6
    # ---- energy, opex
    EN = d["site_month_energy"]
    e = EN.groupby("month").agg(energy_cost=("energy_cost_ngn", "sum"), diesel_l=("diesel_litres", "sum"), grid_kwh=("grid_kwh", "sum"),
                                solar_kwh=("solar_kwh", "sum"), load_kwh=("load_kwh", "sum"), solar_sites=("power_config", lambda s: (s == "Solar hybrid").sum()))
    F = F.join(e)
    F["tower_lease"] = len(S) * 1.05e6 * (1 + .09 * i / 12)
    F["transmission_om"] = 7.5e9 * (1 + .12 * i / 12)
    # ---- compensation
    B = d["qos_breaches"].merge(L[["lga_id", "lga", "state"]], on="lga_id")
    B["month"] = B.start_date.str[:7]
    lga_share = P.groupby(["month", "lga_id"]).w.sum().rename("lga_subs").reset_index()
    B = B.merge(lga_share, on=["month", "lga_id"], how="left")
    B["impacted_share"] = np.clip((99.3 - B.min_cssr) / 7 + (B.max_dcr - 1) / 5, .15, .7).round(3)
    B["affected_subs"] = (B.lga_subs * B.impacted_share).round(0)
    B["credit_ngn"] = np.where(B.compensable, B.affected_subs * B.month.map(F.arpu) / 30 * B.days, 0).round(0)
    B["fine_exposure_ngn"] = np.where(B.compensable, QOS_FINE + QOS_FINE_DAY * B.days, 0)
    # attribute breach to overlapping event cause, else congestion
    E = d["network_events"].merge(L[["lga_id", "lga", "state"]], on="lga_id")
    E["start"] = pd.to_datetime(E.start_date)
    E["end"] = E.start + pd.to_timedelta(E.impact_days.clip(lower=1), "D")
    Ei = E[E.service_impacting]
    cause = []
    for r in B.itertuples():
        s0, s1 = pd.Timestamp(r.start_date), pd.Timestamp(r.end_date)
        x = Ei[(Ei.lga_id == r.lga_id) & (Ei.start <= s1) & (Ei.end >= s0)]
        cause.append(x.sort_values("share_sites_affected").cause.iloc[-1] if len(x) else "Congestion (busy-hour)")
    B["cause"] = cause
    B["cause_group"] = B.cause.map(lambda c: "Fibre" if c.startswith("Fibre") else "Power" if c.startswith("Power") else "Vandalism" if "vandal" in c.lower() else "Congestion" if c.startswith("Cong") else "Other")
    F["credits"] = B.groupby("month").credit_ngn.sum()
    F["compensated_subs"] = B.groupby("month").affected_subs.sum()
    F["fine_exposure"] = B.groupby("month").fine_exposure_ngn.sum()
    F = F.fillna(0)
    # ---- outages
    dayrev = (F.rev_total / 30.4)
    E["month"] = E.start_date.str[:7]
    E = E.merge(lga_share, on=["month", "lga_id"], how="left")
    E["lga_rev_day"] = E.lga_subs / E.month.map(F.subs) * E.month.map(dayrev)
    E["revenue_lost_ngn"] = np.where(E.service_impacting, E.lga_rev_day * E.share_sites_affected * E.impact_days * .55, E.lga_rev_day * .004 * E.hours_to_restore / 24).round(0)
    E["repair_cost_ngn"] = np.select([E.cause.str.startswith("Fibre"), E.cause.str.contains("vandal", case=False), E.cause == "Flooding"],
                                     [np.clip(E.hours_to_restore * 38000, 250000, 6e6), 3.2e6, 4.5e6], 1.1e6).round(0)
    F["fibre_cuts"] = E[E.cause.str.startswith("Fibre")].groupby("month").size()
    F["outage_events"] = E[E.service_impacting].groupby("month").size()
    F["outage_rev_lost"] = E.groupby("month").revenue_lost_ngn.sum()
    F["repair_cost"] = E.groupby("month").repair_cost_ngn.sum()
    F["mttr_h"] = E[E.cause.str.startswith("Fibre")].groupby("month").hours_to_restore.mean()
    F["complaints"] = CP.groupby("month").w.sum()
    F["care_cost"] = F.complaints * CARE_COST_PER_COMPLAINT
    F = F.fillna(0)
    rt = F.rev_total
    F["reg_fees"] = .025 * rt
    F["marketing_dealer"] = .085 * rt
    F["opex_modelled"] = F[["energy_cost", "tower_lease", "transmission_om", "reg_fees", "marketing_dealer", "credits", "repair_cost", "care_cost"]].sum(axis=1)
    # EBITDA: reported where Airtel published it; other months use the nearest reported margin, moved by the modelled energy-cost change
    F["ebitda"] = tgt_ebitda
    known = F.ebitda.notna()
    F["ebitda_source"] = np.where(known, "Airtel filings", "Modelled")
    m_pre = (F.loc["2024-04":"2024-09", "ebitda"].sum() / F.loc["2024-04":"2024-09", "rev_total"].sum())
    m_post = (F.loc["2026-07":"2026-09", "ebitda"].sum() / F.loc["2026-07":"2026-09", "rev_total"].sum())
    en_share = F.energy_cost / rt
    pre = F.index < "2024-04"; post = F.index > "2026-09"
    F.loc[pre, "ebitda"] = rt[pre] * (m_pre - (en_share[pre] - en_share.loc["2024-04":"2024-09"].mean()) - .012)
    F.loc[post, "ebitda"] = rt[post] * (m_post - (en_share[post] - en_share.loc["2026-07":"2026-09"].mean()))
    F["staff_other"] = rt - F.ebitda - F.opex_modelled
    F["opex"] = rt - F.ebitda
    F["ebitda_margin"] = F.ebitda / rt
    F["network_opex"] = F.energy_cost + F.tower_lease + F.transmission_om + F.repair_cost
    F["cost_per_gb"] = F.network_opex / F.data_gb
    F["energy_per_gb"] = F.energy_cost / F.data_gb
    F["diesel_price"] = Mx.diesel_ngn_per_litre
    # subscriber flows
    P["first"] = P.groupby("customer_id").month.transform("min")
    P["last"] = P.groupby("customer_id").month.transform("max")
    adds = P[P.month == P["first"]].groupby("month").w.sum()
    dis = P[(P.month == P["last"]) & (P.month < MS[-1])].groupby("month").w.sum()
    F["gross_adds"] = adds; F["disconnections"] = dis
    F["churn_rate"] = F.disconnections / F.subs
    F.loc[MS[0], "gross_adds"] = np.nan
    # ---- capacity
    U = d["lga_month_utilisation"].merge(L[["lga_id", "lga", "state", "metro"]], on="lga_id")
    cells = S.groupby("lga_id").cells_4g.sum()
    U["cells"] = U.lga_id.map(cells)
    U["congested_cells"] = (U.cells * (1 - norm.cdf((.90 - U.busy_hour_util) / .06))).round(0)  # cells above 90% busy-hour load
    F["congested_cells"] = U.groupby("month").congested_cells.sum()
    F["avg_util"] = U.groupby("month").busy_hour_util.mean()
    fg = S.five_g_month.dropna()
    F["five_g_sites"] = [int((fg <= m).sum()) for m in MS]
    F["five_g_users"] = P[P.device == "5G smartphone"].groupby("month").w.sum()
    F["smartphone_users"] = P[P.device != "Feature phone"].groupby("month").w.sum()
    # ---- fraud
    FR = d["fraud_monthly"].set_index("month")
    F = F.join(FR)
    F = F.fillna(0)
    F.index.name = "month"
    F.reset_index().to_csv(PROC / "monthly_kpis.csv", index=False)
    B.to_csv(PROC / "qos_breaches_costed.csv", index=False)
    E.drop(columns=["start", "end"]).to_csv(PROC / "network_events_costed.csv.gz", index=False)
    U.to_csv(PROC / "lga_month_capacity.csv", index=False)
    P.drop(columns=["pgb", "pmin"]).to_csv(PROC / "customer_month_enriched.csv.gz", index=False)
    CP.to_csv(PROC / "complaints_weighted.csv", index=False)
    return dict(F=F, B=B, E=E, U=U, P=P, CP=CP, L=L, S=S, C=C, M=M, EN=EN, cw=cw, w=w)


if __name__ == "__main__":
    o = run()
    F = o["F"]
    y = F.groupby(F.index.str[:4])
    print(y[["rev_total", "ebitda", "credits", "energy_cost", "data_gb", "complaints", "fibre_cuts", "outage_rev_lost", "leakage_ngn"]].sum().map(lambda v: f"{v/1e9:,.2f}bn"))
    print(y[["ebitda_margin", "arpu", "gb_per_user", "cost_per_gb", "churn_rate", "price_per_gb"]].mean().round(3))
    print(F[["subs", "credits", "compensated_subs", "congested_cells", "five_g_sites", "five_g_users"]].iloc[::4].round(0))
