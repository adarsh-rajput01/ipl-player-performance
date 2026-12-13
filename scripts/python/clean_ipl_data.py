"""Clean raw Kaggle IPL CSVs into Star-Schema tables and player summaries."""
from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd


TEAM_NAME_MAP = {
    "Delhi Daredevils": "Delhi Capitals",
    "Kings XI Punjab": "Punjab Kings",
    "Royal Challengers Bangalore": "Royal Challengers Bengaluru",
    "Rising Pune Supergiants": "Rising Pune Supergiant",
}

TEAM_SHORT_CODE = {
    "Chennai Super Kings": "CSK",
    "Deccan Chargers": "DCH",
    "Delhi Capitals": "DC",
    "Gujarat Lions": "GL",
    "Gujarat Titans": "GT",
    "Kochi Tuskers Kerala": "KTK",
    "Kolkata Knight Riders": "KKR",
    "Lucknow Super Giants": "LSG",
    "Mumbai Indians": "MI",
    "Pune Warriors": "PWI",
    "Punjab Kings": "PBKS",
    "Rajasthan Royals": "RR",
    "Rising Pune Supergiant": "RPS",
    "Royal Challengers Bengaluru": "RCB",
    "Sunrisers Hyderabad": "SRH",
}

VENUE_CITY_MAP = {
    "Dubai International Cricket Stadium": "Dubai",
    "Sharjah Cricket Stadium": "Sharjah",
    "Sheikh Zayed Stadium": "Abu Dhabi",
}

NON_BOWLER_DISMISSALS = {
    "run out",
    "retired hurt",
    "retired out",
    "obstructing the field",
}


SEASON_OVERRIDE = {
    "2007/08": 2008,
    "2009/10": 2010,
    "2020/21": 2020,
}


def normalize_season(value: object) -> int:
    """Convert raw season labels like '2007/08' or '2020/21' to IPL year."""
    text = str(value).strip()
    if text in SEASON_OVERRIDE:
        return SEASON_OVERRIDE[text]
    if "/" in text:
        start, end = text.split("/", maxsplit=1)
        if len(end) == 2:
            return int(start[:2] + end)
        return int(end)
    return int(text)


def safe_divide(numerator: pd.Series, denominator: pd.Series, scale: float = 1.0) -> pd.Series:
    """Divide two Series safely, returning NaN where denominator is 0 or null."""
    denom = denominator.replace(0, np.nan)
    return (numerator / denom) * scale


