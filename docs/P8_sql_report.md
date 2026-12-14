# P8 — SQL Load & Analytical Queries Report

- **Loader Script:** [`scripts/03_load_and_query.py`](file:///d:/Downloading/Workshop/VM%20project/scripts/03_load_and_query.py)
- **SQLite Database:** [`data/helpdesk.db`](file:///d:/Downloading/Workshop/VM%20project/data/helpdesk.db) (`0` foreign-key violations verified via `PRAGMA foreign_key_check`)
- **Queries File:** [`sql/queries.sql`](file:///d:/Downloading/Workshop/VM%20project/sql/queries.sql)
- **CSV Outputs:** [`reports/sql_outputs/`](file:///d:/Downloading/Workshop/VM%20project/reports/sql_outputs)

## Summary of the 7 Queries
1. **`q1_monthly_trend_mom.csv`** — Monthly ticket volume, closed count, avg resolution hours, SLA compliance %, and Month-over-Month (`LAG`) changes (`JOIN` + `GROUP BY` + `CASE` + `LAG`).
2. **`q2_regional_performance.csv`** — Regional workload (`tickets_per_employee`), avg resolution hours, SLA compliance %, reopen rate %, and avg CSAT (`JOIN` + `GROUP BY` + `CASE`).
3. **`q3_category_sla_bottlenecks.csv`** — Subcategory-level SLA breaches, breach rate %, share of all breaches %, and MTTR (`JOIN` + `GROUP BY` + `CASE` + `SUM(...) OVER ()`).
4. **`q4_priority_sla_breakdown.csv`** — Within-SLA, breached, and in-flight ticket counts, SLA compliance %, and response times by priority (`GROUP BY` + `CASE`).
5. **`q5_tier_and_channel_efficiency.csv`** — Support tier (`L1`/`L2`/`L3`/`Unassigned`) × intake channel comparison (`JOIN` + `GROUP BY` + `CASE`).
6. **`q6_problem_area_category_channel_reopens.csv`** — Top 10 high-volume Category × Channel problem hotspots ranked by SLA breach rate and reopen rate (`JOIN` + `GROUP BY` + `HAVING` + `LIMIT`).
7. **`q7_department_demand_and_csat.csv`** — Requesting department ticket volume, % High/Critical priority, SLA compliance %, and CSAT health band (`GROUP BY` + `CASE`).

## Key Oracle SQL Differences Marked in `sql/queries.sql`
- **Row Limiting (`q6`):** SQLite `LIMIT 10` → Oracle `FETCH FIRST 10 ROWS ONLY` (Oracle 12c+).
- **Division:** SQLite requires `100.0 * ...` or `CAST(... AS REAL)` to avoid integer division; Oracle automatically performs floating-point division on `NUMBER`.
- **Window Functions (`LAG`, `SUM() OVER ()`) & `NULLIF`:** Supported identically in SQLite (3.25+) and Oracle.
