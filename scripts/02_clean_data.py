"""
02_clean_data.py
Reads raw CSVs from data/raw/, applies documented cleaning rules without silently
dropping rows, logs rows affected per rule to data/clean/data_quality_log.csv,
writes cleaned CSVs to data/clean/, and exports an Excel workbook for Excel/Power BI users.
"""

from pathlib import Path
import re
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"
REPORTS_DIR = PROJECT_ROOT / "reports"


def log_issue(log_rows: list, issue: str, rule_applied: str, rows_affected: int) -> None:
    log_rows.append(
        {
            "issue": issue,
            "rule_applied": rule_applied,
            "rows_affected": int(rows_affected),
        }
    )


def clean_dimensions(log_rows: list):
    # 1. dim_locations
    locs = pd.read_csv(RAW_DIR / "dim_locations.csv")
    orig_region = locs["region"].astype(str)
    locs["region"] = orig_region.str.strip().str.title()
    locs["office_name"] = locs["office_name"].astype(str).str.strip()
    locs["country"] = locs["country"].astype(str).str.strip()
    changed_loc = int((orig_region != locs["region"]).sum())
    log_issue(
        log_rows,
        "dim_locations: inconsistent region text",
        "Trim leading/trailing spaces and convert region to Title Case",
        changed_loc,
    )

    # 2. dim_categories
    cats = pd.read_csv(RAW_DIR / "dim_categories.csv")
    cat_map = {
        "network & vpn": "Network & VPN",
        "hardware & peripherals": "Hardware & Peripherals",
        "access & identity": "Access & Identity",
        "software & email": "Software & Email",
        "security & endpoint": "Security & Endpoint",
    }
    orig_cat = cats["category"].astype(str)
    cats["category"] = orig_cat.str.strip().str.lower().map(lambda x: cat_map.get(x, x.title()))
    cats["subcategory"] = cats["subcategory"].astype(str).str.strip()
    cats["default_tier"] = cats["default_tier"].astype(str).str.strip().str.upper()
    changed_cat = int((orig_cat != cats["category"]).sum())
    log_issue(
        log_rows,
        "dim_categories: inconsistent category text",
        "Trim spaces and standardize category names to canonical labels",
        changed_cat,
    )

    # 3. dim_agents
    agents = pd.read_csv(RAW_DIR / "dim_agents.csv")
    orig_name = agents["agent_name"].astype(str)
    orig_tier = agents["tier"].astype(str)
    orig_reg = agents["region"].astype(str)

    agents["agent_name"] = orig_name.apply(lambda s: re.sub(r"\s+", " ", s.strip()))
    agents["tier"] = orig_tier.str.strip().str.upper()
    agents["region"] = orig_reg.str.strip().str.title()
    agents["team"] = agents["team"].astype(str).str.strip()

    changed_agent_text = int(
        ((orig_name != agents["agent_name"]) | (orig_tier != agents["tier"]) | (orig_reg != agents["region"])).sum()
    )
    log_issue(
        log_rows,
        "dim_agents: messy agent_name, tier, or region text",
        "Collapse multiple spaces in agent_name, uppercase tier, and Title Case region",
        changed_agent_text,
    )

    # Add sentinel AGT-000 for unassigned tickets so no fact row is dropped
    if "AGT-000" not in set(agents["agent_id"]):
        sentinel = pd.DataFrame(
            [
                {
                    "agent_id": "AGT-000",
                    "agent_name": "Unassigned Queue",
                    "tier": "Unassigned",
                    "team": "Triage Queue",
                    "region": "Central",
                    "hire_date": "2020-01-01",
                    "is_active": 1,
                }
            ]
        )
        agents = pd.concat([sentinel, agents], ignore_index=True)

    return locs, cats, agents


