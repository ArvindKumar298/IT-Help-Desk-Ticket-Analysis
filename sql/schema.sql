-- P7: Star Schema DDL for SQLite
-- Enable foreign key enforcement in SQLite
PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS fact_tickets;
DROP TABLE IF EXISTS dim_date;
DROP TABLE IF EXISTS dim_agent;
DROP TABLE IF EXISTS dim_category;
DROP TABLE IF EXISTS dim_location;

-- 1. Dimension: Office / Workforce Location
CREATE TABLE dim_location (
    location_id    TEXT PRIMARY KEY,
    office_name    TEXT NOT NULL,
    region         TEXT NOT NULL CHECK (region IN ('North', 'South', 'East', 'West', 'Central', 'Remote')),
    country        TEXT NOT NULL,
    employee_count INTEGER NOT NULL CHECK (employee_count > 0)
);

-- 2. Dimension: Ticket Issue Category
CREATE TABLE dim_category (
    category_id        TEXT PRIMARY KEY,
    category           TEXT NOT NULL,
    subcategory        TEXT NOT NULL,
    default_tier       TEXT NOT NULL CHECK (default_tier IN ('L1', 'L2', 'L3')),
    standard_sla_hours INTEGER NOT NULL CHECK (standard_sla_hours > 0)
);

-- 3. Dimension: Support Agent
CREATE TABLE dim_agent (
    agent_id   TEXT PRIMARY KEY,
    agent_name TEXT NOT NULL,
    tier       TEXT NOT NULL CHECK (tier IN ('L1', 'L2', 'L3', 'Unassigned')),
    team       TEXT NOT NULL,
    region     TEXT NOT NULL CHECK (region IN ('North', 'South', 'East', 'West', 'Central', 'Remote')),
    hire_date  TEXT NOT NULL,
    is_active  INTEGER NOT NULL CHECK (is_active IN (0, 1))
);

-- 4. Dimension: Calendar Date (Conformed Date Dimension)
CREATE TABLE dim_date (
    date_key     INTEGER PRIMARY KEY, -- YYYYMMDD
    full_date    TEXT NOT NULL UNIQUE, -- YYYY-MM-DD
    year         INTEGER NOT NULL CHECK (year >= 2020),
    quarter      INTEGER NOT NULL CHECK (quarter BETWEEN 1 AND 4),
    month_num    INTEGER NOT NULL CHECK (month_num BETWEEN 1 AND 12),
    month_name   TEXT NOT NULL,
    year_month   TEXT NOT NULL, -- YYYY-MM
    day_of_week  TEXT NOT NULL,
    is_weekend   INTEGER NOT NULL CHECK (is_weekend IN (0, 1))
);

-- 5. Fact Table: IT Help-Desk Tickets (Grain: 1 row per unique ticket)
CREATE TABLE fact_tickets (
    ticket_id           TEXT PRIMARY KEY,
    date_key            INTEGER NOT NULL,
    location_id         TEXT NOT NULL,
    category_id         TEXT NOT NULL,
    agent_id            TEXT NOT NULL,
    created_at          TEXT NOT NULL,
    resolved_at         TEXT,
    requester_dept      TEXT NOT NULL,
    priority            TEXT NOT NULL CHECK (priority IN ('Critical', 'High', 'Medium', 'Low')),
    channel             TEXT NOT NULL CHECK (channel IN ('Portal', 'Email', 'Chat', 'Phone', 'Unknown')),
    status              TEXT NOT NULL CHECK (status IN ('Open', 'In Progress', 'Resolved', 'Closed')),
    first_response_mins REAL NOT NULL CHECK (first_response_mins >= 0),
    resolution_hours    REAL CHECK (resolution_hours IS NULL OR resolution_hours >= 0),
    sla_target_hours    INTEGER NOT NULL CHECK (sla_target_hours > 0),
    csat_score          INTEGER CHECK (csat_score IS NULL OR (csat_score BETWEEN 1 AND 5)),
    reopened_flag       INTEGER NOT NULL CHECK (reopened_flag IN (0, 1)),
    FOREIGN KEY (date_key)    REFERENCES dim_date(date_key),
    FOREIGN KEY (location_id) REFERENCES dim_location(location_id),
    FOREIGN KEY (category_id) REFERENCES dim_category(category_id),
    FOREIGN KEY (agent_id)    REFERENCES dim_agent(agent_id)
);

-- Helpful analytical indexes
CREATE INDEX idx_fact_date     ON fact_tickets(date_key);
CREATE INDEX idx_fact_location ON fact_tickets(location_id);
CREATE INDEX idx_fact_category ON fact_tickets(category_id);
CREATE INDEX idx_fact_agent    ON fact_tickets(agent_id);
CREATE INDEX idx_fact_priority ON fact_tickets(priority);
