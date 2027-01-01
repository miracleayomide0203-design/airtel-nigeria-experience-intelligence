"""Models: churn (60-day silent churn), QoS breach early warning, SIM-box detection, data-depletion audit, price elasticity."""
import json
import pickle
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, IsolationForest
from sklearn.metrics import roc_auc_score, average_precision_score
from config import RAW, PROC, MODELS, MONTHS, CSSR_MIN, DCR_MAX

MS = [str(m) for m in MONTHS]
OFFERS = {"Network quality": "Priority fix notice + goodwill data", "Price after tariff change": "Affordable micro-bundle",
          "Moved spend to other SIM": "Loyalty data bonus", "Data depletion / billing": "Usage audit + refund",
          "Poor service / complaint": "Care call-back", "Inactive / lost device": "SIM replacement reminder"}


def _wide(P, col):
    return P.pivot_table(index="customer_id", columns="month", values=col, aggfunc="sum").reindex(columns=MS)


def churn(P, C, DP):
    sp, gb, rc, bd, cp = (_wide(P, c) for c in ["spend_ngn", "data_gb", "recharges", "lga_breach_days", "complaints"])
    ids = sp.index
    Cx = C.set_index("customer_id").reindex(ids)
    dep = DP.assign(v=1).pivot_table(index="customer_id", columns="month", values="v", aggfunc="sum").reindex(index=ids, columns=MS).fillna(0)
    act = sp.notna().values
    last = np.where(act.any(1), act.shape[1] - 1 - np.argmax(act[:, ::-1], 1), -1)
    first = np.argmax(act, 1)
    S, G, R, BD, CPn, DPn = (x.fillna(0).values for x in [sp, gb, rc, bd, cp, dep])
    seg = pd.get_dummies(Cx.segment).astype(int)
    dev = P.pivot_table(index="customer_id", columns="month", values="device", aggfunc="first").reindex(index=ids, columns=MS)

    def snap(t):
        a = act[:, t] & (t >= 3)
        m3 = S[:, t - 3:t].mean(1) + 1
        f = pd.DataFrame({"spend": S[:, t], "spend_ratio_3m": S[:, t] / m3, "spend_trend": (S[:, t] - S[:, t - 1]) / (S[:, t - 1] + 1),
                          "gb": G[:, t], "gb_ratio_3m": G[:, t] / (G[:, t - 3:t].mean(1) + .01), "recharges": R[:, t],
                          "recharge_ratio": R[:, t] / (R[:, t - 3:t].mean(1) + .5), "breach_days_3m": BD[:, t - 2:t + 1].sum(1),
                          "complaints_3m": CPn[:, t - 2:t + 1].sum(1), "depletion_3m": DPn[:, t - 2:t + 1].sum(1),
                          "tenure_m": t - np.maximum(Cx.join_month_index.values, -60), "dual_sim": Cx.dual_sim.astype(int).values,
                          "smartphone": (dev.iloc[:, t] != "Feature phone").astype(int).values}, index=ids)
        f = pd.concat([f, seg], axis=1)
        y = (last <= t + 2) & (last < len(MS) - 1)
        return f[a], y[a]

    tr = [snap(t) for t in range(12, 31, 2)]
    Xtr = pd.concat([x for x, _ in tr]); ytr = np.concatenate([y for _, y in tr])
    Xte, yte = snap(MS.index("2026-09"))
    m = HistGradientBoostingClassifier(max_iter=300, learning_rate=.06, max_leaf_nodes=31, l2_regularization=1.0, random_state=27).fit(Xtr, ytr)
    p = m.predict_proba(Xte)[:, 1]
    auc = roc_auc_score(yte, p); ap = average_precision_score(yte, p)
    q = np.quantile(p, .9)
    lift = yte[p >= q].mean() / yte.mean()
    top_capture = yte[p >= q].sum() / yte.sum()
    # score current base (Dec 2026 -> churn Jan-Feb 2027)
    Xs, _ = snap(len(MS) - 1)
    ps = m.predict_proba(Xs)[:, 1]
    sc = Xs[["spend", "breach_days_3m", "complaints_3m", "depletion_3m", "dual_sim", "spend_ratio_3m"]].copy()
    sc["p_churn"] = ps
    sc = sc.join(Cx[["lga_id", "segment", "churn_reason"]])

    def driver(r):
        if r.depletion_3m > 0: return "Data depletion / billing"
        if r.complaints_3m > 0: return "Poor service / complaint"
        if r.breach_days_3m >= 3: return "Network quality"
        if r.segment in ("Rural value", "Mass prepaid") and r.spend_ratio_3m < .8: return "Price after tariff change"
        if r.dual_sim: return "Moved spend to other SIM"
        return "Inactive / lost device"
    sc["driver"] = sc.apply(driver, axis=1)
    sc["value_at_risk_12m"] = sc.p_churn * sc.spend * 12 * .52
    sc["offer"] = sc.driver.map(OFFERS)
    sc.index.name = "customer_id"
    imp = _perm_importance(m, Xte, yte)
    pickle.dump(m, open(MODELS / "churn_hgb.pkl", "wb"))
    met = {"auc": round(auc, 4), "avg_precision": round(ap, 4), "top_decile_lift": round(lift, 2), "top_decile_capture": round(top_capture, 4),
           "base_rate": round(float(yte.mean()), 4), "train_rows": int(len(Xtr)), "test_rows": int(len(Xte)), "test_snapshot": "2026-09",
           "score_snapshot": "2026-12", "importance": imp}
    return sc.reset_index(), met


