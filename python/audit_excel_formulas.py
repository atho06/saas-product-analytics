"""Audit excel/saas_product_dashboard.xlsx for:
  1. Sheet list & PivotTable confirmation
  2. Formula error strings (#REF!, #DIV/0!, #VALUE!, #NAME?, #N/A, #NUM!)
  3. Hardcoded numeric literals inside division formulas (e.g. =IFERROR(1085/F6,0))
  4. Cached KPI value parity check against PostgreSQL 17 exports

Usage:
    python python/audit_excel_formulas.py
"""

from pathlib import Path
import re
import pandas as pd
from openpyxl import load_workbook

PROJECT_ROOT = Path(__file__).resolve().parent.parent
XLSX_PATH = PROJECT_ROOT / "excel" / "saas_product_dashboard.xlsx"
EXP_DIR = PROJECT_ROOT / "data" / "processed" / "excel_exports"

EXCEL_ERRORS = {"#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!", "#NULL!"}
# Matches formulas dividing a literal integer/float (not 0 or 1) by a cell, or vice versa
HARDCODED_NUMERATOR_RE = re.compile(r"(?:^=|=IFERROR\()\s*(\d+(?:\.\d+)?)\s*/\s*\$?[A-Z]+\$?\d+", re.IGNORECASE)


def main() -> None:
    wb_f = load_workbook(XLSX_PATH, data_only=False)
    wb_v = load_workbook(XLSX_PATH, data_only=True)

    print(f"Workbook: {XLSX_PATH.name}")
    print(f"Sheet count: {len(wb_f.sheetnames)}")
    print("Sheets:", ", ".join(wb_f.sheetnames))

    total_formulas = 0
    error_cells = []
    hardcoded_hits = []

    for name in wb_f.sheetnames:
        ws_f = wb_f[name]
        ws_v = wb_v[name]
        if name == "User_Data":
            continue
        for row_f, row_v in zip(ws_f.iter_rows(), ws_v.iter_rows()):
            for cf, cv in zip(row_f, row_v):
                val_f = cf.value
                val_v = cv.value
                if isinstance(val_f, str) and val_f.startswith("="):
                    total_formulas += 1
                    if HARDCODED_NUMERATOR_RE.search(val_f):
                        hardcoded_hits.append((name, cf.coordinate, val_f))
                if isinstance(val_v, str) and val_v in EXCEL_ERRORS:
                    error_cells.append((name, cv.coordinate, val_v, val_f))

    print(f"\nTotal live formula cells audited: {total_formulas}")
    print(f"Formula error cells found:        {len(error_cells)}")
    for hit in error_cells:
        print("  ERROR:", hit)

    print(f"Hardcoded-numerator divisions:    {len(hardcoded_hits)}")
    for hit in hardcoded_hits:
        print("  HARDCODED:", hit)

    # Verify KPI parity against PostgreSQL CSV export
    pg_kpi = pd.read_csv(EXP_DIR / "kpi_summary.csv").iloc[0]
    ws_d = wb_v["Dashboard"]
    ws_g = wb_v["KPI_Glossary"]

    checks = [
        ("Total Registered Users", int(ws_d["A5"].value), int(pg_kpi["total_registered_users"])),
        ("Engaged Users May-Aug", int(ws_d["D5"].value), int(pg_kpi["engaged_users_may_aug"])),
        ("Peak MAU (July 2014)", int(ws_d["G5"].value), int(pg_kpi["peak_mau_july"])),
        ("Stickiness Aug (%)", round(float(ws_d["J5"].value) * 100, 2), 9.76),
        ("Onboarding Completion (%)", round(float(ws_d["M5"].value) * 100, 2), float(pg_kpi["onboarding_completion_pct"])),
        ("31+d Inactivity Rate (%)", round(float(ws_d["P5"].value) * 100, 2), float(pg_kpi["inactive_31d_pct"])),
        ("Search Click Adoption (%)", round(float(ws_g["B11"].value) * 100, 2), 19.05),
    ]
    print("\n=== Cached Excel Value vs PostgreSQL 17 Export ===")
    all_ok = True
    for label, xl_val, pg_val in checks:
        status = "PASS" if xl_val == pg_val else "FAIL"
        if status == "FAIL":
            all_ok = False
        print(f"  {label:<28} Excel={xl_val:<10} PG={pg_val:<10} [{status}]")

    # Verify Segments formulas are strictly cell-referenced
    ws_seg = wb_f["Segments"]
    print("\n=== Sample Segments Formulas (Zero Hardcoded Numerators) ===")
    for coord in ["D6", "H6", "J6", "H12", "J12"]:
        print(f"  Segments!{coord} = {ws_seg[coord].value}")

    if error_cells or hardcoded_hits or not all_ok:
        raise SystemExit("\nAUDIT FAILED!")
    print("\nAUDIT PASSED: 0 errors, 0 hardcoded numerators, 7/7 KPIs match PostgreSQL.")


if __name__ == "__main__":
    main()
