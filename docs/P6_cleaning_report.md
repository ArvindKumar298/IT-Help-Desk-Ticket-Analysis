# P6 — Data Cleaning Report

Cleaning script: [`scripts/02_clean_data.py`](file:///d:/Downloading/Workshop/VM%20project/scripts/02_clean_data.py)  
Audit log output: [`data/clean/data_quality_log.csv`](file:///d:/Downloading/Workshop/VM%20project/data/clean/data_quality_log.csv)

## One-Line Explanation of Each Cleaning Rule
1. **Location region text normalization:** Trims spaces and converts `dim_locations.region` to Title Case (`2` rows updated).
2. **Category text normalization:** Trims spaces and maps `dim_categories.category` variants to canonical Title/Ampersand names (`2` rows updated).
3. **Agent text normalization:** Collapses extra internal spaces in `agent_name`, uppercases `tier`, and Title Cases `region` (`5` rows updated), plus adds `'AGT-000'` (`Unassigned Queue`) for unassigned tickets.
4. **Exact duplicate removal:** Keeps the first occurrence of exact duplicate rows in `fact_tickets` and logs the `25` removed rows (`2,525` raw → `2,500` unique tickets).
5. **Priority standardization:** Trims whitespace, normalizes casing, and maps `"Med"` to `"Medium"` (`180` rows updated).
6. **Missing channel imputation:** Replaces `NULL` `channel` values with `"Unknown"` so zero tickets are dropped (`30` rows updated).
7. **Channel synonym standardization:** Trims spaces and maps synonyms like `"e-mail"` → `"Email"` and `"self-service"`/`"web portal"` → `"Portal"` (`160` rows updated).
8. **Status standardization:** Trims spaces and maps variants like `"in_progress"` → `"In Progress"` and `"closed"` → `"Closed"` (`150` rows updated).
9. **Missing agent assignment:** Assigns `NULL` `agent_id` values to sentinel `'AGT-000'` to preserve referential integrity (`35` rows updated).
10. **Negative/swapped resolution repair:** Converts negative `resolution_hours` to positive and recomputes `resolved_at = created_at + resolution_hours` (`18` rows updated).
11. **Missing resolution calculation:** Calculates missing `resolution_hours` on `Closed`/`Resolved` tickets directly from `(resolved_at - created_at)` (`25` rows updated).
12. **Negative first-response repair:** Replaces negative `first_response_mins` with the valid median for that ticket's priority (`22` rows updated).
13. **Missing first-response imputation:** Imputes `NULL` `first_response_mins` with the valid median for that ticket's priority (`60` rows updated).
14. **Out-of-range CSAT cleanup:** Converts invalid `csat_score` values (`< 1` or `> 5`) to `NULL` so averages stay accurate while keeping the ticket row (`28` rows updated).
