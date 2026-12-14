# P1 — Project Selection & Problem Definition

**Selected Topic (#27):** IT Help-Desk Ticket Analysis *(Operations, IT and Supply Chain)*  
**Student Profile:** B.Tech 2nd-Year Data Analytics Student  
**Primary Tools:** Python, Excel, Power BI, and SQLite/SQL  

---

## Assumptions Made for Self-Contained Execution
To keep the project realistic and reproducible without waiting for external company credentials:
1. The organization is a mid-sized multi-region enterprise (~1,500 employees across 5 regional offices plus Remote workers) operating an internal IT Service Desk (L1, L2, L3 support tiers).
2. Analysis covers a full 12-month period (**January 2025 – December 2025**) across ~2,500 help-desk tickets.
3. Because real enterprise ticket exports often contain sensitive PII, we generate a realistic synthetic dataset with controlled data-quality issues (duplicates, missing values, invalid timestamps/scores, and inconsistent text) while documenting public dataset alternatives.

---

## Problem Statement (3 Sentences)
The IT service desk faces rising ticket volumes, uneven workloads across regional offices and support tiers, and recurring Service Level Agreement (SLA) breaches on high-priority incidents. Because raw ticket exports contain duplicate records, inconsistent category/priority labels, and missing response metrics, IT managers currently lack reliable visibility into root causes of delays and ticket reopenings. This project cleans, models, and analyzes 12 months of IT help-desk ticket data to uncover bottleneck categories, regional performance gaps, and actionable ways to reduce resolution time and improve employee satisfaction.

---

## 4 Measurable Objectives
1. **Improve Data Reliability to 100% Schema Compliance:** Build an automated Python cleaning pipeline that removes duplicate tickets, standardizes text categories, repairs or flags invalid numeric/date entries, and logs 100% of affected rows in `data_quality_log.csv` with zero silent row drops.
2. **Quantify SLA Compliance & Resolution Speed:** Measure overall and priority-wise SLA compliance rate (target benchmark: **≥ 85%**) and Mean Time to Resolution (MTTR in hours) across all 12 months, regions, and ticket categories.
3. **Identify Top Bottleneck Categories & Reopen Hotspots:** Pinpoint the top 3 ticket categories and support tiers responsible for **≥ 60% of total SLA breaches** and ticket reopenings so IT leadership can target training or automation.
4. **Deliver Decision-Ready Reporting Assets:** Build a normalized star-schema SQLite database, 7 verified SQL analytical queries, 4 publication-ready Python visualizations, an interactive Jupyter notebook, and clean CSV/Excel datasets ready for Power BI dashboards.

---

## 5 Business Questions the Project Must Answer
1. **Monthly Volume & Trend:** How do monthly ticket volumes, SLA breach rates, and average resolution times change over the 12-month period, and which months show seasonal spikes?
2. **Regional Performance:** Which office regions experience the highest ticket load per agent, longest resolution times, and lowest SLA compliance?
3. **Category & Priority Bottlenecks:** Which IT issue categories (e.g., Network/VPN, Hardware, Access/SSO, Software) and priority levels contribute most to SLA breaches and high Mean Time to Resolution (MTTR)?
4. **Support Tier & Agent Efficiency:** How do First Response Time, resolution hours, escalation/reopen rates, and Customer Satisfaction (CSAT) scores compare across L1, L2, and L3 support tiers and intake channels?
5. **Reopened Tickets & Problem Areas:** What combination of ticket category, intake channel, and priority has the highest ticket reopen rate and lowest CSAT, and what process changes can reduce repeat tickets?
