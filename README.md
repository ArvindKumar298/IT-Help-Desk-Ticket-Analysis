# IT Help-Desk Ticket Analysis (Topic #27)

Complete end-to-end data analytics project built for a B.Tech 2nd-year curriculum covering problem definition through an executed Jupyter notebook using **Python**, **SQLite / Oracle SQL notes**, **Excel**, and **Power BI-ready** clean star-schema datasets.

## Project Structure

```text
VM project/
├── data/
│   ├── raw/                  # Synthetic raw CSVs with injected quality issues (seed = 42)
│   ├── clean/                # Cleaned star-schema CSVs + data_quality_log.csv
│   └── helpdesk.db           # SQLite star-schema database (FK & CHECK verified)
├── docs/
│   ├── P1_problem_definition.md
│   ├── P2_synopsis.md
│   ├── P3_srs.md
│   ├── P4_dataset_design.md
│   ├── P5_data_dictionary.md
│   ├── data_dictionary.csv
│   ├── P6_cleaning_report.md
│   ├── P7_data_model.md
│   └── P8_sql_report.md
├── sql/
│   ├── schema.sql            # SQLite Star Schema DDL (+ Oracle notes in docs/P7_data_model.md)
│   └── queries.sql           # 7 analytical queries (JOIN, GROUP BY, CASE, LAG)
├── scripts/
│   ├── 01_generate_raw_data.py
│   ├── 02_clean_data.py
│   ├── 03_load_and_query.py
│   └── 04_analyze_and_plot.py
├── notebooks/
│   └── IT_HelpDesk_Ticket_Analysis.ipynb
└── reports/
    ├── kpis.json
    ├── IT_HelpDesk_Clean_Data.xlsx
    ├── sql_outputs/          # 7 CSV exports from sql/queries.sql
    └── charts/               # 4 PNG analytical visualizations
```

## How to Reproduce End-to-End

```powershell
python scripts/01_generate_raw_data.py
python scripts/02_clean_data.py
python scripts/03_load_and_query.py
python scripts/04_analyze_and_plot.py
```

## Using with Excel & Power BI
- **Excel:** Open `reports/IT_HelpDesk_Clean_Data.xlsx` directly (contains `fact_tickets`, `dim_locations`, `dim_categories`, `dim_agents`, and `data_quality_log` sheets) for PivotTables and slicers.
- **Power BI:** Connect **Get Data -> Text/CSV** to all CSVs in `data/clean/` (`fact_tickets.csv`, `dim_locations.csv`, `dim_categories.csv`, `dim_agents.csv`) and link them in **Model view** on `location_id`, `category_id`, and `agent_id`.
