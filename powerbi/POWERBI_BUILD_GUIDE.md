# Power BI Dashboard Build Guide (`.pbix`)

Follow these simple steps in **Power BI Desktop** (free on Windows Microsoft Store) to create your `.pbix` file in about 15 minutes.

---

## Step 1: Load Clean Data
1. Open **Power BI Desktop** → **Get Data** → **Text/CSV**.
2. Import these files from `data/clean/`:
   - `dim_matches.csv`
   - `dim_teams.csv`
   - `dim_players.csv`
   - `fact_deliveries.csv`
   - `player_season_batting.csv` *(recommended for fast season/comparison visuals)*
   - `player_season_bowling.csv`
   *(Alternatively, connect to Oracle Database and load `DIM_MATCHES`, `DIM_TEAMS`, `DIM_PLAYERS`, `FACT_DELIVERIES`, and the 4 `VW_*` views.)*

## Step 2: Verify Star-Schema Relationships (Model View)
In **Model View**, ensure these **One-to-Many (`1:*`)** relationships exist:
- `dim_matches[match_id]` → `fact_deliveries[match_id]`
- `dim_players[player_id]` → `fact_deliveries[batter_id]` *(Active)*
- `dim_players[player_id]` → `fact_deliveries[bowler_id]` *(Inactive — activated by DAX `USERELATIONSHIP`)*
- `dim_players[player_id]` → `fact_deliveries[player_dismissed_id]` *(Inactive)*
- `dim_teams[team_id]` → `fact_deliveries[batting_team_id]` *(Active)*

---

## Step 3: Create DAX Measures
Create a new table (**Enter Data** → name it `_Measures`) and paste these DAX formulas one by one:

```dax
Total Runs =
CALCULATE(
    SUM(fact_deliveries[batsman_runs]),
    fact_deliveries[is_super_over] = 0
)

Innings Batted =
CALCULATE(
    DISTINCTCOUNT(fact_deliveries[match_id]),
    fact_deliveries[is_super_over] = 0
)

Balls Faced =
CALCULATE(
    SUM(fact_deliveries[is_legal_ball_bat]),
    fact_deliveries[is_super_over] = 0
)

Dismissals =
CALCULATE(
    COUNTROWS(fact_deliveries),
    fact_deliveries[is_super_over] = 0,
    fact_deliveries[is_batter_dismissal] = 1,
    USERELATIONSHIP(dim_players[player_id], fact_deliveries[player_dismissed_id])
)

Batting Average =
DIVIDE([Total Runs], [Dismissals], BLANK())

Batting Strike Rate =
DIVIDE([Total Runs], [Balls Faced], 0) * 100

Total Wickets =
CALCULATE(
    SUM(fact_deliveries[is_bowler_wicket]),
    fact_deliveries[is_super_over] = 0,
    USERELATIONSHIP(dim_players[player_id], fact_deliveries[bowler_id])
)

Legal Balls Bowled =
CALCULATE(
    SUM(fact_deliveries[is_legal_ball_bowl]),
    fact_deliveries[is_super_over] = 0,
    USERELATIONSHIP(dim_players[player_id], fact_deliveries[bowler_id])
)

Runs Conceded =
CALCULATE(
    SUM(fact_deliveries[bowler_runs_conceded]),
    fact_deliveries[is_super_over] = 0,
    USERELATIONSHIP(dim_players[player_id], fact_deliveries[bowler_id])
)

Bowling Economy =
DIVIDE([Runs Conceded], DIVIDE([Legal Balls Bowled], 6), BLANK())
```

---

## Step 4: Build the 3 Dashboard Pages

### Page 1: **IPL Overview & Season Toppers**
- **Top Row (KPI Cards):** `Total Runs`, `Total Wickets`, `Batting Average`, `Batting Strike Rate`, `Bowling Economy`
- **Left Slicers:** `Season` (`dim_matches[season_year]`), `Team` (`dim_teams[team_name]`), `Player` (`dim_players[player_name]`)
- **Visual 1 (Clustered Bar Chart):** Top 10 Batters by `Total Runs` (enable drill-down: `Player` → `Season`)
- **Visual 2 (Clustered Bar Chart):** Top 10 Bowlers by `Total Wickets`
- **Visual 3 (Line Chart):** Season Top Scorer Trend (`season_year` on X-axis, `Total Runs` on Y-axis)

### Page 2: **Player Cards & Comparison** *(Required Acceptance Criterion)*
- **Two Side-by-Side Slicers:**
  - Left Player Slicer (`player_season_batting[batter]` — rename filter title to **Player A**)
  - Right Player Slicer (synced/independent disconnected table or duplicate `Player B` table so you can compare any 2 players side-by-side!)
- **Player Cards (Left vs. Right):** Runs, Innings, Not Outs, Batting Average, Strike Rate, 4s, 6s
- **Comparison Line Chart:** Season-by-Season Runs for **Player A vs. Player B**
- **Drill-Down Matrix:** Season × Team breakdown showing runs, balls faced, and strike rate.

### Page 3: **Data Quality & Verification**
- Import `data_quality_summary.csv` and `five_player_verification.csv` as clean tables so evaluators can see data reconciliation right inside Power BI.

---

## Step 5: Save & Export
1. Save as `powerbi/IPL_Player_Performance.pbix`.
2. Take screenshots of **Page 1** and **Page 2** (`File → Export → Export to PDF` or Windows Snipping Tool) and paste them into your college report / demo video!
