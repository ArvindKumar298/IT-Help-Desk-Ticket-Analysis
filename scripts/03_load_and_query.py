"""
03_load_and_query.py
Creates the SQLite star-schema database (data/helpdesk.db) from sql/schema.sql,
loads cleaned CSVs from data/clean/ (and generates dim_date), verifies foreign keys,
executes all 7 queries in sql/queries.sql, and exports each result as CSV to reports/sql_outputs/.
"""

from pathlib import Path
import re
import sqlite3
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"
DB_PATH = PROJECT_ROOT / "data" / "helpdesk.db"
SCHEMA_PATH = PROJECT_ROOT / "sql" / "schema.sql"
QUERIES_PATH = PROJECT_ROOT / "sql" / "queries.sql"
OUT_DIR = PROJECT_ROOT / "reports" / "sql_outputs"


def build_dim_date(tickets: pd.DataFrame) -> pd.DataFrame:
    created_dates = pd.to_datetime(tickets["created_at"]).dt.normalize().drop_duplicates().sort_values()
    rows = []
    for dt in created_dates:
        rows.append(
            {
                "date_key": int(dt.strftime("%Y%m%d")),
                "full_date": dt.strftime("%Y-%m-%d"),
                "year": int(dt.year),
                "quarter": int((dt.month - 1) // 3 + 1),
                "month_num": int(dt.month),
                "month_name": dt.strftime("%b"),
                "year_month": dt.strftime("%Y-%m"),
                "day_of_week": dt.strftime("%A"),
                "is_weekend": int(dt.dayofweek >= 5),
            }
        )
    return pd.DataFrame(rows)


def parse_named_queries(sql_text: str) -> list[tuple[str, str]]:
    """Splits sql/queries.sql into (query_name, sql_statement) pairs using '-- query: <name>' markers."""
    pattern = re.compile(r"^--\s*query:\s*(\w+)\s*$", re.MULTILINE)
    matches = list(pattern.finditer(sql_text))
    queries = []
    for idx, match in enumerate(matches):
        name = match.group(1)
        start = match.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(sql_text)
        stmt = sql_text[start:end].strip()
        if stmt:
            queries.append((name, stmt))
    return queries


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()

    locs = pd.read_csv(CLEAN_DIR / "dim_locations.csv")
    cats = pd.read_csv(CLEAN_DIR / "dim_categories.csv")
    agents = pd.read_csv(CLEAN_DIR / "dim_agents.csv")
    tickets = pd.read_csv(CLEAN_DIR / "fact_tickets.csv")

    dim_date = build_dim_date(tickets)
    tickets["date_key"] = pd.to_datetime(tickets["created_at"]).dt.strftime("%Y%m%d").astype(int)

    fact_cols = [
        "ticket_id",
        "date_key",
        "location_id",
        "category_id",
        "agent_id",
        "created_at",
        "resolved_at",
        "requester_dept",
        "priority",
        "channel",
        "status",
        "first_response_mins",
        "resolution_hours",
        "sla_target_hours",
        "csat_score",
        "reopened_flag",
    ]
    fact_df = tickets[fact_cols].copy()

    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
        conn.executescript(schema_sql)

        locs.to_sql("dim_location", conn, if_exists="append", index=False)
        cats.to_sql("dim_category", conn, if_exists="append", index=False)
        agents.to_sql("dim_agent", conn, if_exists="append", index=False)
        dim_date.to_sql("dim_date", conn, if_exists="append", index=False)
        fact_df.to_sql("fact_tickets", conn, if_exists="append", index=False)
        conn.commit()

        fk_violations = conn.execute("PRAGMA foreign_key_check;").fetchall()
        if fk_violations:
            raise RuntimeError(f"Foreign key check failed: {fk_violations}")

        print(f"Loaded SQLite DB at {DB_PATH} (0 FK violations):")
        for tbl in ["dim_location", "dim_category", "dim_agent", "dim_date", "fact_tickets"]:
            cnt = conn.execute(f"SELECT COUNT(*) FROM {tbl};").fetchone()[0]
            print(f"  {tbl:14s}: {cnt} rows")

        queries = parse_named_queries(QUERIES_PATH.read_text(encoding="utf-8"))
        print(f"\nExecuting {len(queries)} queries from {QUERIES_PATH.name}:")
        for name, stmt in queries:
            res_df = pd.read_sql_query(stmt, conn)
            out_csv = OUT_DIR / f"{name}.csv"
            res_df.to_csv(out_csv, index=False)
            print(f"  [OK] {name}.csv -> {len(res_df)} rows")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
