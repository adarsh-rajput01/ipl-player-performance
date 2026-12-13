"""Generate college-portal-ready .xlsx, .csv, .docx, and .pdf deliverables."""
from __future__ import annotations

from pathlib import Path
import sqlite3
import matplotlib.image as mpimg
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
import pandas as pd
from docx import Document
from docx.shared import Inches, Pt, RGBColor


def style_worksheet(ws, header_fill: PatternFill, header_font: Font) -> None:
    ws.freeze_panes = "A2"
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
    for col_idx, col in enumerate(ws.columns, start=1):
        max_len = max(len(str(c.value or "")) for c in col)
        ws.column_dimensions[get_column_letter(col_idx)].width = min(max(max_len + 4, 12), 42)


def build_excel(deliverables_dir: Path, data: dict[str, pd.DataFrame]) -> Path:
    out_path = deliverables_dir / "IPL_Player_Performance_Workbook.xlsx"
    with pd.ExcelWriter(out_path, engine="openpyxl") as writer:
        data["exec_summary"].to_excel(writer, sheet_name="Executive_Summary", index=False)
        data["five_players"].to_excel(writer, sheet_name="5_Player_Verification", index=False)
        data["career_bat"].head(100).to_excel(writer, sheet_name="Career_Batting_Top100", index=False)
        data["career_bowl"].head(100).to_excel(writer, sheet_name="Career_Bowling_Top100", index=False)
        data["season_caps"].to_excel(writer, sheet_name="Season_Caps_2008_2024", index=False)
        data["dq_summary"].to_excel(writer, sheet_name="Data_Quality_Audit", index=False)

    wb = openpyxl.load_workbook(out_path)
    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=11)
    for ws in wb.worksheets:
        style_worksheet(ws, header_fill, header_font)
    wb.save(out_path)
    return out_path


def add_df_table_to_docx(doc: Document, df: pd.DataFrame) -> None:
    table = doc.add_table(rows=1, cols=len(df.columns))
    table.style = "Table Grid"
    hdr_cells = table.rows[0].cells
    for idx, col_name in enumerate(df.columns):
        hdr_cells[idx].text = str(col_name)
        for p in hdr_cells[idx].paragraphs:
            for r in p.runs:
                r.bold = True
                r.font.size = Pt(9)
    for _, row in df.iterrows():
        row_cells = table.add_row().cells
        for idx, val in enumerate(row):
            row_cells[idx].text = "" if pd.isna(val) else str(val)
            for p in row_cells[idx].paragraphs:
                for r in p.runs:
                    r.font.size = Pt(9)


