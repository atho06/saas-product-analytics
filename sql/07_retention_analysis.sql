-- ============================================================================
-- 07_retention_analysis.sql
-- Purpose: Cohort retention (weekly & monthly), returning vs new activity,
--          legacy cohort reactivation, and inactivity analysis.
--
-- IMPORTANT DEFINITIONS:
--   * Cohort = users who ACTIVATED (state = 'active') during May-Aug 2014,
--     where full engagement event logs exist from Day 0.
--   * Retained in period N = user performed >= 1 'engagement' event in
--     period N relative to their activation period (period 0).
--   * Right-censoring guard: we only compute offsets whose full window falls
--     on or before the observation cutoff (2014-08-31).
--   * INACTIVITY != CHURN: Without a subscription/cancellation table, users
--     with no recent events are labelled "inactive", never "churned".
-- ============================================================================

-- Q1: Monthly activation cohort retention (May-Aug 2014 cohorts)
WITH cohorts AS (
    SELECT
        user_id,
        DATE_TRUNC('month', activated_at)::DATE AS cohort_month
    FROM users
    WHERE state = 'active'
      AND activated_at >= '2014-05-01'
      AND activated_at <  '2014-09-01'
),
cohort_sizes AS (
    SELECT cohort_month, COUNT(*) AS cohort_size
    FROM cohorts
    GROUP BY cohort_month
),
user_months AS (
    SELECT DISTINCT
        c.user_id,
        c.cohort_month,
        DATE_TRUNC('month', e.occurred_at)::DATE AS activity_month,
        (
            (EXTRACT(YEAR FROM e.occurred_at) - EXTRACT(YEAR FROM c.cohort_month)) * 12
            + (EXTRACT(MONTH FROM e.occurred_at) - EXTRACT(MONTH FROM c.cohort_month))
        )::INTEGER AS month_offset
    FROM cohorts c
    JOIN events e
        ON c.user_id = e.user_id
       AND e.event_type = 'engagement'
)
SELECT
    um.cohort_month,
    cs.cohort_size,
    um.month_offset,
    COUNT(DISTINCT um.user_id) AS retained_users,
    ROUND(100.0 * COUNT(DISTINCT um.user_id) / cs.cohort_size, 2) AS retention_rate_pct
FROM user_months um
JOIN cohort_sizes cs USING (cohort_month)
WHERE um.month_offset >= 0
GROUP BY um.cohort_month, cs.cohort_size, um.month_offset
ORDER BY um.cohort_month, um.month_offset;

-- Q2: Weekly activation cohort retention matrix (full weeks May 5 - Aug 18, 2014; Weeks 0-8)
WITH cohorts AS (
    SELECT
        user_id,
        DATE_TRUNC('week', activated_at)::DATE AS cohort_week
    FROM users
    WHERE state = 'active'
      AND activated_at >= '2014-05-05'
      AND activated_at <  '2014-08-25'
),
cohort_sizes AS (
    SELECT cohort_week, COUNT(*) AS cohort_size
    FROM cohorts
    GROUP BY cohort_week
),
activity_offsets AS (
    SELECT DISTINCT
        c.user_id,
        c.cohort_week,
        ((DATE_TRUNC('week', e.occurred_at)::DATE - c.cohort_week) / 7)::INTEGER AS week_offset
    FROM cohorts c
    JOIN events e
        ON c.user_id = e.user_id
       AND e.event_type = 'engagement'
),
pivoted AS (
    SELECT
        cs.cohort_week,
        cs.cohort_size,
        ROUND(100.0 * COUNT(DISTINCT CASE WHEN a.week_offset = 0 THEN a.user_id END) / cs.cohort_size, 1) AS w0,
        CASE WHEN cs.cohort_week + 7  <= '2014-08-25' THEN ROUND(100.0 * COUNT(DISTINCT CASE WHEN a.week_offset = 1 THEN a.user_id END) / cs.cohort_size, 1) END AS w1,
        CASE WHEN cs.cohort_week + 14 <= '2014-08-25' THEN ROUND(100.0 * COUNT(DISTINCT CASE WHEN a.week_offset = 2 THEN a.user_id END) / cs.cohort_size, 1) END AS w2,
        CASE WHEN cs.cohort_week + 21 <= '2014-08-25' THEN ROUND(100.0 * COUNT(DISTINCT CASE WHEN a.week_offset = 3 THEN a.user_id END) / cs.cohort_size, 1) END AS w3,
        CASE WHEN cs.cohort_week + 28 <= '2014-08-25' THEN ROUND(100.0 * COUNT(DISTINCT CASE WHEN a.week_offset = 4 THEN a.user_id END) / cs.cohort_size, 1) END AS w4,
        CASE WHEN cs.cohort_week + 42 <= '2014-08-25' THEN ROUND(100.0 * COUNT(DISTINCT CASE WHEN a.week_offset = 6 THEN a.user_id END) / cs.cohort_size, 1) END AS w6,
        CASE WHEN cs.cohort_week + 56 <= '2014-08-25' THEN ROUND(100.0 * COUNT(DISTINCT CASE WHEN a.week_offset = 8 THEN a.user_id END) / cs.cohort_size, 1) END AS w8
    FROM cohort_sizes cs
    LEFT JOIN activity_offsets a
        ON cs.cohort_week = a.cohort_week
       AND a.week_offset >= 0
    GROUP BY cs.cohort_week, cs.cohort_size
)
SELECT * FROM pivoted
ORDER BY cohort_week;

