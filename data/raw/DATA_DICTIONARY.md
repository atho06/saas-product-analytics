# Raw Data Dictionary

Source: Mode Analytics / ThoughtSpot public Yammer tutorial dataset, downloaded from `https://github.com/jkurdys/yammer` (`main`, `data/` folder) on 2026-12-29.

Files in `data/raw/` are left untouched. All cleaned outputs go to `data/processed/`.

## Files

| File | Rows | Cols | Size (bytes) | Date range |
| --- | ---: | ---: | ---: | --- |
| `yammer_users.csv` | 19,066 | 6 | 1,155,509 | `created_at`: 2013-01-01 to 2014-08-31 |
| `yammer_events.csv` | 340,832 | 7 | 26,791,281 | `occurred_at`: 2014-05-01 to 2014-08-31 |
| `yammer_emails.csv` | 90,389 | 4 | 4,496,193 | `occurred_at`: 2014-05-01 to 2014-08-31 |
| `dimension_rollup_periods.csv` | 56,002 | 6 | 6,044,515 | `time_id`: 2012-12-30 to 2015-12-31 |

## Columns

### `yammer_users.csv` (1 row per user)
| Column | Raw type | Nulls | Notes |
| --- | --- | ---: | --- |
| `user_id` | float64 | 0 | Unique user ID (19,066). Stored as `.0` floats, cast to int in cleaning. |
| `created_at` | string | 0 | Account creation timestamp (`2013-01-01 04:38:30` to `2014-08-31 20:40:32`). |
| `company_id` | float64 | 0 | Company ID (13,198 unique). Stored as `.0` floats. |
| `language` | string | 0 | 12 values. Contains typo `'portugese'` and label `'indian'`. |
| `activated_at` | string | 9,685 | Null for all `pending` users. |
| `state` | string | 0 | `pending` (9,685) or `active` (9,381). |

### `yammer_events.csv` (1 row per event)
| Column | Raw type | Nulls | Notes |
| --- | --- | ---: | --- |
| `user_id` | float64 | 0 | Links to `yammer_users.user_id` (9,760 users, 0 orphans). |
| `occurred_at` | string | 0 | Event timestamp (`2014-05-01 00:54:09` to `2014-08-31 23:03:39`). |
| `event_type` | string | 0 | `engagement` (321,575) or `signup_flow` (19,257). |
| `event_name` | string | 0 | 21 distinct actions (logins, messages, search, signup steps). |
| `location` | string | 0 | 47 countries/territories. |
| `device` | string | 0 | 26 device names (contains typo `'samsumg galaxy tablet'`). |
| `user_type` | float64 | 15,577 | Segment code (`1`, `2`, `3`, or null). Stored as `.0` floats. |

### `yammer_emails.csv` (1 row per email event)
| Column | Raw type | Nulls | Notes |
| --- | --- | ---: | --- |
| `user_id` | float64 | 0 | Links to `yammer_users.user_id` (6,179 users, 0 orphans). |
| `occurred_at` | string | 0 | Timestamp (`2014-05-01 09:28:25` to `2014-08-31 23:00:42`). |
| `action` | string | 0 | `sent_weekly_digest` (57,267), `email_open` (20,459), `email_clickthrough` (9,010), `sent_reengagement_email` (3,653). |
| `user_type` | float64 | 0 | Segment code (`1`, `2`, `3`). Stored as `.0` floats. |

### `dimension_rollup_periods.csv`
Calendar helper table from Mode (`period_id`: `1`, `2`, `1007`, `1028`, `2001`, `2007`). Kept in `data/raw/` for reference only; PostgreSQL `DATE_TRUNC` replaces it in our queries.

## Things spotted during initial inspection

1. IDs and `user_type` are saved as `.0` floats instead of integers.
2. `yammer_events.csv` has 7 exact duplicate rows (0 in the other files).
3. `yammer_events.csv` has 15,577 null values in `user_type` (checked in cleaning: all of them are pre-activation signup events).
4. Spelling errors: `'portugese'` in `language` (510 rows) and `'samsumg galaxy tablet'` in `device` (1,920 rows). `'indian'` is also used as a language value (583 rows).
5. Basic integrity checks passed: 0 orphan `user_id`s, 0 `activated_at < created_at`, 0 `pending` users with `activated_at`, and 0 events before signup.

## Limitations

- No subscription, plan, or cancellation table, so this dataset cannot measure true customer churn or revenue (MRR/ARR).
- `yammer_users` starts in Jan 2013, while events and emails only start in May 2014 (9,306 users have no events in the window).
- No `session_id` column, so activity is tracked at the user-day/week/month level.
- `user_type` values `1`, `2`, `3` have no official descriptions in the source files.
- Older educational dataset (2013-2014) from Mode's tutorial schema.