def _perm_importance(m, X, y, n=6000):
    rs = np.random.default_rng(1)
    idx = rs.choice(len(X), min(n, len(X)), replace=False)
    Xs, ys = X.iloc[idx].copy(), y[idx]
    base = roc_auc_score(ys, m.predict_proba(Xs)[:, 1])
    out = {}
    for c in ["spend_ratio_3m", "recharge_ratio", "gb_ratio_3m", "spend_trend", "breach_days_3m", "complaints_3m", "depletion_3m", "tenure_m", "dual_sim", "spend"]:
        Xp = Xs.copy(); Xp[c] = rs.permutation(Xp[c].values)
        out[c] = round(base - roc_auc_score(ys, m.predict_proba(Xp)[:, 1]), 4)
    return dict(sorted(out.items(), key=lambda kv: -kv[1]))


def breach_warning(K, B, L, U, M):
    K = K.copy(); K["date"] = pd.to_datetime(K.date)
    Lx = L.set_index("lga_id")
    starts = B.assign(d=pd.to_datetime(B.start_date))
    weeks = pd.date_range("2024-02-05", "2026-12-28", freq="7D")
    rows = []
    cs = K.pivot(index="date", columns="lga_id", values="cssr_pct"); dc = K.pivot(index="date", columns="lga_id", values="dcr_pct")
    br = K.pivot(index="date", columns="lga_id", values="breach_day").astype(int)
    util = U.pivot(index="month", columns="lga_id", values="busy_hour_util")
    diesel = M.set_index("month").diesel_ngn_per_litre
    E = pd.read_csv(RAW / "network_events.csv.gz"); E["s"] = pd.to_datetime(E.start_date); E["e"] = E.s + pd.to_timedelta(E.impact_days, "D")
    for wk in weeks:
        h7 = slice(wk - pd.Timedelta(days=7), wk - pd.Timedelta(days=1)); h28 = slice(wk - pd.Timedelta(days=28), wk - pd.Timedelta(days=1))
        mo = str((wk - pd.Timedelta(days=1)).to_period("M"))
        f = pd.DataFrame({"cssr_mean7": cs.loc[h7].mean(), "cssr_min7": cs.loc[h7].min(), "dcr_max7": dc.loc[h7].max(), "dcr_mean7": dc.loc[h7].mean(),
                          "breach7": br.loc[h7].sum(), "breach28": br.loc[h28].sum(), "last_day_breach": br.loc[wk - pd.Timedelta(days=1)],
                          "util": util.loc[mo], "diesel": diesel[mo], "breach180": br.loc[slice(wk - pd.Timedelta(days=180), wk - pd.Timedelta(days=1))].sum()})
        ev = E[(E.s < wk) & (E.s >= wk - pd.Timedelta(days=28))]
        f["events_open"] = E[(E.s < wk) & (E.e > wk) & E.service_impacting].groupby("lga_id").size().reindex(f.index).fillna(0)
        f["fibre_cuts28"] = ev[ev.cause.str.startswith("Fibre")].groupby("lga_id").size().reindex(f.index).fillna(0)
        f["power_events28"] = ev[ev.cause.str.startswith("Power") | ev.cause.str.contains("vandal")].groupby("lga_id").size().reindex(f.index).fillna(0)
        f["week"] = wk
        nxt = starts[(starts.d >= wk) & (starts.d < wk + pd.Timedelta(days=7))].lga_id.unique()
        f["y"] = f.index.isin(nxt)
        rows.append(f)
    W = pd.concat(rows).reset_index().rename(columns={"index": "lga_id"})
    W = W.join(Lx[["security_risk", "redundancy", "grid_hours", "metro"]], on="lga_id")
    W["metro"] = W.metro.astype(int)
    W["month_num"] = W.week.dt.month
    feats = ["breach180", "events_open", "fibre_cuts28", "power_events28", "cssr_mean7", "cssr_min7", "dcr_max7", "dcr_mean7", "breach7", "breach28", "last_day_breach", "util", "diesel", "security_risk", "redundancy", "grid_hours", "metro", "month_num"]
    tr = W[(W.week < "2026-07-01")]; te = W[(W.week >= "2026-07-01") & (W.week < "2026-12-28")]
    m = HistGradientBoostingClassifier(max_iter=250, learning_rate=.05, random_state=27).fit(tr[feats], tr.y)
    p = m.predict_proba(te[feats])[:, 1]
    auc = roc_auc_score(te.y, p)
    te = te.assign(p=p)
    top = te.sort_values("p", ascending=False).groupby("week").head(10)
    prec10 = top.y.mean()
    recall10 = top.y.sum() / te.y.sum()
    last = W[W.week == W.week.max()].copy()
    last["p_breach_next7"] = m.predict_proba(last[feats])[:, 1]
    last = last.join(Lx[["lga", "state"]], on="lga_id").sort_values("p_breach_next7", ascending=False)
    pickle.dump(m, open(MODELS / "breach_warning_hgb.pkl", "wb"))
    met = {"auc": round(auc, 4), "precision_top10_per_week": round(float(prec10), 4), "recall_top10": round(float(recall10), 4),
           "base_rate": round(float(te.y.mean()), 4), "train_rows": int(len(tr)), "test_rows": int(len(te)), "scored_week": str(W.week.max().date())}
    return last, met