-- Q3: Monthly Active Users split by tenure cohort (new this month vs prior May-Aug vs pre-May legacy)
SELECT
    DATE_TRUNC('month', e.occurred_at)::DATE AS activity_month,
    COUNT(DISTINCT e.user_id) AS mau,
    COUNT(DISTINCT CASE WHEN DATE_TRUNC('month', u.activated_at)::DATE = DATE_TRUNC('month', e.occurred_at)::DATE THEN e.user_id END) AS new_this_month,
    COUNT(DISTINCT CASE WHEN u.activated_at >= '2014-05-01' AND DATE_TRUNC('month', u.activated_at)::DATE < DATE_TRUNC('month', e.occurred_at)::DATE THEN e.user_id END) AS returning_may_aug_cohort,
    COUNT(DISTINCT CASE WHEN u.activated_at < '2014-05-01' THEN e.user_id END) AS returning_pre_may_legacy
FROM events e
JOIN users u USING (user_id)
WHERE e.event_type = 'engagement'
GROUP BY 1
ORDER BY 1;

-- Q4: Pre-observation legacy activation cohorts (Jan 2013 - Apr 2014) active during May-Aug 2014
SELECT
    DATE_TRUNC('quarter', u.activated_at)::DATE AS activation_quarter,
    COUNT(DISTINCT u.user_id) AS activated_users,
    COUNT(DISTINCT e.user_id) AS active_in_may_aug_2014,
    ROUND(100.0 * COUNT(DISTINCT e.user_id) / COUNT(DISTINCT u.user_id), 2) AS pct_active_in_window
FROM users u
LEFT JOIN events e
    ON u.user_id = e.user_id
   AND e.event_type = 'engagement'
WHERE u.state = 'active'
  AND u.activated_at < '2014-05-01'
GROUP BY 1
ORDER BY 1;

-- Q5: Inactivity status as of observation cutoff (2014-08-31) for users activated on or before 2014-07-31
--     (Restricting to <= 2014-07-31 avoids penalizing newly signed-up August users!)
WITH engaged_last AS (
    SELECT
        u.user_id,
        u.activated_at,
        MAX(e.occurred_at)::DATE AS last_active_date,
        (DATE '2014-08-31' - MAX(e.occurred_at)::DATE) AS days_since_last_active
    FROM users u
    JOIN events e
        ON u.user_id = e.user_id
       AND e.event_type = 'engagement'
    WHERE u.state = 'active'
      AND u.activated_at < '2014-08-01'
    GROUP BY u.user_id, u.activated_at
)
SELECT
    CASE
        WHEN days_since_last_active <= 7  THEN '1. Active (0-7d)'
        WHEN days_since_last_active <= 14 THEN '2. Cooling (8-14d)'
        WHEN days_since_last_active <= 30 THEN '3. At Risk (15-30d)'
        ELSE '4. Inactive (31+ days)'
    END AS activity_status,
    COUNT(*) AS user_count,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_users
FROM engaged_last
GROUP BY 1
ORDER BY 1;

-- Q6: Behaviours associated with becoming inactive (31+ days) vs staying active (<= 14 days)
--     Cohort-controlled: May-Jun 2014 activated users ONLY so every user had >= 60 days observed.
--     NOTE: Correlation only — does NOT prove causation!
WITH user_metrics AS (
    SELECT
        u.user_id,
        MAX(e.occurred_at)::DATE AS last_active_date,
        (DATE '2014-08-31' - MAX(e.occurred_at)::DATE) AS days_since_last_active,
        COUNT(*) AS total_events,
        COUNT(DISTINCT e.feature_group) AS distinct_features,
        MAX(CASE WHEN e.feature_group = 'send_message' THEN 1 ELSE 0 END) AS used_send_message,
        MAX(CASE WHEN e.feature_group = 'like_message' THEN 1 ELSE 0 END) AS used_like_message,
        MAX(CASE WHEN e.feature_group = 'search_run' THEN 1 ELSE 0 END) AS used_search_run,
        COUNT(DISTINCT e.occurred_at::DATE) AS active_days_total,
        COUNT(*) FILTER (WHERE e.occurred_at < u.activated_at + INTERVAL '7 days') AS first_7d_events
    FROM users u
    JOIN events e
        ON u.user_id = e.user_id
       AND e.event_type = 'engagement'
    WHERE u.state = 'active'
      AND u.activated_at >= '2014-05-01'
      AND u.activated_at <  '2014-07-01'
    GROUP BY u.user_id, u.activated_at
),
user_emails AS (
    SELECT
        user_id,
        MAX(CASE WHEN action = 'email_open' THEN 1 ELSE 0 END) AS opened_email,
        MAX(CASE WHEN action = 'email_clickthrough' THEN 1 ELSE 0 END) AS clicked_email
    FROM emails
    GROUP BY user_id
)
SELECT
    CASE
        WHEN m.days_since_last_active <= 14 THEN 'Retained (<=14d inactive)'
        WHEN m.days_since_last_active BETWEEN 15 AND 30 THEN 'At Risk (15-30d inactive)'
        ELSE 'Inactive (31+ days)'
    END AS status_as_of_aug31,
    COUNT(*) AS users,
    ROUND(AVG(m.first_7d_events), 2) AS avg_first_7d_events,
    ROUND(AVG(m.distinct_features), 2) AS avg_distinct_features,
    ROUND(100.0 * AVG(m.used_send_message), 1) AS send_msg_adoption_pct,
    ROUND(100.0 * AVG(m.used_search_run), 1) AS search_run_adoption_pct,
    ROUND(100.0 * AVG(COALESCE(em.opened_email, 0)), 1) AS email_open_user_pct,
    ROUND(100.0 * AVG(COALESCE(em.clicked_email, 0)), 1) AS email_click_user_pct
FROM user_metrics m
LEFT JOIN user_emails em USING (user_id)
GROUP BY 1
ORDER BY 1;
