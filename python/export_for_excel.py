"""Export verified PostgreSQL query results to data/processed/excel_exports/ for Excel.

Every table feeding the Excel dashboard comes directly from PostgreSQL 17 so numbers
stay 100% reproducible and auditable.

Usage:
    python python/export_for_excel.py
"""

from pathlib import Path
import os
import pandas as pd
import psycopg2
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

OUT_DIR = PROJECT_ROOT / "data" / "processed" / "excel_exports"
OUT_DIR.mkdir(parents=True, exist_ok=True)

QUERIES = {
    "kpi_summary": """
        SELECT
            (SELECT COUNT(*) FROM users) AS total_registered_users,
            (SELECT COUNT(*) FROM users WHERE state = 'active') AS lifetime_activated_users,
            (SELECT COUNT(*) FROM users WHERE created_at >= '2014-05-01') AS signups_may_aug,
            (SELECT COUNT(*) FROM users WHERE created_at >= '2014-05-01' AND state = 'active') AS activated_may_aug,
            (SELECT COUNT(DISTINCT user_id) FROM events WHERE event_type = 'engagement') AS engaged_users_may_aug,
            (SELECT COUNT(*) FROM events WHERE event_type = 'engagement') AS engagement_events_may_aug,
            (SELECT ROUND(AVG(dau), 1) FROM (
                SELECT occurred_at::DATE, COUNT(DISTINCT user_id) AS dau
                FROM events WHERE event_type = 'engagement' GROUP BY 1
            ) d) AS avg_dau_may_aug,
            (SELECT COUNT(DISTINCT user_id) FROM events WHERE event_type = 'engagement' AND occurred_at >= '2014-07-01' AND occurred_at < '2014-08-01') AS peak_mau_july,
            (SELECT COUNT(DISTINCT user_id) FROM events WHERE event_type = 'engagement' AND occurred_at >= '2014-08-01' AND occurred_at < '2014-09-01') AS mau_august,
            (SELECT ROUND(100.0 * COUNT(DISTINCT user_id) FILTER (WHERE event_name = 'complete_signup')
                    / NULLIF(COUNT(DISTINCT user_id) FILTER (WHERE event_name = 'create_user'), 0), 2)
             FROM events WHERE event_type = 'signup_flow') AS onboarding_completion_pct,
            (SELECT ROUND(100.0 * COUNT(*) FILTER (WHERE days_since_last > 30) / COUNT(*), 2)
             FROM (
                 SELECT u.user_id, (DATE '2014-08-31' - MAX(e.occurred_at)::DATE) AS days_since_last
                 FROM users u JOIN events e ON u.user_id = e.user_id AND e.event_type = 'engagement'
                 WHERE u.state = 'active' AND u.activated_at < '2014-08-01'
                 GROUP BY u.user_id
             ) t) AS inactive_31d_pct;
    """,
    "monthly_signups": """
        SELECT
            DATE_TRUNC('month', created_at)::DATE AS signup_month,
            COUNT(*) AS registered_users,
            SUM(CASE WHEN state = 'active' THEN 1 ELSE 0 END) AS activated_users,
            SUM(CASE WHEN state = 'pending' THEN 1 ELSE 0 END) AS pending_users
        FROM users
        GROUP BY 1
        ORDER BY 1;
    """,
    "daily_activity": """
        SELECT
            occurred_at::DATE AS activity_date,
            COUNT(DISTINCT user_id) AS dau,
            COUNT(*) AS engagement_events
        FROM events
        WHERE event_type = 'engagement'
        GROUP BY 1
        ORDER BY 1;
    """,
    "weekly_activity": """
        SELECT
            DATE_TRUNC('week', occurred_at)::DATE AS week_start,
            COUNT(DISTINCT occurred_at::DATE) AS days_in_week,
            COUNT(DISTINCT user_id) AS wau,
            COUNT(*) AS engagement_events
        FROM events
        WHERE event_type = 'engagement'
        GROUP BY 1
        ORDER BY 1;
    """,
    "monthly_activity": """
        WITH daily_mau AS (
            SELECT DATE_TRUNC('month', occurred_at)::DATE AS activity_month,
                   occurred_at::DATE AS activity_date,
                   COUNT(DISTINCT user_id) AS dau
            FROM events WHERE event_type = 'engagement' GROUP BY 1, 2
        ),
        avg_d AS (
            SELECT activity_month, ROUND(AVG(dau), 1) AS avg_dau FROM daily_mau GROUP BY 1
        ),
        mau_t AS (
            SELECT DATE_TRUNC('month', occurred_at)::DATE AS activity_month,
                   COUNT(DISTINCT user_id) AS mau,
                   COUNT(*) AS engagement_events
            FROM events WHERE event_type = 'engagement' GROUP BY 1
        ),
        cum_a AS (
            SELECT m.activity_month, COUNT(u.user_id) AS cum_activated_users
            FROM mau_t m
            JOIN users u ON u.state = 'active' AND u.activated_at < (m.activity_month + INTERVAL '1 month')
            GROUP BY 1
        )
        SELECT m.activity_month, c.cum_activated_users, d.avg_dau, m.mau, m.engagement_events
        FROM mau_t m
        JOIN avg_d d USING (activity_month)
        JOIN cum_a c USING (activity_month)
        ORDER BY m.activity_month;
    """,
    "monthly_device_mau": """
        SELECT
            DATE_TRUNC('month', occurred_at)::DATE AS activity_month,
            COUNT(DISTINCT user_id) FILTER (WHERE device_category = 'Desktop') AS desktop_mau,
            COUNT(DISTINCT user_id) FILTER (WHERE device_category = 'Mobile')  AS mobile_mau,
            COUNT(DISTINCT user_id) FILTER (WHERE device_category = 'Tablet')  AS tablet_mau,
            COUNT(*) FILTER (WHERE device_category = 'Desktop') AS desktop_events,
            COUNT(*) FILTER (WHERE device_category = 'Mobile')  AS mobile_events,
            COUNT(*) FILTER (WHERE device_category = 'Tablet')  AS tablet_events
        FROM events
        WHERE event_type = 'engagement'
        GROUP BY 1
        ORDER BY 1;
    """,
    "feature_usage": """
        WITH engaged_base AS (
            SELECT COUNT(DISTINCT user_id) AS total_engaged_users
            FROM events WHERE event_type = 'engagement'
        ),
        per_user AS (
            SELECT feature_group, user_id, COUNT(*) AS cnt
            FROM events WHERE event_type = 'engagement'
            GROUP BY 1, 2
        )
        SELECT
            p.feature_group,
            COUNT(*) AS adopting_users,
            b.total_engaged_users,
            SUM(p.cnt) AS total_events,
            ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY p.cnt)::NUMERIC, 1) AS median_events_per_adopter
        FROM per_user p
        CROSS JOIN engaged_base b
        GROUP BY p.feature_group, b.total_engaged_users
        ORDER BY adopting_users DESC;
    """,
    "search_funnel": """
        SELECT step_order, step_name, unique_users, total_events
        FROM (
            SELECT 1 AS step_order, 'search_autocomplete' AS step_name,
                   COUNT(DISTINCT user_id) AS unique_users, COUNT(*) AS total_events
            FROM events WHERE event_type = 'engagement' AND feature_group = 'search_autocomplete'
            UNION ALL
            SELECT 2, 'search_run', COUNT(DISTINCT user_id), COUNT(*)
            FROM events WHERE event_type = 'engagement' AND feature_group = 'search_run'
            UNION ALL
            SELECT 3, 'search_click', COUNT(DISTINCT user_id), COUNT(*)
            FROM events WHERE event_type = 'engagement' AND feature_group = 'search_click'
        ) s
        ORDER BY step_order;
    """,
    "search_click_ranks": """
        SELECT
            CAST(SPLIT_PART(event_name, '_', 4) AS INTEGER) AS result_rank,
            event_name,
            COUNT(*) AS click_count
        FROM events
        WHERE event_name LIKE 'search_click_result_%'
        GROUP BY event_name
        ORDER BY result_rank;
    """,
    "onboarding_funnel": """
        WITH s AS (
            SELECT
                COUNT(DISTINCT user_id) FILTER (WHERE event_name = 'create_user') AS s1,
                COUNT(DISTINCT user_id) FILTER (WHERE event_name = 'enter_email') AS s2,
                COUNT(DISTINCT user_id) FILTER (WHERE event_name = 'enter_info') AS s3,
                COUNT(DISTINCT user_id) FILTER (WHERE event_name = 'complete_signup') AS s4
            FROM events WHERE event_type = 'signup_flow'
        )
        SELECT 1 AS step_order, '1. Create User' AS step_name, s1 AS users_reached FROM s
        UNION ALL SELECT 2, '2. Enter Email', s2 FROM s
        UNION ALL SELECT 3, '3. Enter Info', s3 FROM s
        UNION ALL SELECT 4, '4. Complete Signup', s4 FROM s
        ORDER BY step_order;
    """,
    "onboarding_by_device": """
        WITH first_step AS (
            SELECT DISTINCT ON (user_id) user_id, device_category
            FROM events WHERE event_type = 'signup_flow' AND event_name = 'create_user'
            ORDER BY user_id, occurred_at
        ),
        uf AS (
            SELECT e.user_id, f.device_category,
                   MAX(CASE WHEN e.event_name = 'create_user' THEN 1 ELSE 0 END) AS s1,
                   MAX(CASE WHEN e.event_name = 'enter_email' THEN 1 ELSE 0 END) AS s2,
                   MAX(CASE WHEN e.event_name = 'enter_info' THEN 1 ELSE 0 END) AS s3,
                   MAX(CASE WHEN e.event_name = 'complete_signup' THEN 1 ELSE 0 END) AS s4
            FROM events e JOIN first_step f USING (user_id)
            WHERE e.event_type = 'signup_flow'
            GROUP BY e.user_id, f.device_category
        )
        SELECT device_category, SUM(s1) AS create_user, SUM(s2) AS enter_email,
               SUM(s3) AS enter_info, SUM(s4) AS complete_signup
        FROM uf GROUP BY device_category ORDER BY create_user DESC;
    """,
    "weekly_cohort_retention": """
        WITH cohorts AS (
            SELECT user_id, DATE_TRUNC('week', activated_at)::DATE AS cohort_week
            FROM users
            WHERE state = 'active' AND activated_at >= '2014-05-05' AND activated_at < '2014-08-25'
        ),
        cohort_sizes AS (
            SELECT cohort_week, COUNT(*) AS cohort_size FROM cohorts GROUP BY 1
        ),
        offsets AS (
            SELECT DISTINCT c.user_id, c.cohort_week,
                   ((DATE_TRUNC('week', e.occurred_at)::DATE - c.cohort_week) / 7)::INTEGER AS w
            FROM cohorts c JOIN events e ON c.user_id = e.user_id AND e.event_type = 'engagement'
        )
        SELECT
            cs.cohort_week,
            cs.cohort_size,
            ROUND(100.0 * COUNT(DISTINCT CASE WHEN o.w = 0 THEN o.user_id END) / cs.cohort_size, 1) AS w0,
            CASE WHEN cs.cohort_week + 7  <= '2014-08-25' THEN ROUND(100.0 * COUNT(DISTINCT CASE WHEN o.w = 1 THEN o.user_id END) / cs.cohort_size, 1) END AS w1,
            CASE WHEN cs.cohort_week + 14 <= '2014-08-25' THEN ROUND(100.0 * COUNT(DISTINCT CASE WHEN o.w = 2 THEN o.user_id END) / cs.cohort_size, 1) END AS w2,
            CASE WHEN cs.cohort_week + 21 <= '2014-08-25' THEN ROUND(100.0 * COUNT(DISTINCT CASE WHEN o.w = 3 THEN o.user_id END) / cs.cohort_size, 1) END AS w3,
            CASE WHEN cs.cohort_week + 28 <= '2014-08-25' THEN ROUND(100.0 * COUNT(DISTINCT CASE WHEN o.w = 4 THEN o.user_id END) / cs.cohort_size, 1) END AS w4,
            CASE WHEN cs.cohort_week + 35 <= '2014-08-25' THEN ROUND(100.0 * COUNT(DISTINCT CASE WHEN o.w = 5 THEN o.user_id END) / cs.cohort_size, 1) END AS w5,
            CASE WHEN cs.cohort_week + 42 <= '2014-08-25' THEN ROUND(100.0 * COUNT(DISTINCT CASE WHEN o.w = 6 THEN o.user_id END) / cs.cohort_size, 1) END AS w6,
            CASE WHEN cs.cohort_week + 49 <= '2014-08-25' THEN ROUND(100.0 * COUNT(DISTINCT CASE WHEN o.w = 7 THEN o.user_id END) / cs.cohort_size, 1) END AS w7,
            CASE WHEN cs.cohort_week + 56 <= '2014-08-25' THEN ROUND(100.0 * COUNT(DISTINCT CASE WHEN o.w = 8 THEN o.user_id END) / cs.cohort_size, 1) END AS w8
        FROM cohort_sizes cs
        LEFT JOIN offsets o ON cs.cohort_week = o.cohort_week AND o.w >= 0
        GROUP BY cs.cohort_week, cs.cohort_size
        ORDER BY cs.cohort_week;
    """,
    "monthly_cohort_retention": """
        WITH cohorts AS (
            SELECT user_id, DATE_TRUNC('month', activated_at)::DATE AS cohort_month
            FROM users WHERE state = 'active' AND activated_at >= '2014-05-01' AND activated_at < '2014-09-01'
        ),
        cohort_sizes AS (
            SELECT cohort_month, COUNT(*) AS cohort_size FROM cohorts GROUP BY 1
        ),
        offsets AS (
            SELECT DISTINCT c.user_id, c.cohort_month,
                   ((EXTRACT(YEAR FROM e.occurred_at) - EXTRACT(YEAR FROM c.cohort_month)) * 12
                    + (EXTRACT(MONTH FROM e.occurred_at) - EXTRACT(MONTH FROM c.cohort_month)))::INTEGER AS m
            FROM cohorts c JOIN events e ON c.user_id = e.user_id AND e.event_type = 'engagement'
        )
        SELECT
            cs.cohort_month, cs.cohort_size,
            ROUND(100.0 * COUNT(DISTINCT CASE WHEN o.m = 0 THEN o.user_id END) / cs.cohort_size, 1) AS m0,
            CASE WHEN cs.cohort_month <= '2014-07-01' THEN ROUND(100.0 * COUNT(DISTINCT CASE WHEN o.m = 1 THEN o.user_id END) / cs.cohort_size, 1) END AS m1,
            CASE WHEN cs.cohort_month <= '2014-06-01' THEN ROUND(100.0 * COUNT(DISTINCT CASE WHEN o.m = 2 THEN o.user_id END) / cs.cohort_size, 1) END AS m2,
            CASE WHEN cs.cohort_month <= '2014-05-01' THEN ROUND(100.0 * COUNT(DISTINCT CASE WHEN o.m = 3 THEN o.user_id END) / cs.cohort_size, 1) END AS m3
        FROM cohort_sizes cs
        LEFT JOIN offsets o ON cs.cohort_month = o.cohort_month AND o.m >= 0
        GROUP BY cs.cohort_month, cs.cohort_size
        ORDER BY cs.cohort_month;
    """,
    "inactivity_status": """
        WITH engaged_last AS (
            SELECT u.user_id, (DATE '2014-08-31' - MAX(e.occurred_at)::DATE) AS days_since_last
            FROM users u JOIN events e ON u.user_id = e.user_id AND e.event_type = 'engagement'
            WHERE u.state = 'active' AND u.activated_at < '2014-08-01'
            GROUP BY u.user_id
        )
        SELECT
            CASE
                WHEN days_since_last <= 7  THEN '1. Active (0-7d)'
                WHEN days_since_last <= 14 THEN '2. Cooling (8-14d)'
                WHEN days_since_last <= 30 THEN '3. At Risk (15-30d)'
                ELSE '4. Inactive (31+ days)'
            END AS activity_status,
            COUNT(*) AS user_count
        FROM engaged_last
        GROUP BY 1 ORDER BY 1;
    """,
    "segment_device": """
        WITH pd AS (
            SELECT DISTINCT ON (user_id) user_id, device_category
            FROM (
                SELECT user_id, device_category, COUNT(*) AS cnt
                FROM events WHERE event_type = 'engagement' GROUP BY 1, 2
            ) d
            ORDER BY user_id, cnt DESC, device_category
        ),
        us AS (
            SELECT u.user_id, pd.device_category, COUNT(*) AS total_events,
                   COUNT(DISTINCT e.feature_group) AS features_used,
                   (DATE '2014-08-31' - MAX(e.occurred_at)::DATE) AS days_since_last,
                   CASE WHEN u.activated_at >= '2014-05-01' AND u.activated_at < '2014-08-01' THEN 1 ELSE 0 END AS in_cohort,
                   MAX(CASE WHEN e.occurred_at >= u.activated_at + INTERVAL '28 days'
                             AND e.occurred_at <  u.activated_at + INTERVAL '35 days' THEN 1 ELSE 0 END) AS ret_w4
            FROM users u
            JOIN events e ON u.user_id = e.user_id AND e.event_type = 'engagement'
            JOIN pd ON u.user_id = pd.user_id
            GROUP BY u.user_id, u.activated_at, pd.device_category
        )
        SELECT device_category AS segment_value,
               COUNT(*) AS engaged_users,
               SUM(total_events) AS total_events,
               ROUND(AVG(features_used), 2) AS avg_features_used,
               SUM(in_cohort) AS may_jul_cohort_users,
               SUM(CASE WHEN in_cohort = 1 THEN ret_w4 ELSE 0 END) AS w4_retained_users,
               SUM(CASE WHEN in_cohort = 1 AND days_since_last > 30 THEN 1 ELSE 0 END) AS inactive_31d_users
        FROM us GROUP BY 1 ORDER BY engaged_users DESC;
    """,
    "segment_user_type": """
        WITH us AS (
            SELECT u.user_id, MIN(e.user_type) AS user_type, COUNT(*) AS total_events,
                   COUNT(DISTINCT e.feature_group) AS features_used,
                   (DATE '2014-08-31' - MAX(e.occurred_at)::DATE) AS days_since_last,
                   CASE WHEN u.activated_at >= '2014-05-01' AND u.activated_at < '2014-08-01' THEN 1 ELSE 0 END AS in_cohort,
                   MAX(CASE WHEN e.occurred_at >= u.activated_at + INTERVAL '28 days'
                             AND e.occurred_at <  u.activated_at + INTERVAL '35 days' THEN 1 ELSE 0 END) AS ret_w4
            FROM users u JOIN events e ON u.user_id = e.user_id AND e.event_type = 'engagement'
            GROUP BY u.user_id, u.activated_at
        )
        SELECT 'Type ' || user_type AS segment_value,
               COUNT(*) AS engaged_users,
               SUM(total_events) AS total_events,
               ROUND(AVG(features_used), 2) AS avg_features_used,
               SUM(in_cohort) AS may_jul_cohort_users,
               SUM(CASE WHEN in_cohort = 1 THEN ret_w4 ELSE 0 END) AS w4_retained_users,
               SUM(CASE WHEN in_cohort = 1 AND days_since_last > 30 THEN 1 ELSE 0 END) AS inactive_31d_users
        FROM us GROUP BY user_type ORDER BY user_type;
    """,
    "segment_company_size": """
        WITH cs AS (SELECT company_id, COUNT(*) AS sz FROM users GROUP BY 1),
        us AS (
            SELECT u.user_id, cs.sz,
                   CASE WHEN cs.sz = 1 THEN '1 user (solo)'
                        WHEN cs.sz BETWEEN 2 AND 4 THEN '2-4 users'
                        WHEN cs.sz BETWEEN 5 AND 9 THEN '5-9 users'
                        ELSE '10+ users' END AS bucket,
                   COUNT(*) AS total_events,
                   COUNT(DISTINCT e.feature_group) AS features_used,
                   (DATE '2014-08-31' - MAX(e.occurred_at)::DATE) AS days_since_last,
                   CASE WHEN u.activated_at >= '2014-05-01' AND u.activated_at < '2014-08-01' THEN 1 ELSE 0 END AS in_cohort,
                   MAX(CASE WHEN e.occurred_at >= u.activated_at + INTERVAL '28 days'
                             AND e.occurred_at <  u.activated_at + INTERVAL '35 days' THEN 1 ELSE 0 END) AS ret_w4
            FROM users u JOIN cs USING (company_id)
            JOIN events e ON u.user_id = e.user_id AND e.event_type = 'engagement'
            GROUP BY u.user_id, u.activated_at, cs.sz
        )
        SELECT bucket AS segment_value,
               COUNT(*) AS engaged_users,
               SUM(total_events) AS total_events,
               ROUND(AVG(features_used), 2) AS avg_features_used,
               SUM(in_cohort) AS may_jul_cohort_users,
               SUM(CASE WHEN in_cohort = 1 THEN ret_w4 ELSE 0 END) AS w4_retained_users,
               SUM(CASE WHEN in_cohort = 1 AND days_since_last > 30 THEN 1 ELSE 0 END) AS inactive_31d_users
        FROM us GROUP BY bucket ORDER BY MIN(sz);
    """,
    "segment_countries": """
        WITH pl AS (
            SELECT DISTINCT ON (user_id) user_id, location
            FROM (
                SELECT user_id, location, COUNT(*) AS cnt
                FROM events WHERE event_type = 'engagement' GROUP BY 1, 2
            ) l
            ORDER BY user_id, cnt DESC, location
        ),
        us AS (
            SELECT u.user_id, pl.location, COUNT(*) AS total_events,
                   (DATE '2014-08-31' - MAX(e.occurred_at)::DATE) AS days_since_last,
                   CASE WHEN u.activated_at >= '2014-05-01' AND u.activated_at < '2014-08-01' THEN 1 ELSE 0 END AS in_cohort,
                   MAX(CASE WHEN e.occurred_at >= u.activated_at + INTERVAL '28 days'
                             AND e.occurred_at <  u.activated_at + INTERVAL '35 days' THEN 1 ELSE 0 END) AS ret_w4
            FROM users u JOIN events e ON u.user_id = e.user_id AND e.event_type = 'engagement'
            JOIN pl ON u.user_id = pl.user_id
            GROUP BY u.user_id, u.activated_at, pl.location
        )
        SELECT location AS segment_value,
               COUNT(*) AS engaged_users,
               SUM(total_events) AS total_events,
               SUM(in_cohort) AS may_jul_cohort_users,
               SUM(CASE WHEN in_cohort = 1 THEN ret_w4 ELSE 0 END) AS w4_retained_users,
               SUM(CASE WHEN in_cohort = 1 AND days_since_last > 30 THEN 1 ELSE 0 END) AS inactive_31d_users
        FROM us GROUP BY 1 ORDER BY engaged_users DESC LIMIT 10;
    """,
    "monthly_email_metrics": """
        SELECT
            DATE_TRUNC('month', occurred_at)::DATE AS email_month,
            SUM(CASE WHEN action = 'sent_weekly_digest' THEN 1 ELSE 0 END) AS weekly_digests_sent,
            SUM(CASE WHEN action = 'sent_reengagement_email' THEN 1 ELSE 0 END) AS reengagement_sent,
            SUM(CASE WHEN action = 'email_open' THEN 1 ELSE 0 END) AS email_opens,
            SUM(CASE WHEN action = 'email_clickthrough' THEN 1 ELSE 0 END) AS email_clicks
        FROM emails
        GROUP BY 1 ORDER BY 1;
    """,
    "user_level_pivot": """
        WITH cs AS (SELECT company_id, COUNT(*) AS sz FROM users GROUP BY 1),
        pd AS (
            SELECT DISTINCT ON (user_id) user_id, device_category
            FROM (
                SELECT user_id, device_category, COUNT(*) AS cnt
                FROM events WHERE event_type = 'engagement' GROUP BY 1, 2
            ) d
            ORDER BY user_id, cnt DESC, device_category
        ),
        pl AS (
            SELECT DISTINCT ON (user_id) user_id, location
            FROM (
                SELECT user_id, location, COUNT(*) AS cnt
                FROM events WHERE event_type = 'engagement' GROUP BY 1, 2
            ) l
            ORDER BY user_id, cnt DESC, location
        )
        SELECT
            u.user_id,
            DATE_TRUNC('month', u.activated_at)::DATE AS activation_month,
            CASE WHEN u.activated_at < '2014-05-01' THEN 'Pre-May Legacy' ELSE 'May-Aug 2014' END AS cohort_group,
            u.language,
            pl.location AS primary_location,
            pd.device_category AS primary_device,
            'Type ' || MIN(e.user_type) AS user_type_label,
            CASE WHEN cs.sz = 1 THEN '1 user (solo)'
                 WHEN cs.sz BETWEEN 2 AND 4 THEN '2-4 users'
                 WHEN cs.sz BETWEEN 5 AND 9 THEN '5-9 users'
                 ELSE '10+ users' END AS company_size,
            COUNT(*) AS engagement_events,
            COUNT(DISTINCT e.feature_group) AS distinct_features,
            (DATE '2014-08-31' - MAX(e.occurred_at)::DATE) AS days_since_last_active,
            CASE
                WHEN (DATE '2014-08-31' - MAX(e.occurred_at)::DATE) <= 7  THEN 'Active (0-7d)'
                WHEN (DATE '2014-08-31' - MAX(e.occurred_at)::DATE) <= 14 THEN 'Cooling (8-14d)'
                WHEN (DATE '2014-08-31' - MAX(e.occurred_at)::DATE) <= 30 THEN 'At Risk (15-30d)'
                ELSE 'Inactive (31+d)'
            END AS activity_status,
            CASE WHEN u.activated_at >= '2014-05-01' AND u.activated_at < '2014-08-01' THEN 1 ELSE 0 END AS in_may_jul_cohort,
            MAX(CASE WHEN e.occurred_at >= u.activated_at + INTERVAL '28 days'
                      AND e.occurred_at <  u.activated_at + INTERVAL '35 days' THEN 1 ELSE 0 END) AS retained_w4
        FROM users u
        JOIN cs ON u.company_id = cs.company_id
        JOIN events e ON u.user_id = e.user_id AND e.event_type = 'engagement'
        JOIN pd ON u.user_id = pd.user_id
        JOIN pl ON u.user_id = pl.user_id
        GROUP BY u.user_id, u.activated_at, u.language, pl.location, pd.device_category, cs.sz
        ORDER BY u.user_id;
    """,
}


def main() -> None:
    conn = psycopg2.connect(
        host=os.getenv("PGHOST", "localhost"),
        port=os.getenv("PGPORT", "5432"),
        dbname=os.getenv("PGDATABASE", "saas_analytics"),
        user=os.getenv("PGUSER", "postgres"),
        password=os.getenv("PGPASSWORD"),
    )
    try:
        with conn.cursor() as cur:
            for name, sql in QUERIES.items():
                cur.execute(sql)
                cols = [d[0] for d in cur.description]
                df = pd.DataFrame(cur.fetchall(), columns=cols)
                out_path = OUT_DIR / f"{name}.csv"
                df.to_csv(out_path, index=False)
                print(f"Exported {out_path.name:<30} ({len(df):>3} rows x {len(cols)} cols)")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
