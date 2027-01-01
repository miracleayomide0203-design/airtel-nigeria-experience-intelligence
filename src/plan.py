"""Naira at risk per LGA (2026), fix catalogue, budget optimiser and scenarios."""
import json
import numpy as np
import pandas as pd
from config import PROC, MODELS, CARE_COST_PER_COMPLAINT

BUDGET = 60e9  # ~one quarter of Airtel Nigeria H1 FY27 capex ($177m) in naira
FWD_DIESEL = 1850.0


def run(o, r):
    F, B, E, U, L, S, CP, EN = o["F"], o["B"], o["E"], o["U"], o["L"], o["S"], o["CP"], o["EN"]
    sc = r["scores"]
    w_dec = o["w"].iloc[-1]
    B26 = B[B.month.str[:4] == "2026"]; E26 = E[E.month.str[:4] == "2026"]
    lg = L.set_index("lga_id")[["lga", "state", "zone", "metro", "security_risk", "redundancy"]].copy()
    for g in ["Fibre", "Power", "Vandalism", "Congestion", "Other"]:
        x = B26[B26.cause_group == g]
        lg[f"qos_{g}"] = (x.groupby("lga_id").credit_ngn.sum() + x.groupby("lga_id").fine_exposure_ngn.sum()).reindex(lg.index).fillna(0)
    E26 = E26.assign(cg=E26.cause.map(lambda c: "Fibre" if c.startswith("Fibre") else "Power" if c.startswith("Power") else "Vandalism" if "vandal" in c.lower() else "Other"))
    for g in ["Fibre", "Power", "Vandalism", "Other"]:
        lg[f"out_{g}"] = E26[E26.cg == g].groupby("lga_id").revenue_lost_ngn.sum().reindex(lg.index).fillna(0)
    lg["credits"] = B26.groupby("lga_id").credit_ngn.sum().reindex(lg.index).fillna(0)
    lg["fines"] = B26.groupby("lga_id").fine_exposure_ngn.sum().reindex(lg.index).fillna(0)
    lg["breaches"] = B26.groupby("lga_id").size().reindex(lg.index).fillna(0)
    lg["breach_days"] = B26.groupby("lga_id").days.sum().reindex(lg.index).fillna(0)
    lg["compensated_subs"] = B26.groupby("lga_id").affected_subs.sum().reindex(lg.index).fillna(0)
    lg["outage_loss"] = E26.groupby("lga_id").revenue_lost_ngn.sum().reindex(lg.index).fillna(0)
    lg["fibre_cuts"] = E26[E26.cg == "Fibre"].groupby("lga_id").size().reindex(lg.index).fillna(0)
    cp26 = CP[CP.month.str[:4] == "2026"]
    lg["complaints"] = cp26.groupby("lga_id").w.sum().reindex(lg.index).fillna(0)
    lg["care_cost"] = lg.complaints * CARE_COST_PER_COMPLAINT
    sc = sc.assign(var_w=sc.value_at_risk_12m * w_dec)
    for dv, col in [("Network quality", "churn_network"), ("Data depletion / billing", "churn_billing"), ("Poor service / complaint", "churn_service"),
                    ("Price after tariff change", "churn_price"), ("Moved spend to other SIM", "churn_wallet"), ("Inactive / lost device", "churn_inactive")]:
        lg[col] = sc[sc.driver == dv].groupby("lga_id").var_w.sum().reindex(lg.index).fillna(0)
    lg["churn_value"] = lg[[c for c in lg.columns if c.startswith("churn_")]].sum(axis=1)
    lg["subs"] = (o["P"][o["P"].month == "2026-12"].groupby("lga_id").w.sum()).reindex(lg.index).fillna(0)
    lg["at_risk"] = lg.credits + lg.fines + lg.outage_loss + lg.care_cost + lg.churn_value
    lg["experience_loss"] = lg.credits + lg.fines + lg.outage_loss + lg.care_cost + lg.churn_network + lg.churn_service + lg.churn_billing
    lg["at_risk_per_sub"] = lg.at_risk / lg.subs.clip(lower=1)
    U26 = U[U.month == "2026-12"].set_index("lga_id")
    lg["util_dec"] = U26.busy_hour_util.reindex(lg.index)
    lg["congested_cells"] = U26.congested_cells.reindex(lg.index).fillna(0)
    lg["sites"] = S.groupby("lga_id").size().reindex(lg.index).fillna(0)
    lg["cells"] = S.groupby("lga_id").cells_4g.sum().reindex(lg.index).fillna(0)
    # network-quality churn allocated to causes by the LGA's 2026 QoS loss mix
    net = lg[["qos_Fibre", "qos_Power", "qos_Vandalism", "qos_Congestion"]].add(lg[["out_Fibre", "out_Power", "out_Vandalism"]].rename(columns=lambda c: c.replace("out_", "qos_")), fill_value=0)
    share = net.div(net.sum(axis=1).replace(0, np.nan), axis=0).fillna(.25)
    nchurn = lg.churn_network + lg.churn_service
    loss = {g: net[f"qos_{g}"] + nchurn * share[f"qos_{g}"] for g in ["Fibre", "Power", "Vandalism", "Congestion"]}
    # ---- fix catalogue
    EN26 = EN[EN.month.str[:4] == "2026"].merge(S[["site_id", "lga_id"]], on="site_id")
    dg = EN26[EN26.month == "2026-12"]
    dg_sites = dg[dg.power_config == "DG only"].groupby("lga_id").size().reindex(lg.index).fillna(0)
    dg_litres = EN26[EN26.site_id.isin(dg[dg.power_config == "DG only"].site_id)].groupby("lga_id").diesel_litres.sum().reindex(lg.index).fillna(0)
    fx = []
    for lid, x in lg.iterrows():
        if loss["Fibre"][lid] > 0:
            fx.append({"lga_id": lid, "fix": "Fibre route diversity", "cost": 120e6 + 2.2e6 * x.sites, "benefit": .62 * loss["Fibre"][lid]})
        if dg_sites[lid] > 0:
            n = dg_sites[lid]
            fx.append({"lga_id": lid, "fix": "Solar hybrid + lithium", "cost": 24e6 * n, "benefit": .6 * loss["Power"][lid] + dg_litres[lid] * .55 * FWD_DIESEL})
        if x.security_risk >= 1.3 and loss["Vandalism"][lid] > 0:
            fx.append({"lga_id": lid, "fix": "Site security upgrade", "cost": 3.8e6 * x.sites, "benefit": .45 * loss["Vandalism"][lid]})
        if x.congested_cells >= 3:
            data_rev = x.subs * 12 * F.rev_data.iloc[-12:].sum() / F.subs.iloc[-1] / 12
            fx.append({"lga_id": lid, "fix": "Capacity (carrier add / small cells)", "cost": 4.5e6 * x.congested_cells,
                       "benefit": .7 * loss["Congestion"][lid] + data_rev * .10 * x.congested_cells / max(x.cells, 1)})
    fx = pd.DataFrame(fx)
    dep_churn = lg.churn_billing.sum()
    top = sc[sc.p_churn >= sc.p_churn.quantile(.9)]
    fx = pd.concat([fx, pd.DataFrame([
        {"lga_id": "ALL", "fix": "Billing transparency (usage alerts, renewal opt-in)", "cost": 0.45e9, "benefit": .5 * dep_churn + .3 * lg.churn_service.sum() + .4 * cp26[cp26.category == "Data depletion"].w.sum() * CARE_COST_PER_COMPLAINT + 0.0},
        {"lga_id": "ALL", "fix": "Churn save-offers (top 10% scores)", "cost": len(top) * w_dec * 350 * .4, "benefit": .25 * top.var_w.sum()}])], ignore_index=True)
    fx["benefit"] = fx.benefit.round(0); fx["cost"] = fx.cost.round(0)
    fx = fx[fx.benefit > 0]
    fx["payback_months"] = (fx.cost / (fx.benefit / 12)).round(1)
    fx["roi"] = (fx.benefit / fx.cost).round(3)
    fx = fx.join(lg[["lga", "state"]], on="lga_id")
    fx["lga"] = fx.lga.fillna("All LGAs"); fx["state"] = fx.state.fillna("National")
    fx = fx.sort_values("payback_months").reset_index(drop=True)
    # greedy by payback, with a delivery cap per programme (no single fix type takes more than 45% of the budget)
    spent, by_type, sel_flag = 0.0, {}, []
    for r_ in fx.itertuples():
        ok = spent + r_.cost <= BUDGET and by_type.get(r_.fix, 0) + r_.cost <= .45 * BUDGET and r_.payback_months <= 48
        sel_flag.append(ok)
        if ok:
            spent += r_.cost; by_type[r_.fix] = by_type.get(r_.fix, 0) + r_.cost
    fx["selected"] = sel_flag
    fx["cum_cost"] = np.where(fx.selected, fx.cost, 0).cumsum()
    sel = fx[fx.selected].copy()
    q = np.clip((sel.cum_cost / BUDGET * 4).astype(int), 0, 3)
    sel["quarter"] = [["Q1 2027", "Q2 2027", "Q3 2027", "Q4 2027"][i] for i in q]
    fx = fx.merge(sel[["fix", "lga_id", "quarter"]], on=["fix", "lga_id"], how="left")
    # quarterly ramp: fix delivers benefit from the quarter after it lands
    qs = ["Q1 2027", "Q2 2027", "Q3 2027", "Q4 2027"]
    ramp = []
    for i, qq in enumerate(qs):
        live = sel[sel.quarter.isin(qs[:i])]
        ramp.append({"quarter": qq, "spend": float(sel[sel.quarter == qq].cost.sum()), "protected": float(live.benefit.sum() / 4 + sel[sel.quarter == qq].benefit.sum() / 8)})
    # ---- scenarios (annual EBITDA effect vs 2026 run-rate)
    F26 = F[F.index.str[:4] == "2026"]
    dsl = (F26.diesel_l * F26.diesel_price * 1.06).sum()
    lend_q1 = F26.loc["2026-01":"2026-03", "lending_fee_ngn"].mean()
    scen = [
        {"scenario": "Diesel +20%", "ebitda_ngn": -.2 * dsl},
        {"scenario": "Diesel spike repeats (2 months at \u20a63,000/L)", "ebitda_ngn": -float(((3000 - F26.diesel_price.mean()) * F26.diesel_l.mean() * 1.06) * 2 + F26.loc["2026-04":"2026-05", "credits"].sum() - 2 * F26.credits.median())},
        {"scenario": "Airtime-lending pause (4 months)", "ebitda_ngn": -float(4 * lend_q1 * .85)},
        {"scenario": "Compensation rules tightened (credits x2)", "ebitda_ngn": -float(F26.credits.sum())},
        {"scenario": "Fix-first plan delivered (full-year effect)", "ebitda_ngn": float(sel.benefit.sum())},
    ]
    lg = lg.reset_index()
    lg.to_csv(PROC / "lga_naira_at_risk_2026.csv", index=False)
    fx.to_csv(PROC / "fix_catalogue.csv", index=False)
    out = {"budget": BUDGET, "selected_fixes": int(len(sel)), "selected_cost": float(sel.cost.sum()), "selected_benefit": float(sel.benefit.sum()),
           "payback_months": round(float(sel.cost.sum() / (sel.benefit.sum() / 12)), 1), "lgas_covered": int(sel[sel.lga_id != "ALL"].lga_id.nunique()),
           "at_risk_total": float(lg.at_risk.sum()), "ramp": ramp, "scenarios": scen,
           "spend_by_fix": sel.groupby("fix").cost.sum().sort_values(ascending=False).to_dict()}
    json.dump(out, open(PROC / "plan.json", "w"), indent=1)
    return dict(lga=lg, fx=fx, plan=out)


if __name__ == "__main__":
    import analytics, models
    o = analytics.run(); r = models.run(o); p = run(o, r)
    pl = p["plan"]
    print({k: v for k, v in pl.items() if k not in ("ramp",)})
    print(p["lga"].sort_values("at_risk", ascending=False)[["lga", "state", "at_risk", "credits", "outage_loss", "churn_value", "breaches"]].head(12).to_string())
    print(p["fx"].groupby("fix").agg(n=("cost", "size"), cost=("cost", "sum"), ben=("benefit", "sum"), pb=("payback_months", "median"), sel=("selected", "sum")))
