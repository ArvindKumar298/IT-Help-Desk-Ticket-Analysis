"""
04_analyze_and_plot.py
Computes help-desk KPIs on the cleaned dataset (data/clean/), saves them to reports/kpis.json,
and generates 4 labeled PNG charts in reports/charts/:
  1. Monthly ticket volume & SLA compliance trend
  2. Regional performance (SLA compliance % & average resolution hours)
  3. Ticket volume & SLA breaches by category
  4. Problem area heatmap (SLA breach rate % by Category x Channel)
"""

import json
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# =============================================================================
# ASSUMPTIONS (documented per project requirements):
# 1. SLA compliance, MTTR (mean/median resolution hours), and reopen rate are
#    calculated strictly on Closed and Resolved tickets (in-flight Open and
#    In Progress tickets do not yet have final resolution times).
# 2. First response time (minutes) is evaluated across all 2,500 unique tickets.
# 3. CSAT average is computed over tickets with a valid rating (1-5); NULL/unrated
#    and invalidated out-of-range responses are excluded from the CSAT denominator.
# 4. A ticket is considered SLA-compliant when resolution_hours <= sla_target_hours.
# =============================================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"
REPORTS_DIR = PROJECT_ROOT / "reports"
CHARTS_DIR = REPORTS_DIR / "charts"


def load_clean_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    tickets = pd.read_csv(CLEAN_DIR / "fact_tickets.csv")
    locs = pd.read_csv(CLEAN_DIR / "dim_locations.csv")
    cats = pd.read_csv(CLEAN_DIR / "dim_categories.csv")
    agents = pd.read_csv(CLEAN_DIR / "dim_agents.csv")

    tickets["created_dt"] = pd.to_datetime(tickets["created_at"])
    tickets["year_month"] = tickets["created_dt"].dt.to_period("M").astype(str)
    tickets["is_closed"] = tickets["status"].isin(["Closed", "Resolved"])
    tickets["sla_met"] = np.where(
        tickets["is_closed"],
        tickets["resolution_hours"] <= tickets["sla_target_hours"],
        np.nan,
    )
    tickets["sla_breached"] = np.where(
        tickets["is_closed"],
        tickets["resolution_hours"] > tickets["sla_target_hours"],
        np.nan,
    )

    merged = (
        tickets.merge(locs[["location_id", "office_name", "region", "employee_count"]], on="location_id", how="left")
        .merge(cats[["category_id", "category", "subcategory", "default_tier"]], on="category_id", how="left")
        .merge(agents[["agent_id", "agent_name", "tier", "team"]], on="agent_id", how="left")
    )
    return merged, locs, cats, agents


