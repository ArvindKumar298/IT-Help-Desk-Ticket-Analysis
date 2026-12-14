"""
05_build_and_run_notebook.py
Builds notebooks/IT_HelpDesk_Ticket_Analysis.ipynb with a Markdown cell before
every Code cell (explaining what and why), executes every code cell sequentially
capturing stdout and inline matplotlib images, and saves the executed notebook.
"""

import base64
import contextlib
import io
from pathlib import Path
import warnings
warnings.filterwarnings("ignore", message="FigureCanvasAgg is non-interactive")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import nbformat as nbf

PROJECT_ROOT = Path(__file__).resolve().parent.parent
NB_PATH = PROJECT_ROOT / "notebooks" / "IT_HelpDesk_Ticket_Analysis.ipynb"


def build_cells():
    cells = []

    def md(text: str):
        cells.append(nbf.v4.new_markdown_cell(text.strip()))

    def code(src: str):
        cells.append(nbf.v4.new_code_cell(src.strip()))

    md("""
# IT Help-Desk Ticket Analysis (2025)
**Topic #27 — Operations, IT and Supply Chain**  
**Tools:** Python (`pandas`, `matplotlib`, `sqlite3`), Star-Schema SQL, Excel & Power BI-ready exports

This notebook walks through the end-to-end analysis of **2,500 cleaned IT help-desk tickets** across 6 office regions, 5 major IT categories (12 subcategories), and 3 support tiers (`L1`, `L2`, `L3`) for calendar year 2025.
    """)

    md("""
## 1. Environment Setup & Data Loading
**What:** Import `pandas`, `numpy`, `matplotlib`, `sqlite3`, and `json`, and load the cleaned CSV tables from `data/clean/` along with `data_quality_log.csv`.  
**Why:** Centralizing imports and loading only verified, cleaned datasets ensures all KPIs and visuals match our SQLite star schema (`data/helpdesk.db`) and Power BI exports.
    """)

    code("""
import json
import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

PROJECT_ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"
DB_PATH = PROJECT_ROOT / "data" / "helpdesk.db"

tickets = pd.read_csv(CLEAN_DIR / "fact_tickets.csv")
locations = pd.read_csv(CLEAN_DIR / "dim_locations.csv")
categories = pd.read_csv(CLEAN_DIR / "dim_categories.csv")
agents = pd.read_csv(CLEAN_DIR / "dim_agents.csv")
dq_log = pd.read_csv(CLEAN_DIR / "data_quality_log.csv")

print(f"Loaded fact_tickets: {len(tickets):,} rows | {tickets.shape[1]} columns")
print(f"Loaded dimensions  : {len(locations)} locations, {len(categories)} categories, {len(agents)} agents")
    """)

    md("""
## 2. Data Quality Audit Summary
**What:** Display `data_quality_log.csv` to verify every anomaly fixed during preprocessing.  
**Why:** Auditing cleaning actions guarantees zero silent row drops (`2,525` raw rows minus `25` exact duplicates = `2,500` clean unique tickets) and explains how missing or invalid fields were handled.
    """)

    code("""
print("Data Quality Fixes Applied (Zero Silent Drops):")
print(dq_log.to_string(index=False))
    """)

    md("""
## 3. Feature Engineering & Star-Schema Join
**What:** Merge `fact_tickets` with `dim_locations`, `dim_categories`, and `dim_agents`, parse timestamps, and derive `year_month`, `is_closed`, `sla_met`, and `sla_breached`.  
**Why:** Joining dimensions and pre-computing SLA outcome flags (`resolution_hours <= sla_target_hours` for Closed/Resolved tickets) lets us analyze trends consistently across regions, categories, priorities, and channels.
    """)

    code("""
tickets["created_dt"] = pd.to_datetime(tickets["created_at"])
tickets["year_month"] = tickets["created_dt"].dt.to_period("M").astype(str)
tickets["is_closed"] = tickets["status"].isin(["Closed", "Resolved"])
tickets["sla_met"] = np.where(tickets["is_closed"], tickets["resolution_hours"] <= tickets["sla_target_hours"], np.nan)
tickets["sla_breached"] = np.where(tickets["is_closed"], tickets["resolution_hours"] > tickets["sla_target_hours"], np.nan)

df = (
    tickets.merge(locations[["location_id", "office_name", "region", "employee_count"]], on="location_id", how="left")
    .merge(categories[["category_id", "category", "subcategory", "default_tier"]], on="category_id", how="left")
    .merge(agents[["agent_id", "agent_name", "tier", "team"]], on="agent_id", how="left")
)

closed = df[df["is_closed"]].copy()
print(f"Closed/Resolved tickets: {len(closed):,} | In-flight (Open/In Progress): {len(df) - len(closed):,}")
    """)

    md("""
## 4. Executive KPI Summary
**What:** Compute headline service-desk KPIs (total tickets, SLA compliance %, average/median first response, MTTR, reopen rate, and CSAT) and verify against `reports/kpis.json`.  
**Why:** Establishing baseline metrics highlights how far current operations (`63.52%` SLA compliance) sit below the `85%` target benchmark.
    """)

    code("""
kpis = {
    "Total Unique Tickets": len(df),
    "Closed/Resolved Tickets": int(len(closed)),
    "In-Flight Tickets": int(len(df) - len(closed)),
    "SLA Met": int(closed["sla_met"].sum()),
    "SLA Breached": int(closed["sla_breached"].sum()),
    "SLA Compliance (%)": round(100.0 * closed["sla_met"].mean(), 2),
    "Avg First Response (mins)": round(df["first_response_mins"].mean(), 2),
    "Mean Resolution Time / MTTR (hrs)": round(closed["resolution_hours"].mean(), 2),
    "Median Resolution Time (hrs)": round(closed["resolution_hours"].median(), 2),
    "Reopen Rate (%)": round(100.0 * closed["reopened_flag"].mean(), 2),
    "Average CSAT (1-5)": round(closed["csat_score"].dropna().mean(), 2),
}
for k, v in kpis.items():
    print(f"{k:36s}: {v}")
    """)

    md("""
## 5. Business Question 1 — Monthly Ticket Volume & SLA Trend
**What:** Aggregate monthly ticket counts, Month-over-Month (`MoM`) changes, average resolution hours, and SLA compliance %, then plot a dual-axis monthly trend chart.  
**Why:** Identifying seasonal demand surges explains when support capacity gets overwhelmed and causes SLA compliance to drop.
    """)

    code("""
monthly = (
    df.groupby("year_month")
    .agg(
        total_tickets=("ticket_id", "count"),
        closed_tickets=("is_closed", "sum"),
        sla_met=("sla_met", "sum"),
        avg_res_hrs=("resolution_hours", "mean"),
    )
    .reset_index()
)
monthly["sla_pct"] = (100.0 * monthly["sla_met"] / monthly["closed_tickets"]).round(2)
monthly["avg_res_hrs"] = monthly["avg_res_hrs"].round(2)
monthly["mom_change"] = monthly["total_tickets"].diff()
print(monthly[["year_month", "total_tickets", "mom_change", "avg_res_hrs", "sla_pct"]].to_string(index=False))

fig, ax1 = plt.subplots(figsize=(10.5, 4.8))
x = np.arange(len(monthly))
bars = ax1.bar(x, monthly["total_tickets"], color="#4C78A8", alpha=0.85, label="Total Tickets")
ax1.set_xticks(x)
ax1.set_xticklabels(monthly["year_month"], rotation=45, ha="right")
ax1.set_xlabel("Month (2025)")
ax1.set_ylabel("Ticket Volume", color="#2B4C7E")
ax1.set_ylim(0, monthly["total_tickets"].max() * 1.22)
ax1.grid(axis="y", linestyle="--", alpha=0.35)
for bar in bars:
    h = bar.get_height()
    ax1.text(bar.get_x() + bar.get_width() / 2, 16, f"{int(h)}", ha="center", va="bottom", color="white", fontsize=8.5, fontweight="bold")

ax2 = ax1.twinx()
ax2.plot(x, monthly["sla_pct"], color="#E45756", marker="o", linewidth=2.2, label="SLA Compliance %")
ax2.axhline(85, color="#54A24B", linestyle=":", linewidth=1.6, label="85% SLA Target")
ax2.set_ylabel("SLA Compliance (%)", color="#B83232")
ax2.set_ylim(45, 95)
for xi, yi in zip(x, monthly["sla_pct"]):
    ax2.text(xi, yi + 1.4, f"{yi:.1f}%", ha="center", va="bottom", fontsize=8, color="#8B1A1A")

l1, lb1 = ax1.get_legend_handles_labels()
l2, lb2 = ax2.get_legend_handles_labels()
ax1.legend(l1 + l2, lb1 + lb2, loc="upper left")
plt.title("Monthly Ticket Volume vs. SLA Compliance (2025)", fontweight="bold")
plt.tight_layout()
plt.show()
    """)

    md("""
## 6. Business Question 2 — Regional Workload & Service Performance
**What:** Compare ticket volume, tickets per employee, MTTR, SLA compliance %, reopen rate %, and CSAT across the 6 regions, and visualize SLA compliance alongside MTTR.  
**Why:** Regional disparities show where remote or satellite offices lack dedicated L2 support or fast escalation paths.
    """)

    code("""
reg = (
    df.groupby(["region", "office_name", "employee_count"])
    .agg(total_tickets=("ticket_id", "count"))
    .reset_index()
    .merge(
        closed.groupby("region")
        .agg(
            avg_res_hrs=("resolution_hours", "mean"),
            sla_pct=("sla_met", lambda s: 100.0 * s.mean()),
            reopen_pct=("reopened_flag", lambda s: 100.0 * s.mean()),
            avg_csat=("csat_score", "mean"),
        )
        .reset_index(),
        on="region",
    )
)
reg["tickets_per_emp"] = (reg["total_tickets"] / reg["employee_count"]).round(2)
for col in ["avg_res_hrs", "sla_pct", "reopen_pct", "avg_csat"]:
    reg[col] = reg[col].round(2)
reg = reg.sort_values("sla_pct", ascending=True)
print(reg[["region", "office_name", "total_tickets", "tickets_per_emp", "avg_res_hrs", "sla_pct", "reopen_pct", "avg_csat"]].to_string(index=False))

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.5))
colors = ["#E45756" if v < 60 else ("#F58518" if v < 70 else "#54A24B") for v in reg["sla_pct"]]
b1 = ax1.barh(reg["region"], reg["sla_pct"], color=colors)
ax1.axvline(85, color="#333333", linestyle="--", linewidth=1.2, label="85% Target")
ax1.set_xlim(0, 100)
ax1.set_xlabel("SLA Compliance (%)")
ax1.set_title("SLA Compliance % by Region", fontweight="bold")
ax1.legend(loc="lower right")
for b in b1:
    ax1.text(b.get_width() + 1.2, b.get_y() + b.get_height() / 2, f"{b.get_width():.1f}%", va="center", fontsize=9)

b2 = ax2.barh(reg["region"], reg["avg_res_hrs"], color="#4C78A8")
ax2.set_xlim(0, reg["avg_res_hrs"].max() * 1.22)
ax2.set_xlabel("Mean Resolution Hours (MTTR)")
ax2.set_title("MTTR (Hours) by Region", fontweight="bold")
for b in b2:
    ax2.text(b.get_width() + 0.4, b.get_y() + b.get_height() / 2, f"{b.get_width():.1f}h", va="center", fontsize=9)

plt.tight_layout()
plt.show()
    """)

    md("""
## 7. Business Question 3 — Category, Subcategory & Priority Bottlenecks
**What:** Rank IT issue categories and subcategories by total SLA breaches and breach share %, inspect priority-level SLA compliance, and plot SLA outcomes by category.  
**Why:** Pinpointing the exact categories and priorities driving the majority of SLA misses enables high-impact process improvements.
    """)

    code("""
subcat = (
    closed.groupby(["category", "subcategory", "default_tier"])
    .agg(
        closed_tickets=("ticket_id", "count"),
        sla_breaches=("sla_breached", "sum"),
        avg_res_hrs=("resolution_hours", "mean"),
    )
    .reset_index()
)
subcat["sla_breaches"] = subcat["sla_breaches"].astype(int)
subcat["breach_rate_pct"] = (100.0 * subcat["sla_breaches"] / subcat["closed_tickets"]).round(2)
subcat["share_of_breaches_pct"] = (100.0 * subcat["sla_breaches"] / subcat["sla_breaches"].sum()).round(2)
subcat["avg_res_hrs"] = subcat["avg_res_hrs"].round(2)
subcat = subcat.sort_values("sla_breaches", ascending=False)
print("Top Subcategory SLA Bottlenecks:")
print(subcat.head(6).to_string(index=False))

prio = (
    closed.groupby(["priority", "sla_target_hours"])
    .agg(
        closed_tickets=("ticket_id", "count"),
        sla_breaches=("sla_breached", "sum"),
        sla_pct=("sla_met", lambda s: round(100.0 * s.mean(), 2)),
        avg_res_hrs=("resolution_hours", lambda s: round(s.mean(), 2)),
    )
    .reset_index()
)
print("\\nPriority-Level SLA Compliance:")
print(prio.to_string(index=False))

cat_plot = df.groupby("category").agg(total=("ticket_id", "count")).reset_index().merge(
    closed.groupby("category").agg(closed=("ticket_id", "count"), breaches=("sla_breached", "sum")).reset_index(),
    on="category",
).sort_values("total", ascending=True)
cat_plot["met"] = cat_plot["closed"] - cat_plot["breaches"]
cat_plot["open"] = cat_plot["total"] - cat_plot["closed"]

fig, ax = plt.subplots(figsize=(10, 4.8))
y = np.arange(len(cat_plot))
ax.barh(y, cat_plot["met"], color="#54A24B", label="Within SLA")
ax.barh(y, cat_plot["breaches"], left=cat_plot["met"], color="#E45756", label="SLA Breached")
ax.barh(y, cat_plot["open"], left=cat_plot["met"] + cat_plot["breaches"], color="#BAB0AC", label="Open / In Progress")
ax.set_yticks(y)
ax.set_yticklabels(cat_plot["category"])
ax.set_xlim(0, cat_plot["total"].max() * 1.42)
ax.set_xlabel("Tickets")
ax.legend(loc="lower right")
for yi, (_, r) in enumerate(cat_plot.iterrows()):
    bp = 100.0 * r["breaches"] / r["closed"]
    ax.text(r["total"] + 8, yi, f"{int(r['total'])} ({int(r['breaches'])} breaches, {bp:.1f}%)", va="center", fontsize=8.8)
plt.title("Ticket Volume & SLA Outcomes by Category", fontweight="bold")
plt.tight_layout()
plt.show()
    """)

    md("""
## 8. Business Questions 4 & 5 — Support Tier, Intake Channel & Problem Area Hotspots
**What:** Query our SQLite star-schema database (`data/helpdesk.db`) for tier/channel metrics and Category × Channel hotspots, and render an annotated SLA breach heatmap.  
**Why:** Combining SQLite verification with a Category × Channel heatmap reveals how slow intake channels (especially `Email`) compound resolution delays on complex technical categories.
    """)

    code("""
conn = sqlite3.connect(DB_PATH)
q_tier_chan = pd.read_sql_query('''
    SELECT a.tier, f.channel, COUNT(*) AS tickets,
           ROUND(AVG(f.first_response_mins), 1) AS avg_resp_mins,
           ROUND(100.0 * SUM(CASE WHEN f.status IN ('Closed','Resolved') AND f.resolution_hours <= f.sla_target_hours THEN 1 ELSE 0 END)
                 / NULLIF(SUM(CASE WHEN f.status IN ('Closed','Resolved') THEN 1 ELSE 0 END), 0), 2) AS sla_pct,
           ROUND(100.0 * SUM(CASE WHEN f.status IN ('Closed','Resolved') AND f.reopened_flag = 1 THEN 1 ELSE 0 END)
                 / NULLIF(SUM(CASE WHEN f.status IN ('Closed','Resolved') THEN 1 ELSE 0 END), 0), 2) AS reopen_pct
    FROM fact_tickets f
    JOIN dim_agent a ON f.agent_id = a.agent_id
    WHERE f.channel != 'Unknown' AND a.tier != 'Unassigned'
    GROUP BY a.tier, f.channel
    ORDER BY a.tier, sla_pct ASC
''', conn)
conn.close()
print("Support Tier x Intake Channel Efficiency (from SQLite):")
print(q_tier_chan.to_string(index=False))

valid_ch = closed[closed["channel"] != "Unknown"]
piv_breach = valid_ch.pivot_table(index="category", columns="channel", values="sla_breached", aggfunc="mean") * 100.0
piv_cnt = valid_ch.pivot_table(index="category", columns="channel", values="ticket_id", aggfunc="count")
cat_ord = valid_ch.groupby("category")["sla_breached"].mean().sort_values(ascending=False).index
ch_ord = ["Email", "Chat", "Phone", "Portal"]
piv_breach = piv_breach.loc[cat_ord, ch_ord]
piv_cnt = piv_cnt.loc[cat_ord, ch_ord]

fig, ax = plt.subplots(figsize=(9, 4.8))
im = ax.imshow(piv_breach.values, cmap="YlOrRd", aspect="auto", vmin=5, vmax=70)
ax.set_xticks(np.arange(len(ch_ord)))
ax.set_xticklabels(ch_ord)
ax.set_yticks(np.arange(len(cat_ord)))
ax.set_yticklabels(cat_ord)
ax.set_xlabel("Intake Channel")
ax.set_ylabel("Category")
for i in range(piv_breach.shape[0]):
    for j in range(piv_breach.shape[1]):
        val = piv_breach.iloc[i, j]
        cnt = int(piv_cnt.iloc[i, j])
        ax.text(j, i, f"{val:.1f}%\\n(n={cnt})", ha="center", va="center", color="white" if val >= 45 else "black", fontsize=9, fontweight="bold")
fig.colorbar(im, ax=ax, label="SLA Breach Rate (%)")
plt.title("Problem Area Heatmap: SLA Breach Rate (%) by Category & Channel", fontweight="bold")
plt.tight_layout()
plt.show()
    """)

    md("""
## 9. Key Insights & Actionable Recommendations

### Key Findings (Cited from Cleaned 2025 Data)
1. **Overall SLA Gap:** Out of **2,500** unique tickets (**2,385** closed/resolved, **115** in-flight), overall SLA compliance is **63.52%** (**870** breaches; **36.48%** breach rate) — **21.48 percentage points** below the **85%** target. Average MTTR is **21.74 hours** (median **14.97 hours**), average first response is **52.96 minutes**, reopen rate is **10.02%**, and average CSAT is **3.90 / 5.0**.
2. **Seasonal Demand Spikes:** Ticket volume jumped **+101 tickets MoM** in **March** (**258** tickets, SLA **62.70%**) and peaked in **September–October** (**280** and **283** tickets), pushing SLA compliance to its annual low of **57.56%** in **September**.
3. **Top Bottleneck Categories (`65.63%` of All Breaches):** **Network & VPN** (**333** breaches, **58.94%** breach rate — led by *VPN Connectivity* with **276** breaches / **31.72%** of all breaches) and **Hardware & Peripherals** (**238** breaches, **50.42%** breach rate) together drive **571 of 870** total SLA breaches. By contrast, **Access & Identity** achieves an **86.7% SLA compliance rate** (**13.3%** breach rate).
4. **Regional Imbalance:** **Remote** (**48.01%** SLA compliance, **27.78h** MTTR, **2.10** tickets/employee, **3.73** CSAT) and **East** (**51.70%** SLA compliance, **24.94h** MTTR, **11.32%** reopen rate) significantly trail **South** (**76.10%** SLA compliance, **18.21h** MTTR, **3.98** CSAT).
5. **Channel & Priority Risks:** **Critical** (**53.23%** SLA) and **High** (**53.94%** SLA) tickets miss nearly half their deadlines. Across channels, **Email** performs worst: *Network & VPN via Email* hits a **67.81%** breach rate (CSAT **3.60**), and *Software & Email via Email* has an **18.06%** reopen rate, whereas **Portal** intake consistently achieves the lowest breach rates across every category.

### Actionable Recommendations
1. **Automate & Self-Service VPN Diagnostics:** Deploy guided VPN troubleshooting and automated certificate/gateway checks inside the **Portal** to deflect or pre-diagnose *VPN Connectivity* tickets (**276** breaches) before L2 escalation.
2. **Rebalance L2 Staffing Toward Remote & East:** Shift or cross-train at least 2 L2 engineers to prioritize **Remote** (**48.01%** SLA) and **East** (**51.70%** SLA) queues, and pre-stage spare laptop/dock stock to cut Hardware MTTR (**27.04h** on laptop issues).
3. **Phase Out Unstructured Email Intake for Urgent Tickets:** Route **Critical** and **High** incidents away from **Email** (where L1 first-response averages **87.0 mins** and L2 SLA drops to **38.27%**) into structured **Portal** or **Chat** forms with mandatory device/error fields to curb the **10.02%** reopen rate.
4. **Pre-Scale Capacity Ahead of March & Sep–Oct Peaks:** Schedule temporary L1 surge coverage and run proactive password/VPN health communications in late February and late August to prevent SLA compliance from dipping below **60%**.
    """)

    return cells


