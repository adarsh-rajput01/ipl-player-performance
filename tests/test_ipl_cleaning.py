"""Automated test cases for IPL cleaning logic, edge cases, and 5-player checks."""
from pathlib import Path
import sys
import unittest
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "python"))

from clean_ipl_data import (  # noqa: E402
    add_cricket_flags,
    compute_batting_summary,
    compute_bowling_summary,
    normalize_season,
)


class TestIplCleaningEdgeCases(unittest.TestCase):
    def test_not_out_innings_and_retired_hurt(self) -> None:
        """Not-out innings should not increment dismissals; 0 outs gives NaN avg."""
        sample = pd.DataFrame([
            # Match 1: Player A scores 40*, retired hurt -> 0 dismissals
            {"match_id": 1, "inning": 1, "over": 0, "ball": 1, "batter": "Player A", "bowler": "B1", "batsman_runs": 40, "extra_runs": 0, "total_runs": 40, "extras_type": None, "is_wicket": 1, "player_dismissed": "Player A", "dismissal_kind": "retired hurt"},
            # Match 2: Player A scores 60* (not out) -> still 0 dismissals -> avg NaN
            {"match_id": 2, "inning": 1, "over": 0, "ball": 1, "batter": "Player A", "bowler": "B1", "batsman_runs": 60, "extra_runs": 0, "total_runs": 60, "extras_type": None, "is_wicket": 0, "player_dismissed": None, "dismissal_kind": None},
            # Match 1: Player B scores 50 in 2 innings, out once -> avg 50.0
            {"match_id": 1, "inning": 2, "over": 0, "ball": 1, "batter": "Player B", "bowler": "B1", "batsman_runs": 30, "extra_runs": 0, "total_runs": 30, "extras_type": None, "is_wicket": 1, "player_dismissed": "Player B", "dismissal_kind": "bowled"},
            {"match_id": 2, "inning": 2, "over": 0, "ball": 1, "batter": "Player B", "bowler": "B1", "batsman_runs": 20, "extra_runs": 0, "total_runs": 20, "extras_type": None, "is_wicket": 0, "player_dismissed": None, "dismissal_kind": None},
        ])
        flagged, _ = add_cricket_flags(sample)
        summary = compute_batting_summary(flagged, ["batter"]).set_index("batter")

        self.assertEqual(summary.loc["Player A", "runs"], 100)
        self.assertEqual(summary.loc["Player A", "not_outs"], 2)
        self.assertTrue(pd.isna(summary.loc["Player A", "batting_avg"]))
        self.assertEqual(summary.loc["Player B", "dismissals"], 1)
        self.assertEqual(summary.loc["Player B", "batting_avg"], 50.0)

    def test_ties_in_rank(self) -> None:
        """Players with identical runs/wickets must share the exact same rank."""
        sample = pd.DataFrame([
            {"match_id": 1, "inning": 1, "over": 0, "ball": 1, "batter": "P1", "bowler": "B1", "batsman_runs": 50, "extra_runs": 0, "total_runs": 50, "extras_type": None, "is_wicket": 1, "player_dismissed": "P1", "dismissal_kind": "caught"},
            {"match_id": 1, "inning": 1, "over": 0, "ball": 2, "batter": "P2", "bowler": "B2", "batsman_runs": 50, "extra_runs": 0, "total_runs": 50, "extras_type": None, "is_wicket": 1, "player_dismissed": "P2", "dismissal_kind": "run out"},
            {"match_id": 1, "inning": 1, "over": 0, "ball": 3, "batter": "P3", "bowler": "B2", "batsman_runs": 10, "extra_runs": 0, "total_runs": 10, "extras_type": None, "is_wicket": 0, "player_dismissed": None, "dismissal_kind": None},
        ])
        flagged, _ = add_cricket_flags(sample)
        bat = compute_batting_summary(flagged, ["batter"]).set_index("batter")
        self.assertEqual(bat.loc["P1", "runs_rank"], 1)
        self.assertEqual(bat.loc["P2", "runs_rank"], 1)
        self.assertEqual(bat.loc["P3", "runs_rank"], 3)
        self.assertEqual(bat.loc["P3", "runs_dense_rank"], 2)

        bowl = compute_bowling_summary(flagged, ["bowler"]).set_index("bowler")
        # Run out must NOT be credited to B2
        self.assertEqual(bowl.loc["B1", "wickets"], 1)
        self.assertEqual(bowl.loc["B2", "wickets"], 0)

    def test_missing_and_invalid_balls_data(self) -> None:
        """Missing or <=0 ball numbers must be dropped and counted; wides excluded from BF."""
        sample = pd.DataFrame([
            {"match_id": 1, "inning": 1, "over": 0, "ball": None, "batter": "P1", "bowler": "B1", "batsman_runs": 4, "extra_runs": 0, "total_runs": 4, "extras_type": None, "is_wicket": 0, "player_dismissed": None, "dismissal_kind": None},
            {"match_id": 1, "inning": 1, "over": 0, "ball": 0, "batter": "P1", "bowler": "B1", "batsman_runs": 1, "extra_runs": 0, "total_runs": 1, "extras_type": None, "is_wicket": 0, "player_dismissed": None, "dismissal_kind": None},
            {"match_id": 1, "inning": 1, "over": 0, "ball": 1, "batter": "P1", "bowler": "B1", "batsman_runs": 0, "extra_runs": 1, "total_runs": 1, "extras_type": "wides", "is_wicket": 0, "player_dismissed": None, "dismissal_kind": None},
            {"match_id": 1, "inning": 1, "over": 0, "ball": 2, "batter": "P1", "bowler": "B1", "batsman_runs": 6, "extra_runs": 0, "total_runs": 6, "extras_type": None, "is_wicket": 0, "player_dismissed": None, "dismissal_kind": None},
        ])
        flagged, stats = add_cricket_flags(sample)
        self.assertEqual(stats["invalid_ball_rows_dropped"], 2)
        bat = compute_batting_summary(flagged, ["batter"]).set_index("batter")
        self.assertEqual(bat.loc["P1", "balls_faced"], 1)
        self.assertEqual(bat.loc["P1", "runs"], 6)
        self.assertEqual(bat.loc["P1", "strike_rate"], 600.0)

    def test_season_normalization(self) -> None:
        self.assertEqual(normalize_season("2007/08"), 2008)
        self.assertEqual(normalize_season("2009/10"), 2010)
        self.assertEqual(normalize_season("2020/21"), 2020)
        self.assertEqual(normalize_season("2024"), 2024)

    def test_clean_outputs_match_five_sample_players(self) -> None:
        """Verify cleaned career batting output matches official IPL 2024 totals."""
        bat_path = ROOT / "data" / "clean" / "player_career_batting.csv"
        if not bat_path.exists():
            self.skipTest("Cleaned CSV not yet generated")
        bat = pd.read_csv(bat_path).set_index("batter")
        expected_runs = {
            "V Kohli": 8004,
            "RG Sharma": 6628,
            "DA Warner": 6565,
            "SK Raina": 5528,
            "MS Dhoni": 5243,
        }
        for player, runs in expected_runs.items():
            self.assertEqual(int(bat.loc[player, "runs"]), runs)


if __name__ == "__main__":
    unittest.main(verbosity=2)
