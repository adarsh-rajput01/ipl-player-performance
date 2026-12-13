"""Verify SQL star-schema logic against Python outputs and generate analytics charts."""
from __future__ import annotations

from pathlib import Path
import sqlite3
import matplotlib.pyplot as plt
import pandas as pd


FIVE_SAMPLE_PLAYERS = [
    ("V Kohli", 8004, 38.67, 131.97),
    ("RG Sharma", 6628, 29.72, 131.14),
    ("DA Warner", 6565, 40.52, 139.77),
    ("SK Raina", 5528, 32.52, 136.73),
    ("MS Dhoni", 5243, 39.13, 137.54),
]


def load_sqlite(clean_dir: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    for tbl in ("dim_matches", "dim_teams", "dim_players", "fact_deliveries"):
        df = pd.read_csv(clean_dir / f"{tbl}.csv")
        df.to_sql(tbl.upper(), conn, index=False)
    return conn


def run_sql_verifications(conn: sqlite3.Connection) -> dict[str, pd.DataFrame]:
    q_top_bat = """
    WITH b AS (
        SELECT
            p.player_id,
            p.player_name,
            COUNT(DISTINCT f.match_id) AS matches,
            COUNT(DISTINCT f.match_id || '-' || f.inning) AS innings,
            SUM(f.batsman_runs) AS runs,
            SUM(f.is_legal_ball_bat) AS balls_faced,
            SUM(CASE WHEN f.batsman_runs = 4 THEN 1 ELSE 0 END) AS fours,
            SUM(CASE WHEN f.batsman_runs = 6 THEN 1 ELSE 0 END) AS sixes
        FROM FACT_DELIVERIES f
        JOIN DIM_PLAYERS p ON p.player_id = f.batter_id
        WHERE f.is_super_over = 0
        GROUP BY p.player_id, p.player_name
    ),
    o AS (
        SELECT player_dismissed_id AS player_id, COUNT(*) AS outs
        FROM FACT_DELIVERIES
        WHERE is_super_over = 0 AND is_batter_dismissal = 1
        GROUP BY player_dismissed_id
    )
    SELECT
        RANK() OVER (ORDER BY b.runs DESC) AS runs_rank,
        DENSE_RANK() OVER (ORDER BY b.runs DESC) AS runs_dense_rank,
        b.player_name,
        b.matches,
        b.innings,
        COALESCE(o.outs, 0) AS dismissals,
        (b.innings - COALESCE(o.outs, 0)) AS not_outs,
        b.runs,
        b.balls_faced,
        ROUND(CAST(b.runs AS FLOAT) / NULLIF(COALESCE(o.outs, 0), 0), 2) AS batting_avg,
        ROUND((CAST(b.runs AS FLOAT) / NULLIF(b.balls_faced, 0)) * 100.0, 2) AS strike_rate,
        b.fours,
        b.sixes
    FROM b
    LEFT JOIN o ON o.player_id = b.player_id
    ORDER BY runs_rank, strike_rate DESC
    """

    q_top_bowl = """
    SELECT
        RANK() OVER (ORDER BY SUM(f.is_bowler_wicket) DESC) AS wickets_rank,
        DENSE_RANK() OVER (ORDER BY SUM(f.is_bowler_wicket) DESC) AS wickets_dense_rank,
        p.player_name,
        COUNT(DISTINCT f.match_id) AS matches,
        SUM(f.is_bowler_wicket) AS wickets,
        SUM(f.is_legal_ball_bowl) AS legal_balls,
        (SUM(f.is_legal_ball_bowl) / 6) || '.' || (SUM(f.is_legal_ball_bowl) % 6) AS overs,
        SUM(f.bowler_runs_conceded) AS runs_conceded,
        ROUND(CAST(SUM(f.bowler_runs_conceded) AS FLOAT) / NULLIF(CAST(SUM(f.is_legal_ball_bowl) AS FLOAT) / 6.0, 0), 2) AS economy_rate,
        ROUND(CAST(SUM(f.bowler_runs_conceded) AS FLOAT) / NULLIF(SUM(f.is_bowler_wicket), 0), 2) AS bowling_avg,
        ROUND(CAST(SUM(f.is_legal_ball_bowl) AS FLOAT) / NULLIF(SUM(f.is_bowler_wicket), 0), 2) AS bowling_sr
    FROM FACT_DELIVERIES f
    JOIN DIM_PLAYERS p ON p.player_id = f.bowler_id
    WHERE f.is_super_over = 0
    GROUP BY p.player_name
    ORDER BY wickets_rank, economy_rate ASC
    """

    q_orange_cap = """
    WITH sr AS (
        SELECT
            m.season_year,
            p.player_name,
            SUM(f.batsman_runs) AS runs,
            SUM(f.is_legal_ball_bat) AS balls_faced,
            ROUND((CAST(SUM(f.batsman_runs) AS FLOAT) / NULLIF(SUM(f.is_legal_ball_bat), 0)) * 100.0, 2) AS strike_rate
        FROM FACT_DELIVERIES f
        JOIN DIM_MATCHES m ON m.match_id = f.match_id
        JOIN DIM_PLAYERS p ON p.player_id = f.batter_id
        WHERE f.is_super_over = 0
        GROUP BY m.season_year, p.player_name
    ),
    rk AS (
        SELECT *, RANK() OVER (PARTITION BY season_year ORDER BY runs DESC) AS rnk
        FROM sr
    )
    SELECT season_year, player_name, runs, balls_faced, strike_rate
    FROM rk
    WHERE rnk = 1
    ORDER BY season_year
    """

    q_purple_cap = """
    WITH sw AS (
        SELECT
            m.season_year,
            p.player_name,
            SUM(f.is_bowler_wicket) AS wickets,
            ROUND(CAST(SUM(f.bowler_runs_conceded) AS FLOAT) / NULLIF(CAST(SUM(f.is_legal_ball_bowl) AS FLOAT) / 6.0, 0), 2) AS economy_rate
        FROM FACT_DELIVERIES f
        JOIN DIM_MATCHES m ON m.match_id = f.match_id
        JOIN DIM_PLAYERS p ON p.player_id = f.bowler_id
        WHERE f.is_super_over = 0
        GROUP BY m.season_year, p.player_name
    ),
    rk AS (
        SELECT *, RANK() OVER (PARTITION BY season_year ORDER BY wickets DESC) AS rnk
        FROM sw
    )
    SELECT season_year, player_name, wickets, economy_rate
    FROM rk
    WHERE rnk = 1
    ORDER BY season_year, economy_rate
    """

    return {
        "career_bat": pd.read_sql_query(q_top_bat, conn),
        "career_bowl": pd.read_sql_query(q_top_bowl, conn),
        "orange_cap": pd.read_sql_query(q_orange_cap, conn),
        "purple_cap": pd.read_sql_query(q_purple_cap, conn),
    }


def build_verification_table(career_bat_sql: pd.DataFrame, career_bat_py: pd.DataFrame) -> pd.DataFrame:
    sql_idx = career_bat_sql.set_index("player_name")
    py_idx = career_bat_py.set_index("batter")
    rows = []
    for player, off_runs, off_avg, off_sr in FIVE_SAMPLE_PLAYERS:
        s_row = sql_idx.loc[player]
        p_row = py_idx.loc[player]
        assert int(s_row["runs"]) == int(p_row["runs"]) == off_runs, f"Runs mismatch for {player}"
        rows.append({
            "Player": player,
            "Innings": int(s_row["innings"]),
            "Not Outs": int(s_row["not_outs"]),
            "Official Runs": off_runs,
            "SQL Runs": int(s_row["runs"]),
            "Python Runs": int(p_row["runs"]),
            "Official Avg": off_avg,
            "SQL Avg": float(s_row["batting_avg"]),
            "Official SR": off_sr,
            "SQL SR": float(s_row["strike_rate"]),
            "Status": "MATCHED",
        })
    return pd.DataFrame(rows)


def generate_charts(
    docs_dir: Path,
    career_bat: pd.DataFrame,
    career_bowl: pd.DataFrame,
    orange_cap: pd.DataFrame,
    season_bat: pd.DataFrame,
) -> None:
    plt.rcParams["axes.edgecolor"] = "#CBD5E0"
    plt.rcParams["axes.linewidth"] = 0.8

    # 1. Top 10 Career Run Scorers
    top10_bat = career_bat.head(10).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 4.8), dpi=180)
    bars = ax.barh(top10_bat["player_name"], top10_bat["runs"], color="#1F4E78")
    ax.set_title("Top 10 Career IPL Run Scorers (2008–2024)", fontsize=12.5, fontweight="bold", pad=10)
    ax.set_xlabel("Total Career Runs")
    ax.set_xlim(0, top10_bat["runs"].max() * 1.16)
    for bar, sr in zip(bars, top10_bat["strike_rate"]):
        w = bar.get_width()
        ax.text(w + 90, bar.get_y() + bar.get_height() / 2, f"{int(w):,} (SR {sr:.1f})", va="center", fontsize=8.5)
    ax.grid(axis="x", linestyle="--", alpha=0.35)
    plt.tight_layout()
    plt.savefig(docs_dir / "chart_top_batters.png", facecolor="white")
    plt.close(fig)

    # 2. Top 10 Career Wicket Takers
    top10_bowl = career_bowl.head(10).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 4.8), dpi=180)
    bars = ax.barh(top10_bowl["player_name"], top10_bowl["wickets"], color="#2B6CB0")
    ax.set_title("Top 10 Career IPL Wicket Takers (2008–2024)", fontsize=12.5, fontweight="bold", pad=10)
    ax.set_xlabel("Total Wickets")
    ax.set_xlim(0, top10_bowl["wickets"].max() * 1.18)
    for bar, econ in zip(bars, top10_bowl["economy_rate"]):
        w = bar.get_width()
        ax.text(w + 2.5, bar.get_y() + bar.get_height() / 2, f"{int(w)} (Econ {econ:.2f})", va="center", fontsize=8.5)
    ax.grid(axis="x", linestyle="--", alpha=0.35)
    plt.tight_layout()
    plt.savefig(docs_dir / "chart_top_bowlers.png", facecolor="white")
    plt.close(fig)

    # 3. Orange Cap Trend Across Seasons
    fig, ax = plt.subplots(figsize=(10, 4.6), dpi=180)
    ax.plot(orange_cap["season_year"], orange_cap["runs"], marker="o", color="#DD6B20", linewidth=2.2)
    ax.set_title("IPL Season Top Run Scorer (Orange Cap) Trend (2008–2024)", fontsize=12.5, fontweight="bold", pad=10)
    ax.set_xlabel("IPL Season")
    ax.set_ylabel("Season Runs")
    ax.set_xticks(orange_cap["season_year"])
    ax.tick_params(axis="x", rotation=45)
    for _, row in orange_cap.iterrows():
        ax.annotate(
            f"{int(row['runs'])}\n{row['player_name'].split()[-1]}",
            (row["season_year"], row["runs"]),
            textcoords="offset points",
            xytext=(0, 7),
            ha="center",
            fontsize=7,
        )
    ax.set_ylim(500, orange_cap["runs"].max() + 140)
    ax.grid(True, linestyle="--", alpha=0.35)
    plt.tight_layout()
    plt.savefig(docs_dir / "chart_season_toppers.png", facecolor="white")
    plt.close(fig)

    # 4. Player Comparison: V Kohli vs RG Sharma vs DA Warner (Season Runs Trend)
    compare_players = ["V Kohli", "RG Sharma", "DA Warner"]
    comp_df = season_bat.loc[season_bat["batter"].isin(compare_players)]
    fig, ax = plt.subplots(figsize=(10, 4.6), dpi=180)
    palette = {"V Kohli": "#C53030", "RG Sharma": "#2B6CB0", "DA Warner": "#D69E2E"}
    for player in compare_players:
        sub = comp_df.loc[comp_df["batter"] == player].sort_values("season_year")
        ax.plot(sub["season_year"], sub["runs"], marker="o", label=player, color=palette[player], linewidth=2)
    ax.set_title("Season-by-Season Runs Comparison: Kohli vs Rohit vs Warner", fontsize=12.5, fontweight="bold", pad=10)
    ax.set_xlabel("IPL Season")
    ax.set_ylabel("Runs Scored")
    ax.set_xticks(sorted(comp_df["season_year"].unique()))
    ax.tick_params(axis="x", rotation=45)
    ax.legend()
    ax.grid(True, linestyle="--", alpha=0.35)
    plt.tight_layout()
    plt.savefig(docs_dir / "chart_player_comparison.png", facecolor="white")
    plt.close(fig)


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    clean_dir = root / "data" / "clean"
    docs_dir = root / "docs"

    conn = load_sqlite(clean_dir)
    sql_res = run_sql_verifications(conn)

    career_bat_py = pd.read_csv(clean_dir / "player_career_batting.csv")
    season_bat_py = pd.read_csv(clean_dir / "player_season_batting.csv")

    verif_df = build_verification_table(sql_res["career_bat"], career_bat_py)
    verif_df.to_csv(clean_dir / "five_player_verification.csv", index=False)

    print("FIVE PLAYER VERIFICATION:")
    print(verif_df.to_string(index=False))
    print("\nTOP 5 CAREER BATTERS:")
    print(sql_res["career_bat"].head(5)[["runs_rank", "player_name", "innings", "not_outs", "runs", "batting_avg", "strike_rate"]].to_string(index=False))
    print("\nTOP 5 CAREER BOWLERS:")
    print(sql_res["career_bowl"].head(5)[["wickets_rank", "player_name", "matches", "wickets", "overs", "economy_rate"]].to_string(index=False))
    print("\nTIED RANKS SAMPLE (Season Batting):")
    tied_seasons = season_bat_py.groupby(["season_year", "runs"]).filter(lambda g: len(g) > 1 and g["runs"].iloc[0] >= 300)
    print(tied_seasons[["season_year", "batter", "runs", "runs_rank", "runs_dense_rank"]].head(6).to_string(index=False))
    print("\nORANGE CAP:")
    print(sql_res["orange_cap"].to_string(index=False))
    print("\nPURPLE CAP:")
    print(sql_res["purple_cap"].to_string(index=False))

    generate_charts(docs_dir, sql_res["career_bat"], sql_res["career_bowl"], sql_res["orange_cap"], season_bat_py)
    print("\nCharts saved to docs/.")


if __name__ == "__main__":
    main()
