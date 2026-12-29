-- ============================================================================
-- 03_data_quality.sql
-- Purpose: Automated SQL data quality checks against PostgreSQL tables.
--          Every check should return issue_count = 0 (or match expected rules).
-- ============================================================================

-- Unified quality audit scorecard
SELECT check_name, issue_count, expected, status
FROM (
    -- 1. Orphan user_ids in events
    SELECT
        'orphan_events_user_id' AS check_name,
        COUNT(*) AS issue_count,
        0 AS expected,
        CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END AS status
    FROM events e
    LEFT JOIN users u ON e.user_id = u.user_id
    WHERE u.user_id IS NULL

    UNION ALL

    -- 2. Orphan user_ids in emails
    SELECT
        'orphan_emails_user_id',
        COUNT(*),
        0,
        CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
    FROM emails m
    LEFT JOIN users u ON m.user_id = u.user_id
    WHERE u.user_id IS NULL

    UNION ALL

    -- 3. Events occurring before user created_at
    SELECT
        'events_before_signup',
        COUNT(*),
        0,
        CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
    FROM events e
    JOIN users u ON e.user_id = u.user_id
    WHERE e.occurred_at < u.created_at

    UNION ALL

    -- 4. Users with activated_at < created_at
    SELECT
        'activated_before_created',
        COUNT(*),
        0,
        CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
    FROM users
    WHERE activated_at IS NOT NULL AND activated_at < created_at

    UNION ALL

    -- 5. Exact duplicate event records remaining
    SELECT
        'exact_duplicate_events',
        COUNT(*) - COUNT(DISTINCT (user_id, occurred_at, event_type, event_name, location, device, COALESCE(user_type, -1))),
        0,
        CASE
            WHEN COUNT(*) - COUNT(DISTINCT (user_id, occurred_at, event_type, event_name, location, device, COALESCE(user_type, -1))) = 0
            THEN 'PASS' ELSE 'FAIL'
        END
    FROM events

    UNION ALL

    -- 6. Engagement events missing user_type (must be 0; only pre-activation signup_flow may be NULL)
    SELECT
        'engagement_null_user_type',
        COUNT(*),
        0,
        CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
    FROM events
    WHERE event_type = 'engagement' AND user_type IS NULL

    UNION ALL

    -- 7. complete_signup events missing user_type (must be 0)
    SELECT
        'complete_signup_null_user_type',
        COUNT(*),
        0,
        CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
    FROM events
    WHERE event_name = 'complete_signup' AND user_type IS NULL

    UNION ALL

    -- 8. Previously fixed typos should no longer exist
    SELECT
        'typo_portugese_remaining',
        COUNT(*),
        0,
        CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
    FROM users
    WHERE language = 'portugese'

    UNION ALL

    SELECT
        'typo_samsumg_remaining',
        COUNT(*),
        0,
        CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
    FROM events
    WHERE device = 'samsumg galaxy tablet'

    UNION ALL

    -- 9. Users with inconsistent user_type across events
    SELECT
        'multi_user_type_in_events',
        COUNT(*),
        0,
        CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
    FROM (
        SELECT user_id
        FROM events
        WHERE user_type IS NOT NULL
        GROUP BY user_id
        HAVING COUNT(DISTINCT user_type) > 1
    ) t

    UNION ALL

    -- 10. user_type mismatch between events and emails
    SELECT
        'user_type_mismatch_events_emails',
        COUNT(*),
        0,
        CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
    FROM (
        SELECT user_id, MIN(user_type) AS ut FROM events WHERE user_type IS NOT NULL GROUP BY user_id
    ) ev
    JOIN (
        SELECT user_id, MIN(user_type) AS ut FROM emails GROUP BY user_id
    ) em ON ev.user_id = em.user_id
    WHERE ev.ut <> em.ut
) checks;
