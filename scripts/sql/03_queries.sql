-- =============================================================================
-- 03_queries.sql : Analytical Oracle SQL Queries (Batting, Bowling, Ranking)
-- =============================================================================

-- 1. Top 15 Career Batters (with Not-Out Average handling & RANK/DENSE_RANK)
WITH batting_base AS (
    SELECT
        p.player_id,
        p.player_name,
        COUNT(DISTINCT f.match_id)                                AS matches,
        COUNT(DISTINCT f.match_id || '_' || f.inning)             AS innings,
        SUM(f.batsman_runs)                                       AS total_runs,
        SUM(f.is_legal_ball_bat)                                  AS balls_faced,
        SUM(CASE WHEN f.batsman_runs = 4 THEN 1 ELSE 0 END)       AS fours,
        SUM(CASE WHEN f.batsman_runs = 6 THEN 1 ELSE 0 END)       AS sixes
    FROM FACT_DELIVERIES f
    JOIN DIM_PLAYERS p ON p.player_id = f.batter_id
    WHERE f.is_super_over = 0
    GROUP BY p.player_id, p.player_name
),
dismissals AS (
    SELECT
        f.player_dismissed_id AS player_id,
        COUNT(*)              AS outs
    FROM FACT_DELIVERIES f
    WHERE f.is_super_over = 0
      AND f.is_batter_dismissal = 1
    GROUP BY f.player_dismissed_id
)
SELECT
    RANK() OVER (ORDER BY b.total_runs DESC)                            AS runs_rank,
    DENSE_RANK() OVER (ORDER BY b.total_runs DESC)                      AS runs_dense_rank,
    b.player_name,
    b.matches,
    b.innings,
    (b.innings - NVL(d.outs, 0))                                        AS not_outs,
    b.total_runs,
    b.balls_faced,
    ROUND(b.total_runs / NULLIF(NVL(d.outs, 0), 0), 2)                  AS batting_avg,
    ROUND((b.total_runs / NULLIF(b.balls_faced, 0)) * 100, 2)           AS strike_rate,
    b.fours,
    b.sixes
FROM batting_base b
LEFT JOIN dismissals d ON d.player_id = b.player_id
ORDER BY runs_rank, strike_rate DESC
FETCH FIRST 15 ROWS ONLY;


-- 2. Top 15 Career Bowlers (Legal Balls, Overs, Economy, Average, Strike Rate)
SELECT
    RANK() OVER (ORDER BY SUM(f.is_bowler_wicket) DESC)                 AS wickets_rank,
    DENSE_RANK() OVER (ORDER BY SUM(f.is_bowler_wicket) DESC)           AS wickets_dense_rank,
    p.player_name,
    COUNT(DISTINCT f.match_id)                                          AS matches,
    SUM(f.is_bowler_wicket)                                             AS wickets,
    SUM(f.is_legal_ball_bowl)                                           AS legal_balls,
    FLOOR(SUM(f.is_legal_ball_bowl) / 6) || '.' || MOD(SUM(f.is_legal_ball_bowl), 6) AS overs_bowled,
    SUM(f.bowler_runs_conceded)                                         AS runs_conceded,
    ROUND(SUM(f.bowler_runs_conceded) / NULLIF(SUM(f.is_legal_ball_bowl) / 6.0, 0), 2) AS economy_rate,
    ROUND(SUM(f.bowler_runs_conceded) / NULLIF(SUM(f.is_bowler_wicket), 0), 2)         AS bowling_avg,
    ROUND(SUM(f.is_legal_ball_bowl) / NULLIF(SUM(f.is_bowler_wicket), 0), 2)           AS bowling_sr
FROM FACT_DELIVERIES f
JOIN DIM_PLAYERS p ON p.player_id = f.bowler_id
WHERE f.is_super_over = 0
GROUP BY p.player_name
ORDER BY wickets_rank, economy_rate ASC
FETCH FIRST 15 ROWS ONLY;


