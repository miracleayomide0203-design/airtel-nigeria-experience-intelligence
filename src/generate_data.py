"""Generate the synthetic raw data for Kairo Mobile Nigeria (fictional), Jan 2024 - Dec 2026.

Nothing here is real operator data. Shapes and anchors follow public 2024-2026 figures (NCC, NBS, operator reports); see docs/sources.md.
"""
import json
import numpy as np
import pandas as pd
from config import (RAW, SEED, MONTHS, DAYS, SUBS_ANCHORS, ARPU_ANCHORS, DIESEL_ANCHORS, LGAS, STATE_W, METRO, RIVERINE,
                    FIVE_G_STATES, COMP_START, CSSR_MIN, DCR_MAX, BREACH_DAYS, interp, N_SITES, N_5G_SITES_DEC26, NCC_LINES, FX_ANCHORS)

rng = np.random.default_rng(SEED)
NM, ND = len(MONTHS), len(DAYS)
DAY_M = np.array([MONTHS.get_loc(pd.Period(d, "M")) for d in DAYS])


# ----------------------------------------------------------------------------- macro
def macro():
    diesel = interp(DIESEL_ANCHORS).round(0)
    subs = interp(SUBS_ANCHORS)
    arpu = interp(ARPU_ANCHORS)
    m = pd.DataFrame({"month": [str(x) for x in MONTHS], "diesel_ngn_per_litre": diesel.values, "subs_target_m": subs.values.round(3),
                      "ncc_lines_m": interp(NCC_LINES).values.round(3), "usd_ngn": interp(FX_ANCHORS).values.round(1),
                      "arpu_target": arpu.values.round(0)})
    m["tariff_event"] = np.where(m.month == "2025-02", "Tariff adjustment (NCC-approved, up to 50%)",
                        np.where(m.month == "2024-03", "NIN-SIM barring", np.where(m.month == "2026-04", "Airtime-lending pause (FCCPC rules)",
                        np.where(m.month == "2026-12", "4G spectrum declared exhausted", ""))))
    m["price_per_gb_raw"] = np.interp(np.arange(NM), [0, 11, 12, 13, 14, 23, 35], [330, 350, 352, 470, 455, 440, 455]).round(1)
    m["price_per_min_raw"] = np.interp(np.arange(NM), [0, 13, 14, 35], [11.5, 11.8, 16.5, 17.0]).round(2)
    m["grid_tariff_ngn_kwh"] = [68 if x < "2024-04" else 170 if x < "2025-01" else 185 if x < "2026-01" else 199 for x in m.month]
    return m


# ----------------------------------------------------------------------------- geography
def lgas():
    st = pd.read_csv(RAW / "states_ref.csv")
    rows = []
    for s, names in LGAS.items():
        r = st[st.state == s].iloc[0]
        for i, n in enumerate(names):
            metro = n in METRO
            rows.append({"lga": n, "state": s, "zone": r.zone, "metro": metro, "grid_hours": r.avg_grid_hours_per_day,
                         "security_risk": r.security_risk, "lat": round(r.lat + rng.normal(0, .18), 4), "lon": round(r.lon + rng.normal(0, .18), 4),
                         "w_raw": (2.6 if metro else 1.0) * (1.2 if i == 0 else 1.0)})
    L = pd.DataFrame(rows)
    L["w"] = L.w_raw / L.groupby("state").w_raw.transform("sum") * L.state.map(STATE_W)
    L["share"] = L.w / L.w.sum()
    L["lga_id"] = [f"LGA{i:03d}" for i in range(1, len(L) + 1)]
    L["base_cssr"] = np.clip(rng.normal(99.25, 0.18, len(L)) - np.where(L.metro, 0, 0.12), 98.6, 99.7).round(3)
    L["base_dcr"] = np.clip(rng.normal(0.52, 0.08, len(L)) + np.where(L.metro, 0.04, 0.08), 0.32, 0.85).round(3)
    L["redundancy"] = np.where(L.metro, rng.uniform(.55, .9, len(L)), rng.uniform(.15, .55, len(L))).round(2)
    return L.drop(columns=["w_raw", "w"])