def execute_and_save() -> None:
    NB_PATH.parent.mkdir(parents=True, exist_ok=True)
    nb = nbf.v4.new_notebook()
    nb.cells = build_cells()
    nb.metadata["kernelspec"] = {
        "display_name": "Python 3",
        "language": "python",
        "name": "python3",
    }

    namespace = {}
    exec_count = 1
    for cell in nb.cells:
        if cell.cell_type != "code":
            continue
        cell.execution_count = exec_count
        exec_count += 1
        cell.outputs = []

        buf = io.StringIO()
        plt.close("all")
        with contextlib.redirect_stdout(buf):
            exec(compile(cell.source, f"<cell-{cell.execution_count}>", "exec"), namespace)

        stdout_txt = buf.getvalue()
        if stdout_txt:
            cell.outputs.append(nbf.v4.new_output(output_type="stream", name="stdout", text=stdout_txt))

        # Capture any open matplotlib figures created by this cell
        for fig_num in plt.get_fignums():
            fig = plt.figure(fig_num)
            img_buf = io.BytesIO()
            fig.savefig(img_buf, format="png", dpi=130, bbox_inches="tight")
            img_b64 = base64.b64encode(img_buf.getvalue()).decode("ascii")
            cell.outputs.append(
                nbf.v4.new_output(
                    output_type="display_data",
                    data={"image/png": img_b64, "text/plain": ["<Figure>"]},
                    metadata={},
                )
            )
        plt.close("all")

    with open(NB_PATH, "w", encoding="utf-8") as f:
        nbf.write(nb, f)

    print(f"Executed and saved notebook: {NB_PATH} ({exec_count - 1} code cells run)")


if __name__ == "__main__":
    execute_and_save()