def add_cricket_flags(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """Validate delivery rows and derive cricket-specific batting/bowling flags."""
    cleaned = df.copy()
    initial_rows = len(cleaned)

    # Identify missing or invalid ball/over values
    cleaned["over"] = pd.to_numeric(cleaned["over"], errors="coerce")
    cleaned["ball"] = pd.to_numeric(cleaned["ball"], errors="coerce")
    invalid_ball_mask = (
        cleaned["over"].isna()
        | cleaned["ball"].isna()
        | (cleaned["over"] < 0)
        | (cleaned["ball"] <= 0)
    )
    invalid_ball_rows = int(invalid_ball_mask.sum())
    cleaned = cleaned.loc[~invalid_ball_mask].copy()

    cleaned["over"] = cleaned["over"].astype(int)
    cleaned["ball"] = cleaned["ball"].astype(int)
    cleaned["extras_type"] = cleaned["extras_type"].fillna("none").astype(str).str.strip().str.lower()
    cleaned["dismissal_kind"] = cleaned["dismissal_kind"].fillna("none").astype(str).str.strip().str.lower()

    for col in ("batting_team", "bowling_team"):
        if col in cleaned.columns:
            cleaned[col] = cleaned[col].replace(TEAM_NAME_MAP)

    cleaned["is_super_over"] = (cleaned["inning"] > 2).astype(int)
    cleaned["is_legal_ball_bat"] = (cleaned["extras_type"] != "wides").astype(int)
    cleaned["is_legal_ball_bowl"] = (~cleaned["extras_type"].isin(["wides", "noballs"])).astype(int)
    cleaned["is_batter_dismissal"] = (
        cleaned["player_dismissed"].notna() & (cleaned["dismissal_kind"] != "retired hurt")
    ).astype(int)
    cleaned["is_bowler_wicket"] = (
        (cleaned["is_wicket"] == 1) & (~cleaned["dismissal_kind"].isin(NON_BOWLER_DISMISSALS))
    ).astype(int)
    cleaned["bowler_runs_conceded"] = np.where(
        cleaned["extras_type"].isin(["byes", "legbyes", "penalty"]),
        0,
        cleaned["total_runs"],
    )

    stats = {
        "raw_delivery_rows": initial_rows,
        "invalid_ball_rows_dropped": invalid_ball_rows,
        "super_over_deliveries": int(cleaned["is_super_over"].sum()),
        "clean_delivery_rows": len(cleaned),
    }
    return cleaned, stats


def compute_batting_summary(
    deliveries: pd.DataFrame, group_cols: list[str]
) -> pd.DataFrame:
    """Aggregate batting KPIs (excluding Super Overs) with safe not-out handling."""
    reg = deliveries.loc[deliveries["is_super_over"] == 0].copy()
    reg["match_inning"] = reg["match_id"].astype(str) + "_" + reg["inning"].astype(str)
    reg["is_four"] = (reg["batsman_runs"] == 4).astype(int)
    reg["is_six"] = (reg["batsman_runs"] == 6).astype(int)

    bat_agg = (
        reg.groupby(group_cols, as_index=False)
        .agg(
            matches=("match_id", "nunique"),
            innings=("match_inning", "nunique"),
            runs=("batsman_runs", "sum"),
            balls_faced=("is_legal_ball_bat", "sum"),
            fours=("is_four", "sum"),
            sixes=("is_six", "sum"),
        )
    )

    # Dismissals must be attributed to player_dismissed (not necessarily striker on run-outs)
    dismissals_df = reg.loc[reg["is_batter_dismissal"] == 1].copy()
    dismissal_group_cols = [c if c != "batter" else "player_dismissed" for c in group_cols]
    out_agg = (
        dismissals_df.groupby(dismissal_group_cols, as_index=False)
        .agg(dismissals=("is_batter_dismissal", "sum"))
        .rename(columns={"player_dismissed": "batter"})
    )

    merged = bat_agg.merge(out_agg, on=group_cols, how="left")
    merged["dismissals"] = merged["dismissals"].fillna(0).astype(int)
    merged["not_outs"] = (merged["innings"] - merged["dismissals"]).clip(lower=0)
    merged["batting_avg"] = safe_divide(merged["runs"], merged["dismissals"]).round(2)
    merged["strike_rate"] = safe_divide(merged["runs"], merged["balls_faced"], scale=100.0).round(2)

    # Dense and competition rank by runs
    merged["runs_rank"] = merged["runs"].rank(method="min", ascending=False).astype(int)
    merged["runs_dense_rank"] = merged["runs"].rank(method="dense", ascending=False).astype(int)
    return merged.sort_values(["runs", "strike_rate"], ascending=[False, False]).reset_index(drop=True)


def compute_bowling_summary(
    deliveries: pd.DataFrame, group_cols: list[str]
) -> pd.DataFrame:
    """Aggregate bowling KPIs (excluding Super Overs) with legal-ball and economy rules."""
    reg = deliveries.loc[deliveries["is_super_over"] == 0].copy()
    reg["match_inning"] = reg["match_id"].astype(str) + "_" + reg["inning"].astype(str)

    bowl_agg = (
        reg.groupby(group_cols, as_index=False)
        .agg(
            matches=("match_id", "nunique"),
            innings=("match_inning", "nunique"),
            legal_balls=("is_legal_ball_bowl", "sum"),
            runs_conceded=("bowler_runs_conceded", "sum"),
            wickets=("is_bowler_wicket", "sum"),
        )
    )
    bowl_agg["overs"] = (
        (bowl_agg["legal_balls"] // 6).astype(str)
        + "."
        + (bowl_agg["legal_balls"] % 6).astype(str)
    )
    bowl_agg["economy_rate"] = safe_divide(
        bowl_agg["runs_conceded"], bowl_agg["legal_balls"] / 6.0
    ).round(2)
    bowl_agg["bowling_avg"] = safe_divide(
        bowl_agg["runs_conceded"], bowl_agg["wickets"]
    ).round(2)
    bowl_agg["bowling_sr"] = safe_divide(
        bowl_agg["legal_balls"], bowl_agg["wickets"]
    ).round(2)
    bowl_agg["wickets_rank"] = bowl_agg["wickets"].rank(method="min", ascending=False).astype(int)
    bowl_agg["wickets_dense_rank"] = bowl_agg["wickets"].rank(method="dense", ascending=False).astype(int)
    return bowl_agg.sort_values(["wickets", "economy_rate"], ascending=[False, True]).reset_index(drop=True)


def build_star_schema(matches_raw: pd.DataFrame, deliveries_raw: pd.DataFrame) -> dict[str, object]:
    """Clean raw matches and deliveries into normalized star-schema DataFrames."""
    matches = matches_raw.copy()
    raw_match_rows = len(matches)
    dup_matches = int(matches.duplicated(subset=["id"]).sum())
    matches = matches.drop_duplicates(subset=["id"]).copy()

    matches["season_year"] = matches["season"].apply(normalize_season)
    matches["date"] = pd.to_datetime(matches["date"], errors="coerce").dt.strftime("%Y-%m-%d")

    missing_city_before = int(matches["city"].isna().sum())
    matches["city"] = matches["city"].fillna(matches["venue"].map(VENUE_CITY_MAP)).fillna("Unknown")
    missing_city_after = int(matches["city"].isna().sum())

    for col in ("team1", "team2", "toss_winner", "winner"):
        matches[col] = matches[col].replace(TEAM_NAME_MAP)

    matches["winner"] = matches["winner"].fillna("No Result")
    matches["player_of_match"] = matches["player_of_match"].fillna("None")

    dim_matches = matches[[
        "id", "season_year", "season", "date", "city", "venue", "match_type",
        "team1", "team2", "toss_winner", "toss_decision", "winner",
        "result", "result_margin", "super_over", "player_of_match"
    ]].rename(columns={"id": "match_id", "date": "match_date", "season": "season_label"})

    deliveries_clean, deliv_stats = add_cricket_flags(deliveries_raw)
    dup_deliveries = int(deliveries_clean.duplicated().sum())

    # Map teams and players to surrogate keys
    all_teams = sorted(
        set(dim_matches["team1"])
        .union(set(dim_matches["team2"]))
        .union(set(deliveries_clean["batting_team"]))
        .union(set(deliveries_clean["bowling_team"]))
    )
    dim_teams = pd.DataFrame({
        "team_id": range(1, len(all_teams) + 1),
        "team_name": all_teams,
        "short_code": [TEAM_SHORT_CODE.get(t, t[:3].upper()) for t in all_teams],
    })
    team_id_map = dict(zip(dim_teams["team_name"], dim_teams["team_id"]))

    batters_set = set(deliveries_clean["batter"].dropna())
    bowlers_set = set(deliveries_clean["bowler"].dropna())
    all_players = sorted(
        batters_set
        .union(bowlers_set)
        .union(set(deliveries_clean["non_striker"].dropna()))
        .union(set(deliveries_clean["player_dismissed"].dropna()))
    )

    def infer_role(name: str) -> str:
        is_bat = name in batters_set
        is_bowl = name in bowlers_set
        if is_bat and is_bowl:
            return "All-Rounder"
        if is_bowl:
            return "Bowler"
        return "Batter"

    dim_players = pd.DataFrame({
        "player_id": range(1, len(all_players) + 1),
        "player_name": all_players,
        "primary_role": [infer_role(p) for p in all_players],
    })
    player_id_map = dict(zip(dim_players["player_name"], dim_players["player_id"]))

    fact = deliveries_clean.copy()
    fact.insert(0, "delivery_id", range(1, len(fact) + 1))
    fact["batting_team_id"] = fact["batting_team"].map(team_id_map)
    fact["bowling_team_id"] = fact["bowling_team"].map(team_id_map)
    fact["batter_id"] = fact["batter"].map(player_id_map)
    fact["bowler_id"] = fact["bowler"].map(player_id_map)
    fact["non_striker_id"] = fact["non_striker"].map(player_id_map)
    fact["player_dismissed_id"] = fact["player_dismissed"].map(player_id_map)

    fact_deliveries = fact[[
        "delivery_id", "match_id", "inning", "over", "ball",
        "batting_team_id", "bowling_team_id", "batter_id", "bowler_id",
        "non_striker_id", "batsman_runs", "extra_runs", "total_runs",
        "extras_type", "is_wicket", "player_dismissed_id", "dismissal_kind",
        "is_super_over", "is_legal_ball_bat", "is_legal_ball_bowl",
        "is_batter_dismissal", "is_bowler_wicket", "bowler_runs_conceded",
    ]].rename(columns={"over": "over_num", "ball": "ball_num"})

    # Attach season_year for season-level summaries
    deliv_with_season = deliveries_clean.merge(
        dim_matches[["match_id", "season_year"]], on="match_id", how="left"
    )
    career_batting = compute_batting_summary(deliv_with_season, ["batter"])
    career_bowling = compute_bowling_summary(deliv_with_season, ["bowler"])
    season_batting = compute_batting_summary(deliv_with_season, ["season_year", "batter"])
    season_bowling = compute_bowling_summary(deliv_with_season, ["season_year", "bowler"])

    dq_rows = [
        ("Raw match rows", raw_match_rows),
        ("Duplicate match IDs removed", dup_matches),
        ("Clean match rows", len(dim_matches)),
        ("Missing city values before imputation", missing_city_before),
        ("Missing city values after imputation", missing_city_after),
        ("Distinct canonical teams", len(dim_teams)),
        ("Distinct players", len(dim_players)),
        ("Raw delivery rows", deliv_stats["raw_delivery_rows"]),
        ("Duplicate raw delivery rows", dup_deliveries),
        ("Invalid/missing ball-over rows dropped", deliv_stats["invalid_ball_rows_dropped"]),
        ("Super Over deliveries flagged (inning > 2)", deliv_stats["super_over_deliveries"]),
        ("Clean delivery rows", deliv_stats["clean_delivery_rows"]),
        ("Total regular-innings runs (source reconciliation)", int(deliveries_clean.loc[deliveries_clean["is_super_over"] == 0, "total_runs"].sum())),
    ]
    dq_df = pd.DataFrame(dq_rows, columns=["metric", "value"])

    return {
        "dim_matches": dim_matches,
        "dim_teams": dim_teams,
        "dim_players": dim_players,
        "fact_deliveries": fact_deliveries,
        "career_batting": career_batting,
        "career_bowling": career_bowling,
        "season_batting": season_batting,
        "season_bowling": season_bowling,
        "data_quality": dq_df,
    }


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    raw_dir = root / "data" / "raw"
    clean_dir = root / "data" / "clean"
    clean_dir.mkdir(parents=True, exist_ok=True)

    matches_raw = pd.read_csv(raw_dir / "matches.csv")
    deliveries_raw = pd.read_csv(raw_dir / "deliveries.csv")

    outputs = build_star_schema(matches_raw, deliveries_raw)
    file_map = {
        "dim_matches": "dim_matches.csv",
        "dim_teams": "dim_teams.csv",
        "dim_players": "dim_players.csv",
        "fact_deliveries": "fact_deliveries.csv",
        "career_batting": "player_career_batting.csv",
        "career_bowling": "player_career_bowling.csv",
        "season_batting": "player_season_batting.csv",
        "season_bowling": "player_season_bowling.csv",
        "data_quality": "data_quality_summary.csv",
    }

    for key, filename in file_map.items():
        outputs[key].to_csv(clean_dir / filename, index=False)
        print(f"Wrote {filename}: {len(outputs[key]):,} rows")


if __name__ == "__main__":
    main()
