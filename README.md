# SaaS Product Usage & Retention Analytics

An end-to-end product analytics portfolio project investigating user sign-ups, activation, onboarding drop-off, feature engagement, cohort retention, and inactivity patterns using **PostgreSQL**, **Python (pandas)**, and **Microsoft Excel**.

> **Status:** Phase A — Dataset selected & inspected (`Yammer` event-level SaaS dataset). Cleaning, SQL analysis, Excel dashboard, and business insights in progress.

## Business Questions
1. How many users sign up and activate over time?
2. How many users actually become active (DAU / WAU / MAU & stickiness)?
3. Which product features receive the most and least engagement?
4. Where do users abandon the onboarding/signup flow?
5. How well does the product retain users across weekly cohorts?
6. Which user segments (device, location, language, `user_type`) show the highest and lowest retention?
7. What behaviours are associated with users becoming inactive? *(Note: inactivity ≠ subscription churn.)*
8. What product improvements should the team prioritise based on the evidence?

## Dataset
- **Yammer Product Usage Dataset** (public Mode Analytics tutorial dataset, mirrored from `jkurdys/yammer`).
- Raw tables in `data/raw/`: `yammer_users.csv` (19,066 rows), `yammer_events.csv` (340,832 rows), `yammer_emails.csv` (90,389 rows), `dimension_rollup_periods.csv` (56,002 rows).
- See [data/raw/DATA_DICTIONARY.md](data/raw/DATA_DICTIONARY.md) for full schema, initial quality checks, and limitations.

## Tech Stack
- **PostgreSQL 17** — schema setup, SQL analysis, KPIs, funnels, cohort retention
- **Python 3.12 (`pandas`, `numpy`, `sqlalchemy`, `psycopg2`)** — data inspection, cleaning, and PostgreSQL loading
- **Microsoft Excel** — pivot tables, formulas, KPI summary, and interactive dashboard
- **Git & GitHub** — version control and documentation

## Repository Structure
```text
saas-product-analytics/
├── data/
│   ├── raw/                  # Immutable source CSVs + DATA_DICTIONARY.md
│   └── processed/            # Cleaned datasets exported for PostgreSQL & Excel
├── sql/                      # Numbered PostgreSQL scripts (01–08)
├── python/                   # Data cleaning & DB loading notebook
├── excel/                    # Interactive Excel dashboard
├── reports/                  # Dashboard screenshots & business insights report
├── .gitignore
└── README.md
```
