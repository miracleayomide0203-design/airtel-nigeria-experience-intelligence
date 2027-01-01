"""Checks that the modelled layers reconcile to Airtel's public figures and that the dashboard meets the build rules."""
import json
import re
import sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
PROC, PUB, DOCS = ROOT / "data/processed", ROOT / "data/public", ROOT / "docs"
F = pd.read_csv(PROC / "monthly_kpis.csv").set_index("month")
Q = pd.read_csv(PUB / "airtel_nigeria_quarterly.csv")
CP = pd.read_csv(PROC / "complaints_weighted.csv")
D = json.loads((DOCS / "data.js").read_text()[len("window.D="):-1])
HTML = (DOCS / "index.html").read_text()


def months(q):
    n = 6 if q.quarter.startswith("H1") else 3
    return [str(pd.Period(q.first_month, "M") + k) for k in range(n)]


def test_revenue_matches_reported_quarters():
    for q in Q.itertuples():
        m = months(q)
        assert abs((F.loc[m, "rev_total"] / F.loc[m, "usd_ngn"]).sum() / 1e6 - q.revenue_usd_m) < 0.5


def test_ebitda_matches_reported_quarters():
    for q in Q.itertuples():
        m = months(q)
        ratio = F.loc[m, "ebitda"].sum() / F.loc[m, "rev_total"].sum()
        assert abs(ratio - q.ebitda_usd_m / q.revenue_usd_m) < 1e-6


def test_customers_match_reported():
    for m, v in {"2024-12": 52.1, "2025-03": 53.3, "2025-09": 53.6, "2025-12": 56.2, "2026-03": 58.3, "2026-09": 61.7}.items():
        assert abs(F.loc[m, "subs"] / 1e6 - v) < 0.01


def test_complaints_match_ncc():
    h1 = CP[CP.month.between("2026-01", "2026-06")]
    jo = CP[CP.month.between("2026-01", "2026-10")]
    nq = ["Poor voice / no signal", "Poor data / slow internet", "Call drops"]
    assert abs(h1.w.sum() - 228992) < 5
    assert abs(jo.w.sum() - 361690) < 5
    assert abs(h1[h1.category == "Data depletion"].w.sum() - 9806) < 5
    assert abs(jo[jo.category.isin(nq)].w.sum() - 271896) < 5
    assert abs(CP[CP.month.str[:4] == "2025"].w.sum() - 908670) < 5


def test_models_are_useful_but_not_perfect():
    m = json.loads((ROOT / "models/model_metrics.json").read_text())
    assert 0.7 < m["churn"]["auc"] < 0.95
    assert 0.6 < m["breach_warning"]["auc"] < 0.95
    assert 0.6 < m["simbox"]["precision_at_k"] < 0.99


def test_plan_within_budget():
    p = json.loads((PROC / "plan.json").read_text())
    fx = pd.read_csv(PROC / "fix_catalogue.csv")
    assert fx[fx.selected].cost.sum() <= p["budget"] + 1
    assert fx[fx.selected].groupby("fix").cost.sum().max() <= .45 * p["budget"] + 1


def test_dashboard_structure():
    assert len(D["pages"]) == 10
    for p in D["pages"]:
        assert len(p["kpis"]) == 5
        for k in ["area", "donut", "list", "dlist", "bars"]:
            assert "src" in p[k], (p["id"], k)
    assert sum(1 for p in D["pages"] if "map" in p) == 1


def test_build_rules():
    assert "Olumuyiwa Ayomide Olorunfemi" in HTML
    bad = "claude" + ".ai"
    assert bad not in HTML.lower() and bad not in (DOCS / "data.js").read_text().lower()
    assert "Copy page data" not in HTML
    assert re.search(r"@media\(max-width:900px\)\{\.app\{[^}]*\}\.side\{", HTML)
    assert "not affiliated with Airtel" in HTML
