"""
01_generate_raw_data.py
Generates a reproducible synthetic IT Help-Desk dataset (fixed seed = 42)
into data/raw/ with realistic operational patterns and controlled data-quality defects.
"""

from pathlib import Path
from datetime import datetime, timedelta
import numpy as np
import pandas as pd

SEED = 42
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"


def build_locations() -> pd.DataFrame:
    rows = [
        ("LOC-01", "Bengaluru HQ", "South", "India", 450),
        ("LOC-02", "Mumbai Hub", "West", "India", 320),
        ("LOC-03", "Delhi NCR Office", "North", "India", 280),
        ("LOC-04", "Kolkata Center", "East", "India", 160),
        ("LOC-05", "Indore Operations", "Central", "India", 140),
        ("LOC-06", "Remote Workforce", "Remote", "India", 250),
    ]
    return pd.DataFrame(
        rows,
        columns=["location_id", "office_name", "region", "country", "employee_count"],
    )


def build_categories() -> pd.DataFrame:
    rows = [
        ("CAT-01", "Network & VPN", "VPN Connectivity", "L2", 8),
        ("CAT-02", "Network & VPN", "Wi-Fi / LAN Outage", "L2", 4),
        ("CAT-03", "Hardware & Peripherals", "Laptop / Battery Issue", "L2", 24),
        ("CAT-04", "Hardware & Peripherals", "Monitor / Dock Issue", "L1", 24),
        ("CAT-05", "Hardware & Peripherals", "Printer / Scanner", "L1", 48),
        ("CAT-06", "Access & Identity", "Password / MFA Reset", "L1", 4),
        ("CAT-07", "Access & Identity", "Role & App Access", "L1", 12),
        ("CAT-08", "Software & Email", "Microsoft 365 / Email", "L1", 12),
        ("CAT-09", "Software & Email", "Software Installation", "L1", 24),
        ("CAT-10", "Software & Email", "ERP / Internal Tools", "L3", 16),
        ("CAT-11", "Security & Endpoint", "Antivirus / Phishing Alert", "L3", 4),
        ("CAT-12", "Security & Endpoint", "OS Patching / Blue Screen", "L2", 16),
    ]
    return pd.DataFrame(
        rows,
        columns=[
            "category_id",
            "category",
            "subcategory",
            "default_tier",
            "standard_sla_hours",
        ],
    )


def build_agents(rng: np.random.Generator) -> pd.DataFrame:
    first_names = [
        "Aarav", "Priya", "Rohan", "Neha", "Vikram", "Ananya", "Karan", "Sneha",
        "Arjun", "Divya", "Siddharth", "Pooja", "Rahul", "Meera", "Aditya",
        "Kavya", "Nikhil", "Riya", "Varun", "Ishita", "Manish", "Tanvi",
        "Suresh", "Shreya", "Deepak", "Nandini", "Gaurav", "Aditi", "Pranav", "Swati",
    ]
    last_names = [
        "Sharma", "Verma", "Patel", "Iyer", "Nair", "Reddy", "Gupta", "Mehta",
        "Joshi", "Kulkarni", "Rao", "Singh", "Kapoor", "Das", "Bhat",
    ]
    tiers = (["L1"] * 16) + (["L2"] * 9) + (["L3"] * 5)
    team_map = {"L1": "Service Desk L1", "L2": "Infrastructure & Desktop", "L3": "App & Security Eng"}
    regions = ["South", "West", "North", "East", "Central", "Remote"]

    rows = []
    start_hire = datetime(2020, 1, 15)
    for i in range(30):
        tier = tiers[i]
        region = regions[i % len(regions)]
        hire_dt = start_hire + timedelta(days=int(rng.integers(0, 1500)))
        name = f"{first_names[i]} {last_names[i % len(last_names)]}"
        rows.append(
            (
                f"AGT-{i + 1:03d}",
                name,
                tier,
                team_map[tier],
                region,
                hire_dt.strftime("%Y-%m-%d"),
                1,
            )
        )
    return pd.DataFrame(
        rows,
        columns=["agent_id", "agent_name", "tier", "team", "region", "hire_date", "is_active"],
    )


