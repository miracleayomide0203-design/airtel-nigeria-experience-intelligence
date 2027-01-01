-- AirtelNigeriaExperience KPI queries (SQLite). Each query is named with a "-- name:" line; run by src/sql_pipeline.py.

-- name: yearly_pnl
SELECT substr(month, 1, 4) AS year, ROUND(SUM(rev_total) / 1e9, 2) AS revenue_bn, ROUND(SUM(ebitda) / 1e9, 2) AS ebitda_bn,
       ROUND(100.0 * SUM(ebitda) / SUM(rev_total), 2) AS ebitda_margin_pct, ROUND(SUM(credits) / 1e9, 2) AS credits_bn
FROM monthly GROUP BY 1 ORDER BY 1;

-- name: complaints_by_category_2026
SELECT category, ROUND(SUM(w)) AS complaints, ROUND(100.0 * SUM(w) / (SELECT SUM(w) FROM complaints WHERE month LIKE '2026%'), 1) AS share_pct
FROM complaints WHERE month LIKE '2026%' GROUP BY category ORDER BY complaints DESC;

-- name: lga_breach_league_2026
SELECT l.lga, l.state, COUNT(*) AS breaches, SUM(b.days) AS breach_days, ROUND(SUM(b.credit_ngn) / 1e6, 1) AS credits_m
FROM breaches b JOIN lgas l ON l.lga_id = b.lga_id WHERE b.start_date LIKE '2026%'
GROUP BY l.lga, l.state ORDER BY credits_m DESC LIMIT 15;

-- name: breach_cause_mix_2026
SELECT cause_group, COUNT(*) AS breaches, SUM(days) AS days FROM breaches WHERE start_date LIKE '2026%' GROUP BY cause_group ORDER BY days DESC;

-- name: fibre_routes_2026
SELECT route, COUNT(*) AS cuts, ROUND(AVG(hours_to_restore), 1) AS avg_hours
FROM events WHERE cause LIKE 'Fibre%' AND start_date LIKE '2026%' GROUP BY route ORDER BY cuts DESC LIMIT 15;

-- name: reported_vs_model_quarters
SELECT q.quarter, q.revenue_usd_m AS reported_usd_m,
       ROUND(SUM(m.rev_total / m.usd_ngn) / 1e6, 1) AS model_usd_m
FROM quarters q JOIN monthly m ON m.month >= q.first_month
 AND m.month < CASE WHEN q.quarter LIKE 'H1%' THEN strftime('%Y-%m', date(q.first_month || '-01', '+6 months')) ELSE strftime('%Y-%m', date(q.first_month || '-01', '+3 months')) END
GROUP BY q.quarter, q.revenue_usd_m ORDER BY q.first_month;

-- name: fix_plan_by_type
SELECT fix, COUNT(*) AS fixes, ROUND(SUM(cost) / 1e9, 2) AS cost_bn, ROUND(SUM(benefit) / 1e9, 2) AS benefit_bn,
       ROUND(SUM(cost) / (SUM(benefit) / 12), 1) AS payback_months
FROM fixes WHERE selected = 1 GROUP BY fix ORDER BY cost_bn DESC;
