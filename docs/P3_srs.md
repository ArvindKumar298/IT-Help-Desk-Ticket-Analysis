# P3 — Software Requirements Specification (SRS)
**Project:** IT Help-Desk Ticket Analysis

---

## 1. Introduction
### 1.1 Purpose
This Software Requirements Specification (SRS) defines the functional, non-functional, data, and acceptance requirements for the **IT Help-Desk Ticket Analysis** pipeline. It guides development across Python, SQLite, Excel, and Power BI to ensure accurate, repeatable reporting of IT support operations.

### 1.2 Scope
The system ingests raw CSV files representing IT help-desk tickets, support agents, issue categories, and office locations; cleans and logs data-quality repairs; loads a star-schema SQLite database; executes analytical SQL queries; computes KPIs and visual charts in Python; and exports clean tables for Excel and Power BI dashboards.

---

## 2. Overall Description
### 2.1 User Classes
- **IT Service Desk Manager:** Reviews monthly SLA compliance, backlog trends, regional bottlenecks, and team capacity to optimize shift planning and escalation rules.
- **Support Team Lead (L1/L2/L3):** Monitors category-level MTTR, reopen rates, and agent CSAT scores to identify training or knowledge-base gaps.
- **Data Analyst / Student Developer:** Runs and maintains the Python ETL scripts, SQL schema, Jupyter notebook, and Power BI/Excel data connections.

### 2.2 Assumptions
- Ticket timestamps cover a single 12-month calendar year (2025) in `YYYY-MM-DD HH:MM:SS` format.
- SLA targets are determined by ticket priority (`Critical`: 4h, `High`: 8h, `Medium`: 24h, `Low`: 72h).
- Open or In-Progress tickets do not yet have a final `resolved_at` timestamp or `csat_score`.

### 2.3 Constraints
- Must run offline using open-source Python (`pandas`, `matplotlib`, `sqlite3`, `jupyter`) and local CSV/SQLite storage.
- Cleaned data must remain compatible with Microsoft Excel and Power BI Desktop imports (UTF-8 CSV and `.xlsx`).
- No raw ticket rows may be silently dropped; every row removal (e.g., exact duplicates) or value repair must be recorded in `data_quality_log.csv`.

---

## 3. Functional Requirements

| ID | Requirement | Priority |
| :--- | :--- | :--- |
| **FR1** | The system shall generate reproducible raw CSV files (`fact_tickets.csv`, `dim_agents.csv`, `dim_categories.csv`, `dim_locations.csv`) into `data/raw/` using a fixed random seed (`42`) with documented data-quality defects. | High |
| **FR2** | The cleaning pipeline shall detect and remove exact duplicate ticket rows and record the exact count in `data/clean/data_quality_log.csv`. | High |
| **FR3** | The cleaning pipeline shall standardize inconsistent text (whitespace, casing, and synonymous labels) across `priority`, `channel`, `status`, `tier`, and `region` fields. | High |
| **FR4** | The cleaning pipeline shall repair or impute invalid/missing values (negative durations, swapped `resolved_at < created_at` timestamps, out-of-range CSAT scores, and missing `first_response_mins`/`agent_id`) without silently dropping valid tickets. | High |
| **FR5** | The system shall create a SQLite star schema (`sql/schema.sql`) enforcing primary keys, foreign keys, and `CHECK` constraints across `dim_date`, `dim_agent`, `dim_category`, `dim_location`, and `fact_tickets`. | High |
| **FR6** | The loader script shall populate the SQLite database from `data/clean/*.csv`, execute all 7 analytical queries in `sql/queries.sql`, and export each query result to `reports/sql_outputs/*.csv`. | High |
| **FR7** | The analysis script shall compute core help-desk KPIs and export them to `reports/kpis.json`. | High |
| **FR8** | The analysis script shall generate 4 labeled PNG charts (monthly trend, by region, by category, and SLA/reopen problem area) in `reports/charts/`. | Medium |
| **FR9** | The system shall export cleaned datasets to an Excel workbook (`reports/IT_HelpDesk_Clean_Data.xlsx`) and Power BI-ready CSVs in `data/clean/`. | Medium |
| **FR10** | An executed Jupyter notebook (`notebooks/IT_HelpDesk_Ticket_Analysis.ipynb`) shall document the complete analysis with markdown explanations before each code cell and numeric recommendations. | High |

---

## 4. Non-Functional Requirements

| ID | Requirement | How Measured |
| :--- | :--- | :--- |
| **NFR1** | **Reproducibility:** Re-running scripts `01` through `04` from scratch produces bit-for-bit / value-identical cleaned rows, KPIs, and SQL outputs. | Compare `kpis.json` and row counts across two consecutive full runs from `01_generate_raw_data.py`. |
| **NFR2** | **Performance:** Complete end-to-end pipeline (generation, cleaning, SQLite load + 7 queries, charts) completes quickly on a standard student laptop. | Wall-clock execution time under **30 seconds** for ~2,500 tickets. |
| **NFR3** | **Data Auditability:** 100% of cleaning transformations are traceable with zero silent row loss. | Verify `raw_rows - duplicates_removed == clean_rows` and check every rule has a non-empty entry in `data_quality_log.csv`. |
| **NFR4** | **Referential & Domain Integrity:** All loaded SQLite records pass foreign-key and `CHECK` constraints with zero constraint errors. | `PRAGMA foreign_key_check;` returns 0 rows and `sqlite3` schema load exits with code 0. |
| **NFR5** | **Portability & Readability:** SQL scripts clearly document Oracle SQL syntax differences, and all CSVs use UTF-8 encoding without index clutter. | Manual inspection of `sql/schema.sql`, `sql/queries.sql`, and CSV headers. |

---

## 5. Data Requirements
- **Minimum Volume:** At least 2,400 unique tickets in `fact_tickets` spanning all 12 months of 2025, 30+ agents in `dim_agents` (plus `'AGT-000'` Unassigned sentinel), 12 issue subcategories across 4–5 main categories in `dim_categories`, and 6 office regions in `dim_locations`.
- **Mandatory Fields:** `ticket_id` (unique PK), `created_at` (ISO timestamp), `priority` (`Critical`, `High`, `Medium`, `Low`), `status` (`Open`, `In Progress`, `Resolved`, `Closed`), `sla_target_hours` (> 0).
- **Retention & Encoding:** All CSVs stored as UTF-8 with comma delimiters and explicit header rows; timestamps formatted as `YYYY-MM-DD HH:MM:SS`.

---

## 6. Acceptance Criteria
1. Running `python scripts/01_generate_raw_data.py` creates all 4 raw CSVs in `data/raw/` with injected defects.
2. Running `python scripts/02_clean_data.py` produces clean CSVs in `data/clean/` and `data_quality_log.csv` with `raw_count - duplicate_count == clean_count`.
3. Running `python scripts/03_load_and_query.py` builds `data/helpdesk.db` with foreign keys enabled (`PRAGMA foreign_keys = ON`), passes all `CHECK` constraints, and writes 7 non-empty CSV results in `reports/sql_outputs/`.
4. Running `python scripts/04_analyze_and_plot.py` writes `reports/kpis.json` and 4 readable PNG charts in `reports/charts/`.
5. `notebooks/IT_HelpDesk_Ticket_Analysis.ipynb` executes cleanly from top to bottom with zero errors and contains specific numeric insights matching `reports/kpis.json`.
