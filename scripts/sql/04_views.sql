-- =============================================================================
-- 04_views.sql : Reusable Oracle Views for Power BI & Reporting
-- =============================================================================

-- View 1: Career Batting Summary
CREATE OR REPLACE VIEW VW_PLAYER_CAREER_BATTING AS
WITH bat AS (
    SELECT
        p.player_id,
        p.player_name,
        COUNT(DISTINCT f.match_id)                    AS matches,
        COUNT(DISTINCT f.match_id || '_' || f.inning) AS innings,
        SUM(f.batsman_runs)                           AS runs,
        SUM(f.is_legal_ball_bat)                      AS balls_faced,
        SUM(CASE WHEN f.batsman_runs = 4 THEN 1 ELSE 0 END) AS fours,
        SUM(CASE WHEN f.batsman_runs = 6 THEN 1 ELSE 0 END) AS sixes
    FROM FACT_DELIVERIES f
    JOIN DIM_PLAYERS p ON p.player_id = f.batter_id
    WHERE f.is_super_over = 0
    GROUP BY p.player_id, p.player_name
),
outs AS (
    SELECT
        player_dismissed_id AS player_id,
        COUNT(*)            AS dismissals
    FROM FACT_DELIVERIES
    WHERE is_super_over = 0 AND is_batter_dismissal = 1
    GROUP BY player_dismissed_id
)
SELECT
    b.player_id,
    b.player_name,
    b.matches,
    b.innings,
    NVL(o.dismissals, 0)                                  AS dismissals,
    b.innings - NVL(o.dismissals, 0)                      AS not_outs,
    b.runs,
    b.balls_faced,
    ROUND(b.runs / NULLIF(NVL(o.dismissals, 0), 0), 2)    AS batting_avg,
    ROUND((b.runs / NULLIF(b.balls_faced, 0)) * 100, 2)   AS strike_rate,
    b.fours,
    b.sixes,
    RANK() OVER (ORDER BY b.runs DESC)                    AS runs_rank,
    DENSE_RANK() OVER (ORDER BY b.runs DESC)              AS runs_dense_rank
FROM bat b
LEFT JOIN outs o ON o.player_id = b.player_id;


-- View 2: Career Bowling Summary
CREATE OR REPLACE VIEW VW_PLAYER_CAREER_BOWLING AS
SELECT
    p.player_id,
    p.player_name,
    COUNT(DISTINCT f.match_id)                                          AS matches,
    COUNT(DISTINCT f.match_id || '_' || f.inning)                       AS innings,
    SUM(f.is_legal_ball_bowl)                                           AS legal_balls,
    FLOOR(SUM(f.is_legal_ball_bowl) / 6) || '.' || MOD(SUM(f.is_legal_ball_bowl), 6) AS overs,
    SUM(f.bowler_runs_conceded)                                         AS runs_conceded,
    SUM(f.is_bowler_wicket)                                             AS wickets,
    ROUND(SUM(f.bowler_runs_conceded) / NULLIF(SUM(f.is_legal_ball_bowl) / 6.0, 0), 2) AS economy_rate,
    ROUND(SUM(f.bowler_runs_conceded) / NULLIF(SUM(f.is_bowler_wicket), 0), 2)         AS bowling_avg,
    ROUND(SUM(f.is_legal_ball_bowl) / NULLIF(SUM(f.is_bowler_wicket), 0), 2)           AS bowling_sr,
    RANK() OVER (ORDER BY SUM(f.is_bowler_wicket) DESC)                 AS wickets_rank,
    DENSE_RANK() OVER (ORDER BY SUM(f.is_bowler_wicket) DESC)           AS wickets_dense_rank
FROM FACT_DELIVERIES f
JOIN DIM_PLAYERS p ON p.player_id = f.bowler_id
WHERE f.is_super_over = 0
GROUP BY p.player_id, p.player_name;