def clean_tickets(log_rows: list) -> pd.DataFrame:
    df = pd.read_csv(RAW_DIR / "fact_tickets.csv")
    raw_count = len(df)

    # Rule 1: Remove exact duplicates (logged explicitly)
    dup_mask = df.duplicated(keep="first")
    dup_count = int(dup_mask.sum())
    df = df.loc[~dup_mask].copy().reset_index(drop=True)
    log_issue(
        log_rows,
        "fact_tickets: exact duplicate rows",
        "Keep first occurrence of each exact duplicate ticket row and log removed count",
        dup_count,
    )

    # Rule 2: Standardize priority text
    prio_map = {
        "critical": "Critical",
        "high": "High",
        "med": "Medium",
        "medium": "Medium",
        "low": "Low",
    }
    orig_prio = df["priority"].astype(str)
    df["priority"] = orig_prio.str.strip().str.lower().map(lambda x: prio_map.get(x, x.title()))
    changed_prio = int((orig_prio != df["priority"]).sum())
    log_issue(
        log_rows,
        "fact_tickets: inconsistent priority labels",
        "Trim spaces, normalize case, and map abbreviations (e.g., Med -> Medium)",
        changed_prio,
    )

    # Rule 3: Fill missing channel and standardize channel labels
    miss_chan = int(df["channel"].isna().sum())
    df["channel"] = df["channel"].fillna("Unknown")
    log_issue(
        log_rows,
        "fact_tickets: missing channel values",
        "Fill missing channel values with 'Unknown' to retain all ticket rows",
        miss_chan,
    )

    chan_map = {
        "e-mail": "Email",
        "email": "Email",
        "self-service": "Portal",
        "web portal": "Portal",
        "portal": "Portal",
        "chat": "Chat",
        "phone": "Phone",
        "unknown": "Unknown",
    }
    orig_chan = df["channel"].astype(str)
    df["channel"] = orig_chan.str.strip().str.lower().map(lambda x: chan_map.get(x, x.title()))
    changed_chan = int((orig_chan != df["channel"]).sum())
    log_issue(
        log_rows,
        "fact_tickets: inconsistent channel labels",
        "Trim spaces and map synonymous channel names (e.g., e-mail -> Email, self-service -> Portal)",
        changed_chan,
    )

    # Rule 4: Standardize status text
    status_map = {
        "closed": "Closed",
        "resolved": "Resolved",
        "in_progress": "In Progress",
        "in progress": "In Progress",
        "open": "Open",
    }
    orig_status = df["status"].astype(str)
    df["status"] = orig_status.str.strip().str.lower().map(lambda x: status_map.get(x, x.title()))
    changed_status = int((orig_status != df["status"]).sum())
    log_issue(
        log_rows,
        "fact_tickets: inconsistent status labels",
        "Trim spaces and map status variants (e.g., in_progress -> In Progress)",
        changed_status,
    )

    # Rule 5: Impute missing agent_id with AGT-000
    miss_agent = int(df["agent_id"].isna().sum())
    df["agent_id"] = df["agent_id"].fillna("AGT-000").astype(str).str.strip()
    log_issue(
        log_rows,
        "fact_tickets: missing agent_id",
        "Assign missing agent_id to sentinel 'AGT-000' (Unassigned Queue) to preserve foreign-key integrity",
        miss_agent,
    )

    # Rule 6: Repair invalid negative resolution_hours / resolved_at < created_at
    created_dt = pd.to_datetime(df["created_at"], errors="coerce")
    resolved_dt = pd.to_datetime(df["resolved_at"], errors="coerce")
    closed_mask = df["status"].isin(["Closed", "Resolved"])

    bad_time_mask = closed_mask & (
        (resolved_dt < created_dt) | (df["resolution_hours"].notna() & (df["resolution_hours"] < 0))
    )
    bad_time_count = int(bad_time_mask.sum())
    if bad_time_count > 0:
        for idx in df.index[bad_time_mask]:
            c_dt = created_dt.loc[idx]
            r_dt = resolved_dt.loc[idx]
            hrs = df.loc[idx, "resolution_hours"]
            if pd.notna(hrs) and hrs < 0:
                fixed_hrs = round(abs(float(hrs)), 2)
            elif pd.notna(r_dt) and pd.notna(c_dt):
                fixed_hrs = round(abs((c_dt - r_dt).total_seconds()) / 3600.0, 2)
            else:
                fixed_hrs = np.nan
            df.loc[idx, "resolution_hours"] = fixed_hrs
            if pd.notna(fixed_hrs):
                resolved_dt.loc[idx] = c_dt + pd.Timedelta(hours=fixed_hrs)
                df.loc[idx, "resolved_at"] = resolved_dt.loc[idx].strftime("%Y-%m-%d %H:%M:%S")

    log_issue(
        log_rows,
        "fact_tickets: negative resolution_hours or resolved_at < created_at",
        "Take absolute resolution_hours and recompute resolved_at = created_at + resolution_hours",
        bad_time_count,
    )

    # Rule 7: Recalculate missing resolution_hours for Closed/Resolved tickets
    miss_res_mask = closed_mask & df["resolution_hours"].isna() & resolved_dt.notna() & created_dt.notna()
    miss_res_count = int(miss_res_mask.sum())
    if miss_res_count > 0:
        df.loc[miss_res_mask, "resolution_hours"] = (
            (resolved_dt.loc[miss_res_mask] - created_dt.loc[miss_res_mask]).dt.total_seconds() / 3600.0
        ).round(2)
    log_issue(
        log_rows,
        "fact_tickets: missing resolution_hours on closed/resolved tickets",
        "Calculate resolution_hours from (resolved_at - created_at) in hours",
        miss_res_count,
    )

    # Rule 8: Fix negative and missing first_response_mins using priority median
    valid_resp_medians = (
        df.loc[df["first_response_mins"].notna() & (df["first_response_mins"] >= 0)]
        .groupby("priority")["first_response_mins"]
        .median()
        .round(1)
        .to_dict()
    )

    neg_resp_mask = df["first_response_mins"].notna() & (df["first_response_mins"] < 0)
    neg_resp_count = int(neg_resp_mask.sum())
    for idx in df.index[neg_resp_mask]:
        df.loc[idx, "first_response_mins"] = valid_resp_medians[df.loc[idx, "priority"]]
    log_issue(
        log_rows,
        "fact_tickets: negative first_response_mins",
        "Replace negative first_response_mins with the valid median for that ticket priority",
        neg_resp_count,
    )

    miss_resp_mask = df["first_response_mins"].isna()
    miss_resp_count = int(miss_resp_mask.sum())
    for idx in df.index[miss_resp_mask]:
        df.loc[idx, "first_response_mins"] = valid_resp_medians[df.loc[idx, "priority"]]
    log_issue(
        log_rows,
        "fact_tickets: missing first_response_mins",
        "Impute missing first_response_mins with the valid median for that ticket priority",
        miss_resp_count,
    )

    # Rule 9: Nullify out-of-range CSAT scores (<1 or >5) without dropping ticket rows
    inv_csat_mask = df["csat_score"].notna() & ((df["csat_score"] < 1) | (df["csat_score"] > 5))
    inv_csat_count = int(inv_csat_mask.sum())
    df.loc[inv_csat_mask, "csat_score"] = np.nan
    log_issue(
        log_rows,
        "fact_tickets: out-of-range csat_score (< 1 or > 5)",
        "Set invalid out-of-range CSAT scores to NULL so averages stay valid and ticket rows are preserved",
        inv_csat_count,
    )

    # Ensure clean formatting for integer/nullable columns
    df["sla_target_hours"] = df["sla_target_hours"].astype(int)
    df["reopened_flag"] = df["reopened_flag"].astype(int)
    df["csat_score"] = df["csat_score"].astype("Int64")

    assert len(df) == raw_count - dup_count, "Row count mismatch: unexpected row drop!"
    return df


