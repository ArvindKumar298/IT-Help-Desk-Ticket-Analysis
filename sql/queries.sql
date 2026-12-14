-- P8: 7 Analytical SQL Queries for IT Help-Desk Ticket Analysis (SQLite)
-- Uses JOIN, GROUP BY, CASE expressions, and LAG() window function.
-- Oracle SQL syntax differences are marked in comments for each query.

-- query: q1_monthly_trend_mom
-- Business Question 1: Monthly ticket volume, SLA compliance %, MTTR, and MoM changes (uses LAG)
-- Oracle differences:
--   1. SQLite `ROUND(CAST(x AS REAL), 2)` -> Oracle `ROUND(x, 2)` (Oracle integer division already yields decimal).
--   2. Window `LAG(...) OVER (ORDER BY d.year_month)` works identically in both SQLite 3.25+ and Oracle.
WITH monthly AS (
    SELECT
        d.year_month,
        COUNT(*) AS total_tickets,
        SUM(CASE WHEN f.status IN ('Closed', 'Resolved') THEN 1 ELSE 0 END) AS closed_tickets,
        SUM(CASE
            WHEN f.status IN ('Closed', 'Resolved') AND f.resolution_hours <= f.sla_target_hours THEN 1
            ELSE 0
        END) AS sla_met_tickets,
        ROUND(AVG(CASE WHEN f.status IN ('Closed', 'Resolved') THEN f.resolution_hours END), 2) AS avg_resolution_hours,
        ROUND(
            100.0 * SUM(CASE
                WHEN f.status IN ('Closed', 'Resolved') AND f.resolution_hours <= f.sla_target_hours THEN 1
                ELSE 0
            END) / NULLIF(SUM(CASE WHEN f.status IN ('Closed', 'Resolved') THEN 1 ELSE 0 END), 0),
            2
        ) AS sla_compliance_pct
    FROM fact_tickets f
    JOIN dim_date d ON f.date_key = d.date_key
    GROUP BY d.year_month
)
SELECT
    year_month,
    total_tickets,
    LAG(total_tickets) OVER (ORDER BY year_month) AS prev_month_tickets,
    total_tickets - LAG(total_tickets) OVER (ORDER BY year_month) AS mom_ticket_change,
    closed_tickets,
    avg_resolution_hours,
    sla_compliance_pct,
    ROUND(sla_compliance_pct - LAG(sla_compliance_pct) OVER (ORDER BY year_month), 2) AS mom_sla_pct_change
FROM monthly
ORDER BY year_month;

-- query: q2_regional_performance
-- Business Question 2: Ticket volume, SLA compliance, MTTR, reopen rate, and CSAT by region
-- Oracle differences:
--   1. `100.0 * ...` works in both; Oracle also allows `100 * ...` without integer truncation.
SELECT
    l.region,
    l.office_name,
    l.employee_count,
    COUNT(*) AS total_tickets,
    ROUND(1.0 * COUNT(*) / l.employee_count, 2) AS tickets_per_employee,
    ROUND(AVG(CASE WHEN f.status IN ('Closed', 'Resolved') THEN f.resolution_hours END), 2) AS avg_resolution_hours,
    ROUND(
        100.0 * SUM(CASE
            WHEN f.status IN ('Closed', 'Resolved') AND f.resolution_hours <= f.sla_target_hours THEN 1
            ELSE 0
        END) / NULLIF(SUM(CASE WHEN f.status IN ('Closed', 'Resolved') THEN 1 ELSE 0 END), 0),
        2
    ) AS sla_compliance_pct,
    ROUND(
        100.0 * SUM(CASE WHEN f.status IN ('Closed', 'Resolved') AND f.reopened_flag = 1 THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN f.status IN ('Closed', 'Resolved') THEN 1 ELSE 0 END), 0),
        2
    ) AS reopen_rate_pct,
    ROUND(AVG(f.csat_score), 2) AS avg_csat
FROM fact_tickets f
JOIN dim_location l ON f.location_id = l.location_id
GROUP BY l.region, l.office_name, l.employee_count
ORDER BY sla_compliance_pct ASC, avg_resolution_hours DESC;

