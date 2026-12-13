-- =============================================================================
-- 02_load.sql : Loading Clean Star-Schema CSVs into Oracle Database
-- =============================================================================
-- Option A: Oracle SQLcl (recommended one-line CSV load per table)
-- Run from project root inside SQLcl after running 01_ddl.sql:
--
--   SET DATEFORMAT YYYY-MM-DD;
--   LOAD DIM_MATCHES     data/clean/dim_matches.csv
--   LOAD DIM_TEAMS       data/clean/dim_teams.csv
--   LOAD DIM_PLAYERS     data/clean/dim_players.csv
--   LOAD FACT_DELIVERIES data/clean/fact_deliveries.csv
--
-- Option B: Oracle SQL Developer GUI
--   Right-click each table -> Import Data... -> select corresponding CSV in data/clean/
--   (Make sure Date Format is set to YYYY-MM-DD for DIM_MATCHES.MATCH_DATE)
--
-- Option C: Post-Load Reconciliation Checks (Run after loading)
-- =============================================================================

SELECT 'DIM_MATCHES'     AS table_name, COUNT(*) AS row_count FROM DIM_MATCHES
UNION ALL
SELECT 'DIM_TEAMS'       AS table_name, COUNT(*) AS row_count FROM DIM_TEAMS
UNION ALL
SELECT 'DIM_PLAYERS'     AS table_name, COUNT(*) AS row_count FROM DIM_PLAYERS
UNION ALL
SELECT 'FACT_DELIVERIES' AS table_name, COUNT(*) AS row_count FROM FACT_DELIVERIES;

-- Verify total regular-innings runs matches source (expected: 347,470)
SELECT
    COUNT(*)        AS regular_deliveries,
    SUM(total_runs) AS total_regular_runs
FROM FACT_DELIVERIES
WHERE is_super_over = 0;