def simbox(LP):
    feats = ["out_calls_day", "distinct_callees_day", "incoming_ratio", "sms_ratio", "cell_changes_day", "night_share", "avg_call_sec", "imei_changes_30d", "data_mb_day"]
    X = LP[feats].copy()
    for c in ["out_calls_day", "distinct_callees_day", "data_mb_day"]:
        X[c] = np.log1p(X[c])
    iso = IsolationForest(n_estimators=300, contamination=.02, random_state=27).fit(X)
    s = -iso.score_samples(X)
    LP = LP.assign(anomaly=s)
    k = int(LP.is_simbox_truth.sum())
    top = LP.nlargest(k, "anomaly")
    prec = top.is_simbox_truth.mean()
    flagged = LP[iso.predict(X) == -1]
    met = {"precision_at_k": round(float(prec), 4), "k": k, "flagged": int(len(flagged)), "flag_precision": round(float(flagged.is_simbox_truth.mean()), 4),
           "flag_recall": round(float(flagged.is_simbox_truth.sum() / k), 4), "lines_scored": int(len(LP))}
    return LP.nlargest(40, "anomaly"), met


def depletion_audit(DP):
    DP = DP.assign(ratio=DP.billed_gb / DP.metered_gb)
    DP["billing_fault"] = DP.ratio > 1.10
    met = {"cases": int(len(DP)), "billing_fault_share": round(float(DP.billing_fault.mean()), 4),
           "genuine_usage_share": round(float((~DP.billing_fault).mean()), 4), "refund_ngn_sample": float(DP.refund_ngn.sum()),
           "root_causes": DP.root_cause.value_counts(normalize=True).round(4).to_dict()}
    return DP, met


def elasticity(P, C):
    P = P.merge(C[["customer_id"]], on="customer_id")
    a = P[P.data_gb > .3].groupby(["segment", "month"]).agg(gb=("data_gb", "mean"), rev=("rev_data", "sum"), tgb=("data_gb", "sum")).reset_index()
    a["ppgb"] = a.rev / a.tgb
    out = {}
    for s, g in a.groupby("segment"):
        t = np.arange(len(g))
        X = np.c_[np.ones(len(g)), t, np.log(g.ppgb.values)]
        b = np.linalg.lstsq(X, np.log(g.gb.values), rcond=None)[0]
        out[s] = round(float(b[2]), 3)
    return out


def run(o):
    MODELS.mkdir(exist_ok=True)
    C, P = o["C"], o["P"]
    DP = pd.read_csv(RAW / "data_depletion_cases.csv")
    K = pd.read_csv(RAW / "lga_daily_kpi.csv.gz")
    LP = pd.read_csv(RAW / "line_call_profiles.csv.gz")
    sc, m1 = churn(P, C, DP)
    bw, m2 = breach_warning(K, o["B"], o["L"], pd.read_csv(RAW / "lga_month_utilisation.csv"), o["M"])
    sb, m3 = simbox(LP)
    dpa, m4 = depletion_audit(DP)
    el = elasticity(P, C)
    sc.to_csv(PROC / "churn_scores_2026_12.csv.gz", index=False)
    bw.to_csv(PROC / "breach_warning_next_week.csv", index=False)
    sb.to_csv(PROC / "simbox_top_lines.csv", index=False)
    dpa.to_csv(PROC / "depletion_audit.csv", index=False)
    met = {"churn": m1, "breach_warning": m2, "simbox": m3, "depletion_audit": m4, "elasticity": el}
    json.dump(met, open(MODELS / "model_metrics.json", "w"), indent=2)
    return dict(scores=sc, warn=bw, simbox=sb, dep=dpa, met=met)


if __name__ == "__main__":
    import analytics
    o = analytics.run()
    r = run(o)
    print(json.dumps(r["met"], indent=1))