def sites(L):
    n = np.maximum(16, np.round(N_SITES * L.share.values ** 0.92 / (L.share.values ** 0.92).sum())).astype(int)
    rows = []
    k = 0
    for (_, r), c in zip(L.iterrows(), n):
        gh = r.grid_hours
        for j in range(c):
            k += 1
            p_off = np.clip(0.30 + 0.04 * (11 - gh) + (-0.12 if r.metro else 0.08), 0.05, 0.85)
            u = rng.random()
            cfg = "DG only" if u < p_off * 0.8 else "Solar hybrid" if u < p_off else ("Grid + DG + battery" if rng.random() < .14 else "Grid + DG")
            fiveg = None
            rows.append({"site_id": f"KMN-{k:05d}", "lga_id": r.lga_id, "lga": r.lga, "state": r.state, "power_config": cfg,
                         "towerco": rng.choice(["IHS", "ATC", "Other towerco", "Airtel-owned"], p=[.56, .24, .12, .08]), "cells_4g": int(rng.choice([3, 3, 3, 6], p=[.5, .2, .1, .2])),
                         "has_2g3g": True, "five_g_month": fiveg, "lat": round(r.lat + rng.normal(0, .06), 4), "lon": round(r.lon + rng.normal(0, .06), 4),
                         "solar_conversion_month": str(pd.Period("2025-01", "M") + int(rng.integers(0, 24))) if cfg == "DG only" and rng.random() < .16 else None})
    S = pd.DataFrame(rows)
    # 5G: ~150 sites at Jan 2024, ~400 by Dec 2025, >1,000 added in 2026 (Airtel: 759 integrated Dec 2025 - Aug 2026)
    metro_ids = S.index[S.lga.isin(METRO)].values
    pick = rng.choice(metro_ids, N_5G_SITES_DEC26, replace=False)
    cum = np.interp(np.arange(NM), [0, 11, 23, 31, 35], [150, 260, 420, 1180, N_5G_SITES_DEC26])
    rank = np.arange(N_5G_SITES_DEC26)
    mon = np.searchsorted(cum, rank + 1)
    S.loc[pick, "five_g_month"] = [str(MONTHS[min(int(x), NM - 1)]) for x in mon]
    return S


# ----------------------------------------------------------------------------- network events and daily KPIs
GRID_COLLAPSE = ["2024-02-04", "2024-03-11", "2024-10-14", "2024-10-19", "2024-11-06", "2025-03-18", "2025-09-10", "2026-02-21", "2026-05-09", "2026-10-02"]