def main() -> None:
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    log_rows = []
    locs, cats, agents = clean_dimensions(log_rows)
    tickets = clean_tickets(log_rows)

    locs.to_csv(CLEAN_DIR / "dim_locations.csv", index=False)
    cats.to_csv(CLEAN_DIR / "dim_categories.csv", index=False)
    agents.to_csv(CLEAN_DIR / "dim_agents.csv", index=False)
    tickets.to_csv(CLEAN_DIR / "fact_tickets.csv", index=False)

    log_df = pd.DataFrame(log_rows, columns=["issue", "rule_applied", "rows_affected"])
    log_df.to_csv(CLEAN_DIR / "data_quality_log.csv", index=False)

    # Export multi-sheet Excel workbook for Excel & Power BI convenience
    xlsx_path = REPORTS_DIR / "IT_HelpDesk_Clean_Data.xlsx"
    with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
        tickets.to_excel(writer, sheet_name="fact_tickets", index=False)
        locs.to_excel(writer, sheet_name="dim_locations", index=False)
        cats.to_excel(writer, sheet_name="dim_categories", index=False)
        agents.to_excel(writer, sheet_name="dim_agents", index=False)
        log_df.to_excel(writer, sheet_name="data_quality_log", index=False)

    print("Cleaned CSVs written to:", CLEAN_DIR)
    print("Excel workbook written to:", xlsx_path)
    print("\nData Quality Log:")
    print(log_df.to_string(index=False))


if __name__ == "__main__":
    main()
