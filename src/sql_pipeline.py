"""Load processed tables into SQLite (database/airtel_nigeria.db), run sql/kpi_queries.sql and save each result to reports/sql/."""
import re
import sqlite3
import pandas as pd
from config import ROOT, RAW, PROC, DB, REPORTS

PUB = ROOT / "data" / "public"


def main():
    DB.mkdir(exist_ok=True); out = REPORTS / "sql"; out.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB / "airtel_nigeria.db")
    tabs = {"monthly": PROC / "monthly_kpis.csv", "complaints": PROC / "complaints_weighted.csv", "breaches": PROC / "qos_breaches_costed.csv",
            "events": PROC / "network_events_costed.csv.gz", "lgas": RAW / "lgas.csv", "sites": RAW / "sites.csv", "quarters": PUB / "airtel_nigeria_quarterly.csv",
            "fixes": PROC / "fix_catalogue.csv", "lga_risk": PROC / "lga_naira_at_risk_2026.csv"}
    for t, p in tabs.items():
        pd.read_csv(p).to_sql(t, con, if_exists="replace", index=False)
    sql = (ROOT / "sql" / "kpi_queries.sql").read_text()
    res = {}
    for name, q in re.findall(r"-- name: (\w+)\n(.*?;)", sql, flags=re.S):
        df = pd.read_sql_query(q, con); df.to_csv(out / f"{name}.csv", index=False); res[name] = df
    con.close(); print("sql:", ", ".join(f"{k} ({len(v)})" for k, v in res.items()))
    return res


if __name__ == "__main__":
    r = main(); print(r["reported_vs_model_quarters"].to_string(index=False)); print(r["yearly_pnl"].to_string(index=False))