def network(L, S, M):
    nl = len(L)
    site_n = S.groupby("lga_id").size().reindex(L.lga_id).values
    dg_share = S.assign(dg=S.power_config.isin(["DG only", "Grid + DG"])).groupby("lga_id").dg.mean().reindex(L.lga_id).values
    diesel = M.diesel_ngn_per_litre.values[DAY_M]
    yr = DAYS.year.values
    mon = DAYS.month.values
    yfac = np.select([yr == 2024, yr == 2025], [1.0, 1.07], 1.16)
    dry = np.where(np.isin(mon, [11, 12, 1, 2, 3]), 1.25, 0.9)
    stress = np.clip((diesel / 1500) ** 3.2, 0.5, 9)
    rainy = np.isin(mon, [7, 8, 9, 10])
    cssr = np.tile(L.base_cssr.values[:, None], (1, ND)) + rng.normal(0, 0.12, (nl, ND))
    dcr = np.tile(L.base_dcr.values[:, None], (1, ND)) + rng.normal(0, 0.05, (nl, ND))
    ev = []
    eid = 0
    routes = {}
    for i, r in L.iterrows():
        routes[r.lga_id] = [f"{r.lga} \u2013 {r.state} ring", f"{r.lga} \u2013 regional backbone"]
    specs = {  # cause: (base daily rate per 22 sites, impact share range, duration days mean)
        "Fibre cut (road works)": (0.062, (.15, .6), 1.5), "Fibre cut (vandalism/theft)": (0.040, (.15, .7), 2.6),
        "Power: diesel stock-out": (0.0045, (.08, .45), 1.6), "Power: grid collapse": (0.0, (.05, .3), 1.2),
        "Site vandalism / battery theft": (0.0035, (.05, .35), 3.2), "Equipment fault": (0.0022, (.04, .2), 1.3),
        "Flooding": (0.0, (.2, .7), 4.5)}
    frag = rng.lognormal(0, .75, nl)  # persistent route / site fragility per LGA (right-of-way disputes, theft hotspots)
    frag = frag / frag.mean()
    for li, r in L.iterrows():
        sc = site_n[li] / 89 * frag[li]
        sec = r.security_risk
        for cause, (base, (a, b), dur) in specs.items():
            if cause.startswith("Fibre"):
                lam = base * sc * (1.45 if (r.metro and "road" in cause) else 1.0) * (sec ** 2 if "vandal" in cause else 1) * yfac * dry
            elif cause == "Power: diesel stock-out":
                lam = base * sc * (0.4 + dg_share[li]) * stress * (12 / max(r.grid_hours, 3)) ** 0.5
            elif cause == "Power: grid collapse":
                lam = np.where(DAYS.isin(pd.to_datetime(GRID_COLLAPSE)), 0.55 * (r.grid_hours / 10), 0.0)
            elif cause == "Site vandalism / battery theft":
                lam = base * sc * sec ** 3 * yfac
            elif cause == "Equipment fault":
                lam = np.full(ND, base * sc)
            else:
                lam = np.where(rainy & (r.state in RIVERINE), 0.0042, 0.0)
            cnt = rng.poisson(np.broadcast_to(lam, (ND,)))
            for d in np.nonzero(cnt)[0]:
                for _ in range(cnt[d]):
                    eid += 1
                    fibre = cause.startswith("Fibre")
                    impacting = (rng.random() > r.redundancy) and (rng.random() < (0.11 if fibre else 0.8))
                    if fibre:
                        hours = float(np.clip(rng.lognormal(np.log(9 if r.metro else 16), .7) * (1.6 if "vandal" in cause else 1) * (sec ** 1.5), 1.5, 240))
                    else:
                        hours = float(np.clip(rng.lognormal(np.log(dur * 24 * (sec if "vandal" in cause else 1)), .55), 2, 400))
                    days = int(np.ceil(hours / 24)) if impacting else 0
                    share = float(rng.uniform(a, b))
                    if impacting:
                        e = min(ND, d + days)
                        cssr[li, d:e] -= share * rng.uniform(2.6, 6.0)
                        dcr[li, d:e] += share * rng.uniform(0.9, 2.5)
                    ev.append({"event_id": f"EV{eid:06d}", "lga_id": r.lga_id, "cause": cause, "start_date": DAYS[d].date().isoformat(),
                               "hours_to_restore": round(hours, 1), "service_impacting": bool(impacting), "impact_days": days,
                               "share_sites_affected": round(share if impacting else share * .15, 3),
                               "route": routes[r.lga_id][int(rng.integers(0, 2))] if fibre else None})
    # chronic congestion: utilisation rises with data demand; metro LGAs cross 90% in 2026 H2 as 4G spectrum runs out
    util = np.zeros((nl, NM))
    gbg = np.linspace(1.0, 1.0 * 1.28 ** 3, NM)
    for li, r in L.iterrows():
        cap = rng.uniform(.50, .64) * (1.0 if r.metro else 1.04)
        upg = rng.integers(6, 24)
        upg2 = upg + rng.integers(9, 18) if not r.metro else 99
        for mi in range(NM):
            u = cap * gbg[mi] / (1 + 0.42 * (mi >= upg)) / (1 + 0.30 * (mi >= upg2)) / (1 + 0.004 * mi * (r.state in FIVE_G_STATES))
            util[li, mi] = u * (1.04 if MONTHS[mi].month == 12 else 1.0) * (1.05 if r.metro else 0.92)
    util = np.clip(util * rng.normal(1, .03, util.shape), .3, 1.02)
    cong = np.clip(util[:, DAY_M] - 0.86, 0, None)
    busy = rng.random((nl, ND)) < 0.40
    dcr += cong * 3.2 * busy
    cssr -= cong * 6.0 * busy
    cssr = np.clip(cssr, 90, 99.9).round(3)
    dcr = np.clip(dcr, 0.15, 6).round(3)
    K = pd.DataFrame({"lga_id": np.repeat(L.lga_id.values, ND), "date": np.tile(DAYS.date, nl).astype(str),
                      "cssr_pct": cssr.ravel(), "dcr_pct": dcr.ravel()})
    K["breach_day"] = (K.cssr_pct < CSSR_MIN) | (K.dcr_pct > DCR_MAX)
    U = pd.DataFrame({"lga_id": np.repeat(L.lga_id.values, NM), "month": np.tile([str(m) for m in MONTHS], nl), "busy_hour_util": util.ravel().round(3)})
    return pd.DataFrame(ev), K, U


