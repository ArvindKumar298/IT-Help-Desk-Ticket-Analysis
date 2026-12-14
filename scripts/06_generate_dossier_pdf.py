"""
06_generate_dossier_pdf.py
Generates a publication-grade multi-page Project Dossier & Output Report PDF
at reports/IT_HelpDesk_Project_Dossier.pdf by compiling live project metrics,
SQL outputs, PNG charts, and source files into styled HTML/CSS and printing
via Microsoft Edge headless.
"""

import base64
import html
import json
import subprocess
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
REPORTS_DIR = PROJECT_ROOT / "reports"
HTML_PATH = REPORTS_DIR / "IT_HelpDesk_Project_Dossier.html"
PDF_PATH = REPORTS_DIR / "IT_HelpDesk_Project_Dossier.pdf"
EDGE_EXE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")

GITHUB_REPO_GIT = "https://github.com/ArvindKumar298/IT-Help-Desk-Ticket-Analysis.git"
GITHUB_WEB_URL = "https://github.com/ArvindKumar298/IT-Help-Desk-Ticket-Analysis"
COMMIT_HASH = "beac998"


def img_to_data_uri(path: Path) -> str:
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def df_to_html_table(df: pd.DataFrame, highlight_first: bool = False) -> str:
    headers = "".join(f"<th>{html.escape(str(c))}</th>" for c in df.columns)
    rows_html = []
    for idx, row in df.iterrows():
        cls = ' class="highlight-row"' if (highlight_first and idx == 0) else ""
        cells = "".join(
            f"<td>{'' if pd.isna(v) else html.escape(str(v))}</td>"
            for v in row.tolist()
        )
        rows_html.append(f"<tr{cls}>{cells}</tr>")
    return f'<table class="data-table"><thead><tr>{headers}</tr></thead><tbody>{"".join(rows_html)}</tbody></table>'


def code_block(title: str, content: str) -> str:
    escaped = html.escape(content.rstrip())
    return f"""
    <div class="code-card">
      <div class="code-header">{html.escape(title)}</div>
      <pre class="code-pre"><code>{escaped}</code></pre>
    </div>
    """


def build_file_inventory_rows() -> str:
    descriptions = {
        ".gitignore": "Excludes __pycache__/, .venv/, .ipynb_checkpoints/, OS & IDE files",
        "README.md": "Root documentation: project structure, reproduce steps, Excel & Power BI setup",
        "data/raw/dim_locations.csv": "Raw office locations (6 rows, 5 cols, injected region casing/spacing defects)",
        "data/raw/dim_categories.csv": "Raw IT issue categories (12 rows, 5 cols, inconsistent category casing)",
        "data/raw/dim_agents.csv": "Raw support engineers (30 rows, 7 cols, messy names, tiers, regions)",
        "data/raw/fact_tickets.csv": "Raw 2025 help-desk tickets (2,525 rows: 2,500 unique + 25 duplicates + defects)",
        "data/clean/dim_locations.csv": "Cleaned office locations (6 rows, Title Case regions)",
        "data/clean/dim_categories.csv": "Cleaned categories & subcategories (12 rows, canonical labels)",
        "data/clean/dim_agents.csv": "Cleaned agents + AGT-000 Unassigned Queue sentinel (31 rows)",
        "data/clean/fact_tickets.csv": "Cleaned unique 2025 tickets (2,500 rows, 15 cols, zero silent drops)",
        "data/clean/data_quality_log.csv": "Audit trail of all 14 cleaning rules and exact rows_affected counts",
        "data/helpdesk.db": "SQLite star-schema database (5 tables, 0 FK violations verified)",
        "docs/P1_problem_definition.md": "P1 deliverable: 3-sentence problem statement, 4 objectives, 5 business questions",
        "docs/P2_synopsis.md": "P2 deliverable: One-page synopsis with scope, tools, and 6-week plan table",
        "docs/P3_srs.md": "P3 deliverable: Software Requirements Specification (FR1-FR10, NFR1-NFR5)",
        "docs/P4_dataset_design.md": "P4 deliverable: 3 public dataset alternatives + synthetic schema & defects",
        "docs/P5_data_dictionary.md": "P5 deliverable: Complete table/column/type/rule data dictionary",
        "docs/data_dictionary.csv": "Excel-ready CSV version of the complete data dictionary",
        "docs/P6_cleaning_report.md": "P6 deliverable: One-line explanations of all 14 data cleaning rules",
        "docs/P7_data_model.md": "P7 deliverable: Star schema DDL, Oracle migration guide & draw.io ER spec",
        "docs/P8_sql_report.md": "P8 deliverable: Summary of 7 SQL analytical queries & Oracle differences",
        "sql/schema.sql": "SQLite Star Schema DDL (PK, FK, CHECK constraints, analytical indexes)",
        "sql/queries.sql": "7 analytical SQL queries (JOIN, GROUP BY, CASE, LAG, Oracle comments)",
        "scripts/01_generate_raw_data.py": "Fixed-seed (42) synthetic data generator with controlled defect injection",
        "scripts/02_clean_data.py": "Pandas cleaning script, audit logger, and Excel workbook exporter",
        "scripts/03_load_and_query.py": "SQLite star-schema loader, FK checker, and 7-query CSV exporter",
        "scripts/04_analyze_and_plot.py": "KPI engine (reports/kpis.json) and 4 labeled matplotlib PNG charts",
        "scripts/05_build_and_run_notebook.py": "Programmatic Jupyter notebook builder & headless cell executor",
        "notebooks/IT_HelpDesk_Ticket_Analysis.ipynb": "Executed notebook (8 code cells, 4 inline charts, insights & actions)",
        "reports/kpis.json": "Machine-readable executive KPI summary JSON (25 reconciled metrics)",
        "reports/IT_HelpDesk_Clean_Data.xlsx": "5-sheet Excel workbook ready for PivotTables and Power BI",
        "reports/charts/01_monthly_trend.png": "Monthly ticket volume vs. SLA compliance % dual-axis chart",
        "reports/charts/02_by_region.png": "Regional SLA compliance % and Mean Time to Resolution (MTTR) chart",
        "reports/charts/03_by_category.png": "Ticket volume & SLA outcome breakdown by IT issue category",
        "reports/charts/04_problem_area_heatmap.png": "Annotated SLA breach rate % heatmap across Category x Channel",
        "reports/sql_outputs/q1_monthly_trend_mom.csv": "SQL output: Monthly volume, SLA %, MTTR, and MoM LAG() changes (12 rows)",
        "reports/sql_outputs/q2_regional_performance.csv": "SQL output: Regional workload, SLA %, MTTR, reopen rate, CSAT (6 rows)",
        "reports/sql_outputs/q3_category_sla_bottlenecks.csv": "SQL output: Subcategory SLA breaches & % share of total breaches (12 rows)",
        "reports/sql_outputs/q4_priority_sla_breakdown.csv": "SQL output: Priority-level SLA compliance & response times (4 rows)",
        "reports/sql_outputs/q5_tier_and_channel_efficiency.csv": "SQL output: Support tier x intake channel metrics (20 rows)",
        "reports/sql_outputs/q6_problem_area_category_channel_reopens.csv": "SQL output: Top 10 Category x Channel breach/reopen hotspots (10 rows)",
        "reports/sql_outputs/q7_department_demand_and_csat.csv": "SQL output: Department demand, urgency mix, and CSAT health band (6 rows)",
    }
    rows = []
    for rel, desc in descriptions.items():
        p = PROJECT_ROOT / rel
        size = f"{p.stat().st_size:,}" if p.exists() else "-"
        rows.append(
            f"<tr><td><code>{html.escape(rel)}</code></td><td class='num'>{size}</td><td>{html.escape(desc)}</td></tr>"
        )
    return "".join(rows)


