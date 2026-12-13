# IPL Player Performance Analytics Dashboard (Python + Oracle SQL + Power BI)

An end-to-end data analytics project analyzing **17 IPL seasons (2008–2024)** across **1,095 matches** and **260,920 ball-by-ball deliveries** using **Python**, **Oracle SQL**, and **Power BI**.

---

## Project Structure

```text
ipl-player-performance/
├── data/
│   ├── raw/                  # Raw Kaggle CSVs (matches.csv, deliveries.csv)
│   └── clean/                # Cleaned star-schema tables & summary CSVs
├── scripts/
│   ├── python/
│   │   ├── clean_ipl_data.py                # Cleaning & star-schema builder
│   │   ├── verify_and_generate_reports.py   # SQL verification & chart generator
│   │   ├── generate_schema_diagram.py       # Star-schema PNG diagram builder
│   │   └── build_portal_deliverables.py     # Exports .xlsx, .docx, .pdf, .csv
│   └── sql/
│       ├── 01_ddl.sql        # Oracle Star-Schema DDL + indexes
│       ├── 02_load.sql       # SQLcl/SQL Developer load & reconciliation checks
│       ├── 03_queries.sql    # Career, Season, Tie-Rank & 5-Player queries
│       └── 04_views.sql      # Reusable Power BI / reporting views
├── tests/
│   └── test_ipl_cleaning.py  # Automated unit & edge-case tests
├── docs/
│   ├── 01_problem_statement_and_kpis.md
│   ├── 02_star_schema_diagram.md
│   ├── 03_data_quality_report.md
│   ├── 04_insights_summary.md
│   └── star_schema.png
├── powerbi/
│   └── POWERBI_BUILD_GUIDE.md
└── deliverables/             # College-portal-ready .csv, .xlsx, .docx, .pdf files
```

---

## Key Features & Edge Cases Handled
- **Not-Out Innings & Retired Hurt:** Proper cricket batting average (`Total Runs / Dismissals`) returning `NULL` when `0` dismissals, and excluding `retired hurt` from dismissals.
- **Ties in Rank:** Uses SQL `RANK()` and `DENSE_RANK()` window functions across career and season leaderboards.
- **Missing / Invalid Balls Data:** Automated guard flagging and logging missing or non-positive `over`/`ball` records, plus exclusion of `wides` from batter balls faced and `wides`/`noballs` from legal balls bowled.
- **Super Over Exclusion:** Flags `inning > 2` (161 deliveries) so official IPL career totals match official IPL 2024 records.
- **Franchise Standardization:** Consolidates renamed teams (e.g., *Delhi Daredevils → Delhi Capitals*, *Kings XI Punjab → Punjab Kings*, *Royal Challengers Bangalore → Royal Challengers Bengaluru*, *Rising Pune Supergiants → Rising Pune Supergiant*).

---

## How to Run

### 1. Clean Data & Run Tests
```bash
python scripts/python/clean_ipl_data.py
python tests/test_ipl_cleaning.py
```

### 2. Verify SQL Logic & Generate Charts
```bash
python scripts/python/verify_and_generate_reports.py
```

### 3. Run in Oracle SQL (SQLcl / SQL Developer / Live SQL)
1. Execute `scripts/sql/01_ddl.sql`
2. Load cleaned CSVs from `data/clean/` using `scripts/sql/02_load.sql`
3. Run analytical queries in `scripts/sql/03_queries.sql` and create views via `scripts/sql/04_views.sql`

### 4. Build Power BI Dashboard
Follow `powerbi/POWERBI_BUILD_GUIDE.md` to create `powerbi/IPL_Player_Performance.pbix`.

---

## 5-Player Official Verification (2008–2024)

| Player | Official Runs | Computed Runs | Computed Avg | Computed SR | Status |
|---|---:|---:|---:|---:|---|
| V Kohli | 8,004 | 8,004 | 38.67 | 131.97 | MATCHED |
| RG Sharma | 6,628 | 6,628 | 29.72 | 131.14 | MATCHED |
| DA Warner | 6,565 | 6,565 | 40.52 | 139.77 | MATCHED |
| SK Raina | 5,528 | 5,528 | 32.52 | 136.73 | MATCHED |
| MS Dhoni | 5,243 | 5,243 | 39.13 | 137.54 | MATCHED |
