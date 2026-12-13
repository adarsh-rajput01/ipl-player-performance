# IPL Dataset — Data-Quality Report

## 1. Source Dataset Summary
- **Source:** Kaggle — *IPL Complete Dataset (2008–2024)* (`matches.csv` & `deliveries.csv`)
- **Time Span:** 17 IPL seasons (2008 through 2024)
- **Raw Volume:** 1,095 matches and 260,920 ball-by-ball deliveries

---

## 2. Automated Quality Audit & Reconciliation

| Audit Metric | Count | Status / Action Taken |
|---|---:|---|
| Raw match rows (`matches.csv`) | 1,095 | Reconciled 100% |
| Duplicate `match_id` rows removed | 0 | Verified unique primary keys |
| Clean match rows (`dim_matches.csv`) | 1,095 | 0% row loss |
| Missing `city` values before cleaning | 51 | Imputed from `venue` (`Dubai` = 33, `Sharjah` = 18) |
| Missing `city` values after cleaning | 0 | 100% complete |
| Missing `winner` / `player_of_match` | 5 | Filled as `'No Result'` / `'None'` (abandoned matches) |
| Raw team name variants | 19 | Standardized to **15 canonical franchises** |
| Distinct players (`dim_players.csv`) | 732 | Unified across batter, bowler, non-striker, dismissed |
| Raw delivery rows (`deliveries.csv`) | 260,920 | Reconciled 100% |
| Duplicate raw delivery rows | 0 | Verified |
| Invalid / missing `over` or `ball` rows | 0 | Guarded via automated validation (`ball <= 0` or `NaN`) |
| Super Over deliveries (`inning > 2`) | 161 | Flagged (`is_super_over = 1`) and excluded from career totals |
| Clean delivery rows (`fact_deliveries.csv`) | 260,920 | Reconciled 100% |
| Total regular-innings runs (`inning <= 2`) | 347,470 | Reconciled across raw CSV, Python, and SQL |

---

## 3. Domain-Specific Cleaning Rules Applied
1. **Season Standardization (`2007/08`, `2009/10`, `2020/21`):**
   - Raw Cricsheet/Kaggle season strings mixed slash-year labels with 4-digit years. Noticeably, `"2020/21"` corresponds to IPL 2020 (played Sep–Nov 2020 in UAE), whereas `"2021"` is IPL 2021. Verified against actual match dates and mapped cleanly to integer `season_year` (2008–2024).
2. **Franchise Name Consolidation:**
   - `Delhi Daredevils` → `Delhi Capitals`
   - `Kings XI Punjab` → `Punjab Kings`
   - `Royal Challengers Bangalore` → `Royal Challengers Bengaluru`
   - `Rising Pune Supergiants` → `Rising Pune Supergiant` (typo duplicate fix)
3. **Not-Out & Retirement Rules:**
   - `retired hurt` (15 deliveries) does **not** increment batter dismissals.
   - `retired out` (3 deliveries) increments batter dismissals, not bowler wickets.
   - Batters with `0` dismissals return `NULL` Batting Average (preventing division-by-zero).
4. **Super Over Exclusion (`inning > 2`):**
   - Official IPL career statistics exclude Super Over runs and wickets. Flagging `is_super_over = 1` ensures exact alignment with official IPL 2024 career totals.
5. **Legal Delivery & Extras Accounting:**
   - `wides` (8,380 balls) excluded from batter `balls_faced` and bowler `legal_balls`.
   - `noballs` (1,069 balls) included in batter `balls_faced`, excluded from bowler `legal_balls`.
   - `byes` (673), `legbyes` (4,001), and `penalty` (2) excluded from `bowler_runs_conceded`.

---

## 4. Automated Unit Test Verification
All **5 automated unit tests** in `tests/test_ipl_cleaning.py` passed (`0.099s`):
- `test_not_out_innings_and_retired_hurt` — PASS
- `test_ties_in_rank` — PASS
- `test_missing_and_invalid_balls_data` — PASS
- `test_season_normalization` — PASS
- `test_clean_outputs_match_five_sample_players` — PASS
