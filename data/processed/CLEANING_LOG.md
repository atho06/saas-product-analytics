# Data Cleaning Log

Produced by [`python/data_cleaning.ipynb`](../../python/data_cleaning.ipynb).

## Row counts before and after

| Table | Raw | Cleaned | Removed | Output file |
| --- | ---: | ---: | ---: | --- |
| Users | 19,066 | 19,066 | 0 | `data/processed/users_clean.csv` |
| Events | 340,832 | 340,825 | 7 | `data/processed/events_clean.csv` |
| Emails | 90,389 | 90,389 | 0 | `data/processed/emails_clean.csv` |

`dimension_rollup_periods.csv` stays in `data/raw/` only; PostgreSQL `DATE_TRUNC` handles weekly/monthly grouping cleanly.

## What was changed (and what was kept)

| Issue | Table / column | Count | Action | Why |
| --- | --- | ---: | --- | --- |
| `.0` float IDs | All 3 tables | All rows | Cast to `int64` (`Int64` for `events.user_type`) | IDs and segment codes are integers, not floats |
| String timestamps | All 3 tables | All rows | Parsed to datetime | Needed for date math and PostgreSQL loading |
| Exact duplicate rows | `events` | 7 dropped | `drop_duplicates()` | Identical user, timestamp, event, location, device, and `user_type` (6 `search_click_result_*`, 1 `login`), likely double-logged |
| Same-second multi-device rows | `events` | 4 kept (2 pairs) | Kept | Same timestamp on two different devices (e.g. `asus chromebook` + `nexus 7`), plausible concurrent use |
| Null `user_type` | `events` | 15,577 kept | Kept as `NULL` | All 15,577 are pre-activation `signup_flow` rows (`create_user`: 7,298, `enter_email`: 4,407, `enter_info`: 3,872). Dropping them would break the funnel |
| Null `activated_at` | `users` | 9,685 kept | Kept as `NULL` | Matches `state = 'pending'` 1-to-1 |
| `'portugese'` typo | `users.language` | 510 rows | Renamed to `'portuguese'` | Clear spelling error; kept `'indian'` (583 rows) untouched so I don't guess what it means |
| `'samsumg galaxy tablet'` typo | `events.device` | 1,920 rows | Renamed to `'samsung galaxy tablet'` | Clear spelling error |

## Extra columns added

Raw columns were kept as-is. I added three helper columns for SQL and Excel:

- `users_clean.csv` -> `activation_minutes`: minutes from `created_at` to `activated_at` (`NULL` when pending).
- `events_clean.csv` -> `device_category`: maps all 26 device strings into `Desktop` (10), `Mobile` (9), or `Tablet` (7).
- `events_clean.csv` -> `feature_group`: groups `search_click_result_1..10` into `search_click` while keeping `event_name`.

## Checks passed after cleaning

- `users.user_id` is unique (19,066 rows)
- 0 orphan `user_id`s in `events` or `emails`
- 0 users with `activated_at < created_at`
- 0 events logged before `created_at`
- `state = 'pending'` matches `activated_at IS NULL` on every row
- Each user keeps the same `user_type` across `events` and `emails` (0 mismatches across 5,892 overlapping users)
- 0 exact duplicates left in `events` or `emails`