def build_tickets(
    rng: np.random.Generator,
    locations: pd.DataFrame,
    categories: pd.DataFrame,
    agents: pd.DataFrame,
    n_tickets: int = 2500,
) -> pd.DataFrame:
    # Monthly weights: spikes in March (audit/access) and Sep-Oct (OS & VPN rollout)
    month_weights = np.array([0.072, 0.068, 0.098, 0.075, 0.076, 0.078, 0.080, 0.082, 0.105, 0.106, 0.084, 0.076])
    month_weights /= month_weights.sum()

    loc_ids = locations["location_id"].tolist()
    loc_weights = np.array([0.24, 0.19, 0.17, 0.11, 0.09, 0.20])

    cat_ids = categories["category_id"].tolist()
    cat_weights = np.array([0.13, 0.05, 0.11, 0.06, 0.05, 0.15, 0.09, 0.11, 0.08, 0.06, 0.05, 0.06])
    cat_weights /= cat_weights.sum()

    depts = ["Engineering", "Sales", "Finance", "HR", "Operations", "Marketing"]
    dept_weights = [0.28, 0.22, 0.13, 0.10, 0.17, 0.10]

    priorities = ["Critical", "High", "Medium", "Low"]
    sla_by_priority = {"Critical": 4, "High": 8, "Medium": 24, "Low": 72}

    channels = ["Portal", "Email", "Chat", "Phone"]
    channel_weights = [0.40, 0.28, 0.20, 0.12]

    cat_lookup = categories.set_index("category_id").to_dict("index")
    loc_lookup = locations.set_index("location_id").to_dict("index")
    agents_by_tier = {
        t: agents.loc[agents["tier"] == t, "agent_id"].tolist() for t in ["L1", "L2", "L3"]
    }

    days_in_month = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]

    records = []
    for idx in range(n_tickets):
        ticket_id = f"TKT-{10001 + idx}"
        month = int(rng.choice(np.arange(1, 13), p=month_weights))
        day = int(rng.integers(1, days_in_month[month - 1] + 1))
        hour = int(rng.integers(8, 20))
        minute = int(rng.integers(0, 60))
        created_dt = datetime(2025, month, day, hour, minute, 0)

        loc_id = str(rng.choice(loc_ids, p=loc_weights))
        region = loc_lookup[loc_id]["region"]

        # Remote & East experience slightly more VPN/Network issues
        if region in ("Remote", "East") and rng.random() < 0.22:
            cat_id = "CAT-01"
        else:
            cat_id = str(rng.choice(cat_ids, p=cat_weights))

        cat_info = cat_lookup[cat_id]
        tier = cat_info["default_tier"]
        agent_id = str(rng.choice(agents_by_tier[tier]))

        dept = str(rng.choice(depts, p=dept_weights))
        channel = str(rng.choice(channels, p=channel_weights))

        # Priority distribution depends mildly on category
        if cat_info["category"] in ("Security & Endpoint", "Network & VPN"):
            p_weights = [0.16, 0.34, 0.36, 0.14]
        else:
            p_weights = [0.07, 0.23, 0.45, 0.25]
        priority = str(rng.choice(priorities, p=p_weights))
        sla_target = sla_by_priority[priority]

        # Status: ~93% Closed/Resolved, ~7% Open/In Progress (mostly Dec)
        if month == 12 and day >= 20 and rng.random() < 0.45:
            status = str(rng.choice(["Open", "In Progress"], p=[0.45, 0.55]))
        elif rng.random() < 0.03:
            status = str(rng.choice(["Open", "In Progress"], p=[0.40, 0.60]))
        else:
            status = str(rng.choice(["Closed", "Resolved"], p=[0.72, 0.28]))

        # First response time (mins): Email is slower than Chat/Portal
        base_resp = {"Critical": 12, "High": 25, "Medium": 55, "Low": 95}[priority]
        if channel == "Email":
            base_resp *= 1.65
        elif channel == "Chat":
            base_resp *= 0.70
        elif channel == "Portal":
            base_resp *= 0.90
        first_resp = round(float(max(2.0, rng.gamma(shape=2.4, scale=base_resp / 2.4))), 1)

        if status in ("Open", "In Progress"):
            resolved_str = ""
            res_hours = np.nan
            csat = np.nan
            reopened = 0
        else:
            # Resolution hours model: Network & Hardware + Remote/East + Email take longer
            base_res = {"Critical": 3.1, "High": 6.4, "Medium": 16.5, "Low": 36.0}[priority]
            if cat_info["category"] == "Network & VPN":
                base_res *= 1.38
            elif cat_info["category"] == "Hardware & Peripherals":
                base_res *= 1.32
            elif cat_info["category"] == "Access & Identity":
                base_res *= 0.72

            if region == "Remote":
                base_res *= 1.25
            elif region == "East":
                base_res *= 1.20
            elif region == "South":
                base_res *= 0.88

            if channel == "Email":
                base_res *= 1.25
            elif channel == "Portal":
                base_res *= 0.90

            # Seasonal pressure in Sep-Oct and Mar
            if month in (3, 9, 10):
                base_res *= 1.15

            res_hours = round(float(max(0.25, rng.lognormal(mean=np.log(base_res), sigma=0.52))), 2)
            resolved_dt = created_dt + timedelta(hours=res_hours)
            resolved_str = resolved_dt.strftime("%Y-%m-%d %H:%M:%S")

            breached = res_hours > sla_target
            reopen_prob = 0.06 + (0.08 if breached else 0.0) + (0.05 if channel == "Email" else 0.0)
            reopened = int(rng.random() < reopen_prob)

            # CSAT (1-5): ~82% response rate; lower if breached or reopened
            if rng.random() < 0.82:
                mean_csat = 4.35 - (0.95 if breached else 0.0) - (0.75 if reopened else 0.0)
                raw_score = int(np.clip(round(rng.normal(mean_csat, 0.65)), 1, 5))
                csat = float(raw_score)
            else:
                csat = np.nan

        records.append(
            {
                "ticket_id": ticket_id,
                "created_at": created_dt.strftime("%Y-%m-%d %H:%M:%S"),
                "resolved_at": resolved_str,
                "requester_dept": dept,
                "location_id": loc_id,
                "category_id": cat_id,
                "agent_id": agent_id,
                "priority": priority,
                "channel": channel,
                "status": status,
                "first_response_mins": first_resp,
                "resolution_hours": res_hours,
                "sla_target_hours": sla_target,
                "csat_score": csat,
                "reopened_flag": reopened,
            }
        )

    return pd.DataFrame(records)


