# P4 — Dataset Design & Synthetic Data Generation

## 1. Public Dataset Alternatives (Optional Reference)
If you ever want to compare your synthetic pipeline against open datasets, here are 3 public options:
1. **IT Helpdesk Ticket Dataset (Kaggle — `adisongoh/it-service-ticket-classification-dataset`)**  
   - **Licence:** CC0 / Public Domain (check dataset page before redistribution)  
   - **Link:** https://www.kaggle.com/datasets/adisongoh/it-service-ticket-classification-dataset  
   - **Notes:** Good for text classification, though it lacks multi-table region/agent/SLA timestamps.
2. **ServiceNow IT Incident Event Log (UCI Machine Learning Repository)**  
   - **Licence:** CC BY 4.0  
   - **Link:** https://archive.ics.uci.edu/dataset/498/incident+management+process+enriched+event+log  
   - **Notes:** Real-world ITIL incident lifecycle log with timestamps, priorities, and assignment groups.
3. **Mendeley IT Support Ticket Dataset**  
   - **Licence:** CC BY 4.0  
   - **Link:** https://data.mendeley.com/datasets/ (search "IT Support Tickets")  
   - **Notes:** Contains category, priority, and satisfaction metrics.

---

## 2. Synthetic Dataset Design (Selected Approach)
To satisfy the star-schema, multi-region, SLA, and controlled data-quality requirements of this project, we generate a synthetic enterprise IT Help-Desk dataset in Python with a **fixed seed (`SEED = 42`)**.

### Table Inventory & Row Counts (`data/raw/`)
| Table / File | Role | Raw Rows | Clean Rows | Description |
| :--- | :--- | :---: | :---: | :--- |
| `dim_locations.csv` | Dimension | 6 | 6 | Office campuses and Remote workforce across 6 regions |
| `dim_categories.csv` | Dimension | 12 | 12 | IT issue categories, subcategories, default support tier, and standard SLA |
| `dim_agents.csv` | Dimension | 30 | 31* | Support engineers across L1/L2/L3 (*`AGT-000` Unassigned added during cleaning) |
| `fact_tickets.csv` | Fact | 2,525 | 2,500 | 2,500 unique 2025 help-desk tickets + 25 injected exact duplicates |

### Columns & Data Types
- **`dim_locations.csv`**: `location_id` (str), `office_name` (str), `region` (str), `country` (str), `employee_count` (int)
- **`dim_categories.csv`**: `category_id` (str), `category` (str), `subcategory` (str), `default_tier` (str), `standard_sla_hours` (int)
- **`dim_agents.csv`**: `agent_id` (str), `agent_name` (str), `tier` (str), `team` (str), `region` (str), `hire_date` (date str), `is_active` (int 0/1)
- **`fact_tickets.csv`**: `ticket_id` (str), `created_at` (datetime str), `resolved_at` (datetime str), `requester_dept` (str), `location_id` (str), `category_id` (str), `agent_id` (str), `priority` (str), `channel` (str), `status` (str), `first_response_mins` (float), `resolution_hours` (float), `sla_target_hours` (int), `csat_score` (float/int), `reopened_flag` (int 0/1)

---

## 3. Controlled Data-Quality Problems Injected into `data/raw/`
1. **Exact Duplicate Rows:** 25 exact duplicate rows appended to `fact_tickets.csv`.
2. **Missing Values:**
   - 35 tickets with missing `agent_id`.
   - 60 tickets with missing `first_response_mins`.
   - 30 tickets with missing `channel`.
   - 25 `Closed`/`Resolved` tickets with missing `resolution_hours` (even though `created_at` and `resolved_at` exist).
3. **Invalid Values:**
   - 18 `Closed`/`Resolved` tickets with `resolved_at < created_at` and negative `resolution_hours`.
   - 22 tickets with negative `first_response_mins` (e.g., `-15`).
   - 28 tickets with out-of-range `csat_score` (`0`, `6`, `9`, `-1` instead of `1–5`).
4. **Inconsistent Text:**
   - Mixed case, trailing/leading spaces, and synonyms in `priority` (`" high "`, `"HIGH"`, `"critical"`, `"Med"`), `channel` (`"e-mail"`, `"self-service"`, `"web portal"`), and `status` (`"closed"`, `"in_progress"`, `"RESOLVED "`).
   - Mixed case and extra spaces in `dim_agents.csv` (`tier`, `region`, `agent_name`), `dim_categories.csv` (`category`), and `dim_locations.csv` (`region`).
