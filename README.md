# SaaS Product Usage & Retention Analytics

Product analytics project analyzing user signups, activation, onboarding drop-off, feature usage, cohort retention, and inactivity on the Yammer event dataset. Built with PostgreSQL 17, Python (pandas), and Excel.

I already did an e-commerce conversion project before this, so I wanted this one to focus on ongoing product usage and retention instead of purchases.

![Dashboard preview](reports/dashboard.png)

## Main findings

- Signups grew roughly 6x between Jan 2013 (332/month) and Aug 2014 (1,990/month), but active usage dipped in August 2014. MAU hit 3,058 in July and dropped to 2,795 in August (-8.6%), while average DAU went from 320.2 to 272.8 (-14.8%).
- The August dip was mostly on mobile and tablet. Desktop MAU stayed almost flat (2,299 to 2,266, -1.4%), while mobile dropped from 1,784 to 1,341 (-24.8%) and tablet from 787 to 567 (-28.0%).
- Email open rates barely moved in August (33.3% in July vs 34.1% in August), but click-to-open rate dropped from 48.5% to 33.3%. That lines up in time with the mobile/tablet drop, though event logs alone cannot prove what caused it.
- Out of 7,298 users who started signup in May-Aug 2014, 3,680 completed it (50.4%). Nearly 80% of dropouts (2,891 users) left between `create_user` and `enter_email`, and completion was almost the same across desktop (50.5%), mobile (50.2%), and tablet (50.5%).
- Core features have high usage (like_message 90.7%, view_inbox 89.5%, send_message 80.1%). Search is much weaker: 65.7% tried autocomplete, 35.5% ran a search, and only 19.0% clicked a result. Result #2 (15.3%) actually got more clicks than result #1 (14.5%), and 45.7% of clicks were on positions 5-10.
- `user_type = 1` retained at 30.1% in Week 4 (117.5 avg events/user) compared to 15.2% for type 2 and 13.7% for type 3. These codes are not labelled in the dataset, so I kept them as raw numbers instead of guessing what they mean.
- As of Aug 31, 2014, 65.5% of users activated by Jul 31 (3,347 / 5,111) had no events for 31+ days. There is no billing or cancellation table in this dataset, so I labelled this as inactivity, not churn.

Full write-up and recommendations: [reports/business_insights.md](reports/business_insights.md)

## Key numbers (PostgreSQL vs Excel)

| Metric | PostgreSQL 17 | Excel | Notes |
| --- | ---: | ---: | --- |
| Total registered users | 19,066 | 19,066 | Jan 2013 - Aug 2014 (49.2% active) |
| Engaged users | 6,142 | 6,142 | May - Aug 2014, engagement events only |
| Peak MAU | 3,058 | 3,058 | July 2014 |
| Stickiness (Aug avg DAU / MAU) | 9.76% | 9.76% | Down from 11.01% in May |
| Onboarding completion | 50.42% | 50.42% | 3,680 / 7,298 users |
| Search click adoption | 19.05% | 19.05% | 1,170 / 6,142 engaged users |
| 31+ day inactivity | 65.49% | 65.49% | 3,347 / 5,111 activated on or before Jul 31 |

## Folder structure

```text
saas-product-analytics/
├── data/
│   ├── raw/                     # original CSVs + data dictionary
│   └── processed/               # cleaned CSVs, cleaning log, excel exports
├── sql/
│   ├── 01_database_setup.sql    # schema, check constraints, indexes
│   ├── 02_data_exploration.sql
│   ├── 03_data_quality.sql      # 11 pass/fail integrity checks
│   ├── 04_user_activity.sql     # signups, DAU/WAU/MAU, stickiness
│   ├── 05_feature_usage.sql     # feature adoption, search funnel, email rates
│   ├── 06_onboarding_funnel.sql
│   ├── 07_retention_analysis.sql
│   └── 08_user_segmentation.sql
├── python/
│   ├── data_cleaning.ipynb
│   ├── load_to_postgres.py      # loads cleaned CSVs via COPY
│   ├── run_sql_file.py          # helper to run multi-query .sql files
│   ├── export_for_excel.py      # exports 20 summary CSVs from postgres
│   ├── build_excel_dashboard.py # builds 7-sheet base workbook
│   ├── finalize_excel_dashboard.ps1 # adds Interactive_Pivot (8th sheet) & exports PNG
│   └── audit_excel_formulas.py  # checks formulas, errors, and KPI parity
├── excel/
│   └── saas_product_dashboard.xlsx
├── reports/
│   ├── dashboard.png
│   ├── business_insights.md
│   └── verification/            # saved logs from postgres + excel checks
├── .gitignore
└── README.md
```

