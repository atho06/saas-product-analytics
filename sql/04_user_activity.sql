-- ============================================================================
-- 04_user_activity.sql
-- Purpose: User sign-up trends, activation rates, DAU, WAU, MAU, and
--          stickiness (Avg DAU / MAU).
--
-- ANALYTICAL RULE:
--   "Active User" counts ONLY event_type = 'engagement' (May-Aug 2014).
--   Pre-activation signup_flow events are EXCLUDED so users who abandon
--   signup never inflate DAU/WAU/MAU.
-- ============================================================================

-- Q1: Monthly sign-ups, activations, activation rate, and cumulative totals (2013-01 to 2014-08)
WITH monthly_signups AS (
    SELECT
        DATE_TRUNC('month', created_at)::DATE AS signup_month,
        COUNT(*) AS registered_users,
        SUM(CASE WHEN state = 'active' THEN 1 ELSE 0 END) AS activated_users,
        SUM(CASE WHEN state = 'pending' THEN 1 ELSE 0 END) AS pending_users
    FROM users
    GROUP BY 1
)
SELECT
    signup_month,
    registered_users,
    activated_users,
    pending_users,
    ROUND(100.0 * activated_users / registered_users, 2) AS activation_rate_pct,
    ROUND(
        100.0 * (registered_users - LAG(registered_users) OVER (ORDER BY signup_month))
        / NULLIF(LAG(registered_users) OVER (ORDER BY signup_month), 0),
        2
    ) AS mom_signup_growth_pct,
    SUM(registered_users) OVER (ORDER BY signup_month) AS cumulative_registered,
    SUM(activated_users) OVER (ORDER BY signup_month) AS cumulative_activated
FROM monthly_signups
ORDER BY signup_month;

-- Q2: Daily Active Users (DAU) summary & 7-day rolling average (sample: first & last 7 days + summary)
WITH daily_active AS (
    SELECT
        occurred_at::DATE AS activity_date,
        COUNT(DISTINCT user_id) AS dau,
        COUNT(*) AS engagement_events
    FROM events
    WHERE event_type = 'engagement'
    GROUP BY 1
),
with_rolling AS (
    SELECT
        activity_date,
        dau,
        engagement_events,
        ROUND(AVG(dau) OVER (ORDER BY activity_date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 1) AS dau_7d_rolling_avg
    FROM daily_active
)
SELECT
    COUNT(*) AS total_days,
    MIN(dau) AS min_dau,
    ROUND(AVG(dau), 1) AS avg_dau,
    ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY dau)::NUMERIC, 1) AS median_dau,
    MAX(dau) AS max_dau,
    ROUND(AVG(CASE WHEN EXTRACT(DOW FROM activity_date) BETWEEN 1 AND 5 THEN dau END), 1) AS weekday_avg_dau,
    ROUND(AVG(CASE WHEN EXTRACT(DOW FROM activity_date) IN (0, 6) THEN dau END), 1) AS weekend_avg_dau
FROM with_rolling;

-- Q3: Weekly Active Users (WAU) with WoW % change (flagging partial boundary weeks)
WITH weekly_active AS (
    SELECT
        DATE_TRUNC('week', occurred_at)::DATE AS week_start,
        COUNT(DISTINCT occurred_at::DATE) AS days_in_week,
        COUNT(DISTINCT user_id) AS wau,
        COUNT(*) AS engagement_events,
        ROUND(1.0 * COUNT(*) / COUNT(DISTINCT user_id), 2) AS events_per_wau
    FROM events
    WHERE event_type = 'engagement'
    GROUP BY 1
)
SELECT
    week_start,
    days_in_week,
    CASE WHEN days_in_week < 7 THEN 'PARTIAL' ELSE 'FULL' END AS week_status,
    wau,
    engagement_events,
    events_per_wau,
    ROUND(
        100.0 * (wau - LAG(wau) OVER (ORDER BY week_start))
        / NULLIF(LAG(wau) OVER (ORDER BY week_start), 0),
        2
    ) AS wow_wau_change_pct
FROM weekly_active
ORDER BY week_start;

-- Q4: Monthly Active Users (MAU), Avg DAU, Stickiness (Avg DAU / MAU), and % of cumulative activated users
WITH daily_mau AS (
    SELECT
        DATE_TRUNC('month', occurred_at)::DATE AS activity_month,
        occurred_at::DATE AS activity_date,
        COUNT(DISTINCT user_id) AS dau
    FROM events
    WHERE event_type = 'engagement'
    GROUP BY 1, 2
),
monthly_avg_dau AS (
    SELECT
        activity_month,
        ROUND(AVG(dau), 1) AS avg_dau
    FROM daily_mau
    GROUP BY 1
),
monthly_mau AS (
    SELECT
        DATE_TRUNC('month', occurred_at)::DATE AS activity_month,
        COUNT(DISTINCT user_id) AS mau,
        COUNT(*) AS engagement_events
    FROM events
    WHERE event_type = 'engagement'
    GROUP BY 1
),
cum_activated AS (
    SELECT
        m.activity_month,
        COUNT(u.user_id) AS cum_activated_users
    FROM monthly_mau m
    JOIN users u
        ON u.state = 'active'
       AND u.activated_at < (m.activity_month + INTERVAL '1 month')
    GROUP BY 1
)
SELECT
    m.activity_month,
    c.cum_activated_users,
    d.avg_dau,
    m.mau,
    ROUND(100.0 * d.avg_dau / m.mau, 2) AS stickiness_dau_mau_pct,
    ROUND(100.0 * m.mau / c.cum_activated_users, 2) AS pct_of_activated_active,
    m.engagement_events,
    ROUND(1.0 * m.engagement_events / m.mau, 2) AS events_per_mau
FROM monthly_mau m
JOIN monthly_avg_dau d USING (activity_month)
JOIN cum_activated c USING (activity_month)
ORDER BY m.activity_month;

-- Q5: Overall KPI snapshot for May-Aug 2014 observation window
SELECT
    (SELECT COUNT(*) FROM users) AS total_registered_users,
    (SELECT COUNT(*) FROM users WHERE state = 'active') AS lifetime_activated_users,
    (SELECT COUNT(*) FROM users WHERE created_at >= '2014-05-01') AS signups_may_aug_2014,
    (SELECT COUNT(*) FROM users WHERE created_at >= '2014-05-01' AND state = 'active') AS activated_may_aug_2014,
    (SELECT COUNT(DISTINCT user_id) FROM events WHERE event_type = 'engagement') AS total_engaged_users_may_aug,
    (SELECT COUNT(*) FROM events WHERE event_type = 'engagement') AS total_engagement_events;