def compute_kpis(df: pd.DataFrame) -> dict:
    closed = df[df["is_closed"]].copy()

    total_tickets = int(len(df))
    closed_count = int(len(closed))
    in_flight_count = int(total_tickets - closed_count)

    sla_met_count = int(closed["sla_met"].sum())
    sla_breach_count = int(closed["sla_breached"].sum())
    sla_compliance_pct = round(100.0 * sla_met_count / closed_count, 2)
    sla_breach_rate_pct = round(100.0 * sla_breach_count / closed_count, 2)

    avg_first_resp = round(float(df["first_response_mins"].mean()), 2)
    median_first_resp = round(float(df["first_response_mins"].median()), 2)
    avg_res_hours = round(float(closed["resolution_hours"].mean()), 2)
    median_res_hours = round(float(closed["resolution_hours"].median()), 2)

    reopened_count = int(closed["reopened_flag"].sum())
    reopen_rate_pct = round(100.0 * reopened_count / closed_count, 2)
    avg_csat = round(float(closed["csat_score"].dropna().mean()), 2)
    csat_responses = int(closed["csat_score"].notna().sum())

    # Monthly peak
    monthly_counts = df.groupby("year_month").size()
    peak_month = str(monthly_counts.idxmax())
    peak_month_tickets = int(monthly_counts.max())

    # Top bottleneck category (by breach count)
    cat_breaches = closed.groupby("category").agg(
        closed_tickets=("ticket_id", "count"),
        breaches=("sla_breached", "sum"),
        avg_res=("resolution_hours", "mean"),
    )
    cat_breaches["breach_rate_pct"] = (100.0 * cat_breaches["breaches"] / cat_breaches["closed_tickets"]).round(2)
    top_cat = str(cat_breaches["breaches"].idxmax())

    # Worst & best regions (by SLA compliance)
    reg_stats = closed.groupby("region").agg(
        closed_tickets=("ticket_id", "count"),
        sla_met=("sla_met", "sum"),
        avg_res=("resolution_hours", "mean"),
    )
    reg_stats["sla_pct"] = (100.0 * reg_stats["sla_met"] / reg_stats["closed_tickets"]).round(2)
    worst_region = str(reg_stats["sla_pct"].idxmin())
    best_region = str(reg_stats["sla_pct"].idxmax())

    kpis = {
        "dataset_period": "2025-01 to 2025-12",
        "total_tickets": total_tickets,
        "closed_or_resolved_tickets": closed_count,
        "open_or_in_progress_tickets": in_flight_count,
        "sla_met_tickets": sla_met_count,
        "sla_breached_tickets": sla_breach_count,
        "sla_compliance_pct": sla_compliance_pct,
        "sla_breach_rate_pct": sla_breach_rate_pct,
        "avg_first_response_mins": avg_first_resp,
        "median_first_response_mins": median_first_resp,
        "avg_resolution_hours_mttr": avg_res_hours,
        "median_resolution_hours": median_res_hours,
        "reopened_tickets": reopened_count,
        "reopen_rate_pct": reopen_rate_pct,
        "avg_csat_score": avg_csat,
        "csat_response_count": csat_responses,
        "peak_month": peak_month,
        "peak_month_tickets": peak_month_tickets,
        "top_breach_category": top_cat,
        "top_breach_category_count": int(cat_breaches.loc[top_cat, "breaches"]),
        "top_breach_category_rate_pct": float(cat_breaches.loc[top_cat, "breach_rate_pct"]),
        "lowest_sla_region": worst_region,
        "lowest_sla_region_pct": float(reg_stats.loc[worst_region, "sla_pct"]),
        "highest_sla_region": best_region,
        "highest_sla_region_pct": float(reg_stats.loc[best_region, "sla_pct"]),
    }
    return kpis


def plot_monthly_trend(df: pd.DataFrame) -> Path:
    monthly = df.groupby("year_month").agg(
        total_tickets=("ticket_id", "count"),
        closed_tickets=("is_closed", "sum"),
        sla_met=("sla_met", "sum"),
    ).reset_index()
    monthly["sla_pct"] = 100.0 * monthly["sla_met"] / monthly["closed_tickets"]

    fig, ax1 = plt.subplots(figsize=(11, 5.5))
    x = np.arange(len(monthly))
    bars = ax1.bar(x, monthly["total_tickets"], color="#4C78A8", alpha=0.85, label="Total Tickets")
    ax1.set_xlabel("Month (2025)", fontsize=11)
    ax1.set_ylabel("Ticket Volume", color="#2B4C7E", fontsize=11)
    ax1.set_xticks(x)
    ax1.set_xticklabels(monthly["year_month"], rotation=45, ha="right")
    ax1.set_ylim(0, monthly["total_tickets"].max() * 1.22)
    ax1.grid(axis="y", linestyle="--", alpha=0.35)

    for bar in bars:
        h = bar.get_height()
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            16,
            f"{int(h)}",
            ha="center",
            va="bottom",
            fontsize=8.5,
            fontweight="bold",
            color="white",
        )

    ax2 = ax1.twinx()
    ax2.plot(x, monthly["sla_pct"], color="#E45756", marker="o", linewidth=2.4, label="SLA Compliance %")
    ax2.axhline(85, color="#54A24B", linestyle=":", linewidth=1.6, label="85% SLA Target")
    ax2.set_ylabel("SLA Compliance (%)", color="#B83232", fontsize=11)
    ax2.set_ylim(45, 95)

    for xi, yi in zip(x, monthly["sla_pct"]):
        ax2.text(
            xi,
            yi + 1.4,
            f"{yi:.1f}%",
            ha="center",
            va="bottom",
            fontsize=8,
            fontweight="bold",
            color="#8B1A1A",
            bbox=dict(boxstyle="round,pad=0.15", facecolor="white", edgecolor="none", alpha=0.75),
        )

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left", frameon=True)

    plt.title("Monthly IT Help-Desk Ticket Volume vs. SLA Compliance (2025)", fontsize=13, fontweight="bold", pad=12)
    plt.tight_layout()
    out = CHARTS_DIR / "01_monthly_trend.png"
    plt.savefig(out, dpi=150)
    plt.close(fig)
    return out