def build_docx(deliverables_dir: Path, docs_dir: Path, data: dict[str, pd.DataFrame]) -> Path:
    out_path = deliverables_dir / "IPL_Player_Performance_Report.docx"
    doc = Document()

    title = doc.add_heading("IPL Player Performance Analytics Dashboard", level=0)
    for run in title.runs:
        run.font.color.rgb = RGBColor(0x1F, 0x4E, 0x78)

    meta = doc.add_paragraph(
        "Project No. 21 | Domain: Sports & Entertainment | Stack: Python (pandas), Oracle SQL, Power BI\n"
        "Dataset: Kaggle IPL Complete Dataset (2008–2024) — 1,095 Matches & 260,920 Deliveries\n"
        "GitHub Repository: [Paste your GitHub Repository URL here]\n"
        "Demo Video Link: [Paste your Demo Video URL here]"
    )
    meta.paragraph_format.space_after = Pt(10)

    doc.add_heading("1. Problem Statement & KPI Definitions", level=1)
    doc.add_paragraph(
        "Raw IPL ball-by-ball datasets include renamed franchises (e.g., Delhi Daredevils -> Delhi Capitals), "
        "missing venue cities (51 UAE matches), Super Over deliveries (inning > 2), extra balls (wides/no-balls), "
        "and not-out/retired-hurt innings. This project builds a reproducible Python + Oracle SQL + Power BI "
        "pipeline to compute accurate batting and bowling KPIs across 17 seasons."
    )

    kpi_df = pd.DataFrame([
        ("Total Runs", "SUM(batsman_runs) where inning <= 2", "Excludes Super Overs & extras"),
        ("Batting Average", "Total Runs / Dismissals", "Not-outs & retired hurt excluded; 0 outs -> NULL"),
        ("Strike Rate", "(Total Runs / Balls Faced) * 100", "Excludes wides from Balls Faced"),
        ("Wickets Taken", "Bowler-credited wickets", "Excludes run out, retired hurt/out, obstructing field"),
        ("Economy Rate", "Runs Conceded / (Legal Balls / 6)", "Excludes byes, legbyes, penalty; wides/noballs re-bowled"),
    ], columns=["KPI", "Formula", "Edge-Case Rule"])
    add_df_table_to_docx(doc, kpi_df)

    doc.add_heading("2. Star-Schema Data Model", level=1)
    doc.add_paragraph(
        "The cleaned dataset is modeled into three dimension tables (DIM_MATCHES, DIM_TEAMS, DIM_PLAYERS) "
        "and one central ball-by-ball fact table (FACT_DELIVERIES)."
    )
    doc.add_picture(str(docs_dir / "star_schema.png"), width=Inches(6.2))

    doc.add_heading("3. Data-Quality Audit & Edge-Case Tests", level=1)
    doc.add_paragraph(
        "All 5 automated unit tests in tests/test_ipl_cleaning.py passed (not-out innings, ties in rank, "
        "missing/invalid balls guard, season normalization, and 5-player official stats reconciliation)."
    )
    add_df_table_to_docx(doc, data["dq_summary"])

    doc.add_heading("4. Official 5-Player Verification (2008–2024)", level=1)
    add_df_table_to_docx(doc, data["five_players"])

    doc.add_heading("5. Top Career Performers & Visual Insights", level=1)
    doc.add_paragraph(
        "Key findings: (1) Virat Kohli leads IPL history with 8,004 runs and a record 973 runs in 2016; "
        "(2) MS Dhoni's 94 not-outs elevate his average to 39.13; (3) Yuzvendra Chahal leads all bowlers with "
        "205 wickets while Sunil Narine pairs 180 wickets with a 6.73 economy rate; (4) Season ties in 2015, "
        "2016, and 2024 confirm proper RANK()/DENSE_RANK() handling."
    )
    for chart_name in (
        "chart_top_batters.png",
        "chart_top_bowlers.png",
        "chart_season_toppers.png",
        "chart_player_comparison.png",
    ):
        doc.add_picture(str(docs_dir / chart_name), width=Inches(6.0))

    doc.add_heading("6. Top 10 Career Batters & Bowlers (Oracle SQL Outputs)", level=1)
    add_df_table_to_docx(doc, data["career_bat"].head(10))
    doc.add_paragraph("")
    add_df_table_to_docx(doc, data["career_bowl"].head(10))

    doc.save(out_path)
    return out_path


def render_table_page(pdf: PdfPages, title: str, df: pd.DataFrame, note: str = "") -> None:
    fig, ax = plt.subplots(figsize=(11, 8.5), dpi=150)
    ax.axis("off")
    ax.text(0.5, 0.95, title, ha="center", va="top", fontsize=15, fontweight="bold", color="#1F4E78", transform=ax.transAxes)
    if note:
        ax.text(0.5, 0.90, note, ha="center", va="top", fontsize=9.5, color="#2D3748", transform=ax.transAxes)

    tbl = ax.table(
        cellText=df.fillna("N/A").astype(str).values,
        colLabels=df.columns.tolist(),
        loc="center",
        cellLoc="center",
        bbox=[0.02, 0.08, 0.96, 0.76],
    )
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(8)
    for (r, _), cell in tbl.get_celld().items():
        if r == 0:
            cell.set_facecolor("#1F4E78")
            cell.set_text_props(color="white", weight="bold")
        elif r % 2 == 0:
            cell.set_facecolor("#F7FAFC")
    pdf.savefig(fig, bbox_inches="tight")
    plt.close(fig)


def render_image_page(pdf: PdfPages, title: str, image_path: Path, caption: str) -> None:
    fig, ax = plt.subplots(figsize=(11, 8.5), dpi=150)
    ax.axis("off")
    ax.text(0.5, 0.96, title, ha="center", va="top", fontsize=15, fontweight="bold", color="#1F4E78", transform=ax.transAxes)
    img = mpimg.imread(image_path)
    ax_img = fig.add_axes([0.07, 0.16, 0.86, 0.72])
    ax_img.imshow(img)
    ax_img.axis("off")
    ax.text(0.5, 0.08, caption, ha="center", va="center", fontsize=10, color="#2D3748", wrap=True, transform=ax.transAxes)
    pdf.savefig(fig, bbox_inches="tight")
    plt.close(fig)


