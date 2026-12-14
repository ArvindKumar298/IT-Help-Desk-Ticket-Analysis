# P2 — One-Page Project Synopsis: IT Help-Desk Ticket Analysis

## Problem
The IT service desk receives thousands of support tickets across multiple office regions, intake channels, and issue categories, leading to frequent Service Level Agreement (SLA) breaches and slow resolution times. Raw ticket logs contain duplicate entries, missing values, and inconsistent text labels, making manual reporting in spreadsheets slow and error-prone. IT managers need a clean, structured analytics pipeline to pinpoint where delays, escalations, and ticket reopenings happen.

## Objectives
- Clean and validate raw IT help-desk ticket data using Python while logging every data-quality fix transparently.
- Organize the cleaned data into a star-schema database (SQLite) for fast, repeatable SQL reporting.
- Measure key IT service KPIs: total tickets, SLA compliance rate, average first-response time, Mean Time to Resolution (MTTR), reopen rate, and Customer Satisfaction (CSAT).
- Identify top bottleneck categories, underperforming regions, and priority-level SLA risks using Python charts, Excel, and Power BI dashboards.

## Scope
**In Scope:**
- 12 months (Jan 2025 – Dec 2025) of synthetic enterprise IT help-desk ticket records (~2,500 tickets) plus agent, category, and location tables.
- Data profiling, cleaning, data-quality logging, star-schema design, SQL querying, KPI computation, visual charts, and a documented Jupyter notebook.
- Exporting clean tables for Excel pivot analysis and Power BI interactive dashboards.

**Out of Scope:**
- Real-time API integration with live ticketing tools (such as Jira Service Management or ServiceNow).
- Predictive machine learning models (e.g., automated ticket routing or NLP text classification).
- Financial cost-per-ticket accounting or employee payroll analysis.

## Data Source
A reproducible synthetic dataset generated in Python (`scripts/01_generate_raw_data.py`, fixed seed `42`) simulating an enterprise IT service desk across 4 raw tables: `fact_tickets.csv`, `dim_agents.csv`, `dim_categories.csv`, and `dim_locations.csv`. Controlled data-quality defects (duplicates, missing values, negative durations, out-of-range CSAT scores, and messy text formatting) are injected into `data/raw/` to mirror real-world exports.

## Tools
- **Python (`pandas`, `matplotlib`, `sqlite3`, `jupyter`):** Synthetic data generation, automated cleaning, KPI calculation, chart creation, and notebook storytelling.
- **SQLite (SQL):** Star-schema creation, data integrity checks, and analytical SQL queries (with Oracle SQL equivalents documented).
- **Microsoft Excel:** Quick data dictionary review, pivot tables, and ad-hoc tabular validation from clean exports.
- **Power BI:** Interactive management dashboard built on top of the star-schema CSVs in `data/clean/`.

## Deliverables
1. Project documentation (`P1` Problem Definition, `P2` Synopsis, `P3` SRS, `P5` Data Dictionary, `P7` Data Model).
2. Raw and cleaned datasets (`data/raw/`, `data/clean/`) with `data_quality_log.csv`.
3. Reproducible Python scripts (`scripts/01` through `04`) and SQL files (`sql/schema.sql`, `sql/queries.sql`).
4. SQL query CSV outputs (`reports/sql_outputs/`), `reports/kpis.json`, 4 PNG charts (`reports/charts/`), and an Excel workbook (`reports/IT_HelpDesk_Clean_Data.xlsx`).
5. Executed Jupyter notebook (`notebooks/IT_HelpDesk_Ticket_Analysis.ipynb`) with insights and recommendations.

## 6-Week Plan
| Week | Phase | Key Activities | Milestone Output |
| :--- | :--- | :--- | :--- |
| Week 1 | Define & Plan | Finalize problem statement, objectives, business questions, synopsis, and SRS | `P1`, `P2`, `P3` documents |
| Week 2 | Data Acquisition & Profiling | Generate synthetic raw dataset, inspect headers, build data dictionary | `data/raw/*.csv`, `P5` data dictionary |
| Week 3 | Data Cleaning | Write pandas cleaning script, fix anomalies, generate data-quality audit log | `data/clean/*.csv`, `data_quality_log.csv` |
| Week 4 | Data Modeling & SQL | Design star schema (SQLite & Oracle notes), load DB, write & run 7 SQL queries | `sql/schema.sql`, `sql/queries.sql`, query CSVs |
| Week 5 | Analysis & Visualization | Compute KPIs in Python, generate 4 PNG charts, build Excel/Power BI views | `reports/kpis.json`, `reports/charts/*.png` |
| Week 6 | Notebook & Final Review | Compile narrative Jupyter notebook with cited metrics and final presentation | Executed `.ipynb` & final report |

## Expected Outcome
At the end of 6 weeks, the project will deliver a fully automated, end-to-end IT Help-Desk analytics solution that converts messy ticket logs into trustworthy KPIs and clear visual insights. IT supervisors will be able to see exact monthly trends, regional workload imbalances, and which categories drive SLA breaches—enabling targeted fixes such as L1 self-service guides, better shift allocation, and faster escalation paths.
