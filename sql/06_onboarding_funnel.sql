-- ============================================================================
-- 06_onboarding_funnel.sql
-- Purpose: Analyse the May-Aug 2014 signup/onboarding funnel:
--          create_user -> enter_email -> enter_info -> complete_signup
--
-- Scope note: Event-level signup_flow logs only exist from 2014-05-01 to
--             2014-08-31 (7,298 users created in that window).
-- ============================================================================

-- Q1: Overall onboarding funnel (unique users, step conversion, overall conversion, drop-offs)
WITH user_steps AS (
    SELECT
        user_id,
        MAX(CASE WHEN event_name = 'create_user' THEN 1 ELSE 0 END) AS step1_create_user,
        MAX(CASE WHEN event_name = 'enter_email' THEN 1 ELSE 0 END) AS step2_enter_email,
        MAX(CASE WHEN event_name = 'enter_info' THEN 1 ELSE 0 END) AS step3_enter_info,
        MAX(CASE WHEN event_name = 'complete_signup' THEN 1 ELSE 0 END) AS step4_complete_signup
    FROM events
    WHERE event_type = 'signup_flow'
    GROUP BY user_id
),
counts AS (
    SELECT
        SUM(step1_create_user) AS s1,
        SUM(step2_enter_email) AS s2,
        SUM(step3_enter_info) AS s3,
        SUM(step4_complete_signup) AS s4
    FROM user_steps
)
SELECT
    step_order,
    step_name,
    users_reached,
    dropped_from_prev,
    ROUND(100.0 * users_reached / prev_users, 2) AS step_conversion_pct,
    ROUND(100.0 * (prev_users - users_reached) / prev_users, 2) AS step_dropoff_pct,
    ROUND(100.0 * users_reached / s1_total, 2) AS cumulative_conversion_pct
FROM (
    SELECT 1 AS step_order, 'create_user'     AS step_name, s1 AS users_reached, s1 AS prev_users, 0       AS dropped_from_prev, s1 AS s1_total FROM counts
    UNION ALL
    SELECT 2, 'enter_email',     s2, s1, s1 - s2, s1 FROM counts
    UNION ALL
    SELECT 3, 'enter_info',      s3, s2, s2 - s3, s1 FROM counts
    UNION ALL
    SELECT 4, 'complete_signup', s4, s3, s3 - s4, s1 FROM counts
) f
ORDER BY step_order;

-- Q2: Strict timestamp order sanity check (no user skips a step or hits steps out of order)
WITH step_times AS (
    SELECT
        user_id,
        MIN(occurred_at) FILTER (WHERE event_name = 'create_user') AS t1,
        MIN(occurred_at) FILTER (WHERE event_name = 'enter_email') AS t2,
        MIN(occurred_at) FILTER (WHERE event_name = 'enter_info') AS t3,
        MIN(occurred_at) FILTER (WHERE event_name = 'complete_signup') AS t4
    FROM events
    WHERE event_type = 'signup_flow'
    GROUP BY user_id
)
SELECT
    COUNT(*) AS total_funnel_users,
    SUM(CASE WHEN t2 IS NOT NULL AND t1 IS NULL THEN 1 ELSE 0 END) AS email_without_create,
    SUM(CASE WHEN t3 IS NOT NULL AND t2 IS NULL THEN 1 ELSE 0 END) AS info_without_email,
    SUM(CASE WHEN t4 IS NOT NULL AND t3 IS NULL THEN 1 ELSE 0 END) AS complete_without_info,
    SUM(CASE WHEN t2 < t1 OR t3 < t2 OR t4 < t3 THEN 1 ELSE 0 END) AS out_of_order_timestamps,
    ROUND(AVG(EXTRACT(EPOCH FROM (t2 - t1))), 1) AS avg_sec_create_to_email,
    ROUND(AVG(EXTRACT(EPOCH FROM (t3 - t2))), 1) AS avg_sec_email_to_info,
    ROUND(AVG(EXTRACT(EPOCH FROM (t4 - t3))), 1) AS avg_sec_info_to_complete
FROM step_times;