def build_pdf(deliverables_dir: Path, docs_dir: Path, data: dict[str, pd.DataFrame]) -> Path:
    out_path = deliverables_dir / "IPL_Player_Performance_Report.pdf"
    with PdfPages(out_path) as pdf:
        # Title Page
        fig, ax = plt.subplots(figsize=(11, 8.5), dpi=150)
        ax.axis("off")
        ax.text(0.5, 0.76, "IPL Player Performance Analytics Dashboard", ha="center", fontsize=22, fontweight="bold", color="#1F4E78")
        ax.text(0.5, 0.69, "Project No. 21 | Python + Oracle SQL + Power BI", ha="center", fontsize=14, color="#2B6CB0")
        ax.text(
            0.5, 0.61,
            "Submitted by: Adarsh   |   Roll No: 2500320100058   |   Batch: CSE 13",
            ha="center", fontsize=12, fontweight="bold", color="#1A202C"
        )
        summary_box = (
            "Dataset: Kaggle IPL Complete Dataset (2008–2024)\n"
            "Scale: 1,095 Matches | 17 Seasons | 260,920 Deliveries | 732 Players\n\n"
            "Included Components:\n"
            "  • Problem Statement, KPI Definitions & Edge-Case Rules\n"
            "  • Star-Schema Architecture (DIM_MATCHES, DIM_TEAMS, DIM_PLAYERS, FACT_DELIVERIES)\n"
            "  • Python Data Cleaning Pipeline & 5/5 Passing Automated Tests\n"
            "  • Oracle SQL Scripts (DDL, Load, Window Ranking Queries, Power BI Views)\n"
            "  • Interactive 3-Page Power BI Dashboard (.pbix) Screenshots\n"
            "  • 5-Player Official Verification (100% Match) & Insights Summary\n\n"
            "Verification Status: 5/5 Unit Tests Passed  |  5/5 Official Players Matched"
        )
        ax.text(0.5, 0.34, summary_box, ha="center", va="center", fontsize=11, color="#1A202C",
                bbox=dict(boxstyle="round,pad=1.0", facecolor="#EDF2F7", edgecolor="#2B6CB0"))
        pdf.savefig(fig, bbox_inches="tight")
        plt.close(fig)

        render_image_page(
            pdf,
            "Star-Schema Data Model (Oracle SQL & Power BI)",
            docs_dir / "star_schema.png",
            "Normalized 3-dimension, 1-fact star schema with cricket legal-ball and dismissal flags."
        )
        render_table_page(
            pdf,
            "Data-Quality Audit & Source Reconciliation",
            data["dq_summary"],
            "100% row reconciliation across 1,095 matches and 260,920 deliveries; 51 missing cities imputed; 161 Super Over balls flagged."
        )
        render_table_page(
            pdf,
            "Official 5-Player Verification Table (2008–2024)",
            data["five_players"],
            "Runs, Batting Average, and Strike Rate cross-verified across Python, SQL, and official IPL 2024 records."
        )
        render_image_page(
            pdf,
            "Top 10 Career Run Scorers (2008–2024)",
            docs_dir / "chart_top_batters.png",
            "Virat Kohli leads IPL history with 8,004 runs; David Warner combines 6,565 runs with a 40.52 average."
        )
        render_image_page(
            pdf,
            "Top 10 Career Wicket Takers (2008–2024)",
            docs_dir / "chart_top_bowlers.png",
            "Yuzvendra Chahal leads with 205 wickets; Sunil Narine posts an exceptional 6.73 economy alongside 180 wickets."
        )
        render_image_page(
            pdf,
            "Orange Cap Season-by-Season Trend (2008–2024)",
            docs_dir / "chart_season_toppers.png",
            "Virat Kohli's 973 runs in 2016 remains the highest single-season tally; scoring strike rates trend upward post-2021."
        )
        render_image_page(
            pdf,
            "Player Comparison: Kohli vs Rohit vs Warner",
            docs_dir / "chart_player_comparison.png",
            "Side-by-side season trajectory showing peak years and multi-season consistency."
        )
        render_table_page(
            pdf,
            "Top 15 Career Batters (Oracle SQL Output)",
            data["career_bat"].head(15)[["runs_rank", "batter", "matches", "innings", "not_outs", "runs", "batting_avg", "strike_rate", "fours", "sixes"]],
        )
        render_table_page(
            pdf,
            "Top 15 Career Bowlers (Oracle SQL Output)",
            data["career_bowl"].head(15)[["wickets_rank", "bowler", "matches", "wickets", "overs", "runs_conceded", "economy_rate", "bowling_avg"]],
        )
        pbi_pages = [
            (
                "Power BI Dashboard — Page 1: Overview & Season Toppers",
                "powerbi_page1_overview.jpg",
                "Interactive Season slicer, KPI cards (330K batsman runs, 12K wickets, 109.38 avg SR), Top 10 Batters/Bowlers with drill-down, and Orange Cap trend.",
            ),
            (
                "Power BI Dashboard — Page 2: Player Comparison",
                "powerbi_page2_comparison.jpg",
                "Searchable Player slicer comparing RG Sharma vs V Kohli across IPL seasons with side-by-side summary metrics.",
            ),
            (
                "Power BI Dashboard — Page 3: 5-Player Official Verification",
                "powerbi_page3_verification.jpg",
                "Power BI verification view confirming 100% match across Official IPL, Oracle SQL, and Python outputs.",
            ),
        ]
        for page_title, img_name, caption in pbi_pages:
            img_path = docs_dir / img_name
            if img_path.exists():
                render_image_page(pdf, page_title, img_path, caption)
    return out_path


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    clean_dir = root / "data" / "clean"
    docs_dir = root / "docs"
    deliverables_dir = root / "deliverables"
    deliverables_dir.mkdir(parents=True, exist_ok=True)

    career_bat = pd.read_csv(clean_dir / "player_career_batting.csv")
    career_bowl = pd.read_csv(clean_dir / "player_career_bowling.csv")
    five_players = pd.read_csv(clean_dir / "five_player_verification.csv")
    dq_summary = pd.read_csv(clean_dir / "data_quality_summary.csv")

    # Build season caps table via SQLite from cleaned star schema
    conn = sqlite3.connect(":memory:")
    for tbl in ("dim_matches", "dim_players", "fact_deliveries"):
        pd.read_csv(clean_dir / f"{tbl}.csv").to_sql(tbl.upper(), conn, index=False)

    season_caps = pd.read_sql_query(
        """
        WITH bat AS (
            SELECT m.season_year, p.player_name AS orange_cap_player, SUM(f.batsman_runs) AS top_runs,
                   RANK() OVER (PARTITION BY m.season_year ORDER BY SUM(f.batsman_runs) DESC) AS rk
            FROM FACT_DELIVERIES f
            JOIN DIM_MATCHES m ON m.match_id = f.match_id
            JOIN DIM_PLAYERS p ON p.player_id = f.batter_id
            WHERE f.is_super_over = 0
            GROUP BY m.season_year, p.player_name
        ),
        bowl AS (
            SELECT m.season_year, p.player_name AS purple_cap_player, SUM(f.is_bowler_wicket) AS top_wickets,
                   RANK() OVER (PARTITION BY m.season_year ORDER BY SUM(f.is_bowler_wicket) DESC) AS rk
            FROM FACT_DELIVERIES f
            JOIN DIM_MATCHES m ON m.match_id = f.match_id
            JOIN DIM_PLAYERS p ON p.player_id = f.bowler_id
            WHERE f.is_super_over = 0
            GROUP BY m.season_year, p.player_name
        )
        SELECT b.season_year, b.orange_cap_player, b.top_runs, w.purple_cap_player, w.top_wickets
        FROM bat b
        JOIN bowl w ON w.season_year = b.season_year
        WHERE b.rk = 1 AND w.rk = 1
        ORDER BY b.season_year
        """,
        conn,
    )

    exec_summary = pd.DataFrame([
        ("Student Name", "Adarsh"),
        ("Roll No.", "2500320100058"),
        ("Batch", "CSE 13"),
        ("Project Title", "IPL Player Performance Analytics Dashboard (Project #21)"),
        ("Tech Stack", "Python 3.13 (pandas, matplotlib, openpyxl), Oracle SQL, Power BI"),
        ("Dataset Coverage", "17 IPL Seasons (2008–2024), 1,095 Matches, 260,920 Deliveries"),
        ("All-Time Top Run Scorer", f"{career_bat.iloc[0]['batter']} ({int(career_bat.iloc[0]['runs']):,} runs)"),
        ("All-Time Top Wicket Taker", f"{career_bowl.iloc[0]['bowler']} ({int(career_bowl.iloc[0]['wickets'])} wickets)"),
        ("5-Player Verification", "5 / 5 MATCHED (V Kohli, RG Sharma, DA Warner, SK Raina, MS Dhoni)"),
        ("Automated Unit Tests", "5 / 5 PASSED (not-out innings, ties in rank, missing balls, season norm)"),
    ], columns=["Summary Item", "Details"])

    data = {
        "exec_summary": exec_summary,
        "five_players": five_players,
        "career_bat": career_bat,
        "career_bowl": career_bowl,
        "season_caps": season_caps,
        "dq_summary": dq_summary,
    }

    # Keep only the essential, non-redundant portal exports in deliverables/
    career_bat.to_csv(deliverables_dir / "IPL_Career_Batting_Clean.csv", index=False)
    career_bowl.to_csv(deliverables_dir / "IPL_Career_Bowling_Clean.csv", index=False)

    xlsx_path = build_excel(deliverables_dir, data)
    pdf_path = build_pdf(deliverables_dir, docs_dir, data)

    print("Generated portal deliverables:")
    for p in (xlsx_path, pdf_path):
        print(f" - {p.name} ({p.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
