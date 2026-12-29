# Raw Data Dictionary — Yammer Product Usage Dataset

## Source
- **Original dataset:** Mode Analytics / ThoughtSpot public tutorial dataset (*Yammer Product Analytics / User Engagement*)
- **Downloaded mirror:** `https://github.com/jkurdys/yammer` (`main` branch, `data/` directory)
- **Download date:** 2026-12-29
- **Important:** Files in `data/raw/` are **immutable**. Do not edit them directly; all cleaning outputs go to `data/processed/`.

---

## Files Summary

| File | Rows | Columns | Size (bytes) | Date Range |
| :--- | ---: | ---: | ---: | :--- |
| `yammer_users.csv` | 19,066 | 6 | 1,155,509 | `created_at`: 2013-01-01 to 2014-08-31 |
| `yammer_events.csv` | 340,832 | 7 | 26,791,281 | `occurred_at`: 2014-05-01 to 2014-08-31 |
| `yammer_emails.csv` | 90,389 | 4 | 4,496,193 | `occurred_at`: 2014-05-01 to 2014-08-31 |
| `dimension_rollup_periods.csv` | 56,002 | 6 | 6,044,515 | `time_id`: 2012-12-30 to 2015-12-31 |

---

## Column Reference

### 1. `yammer_users.csv` (1 row per user)
| Column | Raw Type | Nulls | Notes |
| :--- | :--- | ---: | :--- |
| `user_id` | float64 | 0 | Unique user identifier (`19,066` unique). Stored as `.0` floats — cast to `INTEGER`. |
| `created_at` | string (timestamp) | 0 | Account creation timestamp (UTC). Range: `2013-01-01 04:38:30` to `2014-08-31 20:40:32`. |
| `company_id` | float64 | 0 | Company/organization identifier (`13,198` unique). Stored as `.0` floats — cast to `INTEGER`. |
| `language` | string | 0 | Preferred language (12 distinct values; note spelling `'portugese'`). |
| `activated_at` | string (timestamp) | 9,685 | Activation timestamp. Null exactly for all `pending` users. |
| `state` | string | 0 | Account state: `pending` (9,685) or `active` (9,381). |

### 2. `yammer_events.csv` (1 row per user event)
| Column | Raw Type | Nulls | Notes |
| :--- | :--- | ---: | :--- |
| `user_id` | float64 | 0 | Foreign key to `yammer_users.user_id` (`9,760` unique users; 0 orphan IDs). |
| `occurred_at` | string (timestamp) | 0 | Event timestamp. Range: `2014-05-01 00:54:09` to `2014-08-31 23:03:39`. |
| `event_type` | string | 0 | Category: `engagement` (321,575) or `signup_flow` (19,257). |
| `event_name` | string | 0 | 21 distinct actions across login, core features, search, and signup flow. |
| `location` | string | 0 | Country/location (47 unique values). |
| `device` | string | 0 | Device model/name (26 unique values). |
| `user_type` | float64 | 15,577 | Numeric user segment code (`1`, `2`, `3`, or null). Stored as `.0` floats. |

### 3. `yammer_emails.csv` (1 row per email event)
| Column | Raw Type | Nulls | Notes |
| :--- | :--- | ---: | :--- |
| `user_id` | float64 | 0 | Foreign key to `yammer_users.user_id` (`6,179` unique users; 0 orphan IDs). |
| `occurred_at` | string (timestamp) | 0 | Email event timestamp. Range: `2014-05-01 09:28:25` to `2014-08-31 23:00:42`. |
| `action` | string | 0 | `sent_weekly_digest` (57,267), `email_open` (20,459), `email_clickthrough` (9,010), `sent_reengagement_email` (3,653). |
| `user_type` | float64 | 0 | Numeric user segment code (`1`, `2`, `3`). Stored as `.0` floats. |

### 4. `dimension_rollup_periods.csv` (calendar rollup helper)
| Column | Raw Type | Nulls | Notes |
| :--- | :--- | ---: | :--- |
| `period_id` | float64 | 0 | Period type identifier (`1`, `2`, `1007`, `1028`, `2001`, `2007`). |
| `time_id` | string (timestamp) | 0 | Reference timestamp. |
| `pst_start` / `pst_end` | string (timestamp) | 0 | Window bounds in PST. |
| `utc_start` / `utc_end` | string (timestamp) | 0 | Window bounds in UTC. |

---

## Initial Data Quality Observations (To Investigate in Cleaning)
1. **ID columns stored as floats** (`.0`) instead of integers across all CSVs.
2. **Exact duplicates:** `yammer_events.csv` contains **7 exact duplicate rows**. (0 in the other 3 files.)
3. **Missing `user_type`:** `yammer_events.csv` has **15,577 NULL** values in `user_type`.
4. **Category spelling:** `yammer_users.language` contains `'portugese'` (510 rows) instead of `'portuguese'`, and `'indian'` (583 rows) as a language label.
5. **Cross-table integrity passes initial checks:**
   - 0 orphan `user_id`s in `events` or `emails`.
   - 0 users with `activated_at < created_at`.
   - 0 `pending` users with non-null `activated_at`; 0 `active` users with null `activated_at`.
   - 0 events occurring before the user's `created_at`.

---

## Known Limitations
- **No subscription, plan tier, or cancellation table:** This dataset does **not** support true customer churn or revenue (MRR/ARR) analysis. Periods without events must be labelled as **inactivity**, never customer churn.
- **Partial event history:** `yammer_users` starts `2013-01-01`, but `yammer_events` and `yammer_emails` only cover **4 months** (`2014-05-01` to `2014-08-31`). Consequently, 9,306 users have zero recorded events in the observation window.
- **No explicit session ID:** Activity is event-level, so engagement metrics use daily/weekly/monthly active users rather than session-based duration.
- **Unlabelled `user_type` codes:** Values `1`, `2`, and `3` have no official lookup dictionary in the source files; they must be analyzed cautiously and documented as raw codes unless verified from data patterns.
- **Historical & educational dataset:** Data dates to 2013–2014 and originates from Mode Analytics' public tutorial schema.