-- query: q3_category_sla_bottlenecks
-- Business Question 3: Category & subcategory SLA breaches, MTTR, and share of total breaches
-- Oracle differences:
--   1. `SUM(SUM(...)) OVER ()` nested aggregate + window works in both SQLite and Oracle.
SELECT
    c.category,
    c.subcategory,
    c.default_tier,
    COUNT(*) AS total_tickets,
    SUM(CASE WHEN f.status IN ('Closed', 'Resolved') THEN 1 ELSE 0 END) AS closed_tickets,
    SUM(CASE
        WHEN f.status IN ('Closed', 'Resolved') AND f.resolution_hours > f.sla_target_hours THEN 1
        ELSE 0
    END) AS sla_breaches,
    ROUND(
        100.0 * SUM(CASE
            WHEN f.status IN ('Closed', 'Resolved') AND f.resolution_hours > f.sla_target_hours THEN 1
            ELSE 0
        END) / NULLIF(SUM(CASE WHEN f.status IN ('Closed', 'Resolved') THEN 1 ELSE 0 END), 0),
        2
    ) AS sla_breach_rate_pct,
    ROUND(
        100.0 * SUM(CASE
            WHEN f.status IN ('Closed', 'Resolved') AND f.resolution_hours > f.sla_target_hours THEN 1
            ELSE 0
        END) / NULLIF(SUM(SUM(CASE
            WHEN f.status IN ('Closed', 'Resolved') AND f.resolution_hours > f.sla_target_hours THEN 1
            ELSE 0
        END)) OVER (), 0),
        2
    ) AS share_of_all_breaches_pct,
    ROUND(AVG(CASE WHEN f.status IN ('Closed', 'Resolved') THEN f.resolution_hours END), 2) AS avg_resolution_hours
FROM fact_tickets f
JOIN dim_category c ON f.category_id = c.category_id
GROUP BY c.category, c.subcategory, c.default_tier
ORDER BY sla_breaches DESC, sla_breach_rate_pct DESC;

-- query: q4_priority_sla_breakdown
-- Business Question 3b: SLA status distribution and response time across ticket priority levels
-- Oracle differences:
--   1. Custom priority sort via `CASE` works identically in SQLite and Oracle.
SELECT
    f.priority,
    f.sla_target_hours,
    COUNT(*) AS total_tickets,
    SUM(CASE
        WHEN f.status IN ('Closed', 'Resolved') AND f.resolution_hours <= f.sla_target_hours THEN 1
        ELSE 0
    END) AS within_sla_count,
    SUM(CASE
        WHEN f.status IN ('Closed', 'Resolved') AND f.resolution_hours > f.sla_target_hours THEN 1
        ELSE 0
    END) AS breached_sla_count,
    SUM(CASE WHEN f.status IN ('Open', 'In Progress') THEN 1 ELSE 0 END) AS in_flight_count,
    ROUND(
        100.0 * SUM(CASE
            WHEN f.status IN ('Closed', 'Resolved') AND f.resolution_hours <= f.sla_target_hours THEN 1
            ELSE 0
        END) / NULLIF(SUM(CASE WHEN f.status IN ('Closed', 'Resolved') THEN 1 ELSE 0 END), 0),
        2
    ) AS sla_compliance_pct,
    ROUND(AVG(f.first_response_mins), 1) AS avg_first_response_mins,
    ROUND(AVG(CASE WHEN f.status IN ('Closed', 'Resolved') THEN f.resolution_hours END), 2) AS avg_resolution_hours
FROM fact_tickets f
GROUP BY f.priority, f.sla_target_hours
ORDER BY CASE f.priority
    WHEN 'Critical' THEN 1
    WHEN 'High' THEN 2
    WHEN 'Medium' THEN 3
    ELSE 4
END;

