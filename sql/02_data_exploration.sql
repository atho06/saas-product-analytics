-- ============================================================================
-- 02_data_exploration.sql
-- Purpose: Understand the shape, observation window, and core distributions
--          of the cleaned Yammer dataset in PostgreSQL.
-- ============================================================================

-- Q1: How big is each table and what date range does it cover?
SELECT
    'users' AS table_name,
    COUNT(*) AS row_count,
    COUNT(DISTINCT user_id) AS distinct_users,
    MIN(created_at)::DATE AS min_date,
    MAX(created_at)::DATE AS max_date
FROM users
UNION ALL
SELECT
    'events',
    COUNT(*),
    COUNT(DISTINCT user_id),
    MIN(occurred_at)::DATE,
    MAX(occurred_at)::DATE
FROM events
UNION ALL
SELECT
    'emails',
    COUNT(*),
    COUNT(DISTINCT user_id),
    MIN(occurred_at)::DATE,
    MAX(occurred_at)::DATE
FROM emails;

-- Q2: What share of all registered users are active vs pending,
--     and how fast do activated users complete activation?
SELECT
    state,
    COUNT(*) AS user_count,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_users,
    ROUND(AVG(activation_minutes), 2) AS avg_activation_min,
    ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY activation_minutes)::NUMERIC, 2) AS median_activation_min
FROM users
GROUP BY state
ORDER BY user_count DESC;

-- Q3: How many users have events in the May-Aug 2014 window, broken down by signup period?
SELECT
    CASE
        WHEN u.created_at < '2014-05-01' THEN 'Pre-observation (Jan 2013 - Apr 2014)'
        ELSE 'Observation window (May - Aug 2014)'
    END AS signup_period,
    u.state,
    COUNT(DISTINCT u.user_id) AS total_users,
    COUNT(DISTINCT e.user_id) AS users_with_events,
    ROUND(100.0 * COUNT(DISTINCT e.user_id) / COUNT(DISTINCT u.user_id), 2) AS pct_with_events
FROM users u
LEFT JOIN events e
    ON u.user_id = e.user_id
GROUP BY 1, 2
ORDER BY 1, 2;

-- Q4: What are all event types, feature groups, and volumes?
SELECT
    event_type,
    feature_group,
    COUNT(*) AS event_count,
    COUNT(DISTINCT user_id) AS unique_users,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_all_events
FROM events
GROUP BY event_type, feature_group
ORDER BY event_type, event_count DESC;

-- Q5: How are events distributed across device categories?
SELECT
    device_category,
    COUNT(*) AS event_count,
    COUNT(DISTINCT user_id) AS unique_users,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_events
FROM events
GROUP BY device_category
ORDER BY event_count DESC;

-- Q6: Top 10 countries by engaged users
SELECT
    location,
    COUNT(DISTINCT user_id) AS engaged_users,
    COUNT(*) AS engagement_events
FROM events
WHERE event_type = 'engagement'
GROUP BY location
ORDER BY engaged_users DESC
LIMIT 10;

-- Q7: User distribution by language
SELECT
    language,
    COUNT(*) AS total_users,
    SUM(CASE WHEN state = 'active' THEN 1 ELSE 0 END) AS active_users,
    ROUND(100.0 * SUM(CASE WHEN state = 'active' THEN 1 ELSE 0 END) / COUNT(*), 2) AS activation_rate_pct
FROM users
GROUP BY language
ORDER BY total_users DESC;

-- Q8: Company size distribution (number of registered users per company)
WITH company_sizes AS (
    SELECT
        company_id,
        COUNT(*) AS user_count
    FROM users
    GROUP BY company_id
)
SELECT
    CASE
        WHEN user_count = 1 THEN '1 user (solo)'
        WHEN user_count BETWEEN 2 AND 4 THEN '2-4 users (small team)'
        WHEN user_count BETWEEN 5 AND 9 THEN '5-9 users (growing team)'
        ELSE '10+ users (larger team)'
    END AS company_size_bucket,
    COUNT(*) AS companies,
    SUM(user_count) AS total_users
FROM company_sizes
GROUP BY 1
ORDER BY MIN(user_count);

-- Q9: Email event breakdown by action
SELECT
    action,
    COUNT(*) AS email_events,
    COUNT(DISTINCT user_id) AS unique_users
FROM emails
GROUP BY action
ORDER BY email_events DESC;
