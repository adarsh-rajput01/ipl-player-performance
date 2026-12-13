# IPL Player Performance — Star Schema & ER Design

## 1. Star-Schema Architecture
We model the IPL dataset into a clean **Star Schema** optimized for both **Oracle SQL** analytics and **Power BI** single-direction filtering:

```mermaid
erDiagram
    DIM_MATCHES ||--o{ FACT_DELIVERIES : "match_id"
    DIM_TEAMS ||--o{ FACT_DELIVERIES : "batting_team_id / bowling_team_id"
    DIM_PLAYERS ||--o{ FACT_DELIVERIES : "batter_id / bowler_id / dismissed_id"

    DIM_MATCHES {
        NUMBER match_id PK
        NUMBER season
        DATE match_date
        VARCHAR2 city
        VARCHAR2 venue
        VARCHAR2 team1
        VARCHAR2 team2
        VARCHAR2 toss_winner
        VARCHAR2 toss_decision
        VARCHAR2 winner
        VARCHAR2 result_type
        NUMBER result_margin
        VARCHAR2 player_of_match
    }

    DIM_PLAYERS {
        NUMBER player_id PK
        VARCHAR2 player_name UK
        VARCHAR2 primary_role
    }

    DIM_TEAMS {
        NUMBER team_id PK
        VARCHAR2 team_name UK
        VARCHAR2 short_code
    }

    FACT_DELIVERIES {
        NUMBER delivery_id PK
        NUMBER match_id FK
        NUMBER inning
        NUMBER over_num
        NUMBER ball_num
        NUMBER batting_team_id FK
        NUMBER bowling_team_id FK
        NUMBER batter_id FK
        NUMBER bowler_id FK
        NUMBER non_striker_id FK
        NUMBER batsman_runs
        NUMBER extra_runs
        NUMBER total_runs
        VARCHAR2 extras_type
        NUMBER is_wicket
        NUMBER player_dismissed_id FK
        VARCHAR2 dismissal_kind
        NUMBER is_legal_ball_bat
        NUMBER is_legal_ball_bowl
        NUMBER is_bowler_wicket
        NUMBER bowler_runs_conceded
    }
```

---

## 2. Why This Schema Works Well
1. **Normalized Player & Team IDs:** Standardizes franchise name changes (e.g., *Delhi Daredevils* → *Delhi Capitals*, *Kings XI Punjab* → *Punjab Kings*, *Royal Challengers Bangalore* → *Royal Challengers Bengaluru*) into canonical team records.
2. **Pre-computed Cricket Flags in `FACT_DELIVERIES`:**
   - `is_legal_ball_bat` (`1` if not wide, `0` if wide)
   - `is_legal_ball_bowl` (`1` if not wide/noball, `0` otherwise)
   - `is_bowler_wicket` (`1` only for bowler-credited dismissals)
   - `bowler_runs_conceded` (`total_runs` minus byes/legbyes)
   This keeps **Oracle SQL** queries and **Power BI DAX** measures fast, consistent, and easy to audit.
3. **Power BI Compatibility:** In Power BI, active relationships connect `DIM_MATCHES[match_id] -> FACT_DELIVERIES[match_id]` and `DIM_PLAYERS[player_id] -> FACT_DELIVERIES[batter_id]` (with inactive relationships for `bowler_id` / `player_dismissed_id` activated via `USERELATIONSHIP`, or separate Batting/Bowling summary views for clean slicers).