def breaches(K):
    """Runs of >= BREACH_DAYS consecutive breach days (over 48 hours) per LGA."""
    out = []
    for lid, g in K.groupby("lga_id", sort=False):
        b = g.breach_day.values
        dates = g.date.values
        i = 0
        n = len(b)
        while i < n:
            if b[i]:
                j = i
                while j < n and b[j]:
                    j += 1
                if j - i >= BREACH_DAYS:
                    seg = g.iloc[i:j]
                    out.append({"lga_id": lid, "start_date": dates[i], "end_date": dates[j - 1], "days": j - i,
                                "min_cssr": seg.cssr_pct.min(), "max_dcr": seg.dcr_pct.max(),
                                "kpi": "Both" if (seg.cssr_pct.min() < CSSR_MIN and seg.dcr_pct.max() > DCR_MAX) else ("CSSR" if seg.cssr_pct.min() < CSSR_MIN else "DCR")})
                i = j
            else:
                i += 1
    B = pd.DataFrame(out)
    B["breach_id"] = [f"BR{i:05d}" for i in range(1, len(B) + 1)]
    B["compensable"] = pd.to_datetime(B.start_date) >= COMP_START
    return B


# ----------------------------------------------------------------------------- customers
SEGMENTS = ["Youth data", "Mass prepaid", "Rural value", "Business & postpaid", "Heavy streamer"]


