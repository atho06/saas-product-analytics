-- ============================================================================
-- 01_database_setup.sql
-- Purpose: Create normalized PostgreSQL schema for Yammer Product Usage Analytics.
-- Target database: saas_analytics (created by python/load_to_postgres.py)
-- ============================================================================

DROP TABLE IF EXISTS emails;
DROP TABLE IF EXISTS events;
DROP TABLE IF EXISTS users;

-- ----------------------------------------------------------------------------
-- 1. USERS (dimension table: 1 row per registered user)
-- ----------------------------------------------------------------------------
CREATE TABLE users (
    user_id            INTEGER      PRIMARY KEY,
    created_at         TIMESTAMP    NOT NULL,
    company_id         INTEGER      NOT NULL,
    language           VARCHAR(30)  NOT NULL,
    activated_at       TIMESTAMP    NULL,          -- NULL expected when state = 'pending'
    state              VARCHAR(20)  NOT NULL CHECK (state IN ('active', 'pending')),
    activation_minutes NUMERIC(8,2) NULL,          -- NULL when pending; minutes from created_at to activated_at
    CONSTRAINT chk_activation_state CHECK (
        (state = 'pending' AND activated_at IS NULL)
        OR (state = 'active' AND activated_at IS NOT NULL AND activated_at >= created_at)
    )
);

-- ----------------------------------------------------------------------------
-- 2. EVENTS (fact table: 1 row per product or signup_flow event)
-- Note: user_type is intentionally nullable because 100% of pre-activation
--       signup_flow events (create_user, enter_email, enter_info) occur
--       before a user receives a user_type code.
-- ----------------------------------------------------------------------------
CREATE TABLE events (
    event_id        BIGSERIAL    PRIMARY KEY,
    user_id         INTEGER      NOT NULL REFERENCES users(user_id),
    occurred_at     TIMESTAMP    NOT NULL,
    event_type      VARCHAR(30)  NOT NULL CHECK (event_type IN ('engagement', 'signup_flow')),
    event_name      VARCHAR(60)  NOT NULL,
    feature_group   VARCHAR(60)  NOT NULL,         -- collapses search_click_result_1..10 -> search_click
    location        VARCHAR(60)  NOT NULL,
    device          VARCHAR(60)  NOT NULL,
    device_category VARCHAR(20)  NOT NULL CHECK (device_category IN ('Desktop', 'Mobile', 'Tablet')),
    user_type       SMALLINT     NULL CHECK (user_type IN (1, 2, 3))
);

-- ----------------------------------------------------------------------------
-- 3. EMAILS (fact table: 1 row per email dispatch/open/click event)
-- ----------------------------------------------------------------------------
CREATE TABLE emails (
    email_event_id  BIGSERIAL    PRIMARY KEY,
    user_id         INTEGER      NOT NULL REFERENCES users(user_id),
    occurred_at     TIMESTAMP    NOT NULL,
    action          VARCHAR(40)  NOT NULL CHECK (
                        action IN (
                            'sent_weekly_digest',
                            'sent_reengagement_email',
                            'email_open',
                            'email_clickthrough'
                        )
                    ),
    user_type       SMALLINT     NOT NULL CHECK (user_type IN (1, 2, 3))
);

-- ----------------------------------------------------------------------------
-- Indexes to speed up time-series, funnel, cohort, and segmentation queries
-- ----------------------------------------------------------------------------
CREATE INDEX idx_users_created_at       ON users(created_at);
CREATE INDEX idx_users_company_id       ON users(company_id);
CREATE INDEX idx_users_state            ON users(state);

CREATE INDEX idx_events_user_id         ON events(user_id);
CREATE INDEX idx_events_occurred_at     ON events(occurred_at);
CREATE INDEX idx_events_type_name       ON events(event_type, event_name);
CREATE INDEX idx_events_feature_group   ON events(feature_group);
CREATE INDEX idx_events_device_category ON events(device_category);
CREATE INDEX idx_events_user_type       ON events(user_type);

CREATE INDEX idx_emails_user_id         ON emails(user_id);
CREATE INDEX idx_emails_occurred_at     ON emails(occurred_at);
CREATE INDEX idx_emails_action          ON emails(action);