def inject_quality_issues(
    rng: np.random.Generator,
    locations: pd.DataFrame,
    categories: pd.DataFrame,
    agents: pd.DataFrame,
    tickets: pd.DataFrame,
):
    locations = locations.copy()
    categories = categories.copy()
    agents = agents.copy()
    tickets = tickets.copy()

    # 1. Dimension text inconsistencies
    locations.loc[0, "region"] = " south "
    locations.loc[2, "region"] = "NORTH"

    categories.loc[0, "category"] = " network & vpn "
    categories.loc[5, "category"] = "ACCESS & IDENTITY"

    agents.loc[0, "agent_name"] = "  Aarav   Sharma "
    agents.loc[1, "tier"] = "l1"
    agents.loc[16, "tier"] = " l2 "
    agents.loc[2, "region"] = "north "
    agents.loc[7, "region"] = "WEST"

    # 2. Fact missing values
    closed_idx = tickets.index[tickets["status"].isin(["Closed", "Resolved"])].to_numpy()
    all_idx = tickets.index.to_numpy()

    miss_agent_idx = rng.choice(all_idx, size=35, replace=False)
    tickets.loc[miss_agent_idx, "agent_id"] = np.nan

    miss_resp_idx = rng.choice(all_idx, size=60, replace=False)
    tickets.loc[miss_resp_idx, "first_response_mins"] = np.nan

    miss_chan_idx = rng.choice(all_idx, size=30, replace=False)
    tickets.loc[miss_chan_idx, "channel"] = np.nan

    miss_res_idx = rng.choice(closed_idx, size=25, replace=False)
    tickets.loc[miss_res_idx, "resolution_hours"] = np.nan

    # 3. Fact invalid values (disjoint subsets of closed/all where appropriate)
    remaining_closed = np.setdiff1d(closed_idx, miss_res_idx)
    inv_res_idx = rng.choice(remaining_closed, size=18, replace=False)
    for i in inv_res_idx:
        c_dt = pd.to_datetime(tickets.loc[i, "created_at"])
        hrs = float(tickets.loc[i, "resolution_hours"])
        # Corrupt by storing negative duration and resolved_at before created_at
        tickets.loc[i, "resolution_hours"] = -abs(hrs)
        tickets.loc[i, "resolved_at"] = (c_dt - timedelta(hours=abs(hrs))).strftime("%Y-%m-%d %H:%M:%S")

    remaining_resp = np.setdiff1d(all_idx, miss_resp_idx)
    inv_resp_idx = rng.choice(remaining_resp, size=22, replace=False)
    tickets.loc[inv_resp_idx, "first_response_mins"] = -rng.integers(5, 40, size=22).astype(float)

    csat_valid_idx = tickets.index[tickets["csat_score"].notna()].to_numpy()
    inv_csat_idx = rng.choice(csat_valid_idx, size=28, replace=False)
    tickets.loc[inv_csat_idx, "csat_score"] = rng.choice([0.0, 6.0, 9.0, -1.0], size=28)

    # 4. Fact inconsistent text labels
    prio_variants = {
        "Critical": ["critical", " CRITICAL "],
        "High": [" high ", "HIGH"],
        "Medium": ["Med", "medium ", "MEDIUM"],
        "Low": ["low ", "LOW"],
    }
    messy_prio_idx = rng.choice(all_idx, size=180, replace=False)
    for i in messy_prio_idx:
        val = tickets.loc[i, "priority"]
        tickets.loc[i, "priority"] = str(rng.choice(prio_variants[val]))

    chan_variants = {
        "Email": ["e-mail", "EMAIL ", " email"],
        "Portal": ["self-service", "web portal", "PORTAL "],
        "Chat": ["chat ", "CHAT"],
        "Phone": ["phone ", "PHONE"],
    }
    valid_chan_idx = tickets.index[tickets["channel"].notna()].to_numpy()
    messy_chan_idx = rng.choice(valid_chan_idx, size=160, replace=False)
    for i in messy_chan_idx:
        val = tickets.loc[i, "channel"]
        tickets.loc[i, "channel"] = str(rng.choice(chan_variants[val]))

    status_variants = {
        "Closed": ["closed", "CLOSED "],
        "Resolved": ["resolved ", "RESOLVED"],
        "In Progress": ["in_progress", "In progress "],
        "Open": ["open ", "OPEN"],
    }
    messy_stat_idx = rng.choice(all_idx, size=150, replace=False)
    for i in messy_stat_idx:
        val = tickets.loc[i, "status"]
        tickets.loc[i, "status"] = str(rng.choice(status_variants[val]))

    # 5. Exact duplicate rows (25 rows)
    dup_rows = tickets.sample(n=25, random_state=SEED)
    tickets = pd.concat([tickets, dup_rows], ignore_index=True)

    return locations, categories, agents, tickets


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)

    locations = build_locations()
    categories = build_categories()
    agents = build_agents(rng)
    tickets = build_tickets(rng, locations, categories, agents, n_tickets=2500)

    locations_raw, categories_raw, agents_raw, tickets_raw = inject_quality_issues(
        rng, locations, categories, agents, tickets
    )

    locations_raw.to_csv(RAW_DIR / "dim_locations.csv", index=False)
    categories_raw.to_csv(RAW_DIR / "dim_categories.csv", index=False)
    agents_raw.to_csv(RAW_DIR / "dim_agents.csv", index=False)
    tickets_raw.to_csv(RAW_DIR / "fact_tickets.csv", index=False)

    print("Generated raw CSVs in:", RAW_DIR)
    print(f"  dim_locations.csv : {len(locations_raw)} rows")
    print(f"  dim_categories.csv: {len(categories_raw)} rows")
    print(f"  dim_agents.csv    : {len(agents_raw)} rows")
    print(f"  fact_tickets.csv  : {len(tickets_raw)} rows (includes 25 duplicates)")


if __name__ == "__main__":
    main()
