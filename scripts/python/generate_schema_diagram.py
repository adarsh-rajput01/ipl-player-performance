"""Generate a clean Star Schema diagram PNG for documentation and reports."""
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch


def draw_table(ax, x, y, w, h, title, fields, header_color="#1F4E78", body_color="#F4F7FA"):
    # Header box
    header_h = 0.55
    header = FancyBboxPatch(
        (x, y + h - header_h), w, header_h,
        boxstyle="round,pad=0.02,rounding_size=0.08",
        facecolor=header_color, edgecolor="#16365C", linewidth=1.5
    )
    ax.add_patch(header)
    ax.text(
        x + w / 2, y + h - header_h / 2, title,
        ha="center", va="center", color="white", fontsize=10.5, fontweight="bold"
    )

    # Body box
    body = FancyBboxPatch(
        (x, y), w, h - header_h,
        boxstyle="round,pad=0.02,rounding_size=0.08",
        facecolor=body_color, edgecolor="#16365C", linewidth=1.2
    )
    ax.add_patch(body)

    line_y = y + h - header_h - 0.32
    step = (h - header_h - 0.35) / max(len(fields), 1)
    for field in fields:
        ax.text(x + 0.18, line_y, field, ha="left", va="center", color="#1A1A1A", fontsize=8.5, family="monospace")
        line_y -= step


def main():
    fig, ax = plt.subplots(figsize=(13, 8.2), dpi=180)
    ax.set_xlim(0, 13)
    ax.set_ylim(0, 8.2)
    ax.axis("off")

    ax.text(
        6.5, 7.85,
        "IPL Player Performance Analytics — Star Schema Diagram",
        ha="center", va="center", fontsize=14, fontweight="bold", color="#1F4E78"
    )

    # Dimension tables on left/top/right, Fact table in center
    draw_table(
        ax, 0.4, 3.8, 3.3, 3.4,
        "DIM_MATCHES",
        [
            "PK  match_id (NUMBER)",
            "    season (NUMBER)",
            "    match_date (DATE)",
            "    city (VARCHAR2)",
            "    venue (VARCHAR2)",
            "    team1 / team2",
            "    winner (VARCHAR2)",
            "    result_type / margin",
            "    player_of_match",
        ],
        header_color="#2B6CB0"
    )

    draw_table(
        ax, 0.4, 0.5, 3.3, 2.6,
        "DIM_TEAMS",
        [
            "PK  team_id (NUMBER)",
            "UK  team_name (VARCHAR2)",
            "    short_code (VARCHAR2)",
            "    canonical_flag (CHAR)",
        ],
        header_color="#2B6CB0"
    )

    draw_table(
        ax, 9.3, 2.3, 3.3, 3.0,
        "DIM_PLAYERS",
        [
            "PK  player_id (NUMBER)",
            "UK  player_name (VARCHAR2)",
            "    primary_role (VARCHAR2)",
            "    matches_played (NUMBER)",
        ],
        header_color="#2B6CB0"
    )

    draw_table(
        ax, 4.55, 0.65, 3.9, 6.5,
        "FACT_DELIVERIES",
        [
            "PK  delivery_id (NUMBER)",
            "FK  match_id -> DIM_MATCHES",
            "    inning / over_num / ball_num",
            "FK  batting_team_id -> DIM_TEAMS",
            "FK  bowling_team_id -> DIM_TEAMS",
            "FK  batter_id -> DIM_PLAYERS",
            "FK  bowler_id -> DIM_PLAYERS",
            "FK  non_striker_id -> DIM_PLAYERS",
            "    batsman_runs / extra_runs",
            "    total_runs / extras_type",
            "    is_wicket / dismissal_kind",
            "FK  player_dismissed_id",
            "    is_legal_ball_bat (0/1)",
            "    is_legal_ball_bowl (0/1)",
            "    is_bowler_wicket (0/1)",
            "    bowler_runs_conceded",
        ],
        header_color="#1F4E78",
        body_color="#EDF2F7"
    )

    # Arrows from dimensions to fact
    arrow_kw = dict(arrowstyle="-|>", color="#2D3748", lw=1.6, mutation_scale=14)
    ax.annotate("", xy=(4.52, 5.9), xytext=(3.75, 5.5), arrowprops=arrow_kw)
    ax.text(4.12, 5.95, "1 : N", fontsize=8.5, fontweight="bold", color="#2D3748")

    ax.annotate("", xy=(4.52, 4.8), xytext=(3.75, 2.0), arrowprops=arrow_kw)
    ax.text(3.92, 3.3, "1 : N", fontsize=8.5, fontweight="bold", color="#2D3748")

    ax.annotate("", xy=(8.48, 4.3), xytext=(9.25, 3.8), arrowprops=arrow_kw)
    ax.text(8.62, 4.25, "1 : N", fontsize=8.5, fontweight="bold", color="#2D3748")

    out_path = Path(__file__).resolve().parents[2] / "docs" / "star_schema.png"
    plt.tight_layout()
    plt.savefig(out_path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Saved: {out_path}")


if __name__ == "__main__":
    main()
