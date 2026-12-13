-- =============================================================================
-- 01_ddl.sql : Oracle SQL Star-Schema DDL for IPL Player Performance Analytics
-- =============================================================================

-- Drop existing tables safely (if re-running)
BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE FACT_DELIVERIES CASCADE CONSTRAINTS';
EXCEPTION WHEN OTHERS THEN NULL;
END;
/
BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE DIM_PLAYERS CASCADE CONSTRAINTS';
EXCEPTION WHEN OTHERS THEN NULL;
END;
/
BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE DIM_TEAMS CASCADE CONSTRAINTS';
EXCEPTION WHEN OTHERS THEN NULL;
END;
/
BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE DIM_MATCHES CASCADE CONSTRAINTS';
EXCEPTION WHEN OTHERS THEN NULL;
END;
/

-- 1. Dimension: Matches
CREATE TABLE DIM_MATCHES (
    match_id        NUMBER(10)      PRIMARY KEY,
    season_year     NUMBER(4)       NOT NULL,
    season_label    VARCHAR2(15)    NOT NULL,
    match_date      DATE            NOT NULL,
    city            VARCHAR2(80)    NOT NULL,
    venue           VARCHAR2(150)   NOT NULL,
    match_type      VARCHAR2(40),
    team1           VARCHAR2(60)    NOT NULL,
    team2           VARCHAR2(60)    NOT NULL,
    toss_winner     VARCHAR2(60),
    toss_decision   VARCHAR2(15),
    winner          VARCHAR2(60),
    result          VARCHAR2(20),
    result_margin   NUMBER(5),
    super_over      VARCHAR2(5),
    player_of_match VARCHAR2(80)
);

-- 2. Dimension: Teams
CREATE TABLE DIM_TEAMS (
    team_id         NUMBER(5)       PRIMARY KEY,
    team_name       VARCHAR2(60)    NOT NULL UNIQUE,
    short_code      VARCHAR2(10)    NOT NULL
);

-- 3. Dimension: Players
CREATE TABLE DIM_PLAYERS (
    player_id       NUMBER(6)       PRIMARY KEY,
    player_name     VARCHAR2(80)    NOT NULL UNIQUE,
    primary_role    VARCHAR2(20)    NOT NULL
);

-- 4. Fact: Deliveries (Ball-by-Ball Grain)
CREATE TABLE FACT_DELIVERIES (
    delivery_id          NUMBER(10)    PRIMARY KEY,
    match_id             NUMBER(10)    NOT NULL REFERENCES DIM_MATCHES(match_id),
    inning               NUMBER(2)     NOT NULL,
    over_num             NUMBER(2)     NOT NULL CHECK (over_num >= 0),
    ball_num             NUMBER(2)     NOT NULL CHECK (ball_num > 0),
    batting_team_id      NUMBER(5)     NOT NULL REFERENCES DIM_TEAMS(team_id),
    bowling_team_id      NUMBER(5)     NOT NULL REFERENCES DIM_TEAMS(team_id),
    batter_id            NUMBER(6)     NOT NULL REFERENCES DIM_PLAYERS(player_id),
    bowler_id            NUMBER(6)     NOT NULL REFERENCES DIM_PLAYERS(player_id),
    non_striker_id       NUMBER(6)     NOT NULL REFERENCES DIM_PLAYERS(player_id),
    batsman_runs         NUMBER(2)     NOT NULL,
    extra_runs           NUMBER(2)     NOT NULL,
    total_runs           NUMBER(2)     NOT NULL,
    extras_type          VARCHAR2(20)  NOT NULL,
    is_wicket            NUMBER(1)     NOT NULL CHECK (is_wicket IN (0, 1)),
    player_dismissed_id  NUMBER(6)     REFERENCES DIM_PLAYERS(player_id),
    dismissal_kind       VARCHAR2(30)  NOT NULL,
    is_super_over        NUMBER(1)     NOT NULL CHECK (is_super_over IN (0, 1)),
    is_legal_ball_bat    NUMBER(1)     NOT NULL CHECK (is_legal_ball_bat IN (0, 1)),
    is_legal_ball_bowl   NUMBER(1)     NOT NULL CHECK (is_legal_ball_bowl IN (0, 1)),
    is_batter_dismissal  NUMBER(1)     NOT NULL CHECK (is_batter_dismissal IN (0, 1)),
    is_bowler_wicket     NUMBER(1)     NOT NULL CHECK (is_bowler_wicket IN (0, 1)),
    bowler_runs_conceded NUMBER(2)     NOT NULL
);

-- Performance indexes for analytical queries & Power BI DirectQuery
CREATE INDEX IDX_FACT_MATCH    ON FACT_DELIVERIES(match_id);
CREATE INDEX IDX_FACT_BATTER   ON FACT_DELIVERIES(batter_id);
CREATE INDEX IDX_FACT_BOWLER   ON FACT_DELIVERIES(bowler_id);
CREATE INDEX IDX_FACT_DISM     ON FACT_DELIVERIES(player_dismissed_id);
CREATE INDEX IDX_MATCH_SEASON  ON DIM_MATCHES(season_year);
