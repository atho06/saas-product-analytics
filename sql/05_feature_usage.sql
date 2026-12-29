-- ============================================================================
-- 05_feature_usage.sql
-- Purpose: Feature adoption rates, usage intensity, search funnel analysis,
--          engagement depth (features per user), and email engagement KPIs.
--
-- KPI DEFINITIONS:
--   Feature Adoption Rate (%) =
--       (Distinct users triggering feature in May-Aug 2014)
--       / (Total distinct engaged users in May-Aug 2014 = 6,142) * 100
-- ============================================================================

-- Q1: Feature adoption & usage intensity (May-Aug 2014)
WITH engaged_base AS (
    SELECT COUNT(DISTINCT user_id) AS total_engaged_users
    FROM events
    WHERE event_type = 'engagement'
),
per_user_feature AS (
    SELECT
        feature_group,
        user_id,
        COUNT(*) AS user_events
    FROM events
    WHERE event_type = 'engagement'
    GROUP BY feature_group, user_id
)
SELECT
    p.feature_group,
    COUNT(*) AS adopting_users,
    b.total_engaged_users,
    ROUND(100.0 * COUNT(*) / b.total_engaged_users, 2) AS adoption_rate_pct,
    SUM(p.user_events) AS total_events,
    ROUND(AVG(p.user_events), 2) AS avg_events_per_adopter,
    ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY p.user_events)::NUMERIC, 1) AS median_events_per_adopter
FROM per_user_feature p
CROSS JOIN engaged_base b
GROUP BY p.feature_group, b.total_engaged_users
ORDER BY adoption_rate_pct DESC;

-- Q2: Monthly feature usage & adoption rate trend (May-Aug 2014)
WITH monthly_mau AS (
    SELECT
        DATE_TRUNC('month', occurred_at)::DATE AS activity_month,
        COUNT(DISTINCT user_id) AS mau
    FROM events
    WHERE event_type = 'engagement'
    GROUP BY 1
)
SELECT
    DATE_TRUNC('month', e.occurred_at)::DATE AS activity_month,
    e.feature_group,
    COUNT(DISTINCT e.user_id) AS active_users,
    m.mau,
    ROUND(100.0 * COUNT(DISTINCT e.user_id) / m.mau, 2) AS monthly_adoption_pct,
    COUNT(*) AS event_count
FROM events e
JOIN monthly_mau m
    ON DATE_TRUNC('month', e.occurred_at)::DATE = m.activity_month
WHERE e.event_type = 'engagement'
GROUP BY 1, 2, m.mau
ORDER BY 2, 1;

-- Q3: Search feature funnel (autocomplete -> search_run -> search_click)
WITH search_steps AS (
    SELECT
        COUNT(DISTINCT CASE WHEN feature_group = 'search_autocomplete' THEN user_id END) AS autocomplete_users,
        COUNT(DISTINCT CASE WHEN feature_group = 'search_run' THEN user_id END) AS search_run_users,
        COUNT(DISTINCT CASE WHEN feature_group = 'search_click' THEN user_id END) AS search_click_users,
        COUNT(*) FILTER (WHERE feature_group = 'search_autocomplete') AS autocomplete_events,
        COUNT(*) FILTER (WHERE feature_group = 'search_run') AS search_run_events,
        COUNT(*) FILTER (WHERE feature_group = 'search_click') AS search_click_events
    FROM events
    WHERE event_type = 'engagement'
)
SELECT
    '1. search_autocomplete' AS step,
    autocomplete_users AS unique_users,
    autocomplete_events AS total_events,
    100.00 AS pct_of_autocomplete,
    100.00 AS step_conversion_pct
FROM search_steps
UNION ALL
SELECT
    '2. search_run',
    search_run_users,
    search_run_events,
    ROUND(100.0 * search_run_users / autocomplete_users, 2),
    ROUND(100.0 * search_run_users / autocomplete_users, 2)
FROM search_steps
UNION ALL
SELECT
    '3. search_click',
    search_click_users,
    search_click_events,
    ROUND(100.0 * search_click_users / autocomplete_users, 2),
    ROUND(100.0 * search_click_users / search_run_users, 2)
FROM search_steps;

-- Q4: Search click position breakdown (result 1..10)
SELECT
    event_name,
    CAST(SPLIT_PART(event_name, '_', 4) AS INTEGER) AS result_rank,
    COUNT(*) AS click_count,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_clicks
FROM events
WHERE event_name LIKE 'search_click_result_%'
GROUP BY event_name
ORDER BY result_rank;

-- Q5: Engagement breadth — how many distinct features does each engaged user adopt?
WITH user_breadth AS (
    SELECT
        user_id,
        COUNT(DISTINCT feature_group) AS features_used,
        COUNT(*) AS total_events
    FROM events
    WHERE event_type = 'engagement'
    GROUP BY user_id
)
SELECT
    features_used,
    COUNT(*) AS user_count,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_engaged_users,
    ROUND(AVG(total_events), 1) AS avg_events_per_user
FROM user_breadth
GROUP BY features_used
ORDER BY features_used;

-- Q6: Email engagement summary (May-Aug 2014)
WITH email_totals AS (
    SELECT
        SUM(CASE WHEN action IN ('sent_weekly_digest', 'sent_reengagement_email') THEN 1 ELSE 0 END) AS total_sent,
        SUM(CASE WHEN action = 'sent_weekly_digest' THEN 1 ELSE 0 END) AS weekly_digest_sent,
        SUM(CASE WHEN action = 'sent_reengagement_email' THEN 1 ELSE 0 END) AS reengagement_sent,
        SUM(CASE WHEN action = 'email_open' THEN 1 ELSE 0 END) AS total_opens,
        SUM(CASE WHEN action = 'email_clickthrough' THEN 1 ELSE 0 END) AS total_clicks
    FROM emails
)
SELECT
    total_sent,
    weekly_digest_sent,
    reengagement_sent,
    total_opens,
    total_clicks,
    ROUND(100.0 * total_opens / total_sent, 2) AS open_rate_pct,
    ROUND(100.0 * total_clicks / total_sent, 2) AS click_to_sent_rate_pct,
    ROUND(100.0 * total_clicks / total_opens, 2) AS click_to_open_rate_pct
FROM email_totals;
