# IPL Player Performance Analytics — Insights & Verification Summary

## 1. Official 5-Player Verification Table (2008–2024)
All metrics were computed independently in **Python (`pandas`)** and **SQL (Star Schema)** excluding Super Over deliveries (`inning > 2`) and cross-checked against official IPL career records through IPL 2024:

| Player | Innings | Not Outs | Official Runs | SQL / Python Runs | Official Avg | Computed Avg | Official SR | Computed SR | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **V Kohli** | 244 | 37 | 8,004 | 8,004 | 38.65–38.67 | 38.67 | 131.97 | 131.97 | **MATCHED** |
| **RG Sharma** | 251 | 28 | 6,628 | 6,628 | 29.72 | 29.72 | 131.14 | 131.14 | **MATCHED** |
| **DA Warner** | 184 | 22 | 6,565 | 6,565 | 40.52 | 40.52 | 139.77 | 139.77 | **MATCHED** |
| **SK Raina** | 200 | 30 | 5,528 | 5,528 | 32.51–32.52 | 32.52 | 136.73 | 136.73 | **MATCHED** |
| **MS Dhoni** | 228 | 94 | 5,243 | 5,243 | 39.13 | 39.13 | 137.54 | 137.54 | **MATCHED** |

---

## 2. Key Analytical Insights

### Batting Insights
1. **All-Time Run Leader & Peak Season:** **Virat Kohli** (`V Kohli`) leads all IPL batters with **8,004 runs** across 244 innings (Average **38.67**, Strike Rate **131.97**) and also holds the highest single-season record (**973 runs** in **2016** at a Strike Rate of **152.03**).
2. **Consistency vs. Power Finishing:**
   - **David Warner** (`DA Warner`) combines high volume (**6,565 runs**) with elite consistency (**40.52 average**) and high scoring speed (**139.77 SR**), winning the Orange Cap **3 times** (2015, 2017, 2019).
   - **MS Dhoni** demonstrates why proper **not-out handling** is critical: with **94 not-outs** in 228 innings (41.2% of innings unbeaten), his Batting Average rises to **39.13** despite batting in the lower-middle order.
3. **Rising Scoring Benchmarks:** Recent Orange Cap winners scored at higher strike rates (**JC Buttler**: 863 @ 149.05 in 2022; **Shubman Gill**: 890 @ 157.80 in 2023; **V Kohli**: 741 @ 154.70 in 2024) compared with early IPL seasons (2008–2010 averages ~132–145 SR).

### Bowling Insights
1. **Top Wicket-Takers:** **Yuzvendra Chahal** (`YS Chahal`) leads IPL history with **205 wickets** in 159 matches (Economy **7.84**), followed by **Piyush Chawla** (192 wickets, Econ **7.96**) and **Dwayne Bravo** (183 wickets, Econ **8.38**).
2. **Elite Economy Among Leaders:** Among the top 5 career wicket-takers, **Sunil Narine** (`SP Narine`) stands out with **180 wickets** at an exceptional **6.73 economy rate** across 679.1 overs.
3. **Single-Season Bowling Records:** **Dwayne Bravo** (2013) and **Harshal Patel** (2021) share the single-season Purple Cap record at **32 wickets**, while **Sohail Tanvir** (2008, 6.46 econ) and **Lasith Malinga** (2011, 5.95 econ) posted standout economy rates during their Purple Cap campaigns.

### Ranking & Edge-Case Findings
- **Ties in Rank Demonstrated:** Multiple seasons show exact run ties (e.g., 2015: **AM Rahane** & **LMP Simmons** at 540 runs; 2016: **G Gambhir** & **S Dhawan** at 501 runs; 2024: **PD Salt** & **YBK Jaiswal** at 435 runs), confirming why `RANK()` / `DENSE_RANK()` must be tested explicitly.

---

## 3. Visual Charts Generated
- [Top 10 Career Batters](file:///C:/Users/adars/.gemini/antigravity/scratch/ipl-player-performance/docs/chart_top_batters.png)
- [Top 10 Career Bowlers](file:///C:/Users/adars/.gemini/antigravity/scratch/ipl-player-performance/docs/chart_top_bowlers.png)
- [Orange Cap Season Trend](file:///C:/Users/adars/.gemini/antigravity/scratch/ipl-player-performance/docs/chart_season_toppers.png)
- [Player Comparison Chart](file:///C:/Users/adars/.gemini/antigravity/scratch/ipl-player-performance/docs/chart_player_comparison.png)