def customers(L, K, M, N=80000):
    metro = L.metro.values
    li = rng.choice(len(L), N, p=L.share.values)
    urb = metro[li]
    seg = np.where(urb, rng.choice(5, N, p=[.30, .34, .06, .12, .18]), rng.choice(5, N, p=[.18, .34, .36, .05, .07]))
    dev = np.where(seg == 2, rng.choice(3, N, p=[.62, .38, 0]), rng.choice(3, N, p=[.16, .81, .03]))
    multi = rng.random(N) < np.array([.62, .44, .30, .52, .58])[seg]
    existing = rng.random(N) < .66
    join = np.where(existing, -rng.integers(1, 120, N), rng.integers(0, NM, N))
    base_gb = rng.lognormal(np.log(np.array([5.2, 2.9, 1.1, 6.3, 14.5])[seg]), .55)
    base_min = rng.lognormal(np.log(np.array([70, 110, 85, 240, 55])[seg]), .5)
    sens = np.clip(rng.normal(np.array([1.1, 1.0, 1.5, .45, .8])[seg], .25), .1, 2.5)
    nin_unverified = rng.random(N) < .094  # Airtel: 4.9m unverified customers in mid-2024
    C = pd.DataFrame({"customer_id": [f"C{i:06d}" for i in range(1, N + 1)], "lga_id": L.lga_id.values[li], "segment": np.array(SEGMENTS)[seg],
                      "device": np.array(["Feature phone", "4G smartphone", "5G smartphone"])[dev], "dual_sim": multi,
                      "join_month_index": join, "price_sensitivity": sens.round(2)})
    # monthly LGA breach days
    Km = K.assign(m=pd.to_datetime(K.date).dt.to_period("M").astype(str)).groupby(["lga_id", "m"]).breach_day.sum().unstack()
    bd = Km.reindex(index=L.lga_id, columns=[str(m) for m in MONTHS]).values[li]  # N x NM
    pgb = M.price_per_gb_raw.values
    pmin = M.price_per_min_raw.values
    growth = 1.0 * 1.26 ** (np.arange(NM) / 12)
    active = np.zeros(N, bool)
    churned = np.zeros(N, bool)
    decline = np.zeros(N, int)
    reason = np.full(N, "", object)
    last_comp = np.full(N, -99)
    dep_open = np.zeros(N, bool)
    rows, comp_rows, dep_rows = [], [], []
    recs = np.zeros(N)
    for mi in range(NM):
        month = str(MONTHS[mi])
        newly = (join == mi) | ((mi == 0) & (join < 0))
        active = (active | newly) & ~churned
        # 5G upgrades in 5G states
        up = active & (dev == 1) & np.isin(L.state.values[li], FIVE_G_STATES) & (rng.random(N) < .0065)
        dev[up] = 2
        tenure = mi - join
        b = np.nan_to_num(bd[:, mi])
        # ---- experience events
        p_comp = .0046 + .0011 * b + np.where(dev == 0, -.001, 0) + np.where(seg == 3, .002, 0)
        dep_event = active & (rng.random(N) < np.where(dev > 0, .0006, .00015) * (1.35 if mi >= 13 else 1.0))
        p_comp = np.where(dep_event, .55, p_comp)
        comp = active & (rng.random(N) < p_comp)
        # ---- churn hazard
        h = .0135 * np.where(tenure < 6, 1.9, np.where(tenure < 18, 1.2, .8)) * np.where(multi, 1.55, .85)
        h *= 1 + .06 * b
        h *= np.where(mi - last_comp <= 3, 1.9, 1.0) * np.where(dep_open, 2.4, 1.0)
        h *= np.where((mi >= 13) & (mi <= 16), 1 + .55 * sens, 1.0)
        h *= np.array([1.15, 1.0, 1.2, .45, 1.05])[seg]
        start = active & (decline == 0) & (rng.random(N) < h)
        # NIN-SIM barring: Feb-Apr 2024 forced disconnects of unverified lines
        nin = active & nin_unverified & (mi in (1, 2, 3)) & (rng.random(N) < .45)
        churned |= nin
        reason[nin] = "NIN-SIM barred"
        active &= ~nin
        for_reason = start & (reason == "")
        rr = np.where(dep_open, "Data depletion / billing", np.where(mi - last_comp <= 3, "Poor service / complaint",
             np.where(b >= 3, "Network quality", np.where((mi >= 13) & (mi <= 16) & (sens > 1.1), "Price after tariff change",
             np.where(multi, "Moved spend to other SIM", "Inactive / lost device")))))
        reason[for_reason] = rr[for_reason]
        decline[start] = rng.choice([3, 2, 1], int(start.sum()), p=[.38, .3, .32])
        # ---- usage and spend
        dfac = np.where(decline == 3, rng.uniform(.55, 1.05, N), np.where(decline == 2, rng.uniform(.3, .9, N), np.where(decline == 1, rng.uniform(.05, .6, N), 1.0)))
        dfac = np.where((decline == 0) & (rng.random(N) < .07), rng.uniform(.25, .7, N), dfac)  # temporary dips (travel, cash-flow)
        price_eff = np.where(mi >= 13, 1 - .09 * sens, 1.0)
        gb = np.where(dev == 0, .12, base_gb * growth[mi] * (1.35 if False else 1) * np.where(dev == 2, 1.55, 1.0)) * price_eff * dfac * rng.lognormal(0, .28, N)
        mins = base_min * (1 - .012 * mi / 12) * price_eff * dfac * rng.lognormal(0, .25, N)
        wallet = np.where(multi & (b >= 3), .85, 1.0)
        spend = (gb * pgb[mi] + mins * pmin[mi] + 95) * wallet
        lend = np.where(rng.random(N) < np.array([.34, .38, .30, .06, .22])[seg], spend * .09, 0) * (0 if mi in (27, 28, 29, 30) else 1)
        recs = np.where(active, np.clip(np.round(spend / np.array([900, 700, 450, 4000, 1800])[seg] * rng.uniform(.7, 1.3, N)), 0, 40), 0)
        a = active.copy()
        rows.append(pd.DataFrame({"customer_id": C.customer_id.values[a], "month": month, "data_gb": gb[a].round(3), "voice_min": mins[a].round(1),
                                  "spend_ngn": spend[a].round(0), "lending_fee_ngn": lend[a].round(0), "recharges": recs[a].astype(int),
                                  "lga_breach_days": b[a].astype(int), "complaints": comp[a].astype(int), "device": np.array(["Feature phone", "4G smartphone", "5G smartphone"])[dev[a]],
                                  "declining": decline[a] > 0}))
        # complaints table
        cat_p = np.array([.40, .25, .10, .09, .04, .035, .04, .045])
        cats = np.array(["Poor voice / no signal", "Poor data / slow internet", "Call drops", "Billing & charges", "VAS / unsolicited subscription", "SIM / NIN issues", "Porting & other", "Data depletion"])
        ci = np.nonzero(comp)[0]
        for i in ci:
            cat = "Data depletion" if dep_event[i] else (rng.choice(["Poor voice / no signal", "Poor data / slow internet"]) if b[i] >= 3 and rng.random() < .6 else rng.choice(cats, p=cat_p))
            res_days = float(np.clip(rng.lognormal(np.log(2.2 if cat != "Data depletion" else 4.8), .8), .1, 60))
            comp_rows.append({"customer_id": C.customer_id.values[i], "lga_id": C.lga_id.values[i], "month": month, "category": cat,
                              "channel": rng.choice(["Call centre", "Social media", "Retail shop", "NCC 622 escalation", "App / USSD"], p=[.44, .22, .14, .06, .14]),
                              "resolution_days": round(res_days, 1), "resolved": bool(rng.random() < .975)})
        last_comp[comp] = mi
        # data depletion records: billed vs metered
        for i in np.nonzero(dep_event)[0]:
            cause = rng.choice(["Background / auto-play usage", "Bundle auto-renewal", "VAS deduction", "Rating error"], p=[.60, .18, .14, .08])
            met = max(.2, gb[i])
            billed = met * (1.0 + (rng.uniform(.0, .06) if cause == "Background / auto-play usage" else rng.uniform(.18, .9)))
            dep_rows.append({"customer_id": C.customer_id.values[i], "month": month, "metered_gb": round(met, 3), "billed_gb": round(billed, 3),
                             "root_cause": cause, "refund_ngn": round((billed - met) * pgb[mi], 0) if cause != "Background / auto-play usage" else 0.0})
        dep_open = np.where(dep_event & (rng.random(N) < .45), True, np.where(rng.random(N) < .5, False, dep_open))
        # decline -> churn
        fin = decline == 1
        churned |= fin & active
        active &= ~fin
        decline = np.where(decline > 0, decline - 1, 0)
        rows[-1]["churn_next"] = False
    P = pd.concat(rows, ignore_index=True)
    C["churned"] = churned
    C["churn_reason"] = reason
    C["device_final"] = np.array(["Feature phone", "4G smartphone", "5G smartphone"])[dev]
    return C, P, pd.DataFrame(comp_rows), pd.DataFrame(dep_rows)


