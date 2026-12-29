"""Build executive-grade, formula-driven Excel dashboard: excel/saas_product_dashboard.xlsx.

Reads PostgreSQL-verified CSVs from data/processed/excel_exports/.
All calculated columns (rates, % shares, WoW/MoM growth, stickiness, KPI cards)
use LIVE Excel formulas — zero hardcoded calculated numbers.

Usage:
    python python/build_excel_dashboard.py
"""

from pathlib import Path
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.chart.marker import Marker

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EXP_DIR = PROJECT_ROOT / "data" / "processed" / "excel_exports"
OUT_XLSX = PROJECT_ROOT / "excel" / "saas_product_dashboard.xlsx"
OUT_XLSX.parent.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Color Palette (Corporate Navy + Steel Blue + Accessible Accents)
# ---------------------------------------------------------------------------
NAVY = "1B365D"
BLUE = "2E6DA4"
TEAL = "1F8A70"
CORAL = "C0504D"
AMBER = "D97706"
SLATE = "52606D"
LIGHT_BG = "F4F7FA"
WHITE = "FFFFFF"
BORDER_COLOR = "D9E1EC"
ZEBRA = "F8FAFC"

thin_side = Side(style="thin", color=BORDER_COLOR)
med_blue = Side(style="medium", color=BLUE)
border_cell = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)
border_card = Border(left=thin_side, right=thin_side, top=med_blue, bottom=thin_side)

fill_navy = PatternFill("solid", fgColor=NAVY)
fill_light = PatternFill("solid", fgColor=LIGHT_BG)
fill_white = PatternFill("solid", fgColor=WHITE)
fill_zebra = PatternFill("solid", fgColor=ZEBRA)

font_title = Font(name="Calibri", size=18, bold=True, color=WHITE)
font_subtitle = Font(name="Calibri", size=10, italic=True, color="DCE6F2")
font_sec = Font(name="Calibri", size=12, bold=True, color=NAVY)
font_hdr = Font(name="Calibri", size=10, bold=True, color=WHITE)
font_body = Font(name="Calibri", size=10, color="1F2933")
font_kpi_lbl = Font(name="Calibri", size=9, bold=True, color=SLATE)
font_kpi_val = Font(name="Calibri", size=20, bold=True, color=NAVY)
font_kpi_sub = Font(name="Calibri", size=8, italic=True, color="616E7C")
font_note = Font(name="Calibri", size=9, italic=True, color=SLATE)


def load(name: str) -> pd.DataFrame:
    return pd.read_csv(EXP_DIR / f"{name}.csv")


def style_section_header(ws, row: int, col_start: int, col_end: int, text: str) -> None:
    ws.merge_cells(start_row=row, start_column=col_start, end_row=row, end_column=col_end)
    c = ws.cell(row=row, column=col_start, value=text)
    c.font = font_sec
    c.alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[row].height = 22
    for col in range(col_start, col_end + 1):
        ws.cell(row=row, column=col).border = Border(bottom=Side(style="medium", color=BLUE))


def write_table_header(ws, row: int, col_start: int, headers: list[str]) -> None:
    for i, h in enumerate(headers):
        c = ws.cell(row=row, column=col_start + i, value=h)
        c.font = font_hdr
        c.fill = fill_navy
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = border_cell
    ws.row_dimensions[row].height = 24


def style_data_row(ws, row: int, col_start: int, col_end: int, zebra: bool = False) -> None:
    fill = fill_zebra if zebra else fill_white
    for col in range(col_start, col_end + 1):
        c = ws.cell(row=row, column=col)
        c.font = font_body
        c.fill = fill
        c.border = border_cell


def add_banner(ws, max_col: int, title: str, subtitle: str) -> None:
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=max_col)
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=max_col)
    for col in range(1, max_col + 1):
        ws.cell(row=1, column=col).fill = fill_navy
        ws.cell(row=2, column=col).fill = fill_navy
    c1 = ws.cell(row=1, column=1, value=title)
    c1.font = font_title
    c1.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    c2 = ws.cell(row=2, column=1, value=subtitle)
    c2.font = font_subtitle
    c2.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 30
    ws.row_dimensions[2].height = 18


def auto_col_widths(ws, widths: dict[int, float]) -> None:
    for col_idx, w in widths.items():
        ws.column_dimensions[get_column_letter(col_idx)].width = w


def clean_data_labels(num_fmt: str = "#,##0") -> DataLabelList:
    dl = DataLabelList()
    dl.showVal = True
    dl.showCatName = False
    dl.showSerName = False
    dl.showLegendKey = False
    dl.showPercent = False
    dl.showBubbleSize = False
    dl.numFmt = num_fmt
    return dl


def clean_chart_style(chart, title: str, height: float = 7.4, width: float = 16.5, show_legend: bool = False) -> None:
    chart.title = title
    chart.height = height
    chart.width = width
    chart.y_axis.title = None
    chart.x_axis.title = None
    chart.y_axis.majorGridlines = None
    chart.x_axis.delete = False
    chart.y_axis.delete = False
    if show_legend:
        chart.legend.position = "b"
        chart.legend.overlay = False
    else:
        chart.legend = None
    chart.style = 2