-- View 3: Season-Wise Batting Performance (Used for Season Slicers & Comparison)
CREATE OR REPLACE VIEW VW_SEASON_BATTING_LEADERS AS
WITH bat_s AS (
    SELECT
        m.season_year,
        p.player_id,
        p.player_name,
        t.team_name                                   AS primary_team,
        COUNT(DISTINCT f.match_id)                    AS matches,
        COUNT(DISTINCT f.match_id || '_' || f.inning) AS innings,
        SUM(f.batsman_runs)                           AS runs,
        SUM(f.is_legal_ball_bat)                      AS balls_faced,
        SUM(CASE WHEN f.batsman_runs = 4 THEN 1 ELSE 0 END) AS fours,
        SUM(CASE WHEN f.batsman_runs = 6 THEN 1 ELSE 0 END) AS sixes
    FROM FACT_DELIVERIES f
    JOIN DIM_MATCHES m ON m.match_id = f.match_id
    JOIN DIM_PLAYERS p ON p.player_id = f.batter_id
    JOIN DIM_TEAMS   t ON t.team_id   = f.batting_team_id
    WHERE f.is_super_over = 0
    GROUP BY m.season_year, p.player_id, p.player_name, t.team_name
),
outs_s AS (
    SELECT
        m.season_year,
        f.player_dismissed_id AS player_id,
        COUNT(*)              AS dismissals
    FROM FACT_DELIVERIES f
    JOIN DIM_MATCHES m ON m.match_id = f.match_id
    WHERE f.is_super_over = 0 AND f.is_batter_dismissal = 1
    GROUP BY m.season_year, f.player_dismissed_id
)
SELECT
    b.season_year,
    b.player_id,
    b.player_name,
    b.primary_team,
    b.matches,
    b.innings,
    NVL(o.dismissals, 0)                                AS dismissals,
    b.innings - NVL(o.dismissals, 0)                    AS not_outs,
    b.runs,
    b.balls_faced,
    ROUND(b.runs / NULLIF(NVL(o.dismissals, 0), 0), 2)  AS batting_avg,
    ROUND((b.runs / NULLIF(b.balls_faced, 0)) * 100, 2) AS strike_rate,
    b.fours,
    b.sixes,
    RANK() OVER (PARTITION BY b.season_year ORDER BY b.runs DESC) AS season_runs_rank
FROM bat_s b
LEFT JOIN outs_s o ON o.season_year = b.season_year AND o.player_id = b.player_id;


-- View 4: Season-Wise Bowling Performance
CREATE OR REPLACE VIEW VW_SEASON_BOWLING_LEADERS AS
SELECT
    m.season_year,
    p.player_id,
    p.player_name,
    t.team_name                                                         AS primary_team,
    COUNT(DISTINCT f.match_id)                                          AS matches,
    SUM(f.is_legal_ball_bowl)                                           AS legal_balls,
    SUM(f.bowler_runs_conceded)                                         AS runs_conceded,
    SUM(f.is_bowler_wicket)                                             AS wickets,
    ROUND(SUM(f.bowler_runs_conceded) / NULLIF(SUM(f.is_legal_ball_bowl) / 6.0, 0), 2) AS economy_rate,
    ROUND(SUM(f.bowler_runs_conceded) / NULLIF(SUM(f.is_bowler_wicket), 0), 2)         AS bowling_avg,
    RANK() OVER (PARTITION BY m.season_year ORDER BY SUM(f.is_bowler_wicket) DESC)     AS season_wickets_rank
FROM FACT_DELIVERIES f
JOIN DIM_MATCHES m ON m.match_id = f.match_id
JOIN DIM_PLAYERS p ON p.player_id = f.bowler_id
JOIN DIM_TEAMS   t ON t.team_id   = f.bowling_team_id
WHERE f.is_super_over = 0
GROUP BY m.season_year, p.player_id, p.player_name, t.team_name;
