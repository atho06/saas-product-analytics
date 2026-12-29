# Business Insights Report: Yammer Usage & Retention

Observation window: May 1 to Aug 31, 2014 (user signups go back to Jan 1, 2013).
Queries were run on PostgreSQL 17 (`saas_analytics`) and cross-checked against `excel/saas_product_dashboard.xlsx` (0 formula errors, logs in `reports/verification/`).

## Short summary

Signups grew 6x from Jan 2013 (332) to Aug 2014 (1,990), so acquisition looked healthy. The problem shows up in August 2014 usage: MAU dropped 8.6% (3,058 to 2,795) and average DAU fell 14.8% (320.2 to 272.8). Breaking the numbers down by device shows desktop barely moved (-1.4%), while mobile (-24.8%) and tablet (-28.0%) fell sharply. Email click-to-open rate dropped 15.2 percentage points in the same month even though open rates stayed flat.

Outside of August, two other issues stand out across all four months: almost 80% of signup dropouts happen right at `enter_email`, and search rarely ends in a click (19.0% of engaged users, with result #2 beating result #1).

![Dashboard](dashboard.png)

## Headline numbers

| Metric | Value | Scope / denominator |
| --- | ---: | --- |
| Registered users | 19,066 | Jan 2013 - Aug 2014 (9,381 active / 49.2%, 9,685 pending / 50.8%) |
| Engaged users | 6,142 | May - Aug 2014 (`event_type = 'engagement'` only; 3,680 new + 2,462 pre-May) |
| Peak MAU / avg DAU | 3,058 / 320.2 | July 2014 (stickiness 10.47%) |
| August MAU / avg DAU | 2,795 / 272.8 | August 2014 (-8.6% MAU, -14.8% avg DAU vs July) |
| Weekday vs weekend DAU | 346.1 vs 131.7 | 123 days (2.6x higher on weekdays) |
| Onboarding completion | 50.42% | 3,680 `complete_signup` / 7,298 `create_user` (May - Aug 2014) |
| 31+ day inactivity | 65.49% | 3,347 / 5,111 engaged users activated on or before Jul 31 |

I kept 31+ day inactivity separate from churn everywhere because the dataset has no subscription or cancellation table.

## Findings

### 1. August usage dropped mostly on mobile and tablet

MAU rose from 2,361 (May) to 2,605 (Jun) to 3,058 (Jul), then fell to 2,795 in August (-8.6%). WAU took its biggest weekly hit in the week of 2014-08-04 (-12.27% to 1,266) and kept sliding to 1,194 by Aug 25. Stickiness (avg DAU / MAU) edged down every month: 11.01% in May, 10.77% in June, 10.47% in July, and 9.76% in August.

By device category (July to August):
- Desktop: 2,299 to 2,266 (-1.44%, events -9.8%)
- Mobile: 1,784 to 1,341 (-24.83%, events -31.4%)
- Tablet: 787 to 567 (-27.95%, events -35.0%)

Desktop holding steady rules out a general company-wide outage or a sudden drop in desktop traffic.

### 2. Email click-to-open rate fell sharply in August while opens stayed flat

Across weekly digests and re-engagement emails:
- Open rate: 33.73% (May), 33.17% (Jun), 33.33% (Jul), 34.06% (Aug)
- Click-to-open rate: 48.03% (May), 48.82% (Jun), 48.49% (Jul), 33.32% (Aug)
- Total clicks: 2,721 in July down to 1,992 in August (-26.8%), even though opens went up (5,611 to 5,978).

People were still opening emails in August, just not clicking through. Combined with the mobile/tablet drop, that points toward a broken mobile link, email redirect, or mobile client bug. Still, this is a timing correlation in event logs, not direct proof of a specific bug. Engineering would need to check release notes and server logs around early August.

### 3. Nearly 80% of onboarding drop-off happens at `enter_email`

For the 7,298 users in the May-Aug 2014 signup flow:
- `create_user` -> `enter_email`: 4,407 users (60.39% step conversion, 2,891 dropped)
- `enter_email` -> `enter_info`: 3,872 users (87.86% step conversion, 535 dropped)
- `enter_info` -> `complete_signup`: 3,680 users (95.04% step conversion, 192 dropped)

That first transition accounts for 79.91% of all dropouts (2,891 / 3,618). Once users enter their email, most finish. Completion rates barely differ across devices (desktop 50.53%, mobile 50.19%, tablet 50.53%) or company sizes (solo 50.14%, 10+ users 50.86%), so this looks like a general friction issue at the email step rather than a mobile layout bug.

### 4. Search gets abandoned more often than core features

Out of 6,142 engaged users, core feature adoption is high: `login` (100.0%), `home_page` (97.1%), `like_message` (90.7%), `view_inbox` (89.5%), and `send_message` (80.1%).

Search tells a different story:
- `search_autocomplete`: 4,033 users (65.66%)
- `search_run`: 2,178 users (35.46%, or 54.0% of autocomplete users)
- `search_click`: 1,170 users (19.05%, or 29.0% of autocomplete users)

Of the 9,766 search clicks, position #1 got 1,412 (14.46%), slightly less than position #2 at 1,496 (15.32%). Positions #5 through #10 got 4,461 clicks (45.68%). That suggests search ranking may be weak, though we don't have query text or zero-result logs to confirm it directly.

### 5. Retention drops fast in the first two months, and 65.5% of prior users are inactive

May 2014 cohort (n = 779): M0 100%, M1 50.71%, M2 24.52%, M3 15.40%. June (n = 873) hit 51.66% in M1 and 18.33% in M2. July (n = 997) dropped a bit to 47.54% in M1, likely pulled down by the August dip.

Weekly cohorts (May 5 to Aug 18, right-censored so incomplete weeks stay blank) average roughly 67% in Week 1, 42% in Week 2, 20% in Week 4, and 10% in Week 8.

Looking at users activated on or before Jul 31 (n = 5,111, excluding August signups so they aren't unfairly counted):
- Active (0-7 days): 614 (12.01%)
- Cooling (8-14 days): 332 (6.50%)
- At risk (15-30 days): 818 (16.00%)
- Inactive (31+ days): 3,347 (65.49%)

Pre-May legacy cohorts (2013 Q1 to 2014 Q1) all show 37.9%-41.5% coming back at least once during May-Aug 2014, so there is a stable core of older workplace users.

### 6. Big differences across `user_type` and primary device

By `user_type` (raw codes 1, 2, 3, May-Jul cohorts for W4 and inactivity):
- Type 1 (n = 1,785 engaged, 682 in cohort): 117.5 avg events/user, 30.06% W4 retention, 63.93% inactive
- Type 2 (n = 1,727 engaged, 775 in cohort): 35.6 avg events/user, 15.23% W4 retention, 75.35% inactive
- Type 3 (n = 2,630 engaged, 1,192 in cohort): 19.1 avg events/user, 13.67% W4 retention, 73.41% inactive

Type 1 retains 2.2x better than Type 3 and generates over 6x as many events per user. Because the dataset doesn't explain what 1, 2, and 3 represent, the first practical step is getting the lookup definition from product/engineering.

By primary device: desktop (20.30% W4, 68.63% inactive) holds up better than mobile (15.64% W4, 74.97% inactive) and tablet (14.87% W4, 78.44% inactive). Company size differences are smaller (2-4 users at 21.02% W4, 10+ at 18.64%, solo at 18.07%, 5-9 at 16.05%).

### 7. Users who stay active tend to use more features and engage slightly earlier

Comparing May-Jun 2014 cohorts only (so everyone had at least 60 days observed):
- Retained (inactive <= 14 days, n = 148): 19.49 avg first-7d events, 6.65 distinct features, 96.6% sent a message, 55.4% ran search, 100.0% clicked an email.
- Inactive (31+ days, n = 1,372): 17.04 avg first-7d events, 5.60 distinct features, 77.8% sent a message, 31.6% ran search, 83.4% clicked an email.

Be careful reading this: active users stick around longer, so they naturally get more chances to click emails and try features (selection bias). The first-7-day event count (19.49 vs 17.04) is a cleaner early signal, and even that should be A/B tested before assuming nudging feature usage directly causes retention.

## Recommendations (in priority order)

| Priority | What to do | Why | How to measure success |
| --- | --- | --- | --- |
| 1 | Check August email links, mobile deep-links, and iOS/Android releases around Aug 4 | Mobile (-24.8%), tablet (-28.0%), and email click-to-open (-15.2 pp) all dropped while desktop held (-1.4%) | Click-to-open back near 46%+ and mobile MAU back toward July levels (~1,780) |
| 2 | Simplify `create_user` -> `enter_email` (test clearer copy, SSO/work email options, fewer steps) | 79.9% of signup abandonment (2,891 users) happens here on every device type | Step 1->2 conversion up from 60.4% to 72%+ |
| 3 | Review search autocomplete and ranking; start logging zero-result queries | Only 29.0% of autocomplete users click a result; 45.7% of clicks go to ranks 5-10 | `search_run -> search_click` up from 53.7% to 65%+ and higher rank-1 click share |
| 4 | Define `user_type` 1/2/3 internally and test Day 1-7 activation nudges for types 2 and 3 | Type 1 keeps 30.1% at W4 vs 15.2% (type 2) and 13.7% (type 3) | +3-5 pp lift in W4 retention for types 2 and 3 in an A/B test |
| 5 | Track `session_id`, `app_version`, zero-result searches, and billing/cancellation status | Fixes the biggest blind spots in the current schema | True churn tracking and faster release debugging |

## Limitations

- No billing, plan tier, or cancellation table, so 31+ day absence means inactivity, not churn.
- Event and email logs only cover 4 months (May-Aug 2014), even though signups go back to Jan 2013. Retention beyond Month 3 cannot be measured for new cohorts.
- `user_type` values 1, 2, and 3 are unlabelled in the raw files.
- No `session_id`, app version, or OS version, so I couldn't measure session length or tie the August dip to a specific app build.
- This is a public synthetic tutorial dataset from Mode Analytics. Activation times fall tightly between 0.82 and 2.10 minutes (median 1.48, std 0.17) and onboarding conversion is nearly flat across devices, which is cleaner than real production logs.
- Countries and languages with under ~100 users in the May-Jul cohort (like `korean`, n = 48) move around a lot, so I avoided basing recommendations on them.