-- query: q5_tier_and_channel_efficiency
-- Business Question 4: Support tier & intake channel performance comparison
-- Oracle differences:
--   1. Standard ANSI `JOIN`, `GROUP BY`, and `CASE` syntax — portable across SQLite and Oracle.
SELECT
    a.tier,
    f.channel,
    COUNT(*) AS total_tickets,
    ROUND(AVG(f.first_response_mins), 1) AS avg_first_response_mins,
    ROUND(AVG(CASE WHEN f.status IN ('Closed', 'Resolved') THEN f.resolution_hours END), 2) AS avg_resolution_hours,
    ROUND(
        100.0 * SUM(CASE
            WHEN f.status IN ('Closed', 'Resolved') AND f.resolution_hours <= f.sla_target_hours THEN 1
            ELSE 0
        END) / NULLIF(SUM(CASE WHEN f.status IN ('Closed', 'Resolved') THEN 1 ELSE 0 END), 0),
        2
    ) AS sla_compliance_pct,
    ROUND(
        100.0 * SUM(CASE WHEN f.status IN ('Closed', 'Resolved') AND f.reopened_flag = 1 THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN f.status IN ('Closed', 'Resolved') THEN 1 ELSE 0 END), 0),
        2
    ) AS reopen_rate_pct,
    ROUND(AVG(f.csat_score), 2) AS avg_csat
FROM fact_tickets f
JOIN dim_agent a ON f.agent_id = a.agent_id
GROUP BY a.tier, f.channel
ORDER BY a.tier, sla_compliance_pct ASC;

-- query: q6_problem_area_category_channel_reopens
-- Business Question 5: Top problem hotspots (Category x Channel with >= 25 closed tickets)
-- Oracle differences:
--   1. SQLite `LIMIT 10` -> Oracle `FETCH FIRST 10 ROWS ONLY` (Oracle 12c+).
SELECT
    c.category,
    f.channel,
    SUM(CASE WHEN f.status IN ('Closed', 'Resolved') THEN 1 ELSE 0 END) AS closed_tickets,
    SUM(CASE
        WHEN f.status IN ('Closed', 'Resolved') AND f.resolution_hours > f.sla_target_hours THEN 1
        ELSE 0
    END) AS sla_breaches,
    ROUND(
        100.0 * SUM(CASE
            WHEN f.status IN ('Closed', 'Resolved') AND f.resolution_hours > f.sla_target_hours THEN 1
            ELSE 0
        END) / NULLIF(SUM(CASE WHEN f.status IN ('Closed', 'Resolved') THEN 1 ELSE 0 END), 0),
        2
    ) AS sla_breach_rate_pct,
    ROUND(
        100.0 * SUM(CASE WHEN f.status IN ('Closed', 'Resolved') AND f.reopened_flag = 1 THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN f.status IN ('Closed', 'Resolved') THEN 1 ELSE 0 END), 0),
        2
    ) AS reopen_rate_pct,
    ROUND(AVG(f.csat_score), 2) AS avg_csat
FROM fact_tickets f
JOIN dim_category c ON f.category_id = c.category_id
GROUP BY c.category, f.channel
HAVING SUM(CASE WHEN f.status IN ('Closed', 'Resolved') THEN 1 ELSE 0 END) >= 25
ORDER BY sla_breach_rate_pct DESC, reopen_rate_pct DESC
LIMIT 10;

-- query: q7_department_demand_and_csat
-- Extra Operational View: Requesting department demand, urgency mix, and CSAT health band
-- Oracle differences:
--   1. No Oracle-specific syntax required; `HAVING` / `CASE` follow ANSI SQL.
SELECT
    f.requester_dept,
    COUNT(*) AS total_tickets,
    ROUND(
        100.0 * SUM(CASE WHEN f.priority IN ('Critical', 'High') THEN 1 ELSE 0 END) / COUNT(*),
        2
    ) AS high_critical_pct,
    ROUND(AVG(CASE WHEN f.status IN ('Closed', 'Resolved') THEN f.resolution_hours END), 2) AS avg_resolution_hours,
    ROUND(
        100.0 * SUM(CASE
            WHEN f.status IN ('Closed', 'Resolved') AND f.resolution_hours <= f.sla_target_hours THEN 1
            ELSE 0
        END) / NULLIF(SUM(CASE WHEN f.status IN ('Closed', 'Resolved') THEN 1 ELSE 0 END), 0),
        2
    ) AS sla_compliance_pct,
    ROUND(AVG(f.csat_score), 2) AS avg_csat,
    CASE
        WHEN AVG(f.csat_score) >= 4.0 THEN 'Healthy'
        WHEN AVG(f.csat_score) >= 3.7 THEN 'Watch'
        ELSE 'At Risk'
    END AS csat_health_band
FROM fact_tickets f
GROUP BY f.requester_dept
ORDER BY total_tickets DESC;