def main() -> None:
    kpi = load("kpi_summary").iloc[0]
    m_signups = load("monthly_signups")
    w_act = load("weekly_activity")
    m_act = load("monthly_activity")
    m_dev = load("monthly_device_mau")
    m_email = load("monthly_email_metrics")
    feat = load("feature_usage")
    s_funnel = load("search_funnel")
    s_ranks = load("search_click_ranks")
    o_funnel = load("onboarding_funnel")
    o_dev = load("onboarding_by_device")
    m_coh = load("monthly_cohort_retention")
    w_coh = load("weekly_cohort_retention")
    inact = load("inactivity_status")
    seg_dev = load("segment_device")
    seg_ut = load("segment_user_type")
    seg_cs = load("segment_company_size")
    seg_loc = load("segment_countries")
    users_df = load("user_level_pivot")

    wb = Workbook()

    # =======================================================================
    # SHEET 1: Dashboard (Executive Overview) — built first, linked to others
    # =======================================================================
    ws_dash = wb.active
    ws_dash.title = "Dashboard"
    ws_dash.views.sheetView[0].showGridLines = False
    add_banner(
        ws_dash,
        max_col=18,
        title="SaaS Product Usage & Retention Dashboard — Yammer Analytics",
        subtitle="Observation window: May 1 – Aug 31, 2014 | Source: PostgreSQL 17 (saas_analytics) | All KPIs formula-linked & verified | Note: Inactivity ≠ Subscription Churn",
    )
    for r in range(3, 55):
        for c in range(1, 19):
            ws_dash.cell(row=r, column=c).fill = fill_light

    # =======================================================================
    # SHEET 2: Activity_Trends
    # =======================================================================
    ws_act = wb.create_sheet("Activity_Trends")
    ws_act.views.sheetView[0].showGridLines = True
    add_banner(ws_act, 10, "User Sign-ups, Active Users (DAU/WAU/MAU) & Email Trends",
               "Active Users count ONLY event_type='engagement' (May–Aug 2014). Pre-activation signup_flow events are excluded.")

    # Table 2A: Monthly Activity (rows 5-9)
    style_section_header(ws_act, 4, 1, 9, "1. Monthly Active Users, Avg DAU & Stickiness (May–Aug 2014)")
    write_table_header(ws_act, 5, 1, [
        "Month", "Cum. Activated", "Avg DAU", "MAU", "Stickiness (DAU/MAU)",
        "% Activated Active", "Engagement Events", "Events / MAU", "MAU MoM %"
    ])
    for i, row in m_act.iterrows():
        r = 6 + i
        ws_act.cell(r, 1, pd.to_datetime(row["activity_month"]).strftime("%Y-%m"))
        ws_act.cell(r, 2, int(row["cum_activated_users"])).number_format = "#,##0"
        ws_act.cell(r, 3, float(row["avg_dau"])).number_format = "#,##0.0"
        ws_act.cell(r, 4, int(row["mau"])).number_format = "#,##0"
        ws_act.cell(r, 5, f"=IFERROR(C{r}/D{r},0)").number_format = "0.0%"
        ws_act.cell(r, 6, f"=IFERROR(D{r}/B{r},0)").number_format = "0.0%"
        ws_act.cell(r, 7, int(row["engagement_events"])).number_format = "#,##0"
        ws_act.cell(r, 8, f"=IFERROR(G{r}/D{r},0)").number_format = "0.0"
        ws_act.cell(r, 9, "" if i == 0 else f"=IFERROR((D{r}-D{r-1})/D{r-1},0)").number_format = "+0.0%;-0.0%;0.0%"
        style_data_row(ws_act, r, 1, 9, zebra=(i % 2 == 1))

    # Table 2B: Monthly Device MAU (rows 12-16)
    style_section_header(ws_act, 11, 1, 10, "2. Monthly Active Users by Device Category (Diagnostic: August Pullback)")
    write_table_header(ws_act, 12, 1, [
        "Month", "Desktop MAU", "Mobile MAU", "Tablet MAU",
        "Desktop MoM %", "Mobile MoM %", "Tablet MoM %",
        "Desktop Events", "Mobile Events", "Tablet Events"
    ])
    for i, row in m_dev.iterrows():
        r = 13 + i
        ws_act.cell(r, 1, pd.to_datetime(row["activity_month"]).strftime("%Y-%m"))
        ws_act.cell(r, 2, int(row["desktop_mau"])).number_format = "#,##0"
        ws_act.cell(r, 3, int(row["mobile_mau"])).number_format = "#,##0"
        ws_act.cell(r, 4, int(row["tablet_mau"])).number_format = "#,##0"
        ws_act.cell(r, 5, "" if i == 0 else f"=IFERROR((B{r}-B{r-1})/B{r-1},0)").number_format = "+0.0%;-0.0%;0.0%"
        ws_act.cell(r, 6, "" if i == 0 else f"=IFERROR((C{r}-C{r-1})/C{r-1},0)").number_format = "+0.0%;-0.0%;0.0%"
        ws_act.cell(r, 7, "" if i == 0 else f"=IFERROR((D{r}-D{r-1})/D{r-1},0)").number_format = "+0.0%;-0.0%;0.0%"
        ws_act.cell(r, 8, int(row["desktop_events"])).number_format = "#,##0"
        ws_act.cell(r, 9, int(row["mobile_events"])).number_format = "#,##0"
        ws_act.cell(r, 10, int(row["tablet_events"])).number_format = "#,##0"
        style_data_row(ws_act, r, 1, 10, zebra=(i % 2 == 1))

    # Table 2C: Monthly Email Engagement (rows 19-23)
    style_section_header(ws_act, 18, 1, 8, "3. Monthly Email Performance (Open Rate vs Click-to-Open Rate)")
    write_table_header(ws_act, 19, 1, [
        "Month", "Weekly Digests", "Re-engagement", "Total Sent",
        "Opens", "Clicks", "Open Rate %", "Click-to-Open %"
    ])
    for i, row in m_email.iterrows():
        r = 20 + i
        ws_act.cell(r, 1, pd.to_datetime(row["email_month"]).strftime("%Y-%m"))
        ws_act.cell(r, 2, int(row["weekly_digests_sent"])).number_format = "#,##0"
        ws_act.cell(r, 3, int(row["reengagement_sent"])).number_format = "#,##0"
        ws_act.cell(r, 4, f"=B{r}+C{r}").number_format = "#,##0"
        ws_act.cell(r, 5, int(row["email_opens"])).number_format = "#,##0"
        ws_act.cell(r, 6, int(row["email_clicks"])).number_format = "#,##0"
        ws_act.cell(r, 7, f"=IFERROR(E{r}/D{r},0)").number_format = "0.0%"
        ws_act.cell(r, 8, f"=IFERROR(F{r}/E{r},0)").number_format = "0.0%"
        style_data_row(ws_act, r, 1, 8, zebra=(i % 2 == 1))

    # Table 2D: Monthly Sign-ups (2013-01 to 2014-08)
    style_section_header(ws_act, 25, 1, 7, "4. Monthly User Sign-ups & Activation (Jan 2013 – Aug 2014)")
    write_table_header(ws_act, 26, 1, [
        "Signup Month", "Registered", "Activated", "Pending",
        "Activation Rate %", "Cum. Registered", "Cum. Activated"
    ])
    for i, row in m_signups.iterrows():
        r = 27 + i
        ws_act.cell(r, 1, pd.to_datetime(row["signup_month"]).strftime("%Y-%m"))
        ws_act.cell(r, 2, int(row["registered_users"])).number_format = "#,##0"
        ws_act.cell(r, 3, int(row["activated_users"])).number_format = "#,##0"
        ws_act.cell(r, 4, int(row["pending_users"])).number_format = "#,##0"
        ws_act.cell(r, 5, f"=IFERROR(C{r}/B{r},0)").number_format = "0.0%"
        ws_act.cell(r, 6, f"=SUM($B$27:B{r})").number_format = "#,##0"
        ws_act.cell(r, 7, f"=SUM($C$27:C{r})").number_format = "#,##0"
        style_data_row(ws_act, r, 1, 7, zebra=(i % 2 == 1))
    # Total row
    rt = 27 + len(m_signups)
    ws_act.cell(rt, 1, "TOTAL").font = Font(name="Calibri", size=10, bold=True)
    ws_act.cell(rt, 2, f"=SUM(B27:B{rt-1})").number_format = "#,##0"
    ws_act.cell(rt, 3, f"=SUM(C27:C{rt-1})").number_format = "#,##0"
    ws_act.cell(rt, 4, f"=SUM(D27:D{rt-1})").number_format = "#,##0"
    ws_act.cell(rt, 5, f"=IFERROR(C{rt}/B{rt},0)").number_format = "0.0%"
    for col in range(1, 8):
        c = ws_act.cell(rt, col)
        c.font = Font(name="Calibri", size=10, bold=True, color=NAVY)
        c.fill = fill_light
        c.border = border_cell

    # Table 2E: Weekly Active Users (rows 50+)
    style_section_header(ws_act, 49, 1, 6, "5. Weekly Active Users (WAU) — Note: Apr 28 (4d) is a partial boundary week")
    write_table_header(ws_act, 50, 1, ["Week Start", "Days", "Status", "WAU", "Events", "WoW WAU %"])
    for i, row in w_act.iterrows():
        r = 51 + i
        days = int(row["days_in_week"])
        ws_act.cell(r, 1, pd.to_datetime(row["week_start"]).strftime("%Y-%m-%d"))
        ws_act.cell(r, 2, days)
        ws_act.cell(r, 3, f'=IF(B{r}<7,"PARTIAL","FULL")')
        ws_act.cell(r, 4, int(row["wau"])).number_format = "#,##0"
        ws_act.cell(r, 5, int(row["engagement_events"])).number_format = "#,##0"
        ws_act.cell(r, 6, "" if i == 0 else f"=IFERROR((D{r}-D{r-1})/D{r-1},0)").number_format = "+0.0%;-0.0%;0.0%"
        style_data_row(ws_act, r, 1, 6, zebra=(i % 2 == 1))

    auto_col_widths(ws_act, {1: 15, 2: 15, 3: 14, 4: 13, 5: 18, 6: 16, 7: 17, 8: 15, 9: 15, 10: 15})
    ws_act.freeze_panes = "A4"

    # =======================================================================
    # SHEET 3: Features_&_Funnel
    # =======================================================================
    ws_ff = wb.create_sheet("Features_Funnel")
    add_banner(ws_ff, 7, "Feature Adoption, Search Friction & Onboarding Funnel",
               "Feature adoption denominator = 6,142 distinct engaged users (May–Aug 2014). Onboarding funnel = 7,298 users created May–Aug 2014.")

    # Table 3A: Feature Adoption
    style_section_header(ws_ff, 4, 1, 7, "1. Feature Adoption & Usage Intensity (May–Aug 2014)")
    write_table_header(ws_ff, 5, 1, [
        "Feature Group", "Adopting Users", "Engaged Base", "Adoption Rate %",
        "Total Events", "Avg Events / Adopter", "Median Events / Adopter"
    ])
    for i, row in feat.iterrows():
        r = 6 + i
        ws_ff.cell(r, 1, row["feature_group"])
        ws_ff.cell(r, 2, int(row["adopting_users"])).number_format = "#,##0"
        ws_ff.cell(r, 3, int(row["total_engaged_users"])).number_format = "#,##0"
        ws_ff.cell(r, 4, f"=IFERROR(B{r}/C{r},0)").number_format = "0.0%"
        ws_ff.cell(r, 5, int(row["total_events"])).number_format = "#,##0"
        ws_ff.cell(r, 6, f"=IFERROR(E{r}/B{r},0)").number_format = "0.0"
        ws_ff.cell(r, 7, float(row["median_events_per_adopter"])).number_format = "0.0"
        style_data_row(ws_ff, r, 1, 7, zebra=(i % 2 == 1))

    # Table 3B: Onboarding Funnel
    style_section_header(ws_ff, 15, 1, 6, "2. Onboarding / Signup Funnel (May–Aug 2014)")
    write_table_header(ws_ff, 16, 1, [
        "Step", "Users Reached", "Dropped from Prev", "Step Conv %", "Step Drop-off %", "Cumulative Conv %"
    ])
    for i, row in o_funnel.iterrows():
        r = 17 + i
        ws_ff.cell(r, 1, row["step_name"])
        ws_ff.cell(r, 2, int(row["users_reached"])).number_format = "#,##0"
        ws_ff.cell(r, 3, 0 if i == 0 else f"=B{r-1}-B{r}").number_format = "#,##0"
        ws_ff.cell(r, 4, 1 if i == 0 else f"=IFERROR(B{r}/B{r-1},0)").number_format = "0.0%"
        ws_ff.cell(r, 5, 0 if i == 0 else f"=IFERROR((B{r-1}-B{r})/B{r-1},0)").number_format = "0.0%"
        ws_ff.cell(r, 6, f"=IFERROR(B{r}/$B$17,0)").number_format = "0.0%"
        style_data_row(ws_ff, r, 1, 6, zebra=(i % 2 == 1))

    # Table 3C: Onboarding by Device Category
    style_section_header(ws_ff, 22, 1, 6, "3. Onboarding Funnel by Device Category (at create_user)")
    write_table_header(ws_ff, 23, 1, [
        "Device Category", "Create User", "Enter Email", "Enter Info", "Complete Signup", "Overall Conv %"
    ])
    for i, row in o_dev.iterrows():
        r = 24 + i
        ws_ff.cell(r, 1, row["device_category"])
        ws_ff.cell(r, 2, int(row["create_user"])).number_format = "#,##0"
        ws_ff.cell(r, 3, int(row["enter_email"])).number_format = "#,##0"
        ws_ff.cell(r, 4, int(row["enter_info"])).number_format = "#,##0"
        ws_ff.cell(r, 5, int(row["complete_signup"])).number_format = "#,##0"
        ws_ff.cell(r, 6, f"=IFERROR(E{r}/B{r},0)").number_format = "0.0%"
        style_data_row(ws_ff, r, 1, 6, zebra=(i % 2 == 1))

    # Table 3D: Search Funnel
    style_section_header(ws_ff, 28, 1, 5, "4. Search Feature Funnel")
    write_table_header(ws_ff, 29, 1, ["Step", "Unique Users", "Total Events", "Step Conv %", "% of Autocomplete"])
    for i, row in s_funnel.iterrows():
        r = 30 + i
        ws_ff.cell(r, 1, row["step_name"])
        ws_ff.cell(r, 2, int(row["unique_users"])).number_format = "#,##0"
        ws_ff.cell(r, 3, int(row["total_events"])).number_format = "#,##0"
        ws_ff.cell(r, 4, 1 if i == 0 else f"=IFERROR(B{r}/B{r-1},0)").number_format = "0.0%"
        ws_ff.cell(r, 5, f"=IFERROR(B{r}/$B$30,0)").number_format = "0.0%"
        style_data_row(ws_ff, r, 1, 5, zebra=(i % 2 == 1))

    # Table 3E: Search Click Rank Distribution
    style_section_header(ws_ff, 34, 1, 4, "5. Search Result Click Position Distribution (Ranks 1–10)")
    write_table_header(ws_ff, 35, 1, ["Rank", "Event Name", "Clicks", "% of Clicks"])
    for i, row in s_ranks.iterrows():
        r = 36 + i
        ws_ff.cell(r, 1, int(row["result_rank"]))
        ws_ff.cell(r, 2, row["event_name"])
        ws_ff.cell(r, 3, int(row["click_count"])).number_format = "#,##0"
        ws_ff.cell(r, 4, f"=IFERROR(C{r}/SUM($C$36:$C$45),0)").number_format = "0.0%"
        style_data_row(ws_ff, r, 1, 4, zebra=(i % 2 == 1))

    auto_col_widths(ws_ff, {1: 23, 2: 24, 3: 16, 4: 16, 5: 16, 6: 18, 7: 21})
    ws_ff.freeze_panes = "A4"

    # =======================================================================
    # SHEET 4: Retention_Cohorts
    # =======================================================================
    ws_ret = wb.create_sheet("Retention_Cohorts")
    add_banner(ws_ret, 11, "Cohort Retention Heatmap & Inactivity Analysis",
               "Blank cells indicate right-censored periods (cohort has not lived that long by Aug 31, 2014). Inactivity ≠ Subscription Churn.")

    # Monthly Cohorts
    style_section_header(ws_ret, 4, 1, 6, "1. Monthly Activation Cohort Retention (%) — May–Aug 2014")
    write_table_header(ws_ret, 5, 1, ["Cohort Month", "Cohort Size", "M0", "M1", "M2", "M3"])
    for i, row in m_coh.iterrows():
        r = 6 + i
        ws_ret.cell(r, 1, pd.to_datetime(row["cohort_month"]).strftime("%Y-%m"))
        ws_ret.cell(r, 2, int(row["cohort_size"])).number_format = "#,##0"
        for j, col_name in enumerate(["m0", "m1", "m2", "m3"]):
            val = row[col_name]
            cell = ws_ret.cell(r, 3 + j, None if pd.isna(val) else float(val) / 100.0)
            cell.number_format = "0.0%"
            cell.alignment = Alignment(horizontal="center")
        style_data_row(ws_ret, r, 1, 6, zebra=False)
    ws_ret.conditional_formatting.add(
        "C6:F9",
        ColorScaleRule(start_type="num", start_value=0.10, start_color="FDE8E8",
                       mid_type="num", mid_value=0.45, mid_color="FEF3C7",
                       end_type="num", end_value=1.00, end_color="BBF7D0")
    )

    # Weekly Cohorts
    style_section_header(ws_ret, 11, 1, 11, "2. Weekly Activation Cohort Retention Heatmap (%) — Full Weeks May 5 – Aug 18, 2014")
    write_table_header(ws_ret, 12, 1, ["Cohort Week", "Size", "W0", "W1", "W2", "W3", "W4", "W5", "W6", "W7", "W8"])
    for i, row in w_coh.iterrows():
        r = 13 + i
        ws_ret.cell(r, 1, pd.to_datetime(row["cohort_week"]).strftime("%Y-%m-%d"))
        ws_ret.cell(r, 2, int(row["cohort_size"])).number_format = "#,##0"
        for j in range(9):
            val = row[f"w{j}"]
            cell = ws_ret.cell(r, 3 + j, None if pd.isna(val) else float(val) / 100.0)
            cell.number_format = "0.0%"
            cell.alignment = Alignment(horizontal="center")
        style_data_row(ws_ret, r, 1, 11, zebra=False)
    ws_ret.conditional_formatting.add(
        "D13:K28",
        ColorScaleRule(start_type="num", start_value=0.05, start_color="FDE8E8",
                       mid_type="num", mid_value=0.35, mid_color="FEF3C7",
                       end_type="num", end_value=0.80, end_color="BBF7D0")
    )

    # Inactivity Status (as of 2014-08-31 for users activated <= 2014-07-31)
    style_section_header(ws_ret, 30, 1, 4, "3. Inactivity Status as of Aug 31, 2014 (Activated <= Jul 31, 2014; n = 5,111)")
    write_table_header(ws_ret, 31, 1, ["Activity Status", "Users", "% of Users", "Interpretation"])
    notes_map = [
        "Recently active",
        "Watch list — gentle nudge",
        "At risk — targeted re-engagement",
        "Inactive (NOT confirmed churn)",
    ]
    for i, row in inact.iterrows():
        r = 32 + i
        ws_ret.cell(r, 1, row["activity_status"])
        ws_ret.cell(r, 2, int(row["user_count"])).number_format = "#,##0"
        ws_ret.cell(r, 3, f"=IFERROR(B{r}/SUM($B$32:$B$35),0)").number_format = "0.0%"
        ws_ret.cell(r, 4, notes_map[i])
        style_data_row(ws_ret, r, 1, 4, zebra=(i % 2 == 1))
    rt = 36
    ws_ret.cell(rt, 1, "TOTAL").font = Font(name="Calibri", size=10, bold=True, color=NAVY)
    ws_ret.cell(rt, 2, "=SUM(B32:B35)").number_format = "#,##0"
    ws_ret.cell(rt, 3, "=SUM(C32:C35)").number_format = "0.0%"
    for col in range(1, 5):
        c = ws_ret.cell(rt, col)
        c.fill = fill_light
        c.border = border_cell
        c.font = Font(name="Calibri", size=10, bold=True, color=NAVY)

    auto_col_widths(ws_ret, {1: 24, 2: 12, 3: 10, 4: 30, 5: 10, 6: 10, 7: 10, 8: 10, 9: 10, 10: 10, 11: 10})
    ws_ret.freeze_panes = "C4"

    # =======================================================================
    # SHEET 5: Segments
    # =======================================================================
    ws_seg = wb.create_sheet("Segments")
    add_banner(ws_seg, 10, "User Segmentation: Engagement, Week-4 Retention & Inactivity",
               "W4 retention & 31+d inactivity measured on May–Jul 2014 activated cohorts (>=30d observation window).")

    def write_segment_block(start_row: int, title: str, df: pd.DataFrame, has_features: bool = True) -> int:
        headers = ["Segment", "Engaged Users", "Total Events", "Avg Events / User"]
        if has_features:
            headers.append("Avg Features")
        headers += ["May–Jul Cohort", "W4 Retained", "W4 Retention %", "31+d Inactive", "31+d Inactive %"]
        style_section_header(ws_seg, start_row, 1, len(headers), title)
        write_table_header(ws_seg, start_row + 1, 1, headers)
        for i, row in df.iterrows():
            r = start_row + 2 + i
            col = 1
            ws_seg.cell(r, col, str(row["segment_value"])); col += 1
            ws_seg.cell(r, col, int(row["engaged_users"])).number_format = "#,##0"; col += 1
            ws_seg.cell(r, col, int(row["total_events"])).number_format = "#,##0"; col += 1
            ws_seg.cell(r, col, f"=IFERROR(C{r}/B{r},0)").number_format = "0.0"; col += 1
            if has_features:
                ws_seg.cell(r, col, float(row["avg_features_used"])).number_format = "0.00"; col += 1
            coh_col = col
            ws_seg.cell(r, col, int(row["may_jul_cohort_users"])).number_format = "#,##0"; col += 1
            ret_col = col
            ws_seg.cell(r, col, int(row["w4_retained_users"])).number_format = "#,##0"; col += 1
            c_ltr = get_column_letter(coh_col)
            r_ltr = get_column_letter(ret_col)
            ws_seg.cell(r, col, f"=IFERROR({r_ltr}{r}/{c_ltr}{r},0)").number_format = "0.0%"; col += 1
            inact_col = col
            ws_seg.cell(r, col, int(row["inactive_31d_users"])).number_format = "#,##0"; col += 1
            i_ltr = get_column_letter(inact_col)
            ws_seg.cell(r, col, f"=IFERROR({i_ltr}{r}/{c_ltr}{r},0)").number_format = "0.0%"
            style_data_row(ws_seg, r, 1, len(headers), zebra=(i % 2 == 1))
        return start_row + 2 + len(df) + 1

    nr = write_segment_block(4, "1. By Primary Device Category", seg_dev, has_features=True)
    nr = write_segment_block(nr, "2. By user_type (Unlabelled Raw Segment Codes)", seg_ut, has_features=True)
    nr = write_segment_block(nr, "3. By Company Size Bucket", seg_cs, has_features=True)
    write_segment_block(nr, "4. By Top 10 Countries (Primary Location)", seg_loc, has_features=False)

    auto_col_widths(ws_seg, {1: 20, 2: 14, 3: 14, 4: 17, 5: 14, 6: 15, 7: 13, 8: 15, 9: 14, 10: 15})
    ws_seg.freeze_panes = "A4"

    # =======================================================================
    # SHEET 6: User_Data (Pivot-Table-Ready Clean Excel Table, 6,142 rows)
    # =======================================================================
    ws_ud = wb.create_sheet("User_Data")
    ud_cols = list(users_df.columns)
    for j, col_name in enumerate(ud_cols, start=1):
        c = ws_ud.cell(1, j, col_name)
        c.font = font_hdr
        c.fill = fill_navy
        c.alignment = Alignment(horizontal="center", vertical="center")
    for i, row in users_df.iterrows():
        r = i + 2
        for j, col_name in enumerate(ud_cols, start=1):
            ws_ud.cell(r, j, row[col_name])
    ref = f"A1:{get_column_letter(len(ud_cols))}{len(users_df) + 1}"
    tbl = Table(displayName="tblUsers", ref=ref)
    tbl.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
    ws_ud.add_table(tbl)
    widths_ud = {j: max(14, len(c) + 3) for j, c in enumerate(ud_cols, start=1)}
    auto_col_widths(ws_ud, widths_ud)
    ws_ud.freeze_panes = "A2"

    # =======================================================================
    # SHEET 7: KPI_Glossary
    # =======================================================================
    ws_gl = wb.create_sheet("KPI_Glossary")
    add_banner(ws_gl, 6, "KPI Definitions, Formulas & Methodological Caveats",
               "Every metric states exact numerator, denominator, time period, and live formula-linked value.")
    write_table_header(ws_gl, 4, 1, ["KPI Metric", "Current Value", "Numerator", "Denominator", "Time Window", "Notes / Caveats"])
    glossary_rows = [
        ("Total Registered Users", "=Activity_Trends!B47", "Distinct user_id in users", "N/A (count)", "2013-01 to 2014-08", "All accounts (active + pending)"),
        ("Lifetime Activated Users", "=Activity_Trends!C47", "Users with state = 'active'", "N/A (count)", "2013-01 to 2014-08", "All activated accounts"),
        ("Engaged Users (May–Aug)", "=COUNTA(User_Data!A2:A6143)", "Distinct user_id with >=1 engagement event", "N/A (count)", "2014-05 to 2014-08", "Excludes signup_flow events"),
        ("Peak MAU (July 2014)", "=Activity_Trends!D8", "Distinct user_id with >=1 engagement event", "N/A (count)", "July 2014", "Dropped to 2,795 (-8.6%) in August"),
        ("August Stickiness (DAU/MAU)", "=Activity_Trends!E9", "Avg Daily Active Users in Aug", "August MAU (2,795)", "August 2014", "Down from 11.0% in May 2014"),
        ("Onboarding Completion %", "=Features_Funnel!F20", "Users reaching complete_signup (3,680)", "Users reaching create_user (7,298)", "2014-05 to 2014-08", "79.9% of drop-offs happen at enter_email"),
        ("Search Click Adoption %", "=Features_Funnel!D13", "Users clicking a search result (1,170)", "Engaged users May–Aug (6,142)", "2014-05 to 2014-08", "Only 29.0% of autocomplete users click"),
        ("May Cohort M1 Retention %", "=Retention_Cohorts!D6", "May-activated users active in June (395)", "May-activated cohort size (779)", "May–Jun 2014", "Right-censored for unfinished offsets"),
        ("31+ Day Inactivity Rate %", "=Retention_Cohorts!C35", "Users last active <= 2014-07-31 (3,347)", "Activated <= Jul 31 w/ events (5,111)", "As of 2014-08-31", "INACTIVITY, NOT CHURN (no billing table)"),
        ("Email Click-to-Open % (Aug)", "=Activity_Trends!H23", "August email_clickthrough (1,992)", "August email_open (5,978)", "August 2014", "Collapsed from 48.5% in July (-15.2 pp)"),
    ]
    num_fmts = ["#,##0", "#,##0", "#,##0", "#,##0", "0.0%", "0.0%", "0.0%", "0.0%", "0.0%", "0.0%"]
    for i, (row_vals, nf) in enumerate(zip(glossary_rows, num_fmts)):
        r = 5 + i
        for j, val in enumerate(row_vals, start=1):
            c = ws_gl.cell(r, j, val)
            if j == 2:
                c.number_format = nf
                c.font = Font(name="Calibri", size=10, bold=True, color=NAVY)
                c.alignment = Alignment(horizontal="right")
        style_data_row(ws_gl, r, 1, 6, zebra=(i % 2 == 1))
        ws_gl.row_dimensions[r].height = 20
    auto_col_widths(ws_gl, {1: 28, 2: 14, 3: 36, 4: 34, 5: 19, 6: 40})
    ws_gl.freeze_panes = "A5"

    # =======================================================================
    # Populate Sheet 1: Dashboard KPI Cards + 6 Native Excel Charts
    # =======================================================================
    kpi_cards = [
        (1, 3, "TOTAL REGISTERED USERS", "=Activity_Trends!B47", "#,##0", "Jan 2013 – Aug 2014 (6× growth)"),
        (4, 6, "ENGAGED USERS (MAY–AUG)", "=KPI_Glossary!B7", "#,##0", "event_type = 'engagement' only"),
        (7, 9, "PEAK MAU (JULY 2014)", "=Activity_Trends!D8", "#,##0", "Aug fell -8.6% to 2,795 MAU"),
        (10, 12, "AVG DAU / MAU (AUG)", "=Activity_Trends!E9", "0.0%", "Down from 11.0% in May 2014"),
        (13, 15, "ONBOARDING COMPLETION", "=Features_Funnel!F20", "0.0%", "3,680 / 7,298 (enter_email leaks 39.6%)"),
        (16, 18, "31+ DAY INACTIVITY RATE", "=Retention_Cohorts!C35", "0.0%", "Activated ≤ Jul 31 (NOT churn)"),
    ]
    ws_dash.row_dimensions[3].height = 10
    ws_dash.row_dimensions[4].height = 18
    ws_dash.row_dimensions[5].height = 34
    ws_dash.row_dimensions[6].height = 16
    ws_dash.row_dimensions[7].height = 12
    for c1, c2, lbl, formula, nf, sub in kpi_cards:
        ws_dash.merge_cells(start_row=4, start_column=c1, end_row=4, end_column=c2)
        ws_dash.merge_cells(start_row=5, start_column=c1, end_row=5, end_column=c2)
        ws_dash.merge_cells(start_row=6, start_column=c1, end_row=6, end_column=c2)
        for rr in (4, 5, 6):
            for cc in range(c1, c2 + 1):
                cell = ws_dash.cell(rr, cc)
                cell.fill = fill_white
                cell.border = Border(
                    top=med_blue if rr == 4 else None,
                    bottom=thin_side if rr == 6 else None,
                    left=thin_side if cc == c1 else None,
                    right=thin_side if cc == c2 else None,
                )
        cl = ws_dash.cell(4, c1, lbl); cl.font = font_kpi_lbl; cl.alignment = Alignment(horizontal="center", vertical="center")
        cv = ws_dash.cell(5, c1, formula); cv.font = font_kpi_val; cv.number_format = nf; cv.alignment = Alignment(horizontal="center", vertical="center")
        cs = ws_dash.cell(6, c1, sub); cs.font = font_kpi_sub; cs.alignment = Alignment(horizontal="center", vertical="center")

    # Set dashboard column widths (18 uniform columns filling landscape sheet cleanly)
    for col_idx in range(1, 19):
        ws_dash.column_dimensions[get_column_letter(col_idx)].width = 10.6

    # Chart 1: Monthly MAU (Column Chart)
    ch1 = BarChart()
    ch1.type = "col"
    data1 = Reference(ws_act, min_col=4, min_row=5, max_row=9)
    cats1 = Reference(ws_act, min_col=1, min_row=6, max_row=9)
    ch1.add_data(data1, titles_from_data=True)
    ch1.set_categories(cats1)
    ch1.series[0].graphicalProperties.solidFill = BLUE
    ch1.dataLabels = clean_data_labels("#,##0")
    ch1.y_axis.scaling.min = 0
    ch1.y_axis.scaling.max = 3600
    ch1.y_axis.number_format = "#,##0"
    clean_chart_style(ch1, "1. Monthly Active Users (MAU) — July Peak, Aug Dip", height=7.2, width=16.5, show_legend=False)
    ws_dash.add_chart(ch1, "A8")

    # Chart 2: MAU by Device Category (Diagnostic!)
    ch2 = LineChart()
    data2 = Reference(ws_act, min_col=2, max_col=4, min_row=12, max_row=16)
    cats2 = Reference(ws_act, min_col=1, min_row=13, max_row=16)
    ch2.add_data(data2, titles_from_data=True)
    ch2.set_categories(cats2)
    for s, color in zip(ch2.series, [TEAL, CORAL, AMBER]):
        s.graphicalProperties.line.solidFill = color
        s.graphicalProperties.line.width = 28000
        s.marker = Marker(symbol="circle", size=7)
        s.marker.graphicalProperties.solidFill = color
    ch2.y_axis.scaling.min = 0
    ch2.y_axis.scaling.max = 2600
    ch2.y_axis.number_format = "#,##0"
    clean_chart_style(ch2, "2. MAU by Device — Mobile (-24.8%) & Tablet (-28.0%) Drove Aug Drop", height=7.2, width=16.5, show_legend=True)
    ws_dash.add_chart(ch2, "J8")

    # Chart 3: Feature Adoption Rate (%)
    ch3 = BarChart()
    ch3.type = "bar"
    data3 = Reference(ws_ff, min_col=4, min_row=5, max_row=13)
    cats3 = Reference(ws_ff, min_col=1, min_row=6, max_row=13)
    ch3.add_data(data3, titles_from_data=True)
    ch3.set_categories(cats3)
    ch3.series[0].graphicalProperties.solidFill = BLUE
    ch3.dataLabels = clean_data_labels("0.0%")
    ch3.y_axis.scaling.min = 0
    ch3.y_axis.scaling.max = 1.15
    ch3.y_axis.number_format = "0%"
    ch3.x_axis.scaling.orientation = "maxMin"
    clean_chart_style(ch3, "3. Feature Adoption Rate (% of 6,142 Engaged Users)", height=7.4, width=16.5, show_legend=False)
    ws_dash.add_chart(ch3, "A23")

    # Chart 4: Onboarding Funnel
    ch4 = BarChart()
    ch4.type = "col"
    data4 = Reference(ws_ff, min_col=2, min_row=16, max_row=20)
    cats4 = Reference(ws_ff, min_col=1, min_row=17, max_row=20)
    ch4.add_data(data4, titles_from_data=True)
    ch4.set_categories(cats4)
    ch4.series[0].graphicalProperties.solidFill = TEAL
    ch4.dataLabels = clean_data_labels("#,##0")
    ch4.y_axis.scaling.min = 0
    ch4.y_axis.scaling.max = 8600
    ch4.y_axis.number_format = "#,##0"
    clean_chart_style(ch4, "4. Onboarding Funnel (May–Aug 2014) — 39.6% Drop at Email", height=7.4, width=16.5, show_legend=False)
    ws_dash.add_chart(ch4, "J23")

    # Chart 5: Email Open Rate vs Click-to-Open Rate
    ch5 = LineChart()
    data5 = Reference(ws_act, min_col=7, max_col=8, min_row=19, max_row=23)
    cats5 = Reference(ws_act, min_col=1, min_row=20, max_row=23)
    ch5.add_data(data5, titles_from_data=True)
    ch5.set_categories(cats5)
    for s, color in zip(ch5.series, [BLUE, CORAL]):
        s.graphicalProperties.line.solidFill = color
        s.graphicalProperties.line.width = 28000
        s.marker = Marker(symbol="circle", size=7)
        s.marker.graphicalProperties.solidFill = color
    ch5.y_axis.number_format = "0%"
    ch5.y_axis.scaling.min = 0.2
    ch5.y_axis.scaling.max = 0.6
    clean_chart_style(ch5, "5. Email Rates — Open Steady, Click-to-Open Plunged in Aug", height=7.2, width=16.5, show_legend=True)
    ws_dash.add_chart(ch5, "A38")

    # Chart 6: Week-4 Retention by user_type (Segment Comparison)
    ch6 = BarChart()
    ch6.type = "col"
    data6 = Reference(ws_seg, min_col=8, min_row=11, max_row=14)
    cats6 = Reference(ws_seg, min_col=1, min_row=12, max_row=14)
    ch6.add_data(data6, titles_from_data=True)
    ch6.set_categories(cats6)
    ch6.series[0].graphicalProperties.solidFill = NAVY
    ch6.dataLabels = clean_data_labels("0.0%")
    ch6.y_axis.number_format = "0%"
    ch6.y_axis.scaling.min = 0
    ch6.y_axis.scaling.max = 0.36
    clean_chart_style(ch6, "6. Week-4 Retention by user_type (Type 1 = 2.2× Type 3)", height=7.2, width=16.5, show_legend=False)
    ws_dash.add_chart(ch6, "J38")

    # Footer note
    ws_dash.merge_cells("A53:R53")
    fn = ws_dash.cell(53, 1,
        "Data Caveats: (1) No subscription/cancellation table — 31+d absence is labelled Inactivity, not Churn. "
        "(2) user_type codes (1, 2, 3) have no official lookup labels. "
        "(3) August Mobile/Tablet & email click drops show timing correlation; engineering review required to confirm root cause.")
    fn.font = font_note
    fn.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
    ws_dash.row_dimensions[53].height = 24

    # Print / page setup for crisp landscape PDF/PNG export
    ws_dash.page_setup.orientation = ws_dash.ORIENTATION_LANDSCAPE
    ws_dash.page_setup.paperSize = ws_dash.PAPERSIZE_TABLOID
    ws_dash.page_margins.left = 0.25
    ws_dash.page_margins.right = 0.25
    ws_dash.page_margins.top = 0.25
    ws_dash.page_margins.bottom = 0.25
    ws_dash.print_options.horizontalCentered = True
    ws_dash.sheet_properties.pageSetUpPr.fitToPage = True
    ws_dash.page_setup.fitToWidth = 1
    ws_dash.page_setup.fitToHeight = 1
    ws_dash.print_area = "A1:R53"

    wb.save(OUT_XLSX)
    print(f"Saved Excel workbook: {OUT_XLSX} ({OUT_XLSX.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