def build_html() -> str:
    kpis = json.loads((REPORTS_DIR / "kpis.json").read_text(encoding="utf-8"))
    dq_log = pd.read_csv(PROJECT_ROOT / "data" / "clean" / "data_quality_log.csv")
    raw_df = pd.read_csv(PROJECT_ROOT / "data" / "raw" / "fact_tickets.csv")
    cln_df = pd.read_csv(PROJECT_ROOT / "data" / "clean" / "fact_tickets.csv")

    q1 = pd.read_csv(REPORTS_DIR / "sql_outputs" / "q1_monthly_trend_mom.csv")
    q2 = pd.read_csv(REPORTS_DIR / "sql_outputs" / "q2_regional_performance.csv")
    q3 = pd.read_csv(REPORTS_DIR / "sql_outputs" / "q3_category_sla_bottlenecks.csv")
    q4 = pd.read_csv(REPORTS_DIR / "sql_outputs" / "q4_priority_sla_breakdown.csv")
    q6 = pd.read_csv(REPORTS_DIR / "sql_outputs" / "q6_problem_area_category_channel_reopens.csv")
    q7 = pd.read_csv(REPORTS_DIR / "sql_outputs" / "q7_department_demand_and_csat.csv")

    c1_uri = img_to_data_uri(REPORTS_DIR / "charts" / "01_monthly_trend.png")
    c2_uri = img_to_data_uri(REPORTS_DIR / "charts" / "02_by_region.png")
    c3_uri = img_to_data_uri(REPORTS_DIR / "charts" / "03_by_category.png")
    c4_uri = img_to_data_uri(REPORTS_DIR / "charts" / "04_problem_area_heatmap.png")

    sample_row = cln_df.iloc[0].to_dict()
    reconcile_text = (
        f"Raw CSV rows: {len(raw_df)} (includes 25 exact duplicates)\n"
        f"Clean CSV rows: {len(cln_df)} | Columns ({len(cln_df.columns)}): {list(cln_df.columns)}\n"
        f"Date range: {cln_df['created_at'].min()} to {cln_df['created_at'].max()}\n"
        f"Closed/Resolved: {kpis['closed_or_resolved_tickets']} | In-Flight: {kpis['open_or_in_progress_tickets']} | "
        f"SLA Compliance: {kpis['sla_compliance_pct']}% | MTTR: {kpis['avg_resolution_hours_mttr']} hrs\n"
        f"Sample clean record: {sample_row}"
    )

    code_01 = (PROJECT_ROOT / "scripts" / "01_generate_raw_data.py").read_text(encoding="utf-8")
    code_02 = (PROJECT_ROOT / "scripts" / "02_clean_data.py").read_text(encoding="utf-8")
    code_03 = (PROJECT_ROOT / "scripts" / "03_load_and_query.py").read_text(encoding="utf-8")
    code_04 = (PROJECT_ROOT / "scripts" / "04_analyze_and_plot.py").read_text(encoding="utf-8")
    sql_schema = (PROJECT_ROOT / "sql" / "schema.sql").read_text(encoding="utf-8")
    sql_queries = (PROJECT_ROOT / "sql" / "queries.sql").read_text(encoding="utf-8")
    readme_txt = (PROJECT_ROOT / "README.md").read_text(encoding="utf-8")
    gitignore_txt = (PROJECT_ROOT / ".gitignore").read_text(encoding="utf-8")
    p1_txt = (PROJECT_ROOT / "docs" / "P1_problem_definition.md").read_text(encoding="utf-8")
    p2_txt = (PROJECT_ROOT / "docs" / "P2_synopsis.md").read_text(encoding="utf-8")
    p3_txt = (PROJECT_ROOT / "docs" / "P3_srs.md").read_text(encoding="utf-8")
    p7_txt = (PROJECT_ROOT / "docs" / "P7_data_model.md").read_text(encoding="utf-8")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>IT Help-Desk Ticket Analysis — Complete Project Dossier</title>
