# P7 — Star Schema Data Model (SQLite & Oracle Guide)

## 1. Star Schema Overview
- **Fact Table (`fact_tickets`):** Grain is **1 row per unique IT help-desk ticket**. Stores quantitative measures (`first_response_mins`, `resolution_hours`, `sla_target_hours`, `csat_score`, `reopened_flag`) and degenerate/ticket attributes (`ticket_id`, `priority`, `channel`, `status`, `requester_dept`).
- **Dimension Tables:**
  - `dim_date`: Conformed calendar attributes (`date_key` `YYYYMMDD`, `year`, `quarter`, `month_num`, `month_name`, `year_month`, `day_of_week`, `is_weekend`).
  - `dim_location`: Office campus and region attributes (`Bengaluru HQ`, `South`, `employee_count`).
  - `dim_category`: Issue category, subcategory, default tier, and standard SLA.
  - `dim_agent`: Support engineer tier (`L1`/`L2`/`L3`/`Unassigned`), team, home region, and active flag.

---

## 2. SQLite `CREATE TABLE` Statements
See [`sql/schema.sql`](file:///d:/Downloading/Workshop/VM%20project/sql/schema.sql) for the full executable DDL with `PRIMARY KEY`, `FOREIGN KEY`, and `CHECK` constraints.

---

## 3. What Must Change for Oracle Database
If you deploy this exact schema to **Oracle (19c/21c/23ai)** instead of SQLite, make these changes:

| Feature | SQLite (`sql/schema.sql`) | Oracle Equivalent |
| :--- | :--- | :--- |
| Foreign key toggle | `PRAGMA foreign_keys = ON;` | Remove this line; Oracle enforces foreign keys by default. |
| Table drops | `DROP TABLE IF EXISTS ...;` | Use `DROP TABLE fact_tickets CASCADE CONSTRAINTS;` (or Oracle 23ai `DROP TABLE IF EXISTS`). |
| String types | `TEXT` | `VARCHAR2(n)` (e.g., `VARCHAR2(20)` for IDs, `VARCHAR2(100)` for names). |
| Numeric types | `INTEGER`, `REAL` | `NUMBER(10)` for integers, `NUMBER(10, 2)` for decimals (`resolution_hours`, `first_response_mins`), `NUMBER(1)` for flags. |
| Date & timestamp | `TEXT` (`'YYYY-MM-DD HH:MM:SS'`) | `DATE` (for `hire_date`, `full_date`) and `TIMESTAMP` (for `created_at`, `resolved_at`), loaded with `TO_DATE` / `TO_TIMESTAMP`. |
| Surrogate auto-ID (if used) | `INTEGER PRIMARY KEY AUTOINCREMENT` | `NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY` |
| `CHECK` syntax | `CHECK (csat_score IS NULL OR (csat_score BETWEEN 1 AND 5))` | `CHECK (csat_score BETWEEN 1 AND 5)` works directly in Oracle because Oracle `CHECK` allows `NULL` unless `NOT NULL` is also specified. |

---

## 4. ER Diagram Description (For Drawing in draw.io)
Draw **1 central Fact box (`fact_tickets`)** surrounded by **4 Dimension boxes** in a star layout:

1. **`dim_date`** (Top-Left) — PK: `date_key` (`1` to `N` `fact_tickets.date_key`)
   - Attributes: `full_date`, `year`, `quarter`, `month_num`, `month_name`, `year_month`, `day_of_week`, `is_weekend`
2. **`dim_location`** (Top-Right) — PK: `location_id` (`1` to `N` `fact_tickets.location_id`)
   - Attributes: `office_name`, `region`, `country`, `employee_count`
3. **`dim_category`** (Bottom-Left) — PK: `category_id` (`1` to `N` `fact_tickets.category_id`)
   - Attributes: `category`, `subcategory`, `default_tier`, `standard_sla_hours`
4. **`dim_agent`** (Bottom-Right) — PK: `agent_id` (`1` to `N` `fact_tickets.agent_id`)
   - Attributes: `agent_name`, `tier`, `team`, `region`, `hire_date`, `is_active`
5. **`fact_tickets`** (Center) — PK: `ticket_id`; FKs: `date_key`, `location_id`, `category_id`, `agent_id`
   - Attributes: `created_at`, `resolved_at`, `requester_dept`, `priority`, `channel`, `status`, `first_response_mins`, `resolution_hours`, `sla_target_hours`, `csat_score`, `reopened_flag`

In **draw.io**: use **Entity Relation** shapes, mark `PK` in bold/underlined at the top of each box, place a divider line, list `FK` attributes in italics inside `fact_tickets`, and connect each dimension's `1` side (`|`) to `fact_tickets`'s `many` side (`crow's foot`).

```mermaid
erDiagram
    DIM_DATE ||--o{ FACT_TICKETS : "date_key"
    DIM_LOCATION ||--o{ FACT_TICKETS : "location_id"
    DIM_CATEGORY ||--o{ FACT_TICKETS : "category_id"
    DIM_AGENT ||--o{ FACT_TICKETS : "agent_id"

    DIM_DATE {
        int date_key PK
        text full_date
        int year
        int quarter
        int month_num
        text month_name
        text year_month
        text day_of_week
        int is_weekend
    }
    DIM_LOCATION {
        text location_id PK
        text office_name
        text region
        text country
        int employee_count
    }
    DIM_CATEGORY {
        text category_id PK
        text category
        text subcategory
        text default_tier
        int standard_sla_hours
    }
    DIM_AGENT {
        text agent_id PK
        text agent_name
        text tier
        text team
        text region
        text hire_date
        int is_active
    }
    FACT_TICKETS {
        text ticket_id PK
        int date_key FK
        text location_id FK
        text category_id FK
        text agent_id FK
        text created_at
        text resolved_at
        text requester_dept
        text priority
        text channel
        text status
        real first_response_mins
        real resolution_hours
        int sla_target_hours
        int csat_score
        int reopened_flag
    }
```
