# IPL Cricket Player Performance Dashboard — Problem Statement & KPI Definitions

## 1. Problem Statement
Indian Premier League (IPL) match data is recorded ball-by-ball across hundreds of matches and seasons. Raw ball-by-ball CSV datasets contain inconsistencies such as renamed franchises (e.g., *Delhi Daredevils* vs. *Delhi Capitals*), missing delivery/balls attributes, extra deliveries (wides and no-balls), and complex dismissal rules (not-out innings).

As a result, calculating accurate season-by-season and career player performance metrics directly from raw files is error-prone. This project builds an end-to-end analytics pipeline using **Python**, **Oracle SQL**, and **Power BI** to:
1. Clean and standardize raw IPL match and delivery data with documented quality checks.
2. Model the data in an Oracle SQL star schema with ranking and analytical views.
3. Deliver an interactive Power BI dashboard featuring player KPI cards, season toppers (Orange/Purple Cap trends), slicers, drill-downs, and a side-by-side Player Comparison page.

---

## 2. Target Business Questions
1. Who are the top run-scorers and wicket-takers overall and per IPL season?
2. How do batters compare on **consistency (Batting Average)** vs. **scoring speed (Strike Rate)**?
3. How do bowlers compare on **Wickets**, **Economy Rate**, and **Bowling Strike Rate**?
4. How does a player's performance vary across seasons, venues, and opposition teams?
5. How do tied rankings behave, and how do not-out innings affect batting averages?

---

## 3. Core KPI Definitions & Exact Formulas

### Batting KPIs
| KPI | Definition / Formula | Edge-Case Rule |
|---|---|---|
| **Total Runs** | `SUM(batsman_runs)` | Excludes extras (`wide`, `bye`, `legbye`, `noball` penalty). |
| **Innings Batted** | `COUNT(DISTINCT match_id || '_' || inning)` where player faced ≥ 1 legal ball or was involved in a ball | Includes not-out innings where the batter came to the crease. |
| **Dismissals (Times Out)** | Count of deliveries where `player_dismissed = batter` | Excludes `retired hurt` if marked non-dismissal; `not out` adds `0` dismissals. |
| **Not-Out Innings** | `Innings Batted - Dismissals` | Tracked explicitly so Batting Average handles `0 dismissals` safely. |
| **Balls Faced (BF)** | Count of deliveries where `extras_type != 'wides'` | **Wides** do NOT count as balls faced by the batter; **no-balls** DO count. |
| **Batting Average** | `Total Runs / Dismissals` | If `Dismissals = 0` (all not-out), return `NULL` (or display as N/A / Total Runs with `*` note) — never divide by zero. |
| **Batting Strike Rate (SR)** | `(Total Runs / Balls Faced) * 100` | If `Balls Faced = 0` (missing balls data), return `NULL`. |
| **Boundaries (4s / 6s)** | Count of `batsman_runs = 4` (excluding overthrows if flagged) and `batsman_runs = 6` | Standard cricket boundary counts. |

### Bowling KPIs
| KPI | Definition / Formula | Edge-Case Rule |
|---|---|---|
| **Legal Balls Bowled** | Count of deliveries where `extras_type NOT IN ('wides', 'noballs')` | Wides and no-balls are re-bowled and do not count as legal deliveries. |
| **Overs Bowled** | `FLOOR(Legal Balls / 6) + (Legal Balls % 6) / 10` (display) or `Legal Balls / 6.0` (math) | Always use `Legal Balls / 6.0` for Economy Rate calculation. |
| **Runs Conceded** | `SUM(total_runs)` excluding `byes` and `legbyes` | Wides and no-ball penalty runs are charged to the bowler; byes/leg-byes are not. |
| **Wickets Taken** | Count of dismissals where `is_wicket = 1` AND `dismissal_kind NOT IN ('run out', 'retired hurt', 'obstructing the field')` | Run-outs and retired-hurt are NOT credited to the bowler. |
| **Bowling Economy** | `Runs Conceded / (Legal Balls / 6.0)` | If `Legal Balls = 0`, return `NULL`. |
| **Bowling Average** | `Runs Conceded / Wickets Taken` | If `Wickets Taken = 0`, return `NULL`. |
| **Bowling Strike Rate** | `Legal Balls / Wickets Taken` | Balls per wicket; `NULL` if `0` wickets. |

---

## 4. Key Test Cases Covered
1. **Not-Out Innings:** Verify batters with high not-out counts (e.g., MS Dhoni) and edge-case players with `0` dismissals never trigger division-by-zero and match official averages.
2. **Ties in Rank:** Verify SQL `RANK()` vs `DENSE_RANK()` when two players have identical runs or wickets in a season.
3. **Missing Balls Data:** Verify rows with null/missing `ball`, `over`, or `extras_type` are caught in Python validation, logged in the data-quality report, and prevented from distorting Strike Rate or Economy.
