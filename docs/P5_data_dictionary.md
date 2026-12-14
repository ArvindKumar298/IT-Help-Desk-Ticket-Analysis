# P5 — Data Dictionary

Below is the complete data dictionary for all raw/cleaned tables in the **IT Help-Desk Ticket Analysis** project.  
*(Tip: An Excel-ready CSV copy is also saved at `docs/data_dictionary.csv` so you can open or paste it directly into Excel.)*

| Table | Column | Type | Description | Example / Rule |
| :--- | :--- | :--- | :--- | :--- |
| `dim_locations` | `location_id` | VARCHAR / TEXT | Unique office or workforce location identifier (Primary Key) | `LOC-01`; Format `LOC-XX`, non-null, unique |
| `dim_locations` | `office_name` | VARCHAR / TEXT | Official name of the office campus or remote group | `Bengaluru HQ`; Non-null trimmed text |
| `dim_locations` | `region` | VARCHAR / TEXT | Geographical business region | `South`; Allowed: `North`, `South`, `East`, `West`, `Central`, `Remote` |
| `dim_locations` | `country` | VARCHAR / TEXT | Country where the office operates | `India`; Non-null text |
| `dim_locations` | `employee_count` | INTEGER | Approximate headcount supported at the location | `450`; Integer > 0 |
| `dim_categories` | `category_id` | VARCHAR / TEXT | Unique ticket category identifier (Primary Key) | `CAT-01`; Format `CAT-XX`, non-null, unique |
| `dim_categories` | `category` | VARCHAR / TEXT | High-level IT support domain | `Network & VPN`; Title-cased trimmed text |
| `dim_categories` | `subcategory` | VARCHAR / TEXT | Specific issue type under the main category | `VPN Connectivity`; Non-null trimmed text |
| `dim_categories` | `default_tier` | VARCHAR / TEXT | Default support tier assigned to handle the issue | `L2`; Allowed: `L1`, `L2`, `L3` |
| `dim_categories` | `standard_sla_hours` | INTEGER | Standard target resolution window for the subcategory | `8`; Integer > 0 (hours) |
| `dim_agents` | `agent_id` | VARCHAR / TEXT | Unique support engineer identifier (Primary Key) | `AGT-001`; Format `AGT-XXX` (`AGT-000` = Unassigned Queue) |
| `dim_agents` | `agent_name` | VARCHAR / TEXT | Full name of the IT support agent | `Aarav Sharma`; Trimmed, single-spaced text |
| `dim_agents` | `tier` | VARCHAR / TEXT | Support escalation level of the agent | `L1`; Allowed: `L1`, `L2`, `L3`, `Unassigned` |
| `dim_agents` | `team` | VARCHAR / TEXT | Functional support team name | `Service Desk L1`; Non-null trimmed text |
| `dim_agents` | `region` | VARCHAR / TEXT | Home office region of the agent | `South`; Allowed: `North`, `South`, `East`, `West`, `Central`, `Remote` |
| `dim_agents` | `hire_date` | DATE / TEXT | Date the agent joined the IT department | `2020-05-27`; ISO date `YYYY-MM-DD` |
| `dim_agents` | `is_active` | INTEGER | Flag indicating whether agent is currently active | `1`; `1` = Active, `0` = Inactive |
| `fact_tickets` | `ticket_id` | VARCHAR / TEXT | Unique service desk ticket identifier (Primary Key) | `TKT-10001`; Unique after removing exact duplicates |
| `fact_tickets` | `created_at` | DATETIME / TEXT | Timestamp when the ticket was logged | `2025-03-03 14:53:00`; `YYYY-MM-DD HH:MM:SS` |
| `fact_tickets` | `resolved_at` | DATETIME / TEXT | Timestamp when the ticket was resolved or closed | `2025-03-06 07:01:24`; NULL for `Open`/`In Progress`, else `>= created_at` |
| `fact_tickets` | `requester_dept` | VARCHAR / TEXT | Business department of the employee raising the ticket | `Sales`; Allowed: `Engineering`, `Sales`, `Finance`, `HR`, `Operations`, `Marketing` |
| `fact_tickets` | `location_id` | VARCHAR / TEXT | Foreign Key referencing `dim_locations.location_id` | `LOC-06`; Must exist in `dim_locations` |
| `fact_tickets` | `category_id` | VARCHAR / TEXT | Foreign Key referencing `dim_categories.category_id` | `CAT-09`; Must exist in `dim_categories` |
| `fact_tickets` | `agent_id` | VARCHAR / TEXT | Foreign Key referencing `dim_agents.agent_id` | `AGT-002`; Must exist in `dim_agents` (`AGT-000` if unassigned) |
| `fact_tickets` | `priority` | VARCHAR / TEXT | Urgency level assigned to the ticket | `High`; Allowed: `Critical`, `High`, `Medium`, `Low` |
| `fact_tickets` | `channel` | VARCHAR / TEXT | Intake channel used to submit the ticket | `Portal`; Allowed: `Portal`, `Email`, `Chat`, `Phone`, `Unknown` |
| `fact_tickets` | `status` | VARCHAR / TEXT | Current lifecycle state of the ticket | `Closed`; Allowed: `Open`, `In Progress`, `Resolved`, `Closed` |
| `fact_tickets` | `first_response_mins` | REAL / FLOAT | Minutes elapsed from ticket creation to first agent response | `16.5`; Numeric `>= 0` (missing/negative imputed by priority median) |
| `fact_tickets` | `resolution_hours` | REAL / FLOAT | Total hours taken to resolve the ticket | `12.76`; NULL if Open/In Progress, else `>= 0` |
| `fact_tickets` | `sla_target_hours` | INTEGER | SLA deadline in hours based on ticket priority | `24`; `Critical=4`, `High=8`, `Medium=24`, `Low=72` |
| `fact_tickets` | `csat_score` | REAL / INTEGER | Post-resolution employee satisfaction rating (1–5) | `4`; `1` to `5` or NULL if unrated / invalid |
| `fact_tickets` | `reopened_flag` | INTEGER | Indicates if the ticket was reopened after initial resolution | `0`; `0` = No, `1` = Yes |
