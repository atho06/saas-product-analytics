-- ============================================================================
-- 08_user_segmentation.sql
-- Purpose: Compare engagement, Week-4 retention, inactivity, and the August
--          pullback across user segments:
--            1. Primary device_category (Desktop / Mobile / Tablet)
--            2. user_type (unlabelled raw codes 1, 2, 3)
--            3. Company size bucket
--            4. Top countries (location)
--            5. Top languages
--            6. Monthly email performance (digest vs re-engagement)
-- ============================================================================

-- Q1: Primary device_category comparison (assigned by user's most-used engagement device)
--     Retention & inactivity measured on May-Jul 2014 activated cohorts (>=30d window).
WITH primary_device AS (
    SELECT DISTINCT ON (user_id)
        user_id,
        device_category AS primary_device_category
    FROM (
        SELECT user_id, device_category, COUNT(*) AS cnt
        FROM events
        WHERE event_type = 'engagement'
        GROUP BY user_id, device_category
    ) d
    ORDER BY user_id, cnt DESC, device_category
),
user_stats AS (
    SELECT
        u.user_id,
        p.primary_device_category,
        COUNT(*) AS total_events,
        COUNT(DISTINCT e.feature_group) AS distinct_features,
        (DATE '2014-08-31' - MAX(e.occurred_at)::DATE) AS days_since_last,
        CASE
            WHEN u.activated_at >= '2014-05-01' AND u.activated_at < '2014-08-01'
            THEN 1 ELSE 0
        END AS in_may_jul_cohort,
        MAX(CASE
            WHEN e.occurred_at >= u.activated_at + INTERVAL '28 days'
             AND e.occurred_at <  u.activated_at + INTERVAL '35 days'
            THEN 1 ELSE 0
        END) AS retained_w4
    FROM users u
    JOIN events e ON u.user_id = e.user_id AND e.event_type = 'engagement'
    JOIN primary_device p ON u.user_id = p.user_id
    GROUP BY u.user_id, u.activated_at, p.primary_device_category
)
SELECT
    primary_device_category,
    COUNT(*) AS engaged_users,
    ROUND(AVG(total_events), 1) AS avg_events_per_user,
    ROUND(AVG(distinct_features), 2) AS avg_features_used,
    SUM(in_may_jul_cohort) AS may_jul_cohort_users,
    ROUND(100.0 * AVG(CASE WHEN in_may_jul_cohort = 1 THEN retained_w4 END), 2) AS week4_retention_pct,
    ROUND(100.0 * AVG(CASE WHEN in_may_jul_cohort = 1 AND days_since_last > 30 THEN 1.0 WHEN in_may_jul_cohort = 1 THEN 0.0 END), 2) AS inactive_31d_pct
FROM user_stats
GROUP BY primary_device_category
ORDER BY engaged_users DESC;

-- Q2: Diagnostic — Monthly Active Users (MAU) by device_category (Did one device drive the August drop?)
WITH monthly_device AS (
    SELECT
        DATE_TRUNC('month', occurred_at)::DATE AS activity_month,
        device_category,
        COUNT(DISTINCT user_id) AS active_users,
        COUNT(*) AS engagement_events
    FROM events
    WHERE event_type = 'engagement'
    GROUP BY 1, 2
)
SELECT
    device_category,
    activity_month,
    active_users,
    engagement_events,
    ROUND(
        100.0 * (active_users - LAG(active_users) OVER (PARTITION BY device_category ORDER BY activity_month))
        / NULLIF(LAG(active_users) OVER (PARTITION BY device_category ORDER BY activity_month), 0),
        2
    ) AS mom_users_pct
FROM monthly_device
ORDER BY device_category, activity_month;

-- Q3: Segment by raw unlabelled user_type (1, 2, 3)
WITH user_stats AS (
    SELECT
        u.user_id,
        MIN(e.user_type) AS user_type,
        u.activated_at,
        COUNT(*) AS total_events,
        (DATE '2014-08-31' - MAX(e.occurred_at)::DATE) AS days_since_last,
        CASE WHEN u.activated_at >= '2014-05-01' AND u.activated_at < '2014-08-01' THEN 1 ELSE 0 END AS in_may_jul_cohort,
        MAX(CASE WHEN e.occurred_at >= u.activated_at + INTERVAL '28 days'
                  AND e.occurred_at <  u.activated_at + INTERVAL '35 days' THEN 1 ELSE 0 END) AS retained_w4
    FROM users u
    JOIN events e ON u.user_id = e.user_id AND e.event_type = 'engagement'
    GROUP BY u.user_id, u.activated_at
)
SELECT
    user_type,
    COUNT(*) AS engaged_users,
    ROUND(100.0 * SUM(CASE WHEN activated_at < '2014-05-01' THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_pre_may_users,
    ROUND(AVG(total_events), 1) AS avg_events_per_user,
    SUM(in_may_jul_cohort) AS may_jul_cohort_users,
    ROUND(100.0 * AVG(CASE WHEN in_may_jul_cohort = 1 THEN retained_w4 END), 2) AS week4_retention_pct,
    ROUND(100.0 * AVG(CASE WHEN in_may_jul_cohort = 1 AND days_since_last > 30 THEN 1.0 WHEN in_may_jul_cohort = 1 THEN 0.0 END), 2) AS inactive_31d_pct
FROM user_stats
GROUP BY user_type
ORDER BY user_type;

-- Q4: Segment by company size bucket
WITH company_sizes AS (
    SELECT company_id, COUNT(*) AS company_users
    FROM users
    GROUP BY company_id
),
user_stats AS (
    SELECT
        u.user_id,
        cs.company_users,
        CASE
            WHEN cs.company_users = 1 THEN '1 user (solo)'
            WHEN cs.company_users BETWEEN 2 AND 4 THEN '2-4 users'
            WHEN cs.company_users BETWEEN 5 AND 9 THEN '5-9 users'
            ELSE '10+ users'
        END AS company_size_bucket,
        COUNT(*) AS total_events,
        (DATE '2014-08-31' - MAX(e.occurred_at)::DATE) AS days_since_last,
        CASE WHEN u.activated_at >= '2014-05-01' AND u.activated_at < '2014-08-01' THEN 1 ELSE 0 END AS in_may_jul_cohort,
        MAX(CASE WHEN e.occurred_at >= u.activated_at + INTERVAL '28 days'
                  AND e.occurred_at <  u.activated_at + INTERVAL '35 days' THEN 1 ELSE 0 END) AS retained_w4
    FROM users u
    JOIN company_sizes cs USING (company_id)
    JOIN events e ON u.user_id = e.user_id AND e.event_type = 'engagement'
    GROUP BY u.user_id, u.activated_at, cs.company_users
)
SELECT
    company_size_bucket,
    COUNT(*) AS engaged_users,
    ROUND(AVG(total_events), 1) AS avg_events_per_user,
    SUM(in_may_jul_cohort) AS may_jul_cohort_users,
    ROUND(100.0 * AVG(CASE WHEN in_may_jul_cohort = 1 THEN retained_w4 END), 2) AS week4_retention_pct,
    ROUND(100.0 * AVG(CASE WHEN in_may_jul_cohort = 1 AND days_since_last > 30 THEN 1.0 WHEN in_may_jul_cohort = 1 THEN 0.0 END), 2) AS inactive_31d_pct
FROM user_stats
GROUP BY company_size_bucket
ORDER BY MIN(company_users);

-- Q5: Top 10 countries (primary location) — engagement & Week-4 retention
WITH primary_loc AS (
    SELECT DISTINCT ON (user_id) user_id, location
    FROM (
        SELECT user_id, location, COUNT(*) AS cnt
        FROM events WHERE event_type = 'engagement'
        GROUP BY user_id, location
    ) l
    ORDER BY user_id, cnt DESC, location
),
user_stats AS (
    SELECT
        u.user_id,
        p.location,
        COUNT(*) AS total_events,
        (DATE '2014-08-31' - MAX(e.occurred_at)::DATE) AS days_since_last,
        CASE WHEN u.activated_at >= '2014-05-01' AND u.activated_at < '2014-08-01' THEN 1 ELSE 0 END AS in_may_jul_cohort,
        MAX(CASE WHEN e.occurred_at >= u.activated_at + INTERVAL '28 days'
                  AND e.occurred_at <  u.activated_at + INTERVAL '35 days' THEN 1 ELSE 0 END) AS retained_w4
    FROM users u
    JOIN events e ON u.user_id = e.user_id AND e.event_type = 'engagement'
    JOIN primary_loc p ON u.user_id = p.user_id
    GROUP BY u.user_id, u.activated_at, p.location
)
SELECT
    location,
    COUNT(*) AS engaged_users,
    ROUND(AVG(total_events), 1) AS avg_events_per_user,
    SUM(in_may_jul_cohort) AS may_jul_cohort_users,
    ROUND(100.0 * AVG(CASE WHEN in_may_jul_cohort = 1 THEN retained_w4 END), 2) AS week4_retention_pct,
    ROUND(100.0 * AVG(CASE WHEN in_may_jul_cohort = 1 AND days_since_last > 30 THEN 1.0 WHEN in_may_jul_cohort = 1 THEN 0.0 END), 2) AS inactive_31d_pct
FROM user_stats
GROUP BY location
ORDER BY engaged_users DESC
LIMIT 10;

-- Q6: Languages — engagement & Week-4 retention
WITH user_stats AS (
    SELECT
        u.user_id,
        u.language,
        COUNT(*) AS total_events,
        (DATE '2014-08-31' - MAX(e.occurred_at)::DATE) AS days_since_last,
        CASE WHEN u.activated_at >= '2014-05-01' AND u.activated_at < '2014-08-01' THEN 1 ELSE 0 END AS in_may_jul_cohort,
        MAX(CASE WHEN e.occurred_at >= u.activated_at + INTERVAL '28 days'
                  AND e.occurred_at <  u.activated_at + INTERVAL '35 days' THEN 1 ELSE 0 END) AS retained_w4
    FROM users u
    JOIN events e ON u.user_id = e.user_id AND e.event_type = 'engagement'
    GROUP BY u.user_id, u.activated_at, u.language
)
SELECT
    language,
    COUNT(*) AS engaged_users,
    ROUND(AVG(total_events), 1) AS avg_events_per_user,
    SUM(in_may_jul_cohort) AS may_jul_cohort_users,
    ROUND(100.0 * AVG(CASE WHEN in_may_jul_cohort = 1 THEN retained_w4 END), 2) AS week4_retention_pct,
    ROUND(100.0 * AVG(CASE WHEN in_may_jul_cohort = 1 AND days_since_last > 30 THEN 1.0 WHEN in_may_jul_cohort = 1 THEN 0.0 END), 2) AS inactive_31d_pct
FROM user_stats
GROUP BY language
ORDER BY engaged_users DESC;

-- Q7: Diagnostic — Monthly email engagement rates (Did email clickthroughs change in August?)
SELECT
    DATE_TRUNC('month', occurred_at)::DATE AS email_month,
    SUM(CASE WHEN action = 'sent_weekly_digest' THEN 1 ELSE 0 END) AS weekly_digests_sent,
    SUM(CASE WHEN action = 'sent_reengagement_email' THEN 1 ELSE 0 END) AS reengagement_sent,
    SUM(CASE WHEN action = 'email_open' THEN 1 ELSE 0 END) AS email_opens,
    SUM(CASE WHEN action = 'email_clickthrough' THEN 1 ELSE 0 END) AS email_clicks,
    ROUND(100.0 * SUM(CASE WHEN action = 'email_open' THEN 1 ELSE 0 END)
          / NULLIF(SUM(CASE WHEN action IN ('sent_weekly_digest', 'sent_reengagement_email') THEN 1 ELSE 0 END), 0), 2) AS open_rate_pct,
    ROUND(100.0 * SUM(CASE WHEN action = 'email_clickthrough' THEN 1 ELSE 0 END)
          / NULLIF(SUM(CASE WHEN action = 'email_open' THEN 1 ELSE 0 END), 0), 2) AS click_to_open_pct
FROM emails
GROUP BY 1
ORDER BY 1;