-- 3. Season Toppers — Orange Cap Winner per Season (Handles Ties via RANK)
WITH season_runs AS (
    SELECT
        m.season_year,
        p.player_name,
        SUM(f.batsman_runs)                             AS season_runs,
        SUM(f.is_legal_ball_bat)                        AS balls_faced,
        ROUND((SUM(f.batsman_runs) / NULLIF(SUM(f.is_legal_ball_bat), 0)) * 100, 2) AS strike_rate
    FROM FACT_DELIVERIES f
    JOIN DIM_MATCHES m ON m.match_id = f.match_id
    JOIN DIM_PLAYERS p ON p.player_id = f.batter_id
    WHERE f.is_super_over = 0
    GROUP BY m.season_year, p.player_name
),
ranked_season AS (
    SELECT
        season_year,
        player_name,
        season_runs,
        balls_faced,
        strike_rate,
        RANK() OVER (PARTITION BY season_year ORDER BY season_runs DESC) AS season_rank
    FROM season_runs
)
SELECT season_year, player_name, season_runs, balls_faced, strike_rate
FROM ranked_season
WHERE season_rank = 1
ORDER BY season_year;


-- 4. Season Toppers — Purple Cap Winner per Season (Shows Tied Ranks Clearly)
WITH season_wkts AS (
    SELECT
        m.season_year,
        p.player_name,
        SUM(f.is_bowler_wicket) AS wickets,
        ROUND(SUM(f.bowler_runs_conceded) / NULLIF(SUM(f.is_legal_ball_bowl) / 6.0, 0), 2) AS economy_rate
    FROM FACT_DELIVERIES f
    JOIN DIM_MATCHES m ON m.match_id = f.match_id
    JOIN DIM_PLAYERS p ON p.player_id = f.bowler_id
    WHERE f.is_super_over = 0
    GROUP BY m.season_year, p.player_name
),
ranked_wkts AS (
    SELECT
        season_year,
        player_name,
        wickets,
        economy_rate,
        RANK()       OVER (PARTITION BY season_year ORDER BY wickets DESC) AS rnk,
        DENSE_RANK() OVER (PARTITION BY season_year ORDER BY wickets DESC) AS dense_rnk
    FROM season_wkts
)
SELECT season_year, player_name, wickets, economy_rate, rnk, dense_rnk
FROM ranked_wkts
WHERE rnk = 1
ORDER BY season_year;


-- 5. Official 5-Player Verification Query (Runs, Average, Strike Rate)
WITH sample_bat AS (
    SELECT
        p.player_id,
        p.player_name,
        COUNT(DISTINCT f.match_id || '_' || f.inning) AS innings,
        SUM(f.batsman_runs)                           AS runs,
        SUM(f.is_legal_ball_bat)                      AS balls_faced
    FROM FACT_DELIVERIES f
    JOIN DIM_PLAYERS p ON p.player_id = f.batter_id
    WHERE f.is_super_over = 0
      AND p.player_name IN ('V Kohli', 'RG Sharma', 'DA Warner', 'SK Raina', 'MS Dhoni')
    GROUP BY p.player_id, p.player_name
),
sample_outs AS (
    SELECT
        f.player_dismissed_id AS player_id,
        COUNT(*)              AS outs
    FROM FACT_DELIVERIES f
    WHERE f.is_super_over = 0
      AND f.is_batter_dismissal = 1
    GROUP BY f.player_dismissed_id
)
SELECT
    b.player_name,
    b.innings,
    NVL(o.outs, 0)                                          AS dismissals,
    b.innings - NVL(o.outs, 0)                              AS not_outs,
    b.runs,
    b.balls_faced,
    ROUND(b.runs / NULLIF(NVL(o.outs, 0), 0), 2)            AS batting_avg,
    ROUND((b.runs / NULLIF(b.balls_faced, 0)) * 100, 2)     AS strike_rate
FROM sample_bat b
LEFT JOIN sample_outs o ON o.player_id = b.player_id
ORDER BY b.runs DESC;