# ----------------------------------------------------------------------------- energy
def energy(S, M):
    rows = []
    diesel = M.diesel_ngn_per_litre.values
    grid_t = M.grid_tariff_ngn_kwh.values
    L = pd.read_csv(RAW / "lgas.csv").set_index("lga_id")
    gh = L.grid_hours.reindex(S.lga_id).values
    for mi, m in enumerate(MONTHS):
        conv = S.solar_conversion_month.notna() & (S.solar_conversion_month <= str(m))
        cfg = np.where(conv, "Solar hybrid", S.power_config.values)
        load_kw = 2.6 + .35 * S.cells_4g.values / 3 + np.where(S.five_g_month.notna() & (S.five_g_month <= str(m)), 1.1, 0)
        hrs = 24 * 30.4
        grid_share = np.select([cfg == "DG only", cfg == "Solar hybrid"], [0, 0], np.clip(gh / 24 * rng.normal(1, .08, len(S)), .05, .8))
        solar_share = np.where(cfg == "Solar hybrid", rng.uniform(.52, .68, len(S)), 0)
        batt = np.where(cfg == "Grid + DG + battery", .12, 0)
        dg_share = np.clip(1 - grid_share - solar_share - batt, 0, 1)
        kwh = load_kw * hrs
        litres = kwh * dg_share / 3.0 * rng.normal(1, .05, len(S))
        rows.append(pd.DataFrame({"site_id": S.site_id, "month": str(m), "power_config": cfg, "load_kwh": kwh.round(0), "diesel_litres": litres.round(0),
                                  "grid_kwh": (kwh * grid_share).round(0), "solar_kwh": (kwh * solar_share).round(0),
                                  "energy_cost_ngn": (litres * diesel[mi] * 1.06 + kwh * grid_share * grid_t[mi]).round(0)}))
    return pd.concat(rows, ignore_index=True)


