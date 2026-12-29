# SaaS Product Usage & Retention Analytics

End-to-end product analytics portfolio project investigating **user sign-ups, activation, onboarding drop-off, feature engagement, cohort retention, segmentation, and inactivity** on the **Yammer** event-level SaaS dataset using **PostgreSQL 17**, **Python (pandas)**, and **Microsoft Excel**.

![Executive Dashboard](reports/dashboard.png)

---

## Key Headline Findings
1. **August Engagement Pullback Isolated to Mobile & Tablet:** Total MAU peaked at **3,058** in July 2014 and dropped **`-8.6%`** to **2,795** in August (`Avg DAU -14.8%`). **Desktop held steady (`-1.4%`)**, whereas **Mobile (`-24.8%`)** and **Tablet (`-28.0%`)** plunged sharply.
2. **Email Click-to-Open Rate Collapsed `-15.2 pp` in August:** Open rate stayed steady (`33.3% → 34.1%`), yet **Click-to-Open Rate fell from `48.5%` to `33.3%`** (`-26.8%` clicks)—a timing correlation warranting an immediate mobile deep-link/email CTA engineering audit.
3. **Onboarding Leaks 79.9% of Dropouts at `enter_email`:** Overall signup completion is **`50.4%`** (`3,680 / 7,298`). Step 1→2 (`create_user → enter_email`) loses **`2,891` users (`39.6%`)** uniformly across Desktop, Mobile, and Tablet.
4. **Search Shows Funnel & Ranking Friction:** Core social features achieve **`80%–97%`** adoption, but only **`19.0%`** of engaged users click a search result (`29.0%` of autocomplete users). Result #1 receives fewer clicks (`14.5%`) than Result #2 (`15.3%`), with **`45.7%`** landing on Ranks #5–#10.
5. **Large Retention Gap by `user_type` & Device:** **`user_type = 1`** retains **`30.1%`** at Week 4 (`117.5` avg events/user) vs. **`13.7%`** for `user_type = 3` (`19.1` avg events/user). Desktop (`20.3%` W4) outperforms Mobile (`15.6%`) and Tablet (`14.9%`).
6. **Inactivity ≠ Churn:** As of Aug 31, 2014, **`65.5%`** (`3,347 / 5,111`) of users activated `≤ Jul 31` had been inactive for `31+ days`. Without a subscription/cancellation table, this is strictly reported as **inactivity**, never churn.

Read the full analysis and prioritized P0–P4 roadmap in [reports/business_insights.md](reports/business_insights.md).

---

## Verified KPI Summary (PostgreSQL 17 ⇄ Excel Exact Match)

| KPI | PostgreSQL 17 | Excel Formula | Period / Definition |
| :--- | ---: | ---: | :--- |
| Total Registered Users | `19,066` | `19,066` | Jan 2013 – Aug 2014 (`49.2%` active) |
| Engaged Users | `6,142` | `6,142` | May – Aug 2014 (`event_type = 'engagement'` only) |
| Peak MAU (July 2014) | `3,058` | `3,058` | Distinct engaged users in July 2014 |
| Stickiness (`Avg DAU / MAU`) | `9.76%` | `9.76%` | August 2014 (down from `11.01%` in May) |
| Onboarding Completion | `50.42%` | `50.42%` | `3,680 / 7,298` (`create_user → complete_signup`) |
| Search Click Adoption | `19.05%` | `19.05%` | `1,170 / 6,142` engaged users |
| 31+ Day Inactivity Rate | `65.49%` | `65.49%` | `3,347 / 5,111` activated `≤ Jul 31, 2014` |

---

## Repository Structure

```text
saas-product-analytics/
├── data/
│   ├── raw/                  # Immutable Yammer CSVs + DATA_DICTIONARY.md
│   └── processed/            # Cleaned CSVs, CLEANING_LOG.md, and excel_exports/
├── sql/
│   ├── 01_database_setup.sql # Normalized PostgreSQL schema, constraints & indexes
│   ├── 02_data_exploration.sql
│   ├── 03_data_quality.sql   # 11 automated PASS/FAIL checks
│   ├── 04_user_activity.sql  # Sign-ups, DAU/WAU/MAU, stickiness
│   ├── 05_feature_usage.sql  # Adoption, search funnel, email KPIs
│   ├── 06_onboarding_funnel.sql
│   ├── 07_retention_analysis.sql  # Right-censored weekly/monthly cohorts & inactivity
│   └── 08_user_segmentation.sql   # Device, user_type, company size, geo & language
├── python/
│   ├── data_cleaning.ipynb        # Executed Phase A notebook with validation assertions
│   ├── load_to_postgres.py        # Bulk COPY loader into PostgreSQL 17
│   ├── run_sql_file.py            # Multi-statement SQL runner
│   ├── export_for_excel.py        # Exports verified SQL KPI tables (20 CSVs)
│   ├── build_excel_dashboard.py   # Builds 7-sheet formula-driven base workbook
│   ├── finalize_excel_dashboard.ps1 # Adds 8th sheet (Interactive_Pivot), audits formulas, exports PNG
│   └── audit_excel_formulas.py    # Audits all 264 formulas, errors, hardcoded literals & KPI parity
├── excel/
│   └── saas_product_dashboard.xlsx  # Final 8-sheet workbook (PivotTables, slicers, live formulas)
├── reports/
│   ├── dashboard.png
│   ├── business_insights.md
│   └── verification/              # Committed PostgreSQL 17 & Excel execution/audit logs
│       ├── 01_postgres_status.log
│       ├── 02_data_quality_check.log
│       ├── 03_excel_validation.log
│       └── 04_formula_audit.log
├── .gitignore
└── README.md
```