-- Q3: Monthly onboarding funnel trend (May-Aug 2014)
WITH user_funnel AS (
    SELECT
        e.user_id,
        DATE_TRUNC('month', MIN(e.occurred_at) FILTER (WHERE e.event_name = 'create_user'))::DATE AS signup_month,
        MAX(CASE WHEN e.event_name = 'create_user' THEN 1 ELSE 0 END) AS s1,
        MAX(CASE WHEN e.event_name = 'enter_email' THEN 1 ELSE 0 END) AS s2,
        MAX(CASE WHEN e.event_name = 'enter_info' THEN 1 ELSE 0 END) AS s3,
        MAX(CASE WHEN e.event_name = 'complete_signup' THEN 1 ELSE 0 END) AS s4
    FROM events e
    WHERE e.event_type = 'signup_flow'
    GROUP BY e.user_id
)
SELECT
    signup_month,
    SUM(s1) AS created,
    SUM(s2) AS entered_email,
    SUM(s3) AS entered_info,
    SUM(s4) AS completed,
    ROUND(100.0 * SUM(s2) / SUM(s1), 2) AS s1_to_s2_pct,
    ROUND(100.0 * SUM(s3) / SUM(s2), 2) AS s2_to_s3_pct,
    ROUND(100.0 * SUM(s4) / SUM(s3), 2) AS s3_to_s4_pct,
    ROUND(100.0 * SUM(s4) / SUM(s1), 2) AS overall_completion_pct
FROM user_funnel
GROUP BY signup_month
ORDER BY signup_month;

-- Q4: Onboarding funnel by device_category (based on user's create_user device)
WITH first_step AS (
    SELECT DISTINCT ON (user_id)
        user_id,
        device_category
    FROM events
    WHERE event_type = 'signup_flow' AND event_name = 'create_user'
    ORDER BY user_id, occurred_at
),
user_funnel AS (
    SELECT
        e.user_id,
        f.device_category,
        MAX(CASE WHEN e.event_name = 'create_user' THEN 1 ELSE 0 END) AS s1,
        MAX(CASE WHEN e.event_name = 'enter_email' THEN 1 ELSE 0 END) AS s2,
        MAX(CASE WHEN e.event_name = 'enter_info' THEN 1 ELSE 0 END) AS s3,
        MAX(CASE WHEN e.event_name = 'complete_signup' THEN 1 ELSE 0 END) AS s4
    FROM events e
    JOIN first_step f USING (user_id)
    WHERE e.event_type = 'signup_flow'
    GROUP BY e.user_id, f.device_category
)
SELECT
    device_category,
    SUM(s1) AS created,
    SUM(s2) AS entered_email,
    SUM(s3) AS entered_info,
    SUM(s4) AS completed,
    ROUND(100.0 * SUM(s2) / SUM(s1), 2) AS s1_to_s2_pct,
    ROUND(100.0 * SUM(s4) / SUM(s1), 2) AS overall_completion_pct
FROM user_funnel
GROUP BY device_category
ORDER BY created DESC;

-- Q5: Onboarding funnel by company size (solo vs small/larger team)
WITH company_sizes AS (
    SELECT company_id, COUNT(*) AS company_users
    FROM users
    GROUP BY company_id
),
user_funnel AS (
    SELECT
        e.user_id,
        CASE
            WHEN cs.company_users = 1 THEN '1 user (solo)'
            WHEN cs.company_users BETWEEN 2 AND 4 THEN '2-4 users'
            WHEN cs.company_users BETWEEN 5 AND 9 THEN '5-9 users'
            ELSE '10+ users'
        END AS company_size_bucket,
        cs.company_users,
        MAX(CASE WHEN e.event_name = 'create_user' THEN 1 ELSE 0 END) AS s1,
        MAX(CASE WHEN e.event_name = 'complete_signup' THEN 1 ELSE 0 END) AS s4
    FROM events e
    JOIN users u ON e.user_id = u.user_id
    JOIN company_sizes cs ON u.company_id = cs.company_id
    WHERE e.event_type = 'signup_flow'
    GROUP BY e.user_id, cs.company_users
)
SELECT
    company_size_bucket,
    SUM(s1) AS created,
    SUM(s4) AS completed,
    ROUND(100.0 * SUM(s4) / SUM(s1), 2) AS overall_completion_pct
FROM user_funnel
GROUP BY company_size_bucket
ORDER BY MIN(company_users);