<style>
  @page {{
    size: A4;
    margin: 18mm 14mm 16mm 14mm;
    @top-left {{
      content: "IT Help-Desk Ticket Analysis — End-to-End Project Documentation";
      font-family: "Segoe UI", Arial, sans-serif;
      font-size: 8.5pt;
      color: #64748b;
    }}
    @bottom-right {{
      content: "Page " counter(page) " of " counter(pages);
      font-family: "Segoe UI", Arial, sans-serif;
      font-size: 8.5pt;
      color: #64748b;
    }}
  }}
  @page :first {{
    margin: 12mm 14mm 12mm 14mm;
    @top-left {{ content: none; }}
    @bottom-right {{ content: none; }}
  }}

  * {{ box-sizing: border-box; }}
  body {{
    font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Arial, sans-serif;
    color: #1e293b;
    font-size: 9.6pt;
    line-height: 1.48;
    margin: 0;
    padding: 0;
  }}

  /* Cover Page */
  .cover-frame {{
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-radius: 12px;
    padding: 26px 26px 22px 26px;
    min-height: 266mm;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}
  .pill-badge {{
    display: inline-block;
    background: #dbeafe;
    color: #1d4ed8;
    font-size: 8pt;
    font-weight: 700;
    letter-spacing: 0.7px;
    padding: 5px 12px;
    border-radius: 999px;
    text-transform: uppercase;
  }}
  .cover-title {{
    font-size: 25pt;
    font-weight: 800;
    color: #0f172a;
    margin: 14px 0 8px 0;
    line-height: 1.15;
  }}
  .cover-subtitle {{
    font-size: 10.6pt;
    color: #475569;
    margin: 0 0 18px 0;
    line-height: 1.5;
  }}
  .dark-links-box {{
    background: #0f172a;
    color: #f8fafc;
    border-radius: 10px;
    padding: 16px 18px;
    margin-bottom: 18px;
  }}
  .dark-links-title {{
    font-size: 8pt;
    font-weight: 700;
    letter-spacing: 0.9px;
    color: #93c5fd;
    margin-bottom: 10px;
    text-transform: uppercase;
  }}
  .links-grid {{
    display: table;
    width: 100%;
    font-size: 9pt;
  }}
  .links-row {{ display: table-row; }}
  .links-label {{
    display: table-cell;
    width: 150px;
    color: #cbd5e1;
    padding: 3px 0;
    font-weight: 600;
  }}
  .links-val {{
    display: table-cell;
    color: #60a5fa;
    padding: 3px 0;
    word-break: break-all;
  }}
  .links-val code {{
    background: #1e293b;
    color: #e2e8f0;
    padding: 2px 6px;
    border-radius: 4px;
    font-family: Consolas, monospace;
    font-size: 8.5pt;
  }}
  .kpi-row {{
    display: flex;
    gap: 10px;
    margin-bottom: 18px;
  }}
  .kpi-card {{
    flex: 1;
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-top: 3px solid #2563eb;
    border-radius: 8px;
    padding: 11px 8px;
    text-align: center;
  }}
  .kpi-label {{
    font-size: 7.2pt;
    font-weight: 700;
    color: #64748b;
    text-transform: uppercase;
    letter-spacing: 0.4px;
    margin-bottom: 4px;
  }}
  .kpi-value {{
    font-size: 13pt;
    font-weight: 800;
    color: #0f172a;
  }}
  .toc-card {{
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 10px;
    padding: 16px 20px;
    margin-bottom: 16px;
  }}
  .toc-title {{
    font-size: 10.5pt;
    font-weight: 700;
    color: #0f172a;
    margin: 0 0 10px 0;
  }}
  .toc-grid {{
    display: flex;
    gap: 24px;
    font-size: 9pt;
    color: #334155;
  }}
  .toc-col {{ flex: 1; }}
  .toc-col div {{ padding: 3.5px 0; }}
  .cover-footer {{
    border-top: 1px solid #cbd5e1;
    padding-top: 10px;
    display: flex;
    justify-content: space-between;
    font-size: 8pt;
    color: #64748b;
    gap: 16px;
  }}

  /* Sections */
  .page-break {{ page-break-before: always; }}
  h1.sec-title {{
    font-size: 15pt;
    font-weight: 800;
    color: #0f172a;
    border-bottom: 2.5px solid #1d4ed8;
    padding-bottom: 5px;
    margin: 14px 0 10px 0;
    page-break-after: avoid;
  }}
  h2.sub-title {{
    font-size: 11pt;
    font-weight: 700;
    color: #1e3a8a;
    margin: 12px 0 6px 0;
    page-break-after: avoid;
  }}
  p {{ margin: 0 0 8px 0; }}
  ul {{ margin: 4px 0 10px 0; padding-left: 18px; }}
  li {{ margin-bottom: 4px; }}
  code {{
    font-family: Consolas, "Courier New", monospace;
    font-size: 8.4pt;
    background: #f1f5f9;
    color: #0f172a;
    padding: 1px 4px;
    border-radius: 3px;
  }}

  /* Architecture / Diagram Containers */
  .diagram-box {{
    border: 1px solid #cbd5e1;
    background: #f8fafc;
    border-radius: 10px;
    padding: 12px;
    margin: 10px 0 12px 0;
    text-align: center;
    page-break-inside: avoid;
  }}

  /* Tables */
  table.data-table {{
    width: 100%;
    border-collapse: collapse;
    margin: 6px 0 14px 0;
    font-size: 8.2pt;
  }}
  table.data-table thead tr {{
    background: #0f172a;
    color: #ffffff;
  }}
  table.data-table th {{
    text-align: left;
    padding: 6px 8px;
    font-weight: 700;
  }}
  table.data-table td {{
    padding: 5px 8px;
    border-bottom: 1px solid #e2e8f0;
    vertical-align: top;
  }}
  table.data-table tbody tr:nth-child(even) {{ background: #f8fafc; }}
  table.data-table tbody tr.highlight-row td {{ font-weight: 700; background: #eff6ff; }}
  table.data-table td.num {{ text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }}

  /* Grid 2 col */
  .two-col {{
    display: flex;
    gap: 14px;
    align-items: flex-start;
  }}
  .col-half {{ flex: 1; min-width: 0; }}

  /* Code Blocks */
  .code-card {{
    background: #0f172a;
    color: #e2e8f0;
    border-radius: 8px;
    margin: 8px 0 12px 0;
    overflow: hidden;
    border: 1px solid #1e293b;
  }}
  .code-header {{
    background: #1e293b;
    color: #93c5fd;
    font-family: Consolas, monospace;
    font-size: 8.2pt;
    font-weight: 700;
    padding: 5px 12px;
    border-bottom: 1px solid #334155;
    page-break-after: avoid;
  }}
  .code-pre {{
    margin: 0;
    padding: 10px 12px;
    font-family: Consolas, "Courier New", monospace;
    font-size: 7.4pt;
    line-height: 1.38;
    white-space: pre-wrap;
    word-break: break-word;
  }}
  .code-pre code {{
    background: transparent;
    color: #e2e8f0;
    padding: 0;
    font-size: inherit;
  }}

  /* Chart Cards */
  .chart-card {{
    border: 1px solid #cbd5e1;
    border-radius: 10px;
    background: #ffffff;
    padding: 12px;
    margin-bottom: 14px;
    page-break-inside: avoid;
  }}
  .chart-card img {{
    width: 100%;
    height: auto;
    display: block;
    border-radius: 6px;
  }}
  .chart-caption {{
    margin-top: 8px;
    font-size: 8.6pt;
    color: #334155;
    line-height: 1.45;
  }}

  /* Audit & Callouts */
  .audit-box {{
    background: #fffbeb;
    border: 1px solid #fcd34d;
    border-left: 4px solid #f59e0b;
    border-radius: 8px;
    padding: 12px 16px;
    margin: 10px 0 14px 0;
    page-break-inside: avoid;
  }}
  .summary-banner {{
    background: #eff6ff;
    border: 1px solid #bfdbfe;
    border-radius: 8px;
    padding: 10px 14px;
    font-size: 8.8pt;
    color: #1e3a8a;
  }}
</style>
</head>
<body>

<!-- PAGE 1: COVER -->
<div class="cover-frame">
  <div>
    <div class="pill-badge">Complete Project Dossier &amp; Output Report</div>
    <div class="cover-title">IT Help-Desk Ticket Analysis</div>
    <p class="cover-subtitle">
      End-to-end IT service-desk analytics pipeline and reporting system (Topic #27):
      Python (<code>pandas</code>) synthetic generation &amp; audited cleaning, SQLite star schema &amp;
      window analytics (with Oracle SQL equivalents), Excel workbook, Power BI-ready clean CSVs,
      and executed Jupyter Notebook.
    </p>

    <div class="dark-links-box">
      <div class="dark-links-title">Project Repository &amp; Deliverable Links</div>
      <div class="links-grid">
        <div class="links-row"><div class="links-label">GitHub Repository:</div><div class="links-val">{GITHUB_REPO_GIT}</div></div>
        <div class="links-row"><div class="links-label">GitHub Web URL:</div><div class="links-val">{GITHUB_WEB_URL}</div></div>
        <div class="links-row"><div class="links-label">Jupyter Notebook:</div><div class="links-val">notebooks/IT_HelpDesk_Ticket_Analysis.ipynb (8 executed cells)</div></div>
        <div class="links-row"><div class="links-label">Excel Deliverable:</div><div class="links-val">reports/IT_HelpDesk_Clean_Data.xlsx (5 sheets)</div></div>
        <div class="links-row"><div class="links-label">Local Source Path:</div><div class="links-val"><code>d:\Downloading\Workshop\VM project</code> (Commit <code>{COMMIT_HASH}</code>)</div></div>
      </div>
    </div>

    <div class="kpi-row">
      <div class="kpi-card">
        <div class="kpi-label">Total Tickets</div>
        <div class="kpi-value">{kpis['total_tickets']:,}</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">SLA Compliance</div>
        <div class="kpi-value">{kpis['sla_compliance_pct']}%</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Avg MTTR</div>
        <div class="kpi-value">{kpis['avg_resolution_hours_mttr']} hrs</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Avg CSAT</div>
        <div class="kpi-value">{kpis['avg_csat_score']} / 5.0</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Top Bottleneck</div>
        <div class="kpi-value" style="font-size:11.2pt;">{kpis['top_breach_category']}</div>
      </div>
    </div>

    <div class="toc-card">
      <div class="toc-title">Contents Covered in This PDF</div>
      <div class="toc-grid">
        <div class="toc-col">
          <div>1. Executive Overview &amp; Architecture</div>
          <div>2. Complete Project Directory &amp; File Inventory</div>
          <div>3. Project Definition, Synopsis &amp; SRS (P1–P3)</div>
          <div>4. Data Engineering, Cleaning &amp; Audit Log (P4–P6)</div>
          <div>5. Star Schema Model &amp; SQL Queries (P7–P8)</div>
        </div>
        <div class="toc-col">
          <div>6. Reconciled Dataset Outputs &amp; SQL Analytics</div>
          <div>7. Visual Output Charts &amp; Jupyter Notebook (P9–P10)</div>
          <div>8. Complete Source Code &amp; Docs Appendix</div>
          <div>9. Technical Audit &amp; Observations</div>
        </div>
      </div>
    </div>
  </div>

  <div class="cover-footer">
    <div>Dataset: Synthetic Enterprise IT Service Desk (2,500 unique tickets, Jan–Dec 2025, seed = 42)</div>
    <div>Stack: Python • SQLite • Oracle SQL • Excel • Power BI • Jupyter</div>
  </div>
</div>

<!-- PAGE 2: SECTION 1 & 2 -->
<div class="page-break"></div>
<h1 class="sec-title">1. Executive Overview &amp; End-to-End Architecture</h1>
<p>
  The <strong>IT Help-Desk Ticket Analysis</strong> project (Topic #27) analyzes 12 months of enterprise IT support
  operations (<code>2025-01-01</code> through <code>2025-12-31</code>, <strong>2,500</strong> unique tickets across
  <strong>2,385</strong> closed/resolved and <strong>115</strong> in-flight tickets) to quantify SLA compliance,
  regional workload disparities, category bottlenecks, and intake channel risk while reconciling KPIs identically across
  <strong>Python</strong>, <strong>SQLite / Oracle SQL</strong>, <strong>Excel</strong>, and <strong>Power BI-ready</strong> exports.
</p>

<div class="diagram-box">
  <svg width="100%" viewBox="0 0 760 125" xmlns="http://www.w3.org/2000/svg" style="font-family:Segoe UI, Arial, sans-serif;">
    <defs>
      <marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="3" orient="auto">
        <path d="M0,0 L0,6 L7,3 z" fill="#475569"/>
      </marker>
    </defs>
    <!-- Raw CSV -->
    <rect x="8" y="25" width="145" height="72" rx="8" fill="#ffffff" stroke="#94a3b8" stroke-width="1.5"/>
    <text x="80" y="48" text-anchor="middle" font-size="11" font-weight="700" fill="#0f172a">Raw CSVs (P4)</text>
    <text x="80" y="65" text-anchor="middle" font-size="9" fill="#475569">data/raw/*.csv</text>
    <text x="80" y="80" text-anchor="middle" font-size="8.5" fill="#64748b">2,525 ticket rows | 4 tables</text>

    <line x1="153" y1="61" x2="188" y2="61" stroke="#475569" stroke-width="1.8" marker-end="url(#arrow)"/>

    <!-- Python Cleaning -->
    <rect x="190" y="25" width="160" height="72" rx="8" fill="#eff6ff" stroke="#3b82f6" stroke-width="1.5"/>
    <text x="270" y="48" text-anchor="middle" font-size="11" font-weight="700" fill="#1e3a8a">Python ETL (P6)</text>
    <text x="270" y="65" text-anchor="middle" font-size="9" fill="#1d4ed8">scripts/02_clean_data.py</text>
    <text x="270" y="80" text-anchor="middle" font-size="8.5" fill="#475569">14 audited rules + .xlsx</text>

    <line x1="350" y1="50" x2="392" y2="33" stroke="#475569" stroke-width="1.8" marker-end="url(#arrow)"/>
    <line x1="350" y1="72" x2="392" y2="89" stroke="#475569" stroke-width="1.8" marker-end="url(#arrow)"/>

    <!-- Clean CSVs -->
    <rect x="394" y="6" width="168" height="52" rx="8" fill="#ecfdf5" stroke="#10b981" stroke-width="1.5"/>
    <text x="478" y="25" text-anchor="middle" font-size="10.5" font-weight="700" fill="#065f46">Clean CSVs &amp; Excel</text>
    <text x="478" y="41" text-anchor="middle" font-size="8.5" fill="#047857">2,500 rows | data_quality_log.csv</text>

    <!-- SQLite Star Schema -->
    <rect x="394" y="66" width="168" height="52" rx="8" fill="#fff7ed" stroke="#f97316" stroke-width="1.5"/>
    <text x="478" y="85" text-anchor="middle" font-size="10.5" font-weight="700" fill="#9a3412">SQLite Star Schema (P7–P8)</text>
    <text x="478" y="101" text-anchor="middle" font-size="8.5" fill="#c2410c">helpdesk.db + 7 SQL CSVs</text>

    <line x1="562" y1="32" x2="594" y2="32" stroke="#475569" stroke-width="1.8" marker-end="url(#arrow)"/>
    <line x1="562" y1="92" x2="594" y2="92" stroke="#475569" stroke-width="1.8" marker-end="url(#arrow)"/>

    <!-- Power BI & Excel -->
    <rect x="596" y="6" width="156" height="52" rx="8" fill="#f5f3ff" stroke="#8b5cf6" stroke-width="1.5"/>
    <text x="674" y="25" text-anchor="middle" font-size="10.5" font-weight="700" fill="#5b21b6">Excel &amp; Power BI</text>
    <text x="674" y="41" text-anchor="middle" font-size="8.5" fill="#6d28d9">Star-model CSVs + .xlsx</text>

    <!-- Charts & Notebook -->
    <rect x="596" y="66" width="156" height="52" rx="8" fill="#ecfeff" stroke="#06b6d4" stroke-width="1.5"/>
    <text x="674" y="85" text-anchor="middle" font-size="10.5" font-weight="700" fill="#155e75">Python &amp; Jupyter (P9–P10)</text>
    <text x="674" y="101" text-anchor="middle" font-size="8.5" fill="#0e7490">kpis.json, 4 PNGs, .ipynb</text>
  </svg>
</div>

<h2 class="sub-title">Reconciled KPI Definitions &amp; Headline Values</h2>
<ul>
  <li><strong>Total Unique Tickets:</strong> <strong>{kpis['total_tickets']:,}</strong> (<code>{kpis['closed_or_resolved_tickets']:,}</code> Closed/Resolved + <code>{kpis['open_or_in_progress_tickets']}</code> Open/In Progress).</li>
  <li><strong>SLA Compliance Rate:</strong> Closed/Resolved tickets meeting target (<code>resolution_hours &lt;= sla_target_hours</code>) &rarr; <strong>{kpis['sla_compliance_pct']}%</strong> (<code>{kpis['sla_met_tickets']:,}</code> met vs. <code>{kpis['sla_breached_tickets']}</code> breached; target benchmark: <strong>&ge; 85%</strong>).</li>
  <li><strong>Mean Time to Resolution (MTTR):</strong> Average resolution hours on closed tickets &rarr; <strong>{kpis['avg_resolution_hours_mttr']} hrs</strong> (median: <strong>{kpis['median_resolution_hours']} hrs</strong>); average first response: <strong>{kpis['avg_first_response_mins']} mins</strong>.</li>
  <li><strong>Reopen Rate &amp; CSAT:</strong> <strong>{kpis['reopen_rate_pct']}%</strong> reopened (<code>{kpis['reopened_tickets']}</code> tickets); average valid CSAT score &rarr; <strong>{kpis['avg_csat_score']} / 5.0</strong> across <code>{kpis['csat_response_count']:,}</code> rated tickets.</li>
  <li><strong>Primary Bottlenecks:</strong> Top breach category &rarr; <strong>{kpis['top_breach_category']}</strong> (<code>{kpis['top_breach_category_count']}</code> breaches, <code>{kpis['top_breach_category_rate_pct']}%</code> breach rate); lowest SLA region &rarr; <strong>{kpis['lowest_sla_region']}</strong> (<code>{kpis['lowest_sla_region_pct']}%</code>) vs. highest &rarr; <strong>{kpis['highest_sla_region']}</strong> (<code>{kpis['highest_sla_region_pct']}%</code>).</li>
</ul>

<h1 class="sec-title">2. Complete Project Directory &amp; File Inventory</h1>
<p>Every tracked file inside <code>d:\Downloading\Workshop\VM project</code> (excluding generated <code>.git/</code> and <code>__pycache__/</code>):</p>
<table class="data-table">
  <thead><tr><th>File Path</th><th style="text-align:right;">Size (Bytes)</th><th>Role &amp; Description</th></tr></thead>
  <tbody>{build_file_inventory_rows()}</tbody>
</table>

<!-- SECTION 3 -->
<div class="page-break"></div>
<h1 class="sec-title">3. Project Definition, Synopsis &amp; SRS Summary (P1–P3)</h1>
<h2 class="sub-title">Problem Statement (3 Sentences)</h2>
<p>
  The IT service desk faces rising ticket volumes, uneven workloads across regional offices and support tiers,
  and recurring Service Level Agreement (SLA) breaches on high-priority incidents. Because raw ticket exports contain
  duplicate records, inconsistent category/priority labels, and missing response metrics, IT managers currently lack
  reliable visibility into root causes of delays and ticket reopenings. This project cleans, models, and analyzes
  12 months of IT help-desk ticket data to uncover bottleneck categories, regional performance gaps, and actionable
  ways to reduce resolution time and improve employee satisfaction.
</p>

<div class="two-col">
  <div class="col-half">
    <h2 class="sub-title">4 Measurable Objectives</h2>
    <ul>
      <li><strong>100% Schema Compliance:</strong> Remove duplicates, standardize text, repair anomalies, and log 100% of fixes in <code>data_quality_log.csv</code> with zero silent row drops.</li>
      <li><strong>Quantify SLA &amp; MTTR:</strong> Measure SLA compliance against an <strong>85%</strong> target benchmark and compute MTTR across months, regions, and categories.</li>
      <li><strong>Pinpoint Bottlenecks:</strong> Isolate top categories/tiers driving <strong>&ge; 60%</strong> of total SLA breaches and reopenings.</li>
      <li><strong>Decision-Ready Assets:</strong> Deliver SQLite star schema, 7 SQL queries, 4 charts, Excel workbook, Power BI CSVs, and executed Jupyter notebook.</li>
    </ul>
  </div>
  <div class="col-half">
    <h2 class="sub-title">5 Business Questions Answered</h2>
    <ul>
      <li><strong>Q1 Monthly Trend:</strong> How do ticket volume, SLA compliance, and MTTR change month over month?</li>
      <li><strong>Q2 Regional Performance:</strong> Which offices have the heaviest per-employee load and lowest SLA compliance?</li>
      <li><strong>Q3 Category &amp; Priority:</strong> Which categories and priorities cause the most SLA misses?</li>
      <li><strong>Q4 Tier &amp; Channel:</strong> How do L1/L2/L3 tiers and Portal/Email/Chat/Phone channels compare?</li>
      <li><strong>Q5 Problem Hotspots:</strong> Which Category &times; Channel pairs drive the highest breach and reopen rates?</li>
    </ul>
  </div>
</div>

<h2 class="sub-title">SRS Requirements Summary (P3: FR1–FR10 &amp; NFR1–NFR5)</h2>
<table class="data-table">
  <thead><tr><th>ID</th><th>Requirement Summary</th><th>Priority / Verification</th></tr></thead>
  <tbody>
    <tr><td><code>FR1–FR4</code></td><td>Fixed-seed (42) raw data generation, exact duplicate removal, text standardization, and repair/imputation of invalid timestamps, negative response times, and out-of-range CSAT with zero silent drops.</td><td>High — Verified via <code>data_quality_log.csv</code></td></tr>
    <tr><td><code>FR5–FR6</code></td><td>Star-schema SQLite DB creation (<code>PK</code>, <code>FK</code>, <code>CHECK</code>) and automated execution of 7 analytical SQL queries exported as CSVs.</td><td>High — <code>PRAGMA foreign_key_check</code> = 0 rows</td></tr>
    <tr><td><code>FR7–FR10</code></td><td>KPI computation (<code>kpis.json</code>), 4 labeled PNG charts, 5-sheet Excel export, and executed Jupyter notebook with cited metrics.</td><td>High/Med — All 8 notebook cells executed</td></tr>
    <tr><td><code>NFR1–NFR5</code></td><td>Bit-reproducible seed runs, &lt;30s end-to-end runtime, 100% row auditability (<code>raw - dups == clean</code>), FK/CHECK integrity, and documented Oracle SQL portability.</td><td>Verified end-to-end</td></tr>
  </tbody>
</table>

<!-- SECTION 4 -->
<h1 class="sec-title">4. Data Engineering, Cleaning &amp; Audit Log (P4–P6)</h1>
<p>
  <code>scripts/01_generate_raw_data.py</code> generates 4 raw CSVs into <code>data/raw/</code> using <code>SEED = 42</code> and
  intentionally injects duplicates, missing fields, negative/swapped timestamps, out-of-range CSAT scores, and messy
  text labels. <code>scripts/02_clean_data.py</code> fixes every anomaly deterministically without silently dropping rows.
</p>
<div class="code-card">
  <div class="code-header">Verified Data &amp; Reconciliation Output (Observed from raw &amp; clean CSVs)</div>
  <pre class="code-pre"><code>{html.escape(reconcile_text)}</code></pre>
</div>

<h2 class="sub-title">Audited Data Quality Log (<code>data/clean/data_quality_log.csv</code>)</h2>
{df_to_html_table(dq_log)}

<!-- SECTION 5 -->
<div class="page-break"></div>
<h1 class="sec-title">5. Star Schema Data Model &amp; Analytical SQL Queries (P7–P8)</h1>
<p>
  <code>sql/schema.sql</code> models the cleaned data as a 5-table Star Schema in SQLite (<code>PRAGMA foreign_keys = ON</code>)
  centered on <code>fact_tickets</code> (grain: 1 row per unique ticket) surrounded by 4 conformed dimensions.
</p>

<div class="diagram-box">
  <svg width="100%" viewBox="0 0 760 220" xmlns="http://www.w3.org/2000/svg" style="font-family:Segoe UI, Arial, sans-serif;">
    <!-- Left top: DIM_DATE -->
    <rect x="10" y="10" width="185" height="86" rx="7" fill="#ffffff" stroke="#2563eb" stroke-width="1.6"/>
    <rect x="10" y="10" width="185" height="22" rx="6" fill="#2563eb"/>
    <text x="102" y="25" text-anchor="middle" font-size="10" font-weight="700" fill="#ffffff">DIM_DATE</text>
    <text x="18" y="45" font-size="8.5" fill="#0f172a"><tspan font-weight="700">PK</tspan> date_key INTEGER</text>
    <text x="18" y="59" font-size="8.5" fill="#334155">full_date, year, quarter</text>
    <text x="18" y="73" font-size="8.5" fill="#334155">month_num, year_month</text>
    <text x="18" y="87" font-size="8.5" fill="#334155">day_of_week, is_weekend</text>

    <!-- Left bottom: DIM_CATEGORY -->
    <rect x="10" y="122" width="185" height="86" rx="7" fill="#ffffff" stroke="#0284c7" stroke-width="1.6"/>
    <rect x="10" y="122" width="185" height="22" rx="6" fill="#0284c7"/>
    <text x="102" y="137" text-anchor="middle" font-size="10" font-weight="700" fill="#ffffff">DIM_CATEGORY</text>
    <text x="18" y="157" font-size="8.5" fill="#0f172a"><tspan font-weight="700">PK</tspan> category_id TEXT</text>
    <text x="18" y="171" font-size="8.5" fill="#334155">category, subcategory</text>
    <text x="18" y="185" font-size="8.5" fill="#334155">default_tier (L1/L2/L3)</text>
    <text x="18" y="199" font-size="8.5" fill="#334155">standard_sla_hours INT</text>

    <!-- Center: FACT_TICKETS -->
    <rect x="260" y="24" width="240" height="172" rx="8" fill="#ffffff" stroke="#0f172a" stroke-width="2"/>
    <rect x="260" y="24" width="240" height="24" rx="7" fill="#0f172a"/>
    <text x="380" y="40" text-anchor="middle" font-size="10.5" font-weight="700" fill="#ffffff">FACT_TICKETS</text>
    <text x="270" y="64" font-size="8.7" fill="#0f172a"><tspan font-weight="700">PK</tspan> ticket_id TEXT</text>
    <text x="270" y="79" font-size="8.5" fill="#1d4ed8"><tspan font-weight="700">FK</tspan> date_key, location_id</text>
    <text x="270" y="93" font-size="8.5" fill="#1d4ed8"><tspan font-weight="700">FK</tspan> category_id, agent_id</text>
    <line x1="270" y1="101" x2="490" y2="101" stroke="#cbd5e1" stroke-width="1"/>
    <text x="270" y="116" font-size="8.5" fill="#334155">created_at, resolved_at, status</text>
    <text x="270" y="131" font-size="8.5" fill="#334155">priority, channel, requester_dept</text>
    <text x="270" y="146" font-size="8.5" fill="#334155">first_response_mins REAL &ge; 0</text>
    <text x="270" y="161" font-size="8.5" fill="#334155">resolution_hours REAL, sla_target_hours</text>
    <text x="270" y="176" font-size="8.5" fill="#334155">csat_score (1..5), reopened_flag (0/1)</text>

    <!-- Right top: DIM_LOCATION -->
    <rect x="565" y="10" width="185" height="86" rx="7" fill="#ffffff" stroke="#059669" stroke-width="1.6"/>
    <rect x="565" y="10" width="185" height="22" rx="6" fill="#059669"/>
    <text x="657" y="25" text-anchor="middle" font-size="10" font-weight="700" fill="#ffffff">DIM_LOCATION</text>
    <text x="573" y="45" font-size="8.5" fill="#0f172a"><tspan font-weight="700">PK</tspan> location_id TEXT</text>
    <text x="573" y="59" font-size="8.5" fill="#334155">office_name TEXT</text>
    <text x="573" y="73" font-size="8.5" fill="#334155">region (6 regions)</text>
    <text x="573" y="87" font-size="8.5" fill="#334155">country, employee_count</text>

    <!-- Right bottom: DIM_AGENT -->
    <rect x="565" y="122" width="185" height="86" rx="7" fill="#ffffff" stroke="#7c3aed" stroke-width="1.6"/>
    <rect x="565" y="122" width="185" height="22" rx="6" fill="#7c3aed"/>
    <text x="657" y="137" text-anchor="middle" font-size="10" font-weight="700" fill="#ffffff">DIM_AGENT</text>
    <text x="573" y="157" font-size="8.5" fill="#0f172a"><tspan font-weight="700">PK</tspan> agent_id TEXT</text>
    <text x="573" y="171" font-size="8.5" fill="#334155">agent_name, tier, team</text>
    <text x="573" y="185" font-size="8.5" fill="#334155">region, hire_date</text>
    <text x="573" y="199" font-size="8.5" fill="#334155">is_active (0/1) | AGT-000</text>

    <!-- Connector Lines -->
    <line x1="195" y1="53" x2="260" y2="75" stroke="#475569" stroke-width="1.6"/>
    <text x="225" y="56" font-size="8.5" font-weight="700" fill="#475569">1 : N</text>

    <line x1="195" y1="165" x2="260" y2="140" stroke="#475569" stroke-width="1.6"/>
    <text x="225" y="168" font-size="8.5" font-weight="700" fill="#475569">1 : N</text>

    <line x1="565" y1="53" x2="500" y2="75" stroke="#475569" stroke-width="1.6"/>
    <text x="530" y="56" font-size="8.5" font-weight="700" fill="#475569">N : 1</text>

    <line x1="565" y1="165" x2="500" y2="140" stroke="#475569" stroke-width="1.6"/>
    <text x="530" y="168" font-size="8.5" font-weight="700" fill="#475569">N : 1</text>
  </svg>
</div>

<p>
  <strong>SQLite vs. Oracle Portability (P7–P8):</strong> <code>sql/queries.sql</code> executes 7 analytical queries using
  <code>JOIN</code>, <code>GROUP BY</code>, <code>CASE</code> expressions, <code>NULLIF</code>, and window functions
  (<code>LAG()</code> for Month-over-Month volume &amp; SLA deltas; <code>SUM() OVER ()</code> for breach share %).
  Oracle migration differences are documented inline: <code>TEXT</code> &rarr; <code>VARCHAR2(n)</code>,
  <code>INTEGER/REAL</code> &rarr; <code>NUMBER(10,2)</code>, <code>LIMIT 10</code> &rarr; <code>FETCH FIRST 10 ROWS ONLY</code>,
  and <code>PRAGMA foreign_keys = ON</code> omitted (default in Oracle).
</p>

<!-- SECTION 6 -->
<h1 class="sec-title">6. Reconciled Dataset Outputs &amp; Analytical Breakdown</h1>
<p>All tables below are loaded directly from <code>reports/sql_outputs/*.csv</code> produced by <code>scripts/03_load_and_query.py</code>:</p>

<h2 class="sub-title">Monthly Ticket Trend &amp; MoM Changes (<code>q1_monthly_trend_mom.csv</code> — <code>LAG()</code> Output)</h2>
{df_to_html_table(q1)}

<div class="two-col">
  <div class="col-half">
    <h2 class="sub-title">Regional Performance (<code>q2_regional_performance.csv</code>)</h2>
    {df_to_html_table(q2, highlight_first=True)}
  </div>
  <div class="col-half">
    <h2 class="sub-title">Priority SLA Breakdown (<code>q4_priority_sla_breakdown.csv</code>)</h2>
    {df_to_html_table(q4, highlight_first=True)}
  </div>
</div>

<div class="page-break"></div>
<h2 class="sub-title">Subcategory SLA Bottlenecks (<code>q3_category_sla_bottlenecks.csv</code>)</h2>
{df_to_html_table(q3, highlight_first=True)}

<h2 class="sub-title">Top 10 Category &times; Channel Problem Hotspots (<code>q6_problem_area_category_channel_reopens.csv</code>)</h2>
{df_to_html_table(q6, highlight_first=True)}

<h2 class="sub-title">Requesting Department Demand &amp; CSAT Health Band (<code>q7_department_demand_and_csat.csv</code>)</h2>
{df_to_html_table(q7)}

<!-- SECTION 7 -->
<div class="page-break"></div>
<h1 class="sec-title">7. Visual Output Charts &amp; Executed Jupyter Notebook (P9–P10)</h1>
<p>
  Generated by <code>scripts/04_analyze_and_plot.py</code> (and embedded inline in
  <code>notebooks/IT_HelpDesk_Ticket_Analysis.ipynb</code> across 8 executed code cells with Markdown explanations before every code cell).
</p>

<div class="chart-card">
  <img src="{c1_uri}" alt="Monthly Trend Chart"/>
  <div class="chart-caption">
    <strong>Output Chart 1 — Monthly Ticket Volume vs. SLA Compliance (2025):</strong> Shows seasonal surges in
    <strong>2025-03</strong> (<code>258</code> tickets, +101 MoM) and <strong>2025-09 / 2025-10</strong> (<code>280</code> and
    <code>283</code> peak tickets), pushing SLA compliance to its annual low of <strong>57.56%</strong> in September against the 85% target.
  </div>
</div>

<div class="chart-card">
  <img src="{c2_uri}" alt="Regional Performance Chart"/>
  <div class="chart-caption">
    <strong>Output Chart 2 — Regional Service Performance:</strong> <strong>Remote</strong> (<code>48.01%</code> SLA, <code>27.78h</code> MTTR,
    <code>2.10</code> tickets/employee) and <strong>East</strong> (<code>51.70%</code> SLA, <code>24.94h</code> MTTR) significantly lag behind
    <strong>South</strong> (<code>76.10%</code> SLA, <code>18.21h</code> MTTR).
  </div>
</div>

<div class="page-break"></div>
<div class="chart-card">
  <img src="{c3_uri}" alt="Category Bottleneck Chart"/>
  <div class="chart-caption">
    <strong>Output Chart 3 — Ticket Volume &amp; SLA Outcomes by Category:</strong> <strong>Network &amp; VPN</strong>
    (<code>333</code> breaches, <code>58.9%</code> breach rate) and <strong>Hardware &amp; Peripherals</strong> (<code>238</code> breaches,
    <code>50.4%</code> breach rate) together drive <strong>65.63%</strong> of all 870 SLA breaches, whereas <strong>Access &amp; Identity</strong>
    achieves <code>86.7%</code> SLA compliance.
  </div>
</div>

<div class="chart-card">
  <img src="{c4_uri}" alt="Problem Area Heatmap"/>
  <div class="chart-caption">
    <strong>Output Chart 4 — Problem Area Heatmap (Category &times; Channel):</strong> <strong>Email</strong> intake yields the highest
    breach rates across every category—led by <em>Network &amp; VPN via Email</em> (<code>67.8%</code>) and <em>Hardware via Email</em>
    (<code>63.9%</code>)—while structured <strong>Portal</strong> intake consistently achieves the lowest breach rates.
  </div>
</div>

<!-- SECTION 8: APPENDIX -->
<div class="page-break"></div>
<h1 class="sec-title">8. Complete Source Code &amp; Documentation Appendix</h1>
{code_block("scripts/01_generate_raw_data.py", code_01)}
{code_block("scripts/02_clean_data.py", code_02)}
{code_block("scripts/03_load_and_query.py", code_03)}
{code_block("scripts/04_analyze_and_plot.py", code_04)}
{code_block("sql/schema.sql", sql_schema)}
{code_block("sql/queries.sql", sql_queries)}
{code_block(".gitignore", gitignore_txt)}
{code_block("README.md", readme_txt)}
{code_block("docs/P1_problem_definition.md", p1_txt)}
{code_block("docs/P2_synopsis.md", p2_txt)}
{code_block("docs/P3_srs.md", p3_txt)}
{code_block("docs/P7_data_model.md", p7_txt)}

<!-- SECTION 9: TECHNICAL AUDIT -->
<h1 class="sec-title">9. Technical Audit &amp; Maintenance Observations</h1>
<div class="audit-box">
  <strong>Findings Observed During Full Codebase Inspection:</strong>
  <ul style="margin-top:6px; margin-bottom:0;">
    <li><strong>Zero Silent Row Drops via Sentinel Key:</strong> <code>fact_tickets.csv</code> had <code>35</code> tickets with missing <code>agent_id</code>; <code>02_clean_data.py</code> inserts sentinel <code>AGT-000</code> (<code>Unassigned Queue</code>) into <code>dim_agents.csv</code> so <code>PRAGMA foreign_key_check</code> passes with 0 violations while preserving all 2,500 unique tickets.</li>
    <li><strong>In-Flight Ticket Handling:</strong> <code>115</code> tickets with status <code>Open</code> or <code>In Progress</code> intentionally carry <code>NULL</code> <code>resolution_hours</code> and <code>csat_score</code>; all SLA compliance and MTTR queries explicitly filter <code>status IN ('Closed', 'Resolved')</code> to avoid skewing averages.</li>
    <li><strong>Notebook Headless Execution:</strong> Because <code>nbconvert</code> is not installed in the local Python environment, <code>scripts/05_build_and_run_notebook.py</code> builds and executes all 8 cells via <code>nbformat</code> directly, embedding stdout and PNG outputs cleanly into <code>notebooks/IT_HelpDesk_Ticket_Analysis.ipynb</code>.</li>
    <li><strong>Power BI &amp; Oracle Readiness:</strong> Clean CSVs in <code>data/clean/</code> and <code>reports/IT_HelpDesk_Clean_Data.xlsx</code> are immediately loadable in Power BI Desktop and Excel PivotTables, while Oracle-specific DDL/query adjustments are marked inline in <code>sql/queries.sql</code> and <code>docs/P7_data_model.md</code>.</li>
  </ul>
</div>

<div class="summary-banner">
  <strong>Summary Links:</strong>
  GitHub Repository: <code>{GITHUB_REPO_GIT}</code> &nbsp;|&nbsp;
  GitHub Web URL: <code>{GITHUB_WEB_URL}</code> &nbsp;|&nbsp;
  Local Path: <code>d:\Downloading\Workshop\VM project</code> (Commit <code>{COMMIT_HASH}</code>)
</div>

</body>
</html>
"""


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    html_str = build_html()
    HTML_PATH.write_text(html_str, encoding="utf-8")

    if not EDGE_EXE.exists():
        raise FileNotFoundError(f"Microsoft Edge not found at {EDGE_EXE}")

    cmd = [
        str(EDGE_EXE),
        "--headless",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={PDF_PATH}",
        HTML_PATH.resolve().as_uri(),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    # Clean up intermediate HTML so reports/ stays neat
    if HTML_PATH.exists():
        HTML_PATH.unlink()

    print("Generated PDF Dossier:", PDF_PATH)
    print(f"PDF Size: {PDF_PATH.stat().st_size:,} bytes")
    if res.stderr:
        print("Edge stderr:", res.stderr.strip()[:300])


if __name__ == "__main__":
    main()