---

## Verification Evidence (Included in Repository)
To let reviewers independently verify every PostgreSQL 17 and Excel claim without needing a local database connection, raw execution logs are committed under `reports/verification/`:
- [01_postgres_status.log](reports/verification/01_postgres_status.log) — Live `PostgreSQL 17.12` connection, `saas_analytics` database, and loaded row counts (`users`: `19,066`, `events`: `340,825`, `emails`: `90,389`).
- [02_data_quality_check.log](reports/verification/02_data_quality_check.log) — Live execution of `sql/03_data_quality.sql` (**11 / 11 `PASS`**).
- [03_excel_validation.log](reports/verification/03_excel_validation.log) — Base build, Excel COM PivotTable/Slicer injection, full recalculation, error check (`0 errors`), and PNG export.
- [04_formula_audit.log](reports/verification/04_formula_audit.log) — Automated `openpyxl` audit of all **264 live formulas** (`0` formula errors, `0` hardcoded division numerators, `7 / 7` cached KPI parity vs. PostgreSQL).

---

## Workbook Structure (7-Sheet Base Builder vs. Final 8-Sheet Workbook)
1. **`python/build_excel_dashboard.py`** generates the **7-sheet formula-driven base workbook**: `Dashboard`, `Activity_Trends`, `Features_Funnel`, `Retention_Cohorts`, `Segments`, `User_Data` (`tblUsers`, 6,142 rows), and `KPI_Glossary`. Every percentage, growth rate, and KPI card uses pure cell-reference formulas (no hardcoded numerators).
2. **`python/finalize_excel_dashboard.ps1`** opens that workbook in Microsoft Excel (Windows COM) to add the **8th sheet (`Interactive_Pivot`)** containing **2 native PivotTables + 2 Slicers** backed by `tblUsers`, polishes chart layouts, recalculates all formulas, verifies 0 errors, and exports `reports/dashboard.png`.

---

## How to Reproduce Locally

1. **Install dependencies:** Python 3.12 (`pandas`, `numpy`, `openpyxl`, `psycopg2-binary`, `sqlalchemy`, `python-dotenv`, `pypdfium2`, `pillow`), PostgreSQL 17, and Microsoft Excel (Windows, required for PivotTable/Slicer finalization).
2. **Create `.env`** in the repo root (gitignored):
   ```env
   PGHOST=localhost
   PGPORT=5432
   PGDATABASE=saas_analytics
   PGUSER=postgres
   PGPASSWORD=your_password_here
   ```
3. **Clean data (optional if using committed `data/processed/`):** Run `python/data_cleaning.ipynb`.
4. **Create DB & bulk-load into PostgreSQL 17:**
   ```powershell
   python python/load_to_postgres.py
   ```
5. **Run SQL analysis & quality audit:**
   ```powershell
   python python/run_sql_file.py sql/02_data_exploration.sql
   python python/run_sql_file.py sql/03_data_quality.sql
   python python/run_sql_file.py sql/04_user_activity.sql
   python python/run_sql_file.py sql/05_feature_usage.sql
   python python/run_sql_file.py sql/06_onboarding_funnel.sql
   python python/run_sql_file.py sql/07_retention_analysis.sql
   python python/run_sql_file.py sql/08_user_segmentation.sql
   ```
6. **Export SQL tables, build 7-sheet base workbook, finalize 8-sheet workbook & audit formulas:**
   ```powershell
   python python/export_for_excel.py
   python python/build_excel_dashboard.py
   powershell -ExecutionPolicy Bypass -File python/finalize_excel_dashboard.ps1
   python python/audit_excel_formulas.py
   ```

---

## Data Source & Limitations
- **Source:** Mode Analytics / ThoughtSpot public *Yammer Product Analytics* dataset (mirror: `jkurdys/yammer`).
- **Key caveats:** No billing/cancellation table (`Inactivity ≠ Churn`); events cover **4 months only** (`May–Aug 2014`); `user_type` codes (`1, 2, 3`) lack official labels; no `session_id` or app version; synthetic tutorial characteristics (e.g., activation times tightly clustered at `0.82–2.10 min`). See [data/raw/DATA_DICTIONARY.md](data/raw/DATA_DICTIONARY.md) and [data/processed/CLEANING_LOG.md](data/processed/CLEANING_LOG.md).