def plot_by_region(df: pd.DataFrame) -> Path:
    closed = df[df["is_closed"]]
    reg = closed.groupby("region").agg(
        total_tickets=("ticket_id", "count"),
        sla_met=("sla_met", "sum"),
        avg_res=("resolution_hours", "mean"),
    ).reset_index()
    reg["sla_pct"] = 100.0 * reg["sla_met"] / reg["total_tickets"]
    reg = reg.sort_values("sla_pct", ascending=True)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))

    colors_sla = ["#E45756" if v < 60 else ("#F58518" if v < 70 else "#54A24B") for v in reg["sla_pct"]]
    bars1 = ax1.barh(reg["region"], reg["sla_pct"], color=colors_sla)
    ax1.axvline(85, color="#333333", linestyle="--", linewidth=1.2, label="Target (85%)")
    ax1.set_xlim(0, 100)
    ax1.set_xlabel("SLA Compliance (%)", fontsize=10.5)
    ax1.set_ylabel("Region", fontsize=10.5)
    ax1.set_title("SLA Compliance % by Region", fontsize=11.5, fontweight="bold")
    ax1.grid(axis="x", linestyle="--", alpha=0.35)
    ax1.legend(loc="lower right")
    for b in bars1:
        w = b.get_width()
        ax1.text(w + 1.2, b.get_y() + b.get_height() / 2, f"{w:.1f}%", va="center", fontsize=9)

    bars2 = ax2.barh(reg["region"], reg["avg_res"], color="#4C78A8")
    ax2.set_xlim(0, reg["avg_res"].max() * 1.22)
    ax2.set_xlabel("Average Resolution Time (Hours)", fontsize=10.5)
    ax2.set_title("Mean Time to Resolution (MTTR) by Region", fontsize=11.5, fontweight="bold")
    ax2.grid(axis="x", linestyle="--", alpha=0.35)
    for b in bars2:
        w = b.get_width()
        ax2.text(w + 0.4, b.get_y() + b.get_height() / 2, f"{w:.1f}h", va="center", fontsize=9)

    plt.suptitle("Regional Help-Desk Service Performance (Closed & Resolved Tickets)", fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = CHARTS_DIR / "02_by_region.png"
    plt.savefig(out, dpi=150)
    plt.close(fig)
    return out


def plot_by_category(df: pd.DataFrame) -> Path:
    closed = df[df["is_closed"]]
    cat = df.groupby("category").agg(total_tickets=("ticket_id", "count")).reset_index()
    cat_closed = closed.groupby("category").agg(
        sla_breaches=("sla_breached", "sum"),
        closed_tickets=("ticket_id", "count"),
    ).reset_index()
    cat = cat.merge(cat_closed, on="category").sort_values("total_tickets", ascending=True)
    cat["sla_met"] = cat["closed_tickets"] - cat["sla_breaches"]
    cat["open_tickets"] = cat["total_tickets"] - cat["closed_tickets"]

    fig, ax = plt.subplots(figsize=(10.5, 5.5))
    y = np.arange(len(cat))
    ax.barh(y, cat["sla_met"], color="#54A24B", label="Closed Within SLA")
    ax.barh(y, cat["sla_breaches"], left=cat["sla_met"], color="#E45756", label="SLA Breached")
    ax.barh(y, cat["open_tickets"], left=cat["sla_met"] + cat["sla_breaches"], color="#BAB0AC", label="Open / In Progress")

    ax.set_yticks(y)
    ax.set_yticklabels(cat["category"], fontsize=10)
    ax.set_xlabel("Number of Tickets", fontsize=11)
    ax.set_ylabel("IT Issue Category", fontsize=11)
    ax.set_xlim(0, cat["total_tickets"].max() * 1.42)
    ax.grid(axis="x", linestyle="--", alpha=0.35)
    ax.legend(loc="lower right", frameon=True)

    for yi, (_, row) in enumerate(cat.iterrows()):
        breach_pct = 100.0 * row["sla_breaches"] / row["closed_tickets"]
        ax.text(
            row["total_tickets"] + 8,
            yi,
            f"{int(row['total_tickets'])} total ({int(row['sla_breaches'])} breaches, {breach_pct:.1f}%)",
            va="center",
            fontsize=8.8,
        )

    plt.title("Ticket Volume & SLA Outcomes by IT Issue Category", fontsize=13, fontweight="bold", pad=12)
    plt.tight_layout()
    out = CHARTS_DIR / "03_by_category.png"
    plt.savefig(out, dpi=150)
    plt.close(fig)
    return out


def plot_problem_area(df: pd.DataFrame) -> Path:
    # Problem Area: SLA Breach Rate (%) across Category x Intake Channel (excluding rare 'Unknown' < 30 tickets overall)
    closed = df[df["is_closed"] & (df["channel"] != "Unknown")].copy()
    piv_breach = closed.pivot_table(
        index="category",
        columns="channel",
        values="sla_breached",
        aggfunc="mean",
    ) * 100.0
    piv_count = closed.pivot_table(
        index="category",
        columns="channel",
        values="ticket_id",
        aggfunc="count",
    )

    # Order categories by overall breach rate descending
    cat_order = closed.groupby("category")["sla_breached"].mean().sort_values(ascending=False).index
    chan_order = ["Email", "Chat", "Phone", "Portal"]
    piv_breach = piv_breach.loc[cat_order, chan_order]
    piv_count = piv_count.loc[cat_order, chan_order]

    fig, ax = plt.subplots(figsize=(9.5, 5.5))
    data = piv_breach.values
    im = ax.imshow(data, cmap="YlOrRd", aspect="auto", vmin=5, vmax=70)

    ax.set_xticks(np.arange(len(chan_order)))
    ax.set_xticklabels(chan_order, fontsize=10.5)
    ax.set_yticks(np.arange(len(cat_order)))
    ax.set_yticklabels(cat_order, fontsize=10)
    ax.set_xlabel("Intake Channel", fontsize=11)
    ax.set_ylabel("IT Issue Category", fontsize=11)

    for i in range(data.shape[0]):
        for j in range(data.shape[1]):
            val = data[i, j]
            cnt = int(piv_count.iloc[i, j])
            txt_color = "white" if val >= 45 else "black"
            ax.text(j, i, f"{val:.1f}%\n(n={cnt})", ha="center", va="center", color=txt_color, fontsize=9, fontweight="bold")

    cbar = fig.colorbar(im, ax=ax)
    cbar.set_label("SLA Breach Rate (%)", fontsize=10)

    plt.title("Problem Area Heatmap: SLA Breach Rate (%) by Category & Channel", fontsize=13, fontweight="bold", pad=12)
    plt.tight_layout()
    out = CHARTS_DIR / "04_problem_area_heatmap.png"
    plt.savefig(out, dpi=150)
    plt.close(fig)
    return out


def main() -> None:
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    df, _, _, _ = load_clean_data()
    kpis = compute_kpis(df)

    kpi_path = REPORTS_DIR / "kpis.json"
    kpi_path.write_text(json.dumps(kpis, indent=2), encoding="utf-8")

    charts = [
        plot_monthly_trend(df),
        plot_by_region(df),
        plot_by_category(df),
        plot_problem_area(df),
    ]

    print("Saved KPIs to:", kpi_path)
    print(json.dumps(kpis, indent=2))
    print("\nSaved 4 PNG charts:")
    for c in charts:
        print(" ", c)


if __name__ == "__main__":
    main()