## Saved verification logs

To make the Postgres and Excel checks easy to inspect without setting up the DB first, I saved the raw outputs in `reports/verification/`:

- [01_postgres_status.log](reports/verification/01_postgres_status.log) (PostgreSQL 17.12 version + table row counts)
- [02_data_quality_check.log](reports/verification/02_data_quality_check.log) (`03_data_quality.sql` output, 11/11 PASS)
- [03_excel_validation.log](reports/verification/03_excel_validation.log) (workbook build, Excel recalculation, PNG export)
- [04_formula_audit.log](reports/verification/04_formula_audit.log) (audit of all 264 formulas: 0 errors, 0 hardcoded division numerators, 7/7 KPI match)

## Note on the Excel workbook

`python/build_excel_dashboard.py` creates a 7-sheet base workbook (`Dashboard`, `Activity_Trends`, `Features_Funnel`, `Retention_Cohorts`, `Segments`, `User_Data`, `KPI_Glossary`). Every rate and KPI card references source cells rather than hardcoded numbers.

`python/finalize_excel_dashboard.ps1` then opens it in Microsoft Excel (Windows COM) to add an 8th sheet (`Interactive_Pivot`) with two PivotTables and two slicers tied to `tblUsers`, recalculates all formulas, checks for errors, and exports `reports/dashboard.png`.

## Running it locally

Requirements: Python 3.12 (`pandas`, `numpy`, `openpyxl`, `psycopg2-binary`, `sqlalchemy`, `python-dotenv`, `pypdfium2`, `pillow`), PostgreSQL 17, and Excel on Windows if you want to re-run the PivotTable/slicer script.

1. Add a `.env` file in the repo root (already gitignored):
   ```env
   PGHOST=localhost
   PGPORT=5432
   PGDATABASE=saas_analytics
   PGUSER=postgres
   PGPASSWORD=your_password_here
   ```
2. Optional: re-run `python/data_cleaning.ipynb` (cleaned CSVs are already in `data/processed/`).
3. Load data into PostgreSQL:
   ```powershell
   python python/load_to_postgres.py
   ```
4. Run the SQL scripts:
   ```powershell
   python python/run_sql_file.py sql/02_data_exploration.sql
   python python/run_sql_file.py sql/03_data_quality.sql
   python python/run_sql_file.py sql/04_user_activity.sql
   python python/run_sql_file.py sql/05_feature_usage.sql
   python python/run_sql_file.py sql/06_onboarding_funnel.sql
   python python/run_sql_file.py sql/07_retention_analysis.sql
   python python/run_sql_file.py sql/08_user_segmentation.sql
   ```
5. Rebuild and verify the Excel dashboard:
   ```powershell
   python python/export_for_excel.py
   python python/build_excel_dashboard.py
   powershell -ExecutionPolicy Bypass -File python/finalize_excel_dashboard.ps1
   python python/audit_excel_formulas.py
   ```

## Dataset source & limitations

The data comes from Mode Analytics' public Yammer tutorial dataset (downloaded from the GitHub mirror `jkurdys/yammer`). Main limitations:

- No billing, plan, or cancellation table, so inactive users cannot be called churned customers.
- `users` spans Jan 2013 to Aug 2014, while `events` and `emails` only cover May to Aug 2014.
- `user_type` values `1`, `2`, `3` have no lookup table in the source files.
- No `session_id`, app version, or OS version, so I cannot measure session duration or link the August dip to a specific release.
- It is a synthetic tutorial dataset (for example, every activated user finishes activation between 0.82 and 2.10 minutes, median 1.48 min).