# ----------------------------------------------------------------------------- fraud
def fraud(n_lines=40000, n_box=760):
    N = n_lines + n_box
    box = np.zeros(N, bool)
    box[:n_box] = True
    rng.shuffle(box)
    f = pd.DataFrame({"line_id": [f"L{i:06d}" for i in range(N)]})
    heavy = (~box) & (rng.random(N) < .018)  # legitimate heavy callers: call centres, sales agents, POS operators
    f["out_calls_day"] = np.where(box, rng.lognormal(np.log(170), .6, N), np.where(heavy, rng.lognormal(np.log(120), .6, N), rng.lognormal(np.log(9), .7, N))).round(1)
    f["distinct_callees_day"] = np.where(box, f.out_calls_day * rng.uniform(.5, .95, N), f.out_calls_day * rng.uniform(.2, .8, N)).round(1)
    f["incoming_ratio"] = np.where(box, rng.beta(1.2, 14, N), np.where(heavy, rng.beta(1.5, 9, N), rng.beta(5, 5, N))).round(3)
    f["sms_ratio"] = np.where(box, rng.beta(1, 35, N), np.where(heavy, rng.beta(1, 20, N), rng.beta(2, 6, N))).round(3)
    f["cell_changes_day"] = np.where(box, rng.poisson(1.2, N), np.where(heavy, rng.poisson(1.5, N), rng.poisson(6, N)))
    f["night_share"] = np.where(box, rng.beta(4, 7, N), rng.beta(2, 12, N)).round(3)
    f["avg_call_sec"] = np.where(box, rng.normal(140, 55, N), rng.lognormal(np.log(95), .6, N)).clip(5).round(0)
    f["imei_changes_30d"] = np.where(box, rng.poisson(1.1, N), rng.poisson(.12, N))
    f["data_mb_day"] = np.where(box, rng.exponential(25, N), rng.lognormal(np.log(280), 1.2, N)).round(1)
    f["is_simbox_truth"] = box
    # monthly fraud stats
    rows = []
    for mi, m in enumerate(MONTHS):
        caught = int(rng.poisson(160 + 60 * (mi >= 20) + 90 * (mi >= 32)))  # call-masking resurgence flagged Sept 2026
        mins_diverted = caught * rng.uniform(9000, 13000)
        rows.append({"month": str(m), "simbox_lines_caught": caught, "diverted_minutes": round(mins_diverted),
                     "leakage_ngn": round(mins_diverted * rng.uniform(70, 90) * (1.5 if mi >= 32 else 1.0)),
                     "sim_swap_alerts": int(rng.poisson(5200 + 2600 * (mi >= 27))), "sim_swap_confirmed_fraud": int(rng.poisson(310 - 90 * (mi >= 27))),
                     "recovered_ngn": 0})
    F = pd.DataFrame(rows)
    F["recovered_ngn"] = (F.leakage_ngn * np.clip(np.linspace(.32, .58, NM) + rng.normal(0, .03, NM), .2, .7)).round(0)
    return f, F


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    M = macro(); M.to_csv(RAW / "macro_monthly.csv", index=False)
    L = lgas(); L.to_csv(RAW / "lgas.csv", index=False)
    S = sites(L); S.to_csv(RAW / "sites.csv", index=False)
    E, K, U = network(L, S, M)
    E.to_csv(RAW / "network_events.csv.gz", index=False); K.to_csv(RAW / "lga_daily_kpi.csv.gz", index=False); U.to_csv(RAW / "lga_month_utilisation.csv", index=False)
    B = breaches(K); B.to_csv(RAW / "qos_breaches.csv", index=False)
    C, P, CP, DP = customers(L, K, M)
    raw = P.groupby("month").spend_ngn.mean()
    fac = (M.set_index("month").arpu_target / raw).reindex(P.month).values
    P["spend_ngn"] = (P.spend_ngn * fac).round(0); P["lending_fee_ngn"] = (P.lending_fee_ngn * fac).round(0)
    C.to_csv(RAW / "customers.csv.gz", index=False); P.to_csv(RAW / "customer_month.csv.gz", index=False)
    CP.to_csv(RAW / "complaints.csv.gz", index=False); DP.to_csv(RAW / "data_depletion_cases.csv", index=False)
    EN = energy(S, M); EN.to_csv(RAW / "site_month_energy.csv.gz", index=False)
    fl, F = fraud(); fl.to_csv(RAW / "line_call_profiles.csv.gz", index=False); F.to_csv(RAW / "fraud_monthly.csv", index=False)
    print(json.dumps({"lgas": len(L), "sites": len(S), "events": len(E), "impacting": int(E.service_impacting.sum()), "breaches": len(B),
                      "compensable": int(B.compensable.sum()), "customers": len(C), "cust_months": len(P), "complaints": len(CP), "depletion": len(DP)}))


if __name__ == "__main__":
    main()
