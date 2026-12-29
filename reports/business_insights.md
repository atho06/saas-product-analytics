# Business Insights Report — Yammer SaaS Product Usage & Retention Analytics

**Observation window:** May 1 – August 31, 2014 (user registration history: Jan 1, 2013 – Aug 31, 2014)  
**Data source:** Cleaned Yammer event logs loaded and queried in **PostgreSQL 17** (`saas_analytics`), cross-checked in **Microsoft Excel** (`excel/saas_product_dashboard.xlsx`, 0 formula errors).

> **Executive Summary:** Yammer achieved **6× monthly sign-up growth** from Jan 2013 (`332`) to Aug 2014 (`1,990`), yet engagement pulled back sharply in **August 2014** (`MAU -8.6%`, `Avg DAU -14.8%`). Diagnostic segmentation isolates two coinciding signals: **Mobile (`-24.8%`) and Tablet (`-28.0%`) MAU fell sharply while Desktop stayed flat (`-1.4%`)**, and **email click-to-open rate dropped `-15.2 pp`** despite steady open rates. Separately, **79.9% of all onboarding drop-off occurs at one step (`enter_email`)**, and **search clicks reach only 19.0% of engaged users**.

![Executive Dashboard](dashboard.png)

---

## 1. Overall Engagement, Sign-ups & Retention Snapshot

| KPI | Value | Period / Denominator |
| :--- | ---: | :--- |
| Total Registered Users | **19,066** | Jan 2013 – Aug 2014 (`9,381` active / `49.2%`, `9,685` pending / `50.8%`) |
| Engaged Users (`event_type = 'engagement'`) | **6,142** | May – Aug 2014 (`3,680` newly activated + `2,462` pre-May active) |
| Peak MAU / Avg DAU | **3,058 / 320.2** | July 2014 (`Avg DAU / MAU = 10.47%`) |
| August MAU / Avg DAU | **2,795 / 272.8** | August 2014 (`-8.6%` MAU, `-14.8%` Avg DAU vs. July) |
| Weekday vs. Weekend Avg DAU | **346.1 vs. 131.7** | 123 days (`2.6×` higher on workdays) |
| Onboarding Completion Rate | **50.42%** | `3,680 complete_signup / 7,298 create_user` (May – Aug 2014) |
| 31+ Day Inactivity Rate *(NOT churn)* | **65.49%** | `3,347 / 5,111` engaged users activated `≤ Jul 31, 2014` |

*(Methodological note: Because the dataset contains **no subscription or cancellation table**, absence of events for 31+ days is labelled **Inactivity**, never customer churn.)*

---

## 2. Seven Evidence-Backed Findings

### Finding 1 — The August Engagement Drop Concentrated on Mobile & Tablet, Not Desktop
- Total MAU grew steadily from **2,361** (May) → **2,605** (Jun) → **3,058** (Jul), then fell **`-8.60%`** to **2,795** in August (`Avg DAU` dropped **`-14.80%`**, `320.2 → 272.8`). Weekly Active Users dropped **`-12.27%`** starting the week of **2014-08-04** (`1,266`, drifting to `1,194` by Aug 25).
- **Stickiness (`Avg DAU / MAU`) declined every single month:** `11.01%` (May) → `10.77%` (Jun) → `10.47%` (Jul) → **`9.76%` (Aug)**.
- Splitting MAU by device isolates the pullback:
  - **Desktop:** `2,299` (Jul) → `2,266` (Aug) (**`-1.44%`** — essentially flat; events `-9.8%`).
  - **Mobile:** `1,784` → `1,341` (**`-24.83%`**; events **`-31.4%`**).
  - **Tablet:** `787` → `567` (**`-27.95%`**; events **`-35.0%`**).

### Finding 2 — Email Click-to-Open Rate Collapsed `-15.2 pp` in August While Open Rates Held Steady
- Across all emails sent (`sent_weekly_digest` + `sent_reengagement_email`), **Open Rate barely moved**: `33.73%` (May), `33.17%` (Jun), `33.33%` (Jul), **`34.06%` (Aug)**.
- **Click-to-Open Rate dropped abruptly in August:** `48.03%` (May) → `48.82%` (Jun) → `48.49%` (Jul) → **`33.32%` (Aug, `-15.17 pp`)**, cutting total clicks from **`2,721` to `1,992` (`-26.8%`)** despite more emails being opened (`5,611 → 5,978`).
- **Correlation vs. causation:** Both the Mobile/Tablet drop and the email click-to-open drop align in August, pointing strongly toward a **mobile deep-link, email CTA, or mobile client regression**. However, event logs alone prove **timing correlation**, not the underlying engineering defect.

### Finding 3 — Onboarding Loses 79.9% of All Dropouts at One Step (`enter_email`)
- Of **7,298** users entering the May–Aug 2014 signup flow:
  - `create_user` → `enter_email`: **4,407** (**`60.39%` conversion — `2,891` lost / `39.61%` drop**)
  - `enter_email` → `enter_info`: **3,872** (`87.86%` conversion — `535` lost)
  - `enter_info` → `complete_signup`: **3,680** (`95.04%` conversion — `192` lost)
- Step 1→2 alone accounts for **`2,891 / 3,618 = 79.91%`** of total abandonment.
- Overall completion is virtually identical across devices (`Desktop 50.53%`, `Mobile 50.19%`, `Tablet 50.53%`) and company sizes (`Solo 50.14%` vs. `10+ users 50.86%`). This indicates **platform-wide friction at email entry**, not a device-specific UI bug.

### Finding 4 — Core Social Features Succeed, While Search Shows Severe Funnel & Ranking Friction
- Core engagement adoption (out of **6,142** engaged users) is broad: `login` (`100.0%`), `home_page` (`97.1%`), `like_message` (`90.7%`), `view_inbox` (`89.5%`), `send_message` (`80.1%`).
- **Search leaks at every stage:**
  - `search_autocomplete`: **4,033** users (**`65.66%`**)
  - `search_run`: **2,178** users (**`35.46%`** — only **`54.0%`** of autocomplete users execute a search)
  - `search_click`: **1,170** users (**`19.05%`** — only **`29.0%`** of autocomplete users click any result)
- **Click position distribution suggests weak relevance ranking:** Only **`14.46%`** of clicks hit **Result #1** (`1,412`), fewer than **Result #2** (`15.32%`, `1,496`), and **`45.68%`** (`4,461 / 9,766`) of clicks land on **Results #5–#10**. *(Hypothesis to verify with relevance testing and zero-result logging.)*

### Finding 5 — Retention Decays Steeply in Weeks 1–8; 65.5% of Prior Users Are Inactive (31+ Days)
- **Monthly cohort retention (May 2014, `n=779`):** `M0: 100.0%` → **`M1: 50.71%`** → **`M2: 24.52%`** → **`M3: 15.40%`**. June (`n=873`) followed a similar path (`M1: 51.66%`, `M2: 18.33%`), while July (`n=997`) dipped slightly to **`M1: 47.54%`** (affected by the August pullback).
- **Weekly cohorts** (May 5 – Aug 18, right-censored cleanly) retain roughly **~67% at Week 1**, **~42% at Week 2**, **~20% at Week 4**, and **~10% at Week 8**.
- As of Aug 31, 2014 (restricted to users activated `≤ Jul 31`, `n=5,111` to avoid penalizing August sign-ups):
  - Active (`0–7d`): **614 (`12.01%`)** | Cooling (`8–14d`): **332 (`6.50%`)** | At Risk (`15–30d`): **818 (`16.00%`)** | **Inactive (`31+d`): 3,347 (`65.49%`)**.
- **Pre-May legacy plateau:** `2013 Q1–2014 Q1` activation cohorts all show **`37.9%–41.5%`** returning during May–Aug 2014, suggesting a durable core of long-term workplace users.

### Finding 6 — Large Segment Gaps by `user_type` and Primary Device
- **`user_type` (unlabelled raw codes `1`, `2`, `3`):**
  - **Type 1** (`n=1,785`, `682` May–Jul cohort): **`117.5` avg events/user**, **`30.06%` Week-4 retention**, `63.93%` inactive.
  - **Type 2** (`n=1,727`, `775` cohort): **`35.6` avg events/user**, **`15.23%` W4 retention**, `75.35%` inactive.
  - **Type 3** (`n=2,630`, `1,192` cohort): **`19.1` avg events/user**, **`13.67%` W4 retention**, `73.41%` inactive.
  - *Type 1 retains at **2.2× the rate of Type 3** and generates **6.2× more events/user**.*
- **Primary device category (May–Jul cohorts):** Desktop (**`20.30%` W4**, `68.63%` inactive) outperforms Mobile (**`15.64%` W4**, `74.97%` inactive) and Tablet (**`14.87%` W4**, `78.44%` inactive).
- **Company size shows modest differences:** `2–4 user` teams retain best (**`21.02%` W4**), ahead of `10+` (`18.64%`), solo (`18.07%`), and `5–9` (`16.05%`).

### Finding 7 — Early Engagement Breadth Correlates With Staying Active
- Controlling for activation tenure (**May–Jun 2014 cohorts only**, ≥60 days observed):
  - **Retained (`≤14d` inactive, `n=148`):** `19.49` avg first-7d events | **`6.65` distinct features** | **`96.6%` sent a message** | **`55.4%` ran search** | `100.0%` clicked email.
  - **Inactive (`31+d`, `n=1,372`):** `17.04` avg first-7d events | **`5.60` distinct features** | **`77.8%` sent a message** | **`31.6%` ran search** | `83.4%` clicked email.
- **Correlation ≠ causation:** Users who stay active naturally accumulate more opportunities to adopt features and click emails (selection bias). The cleaner leading indicator is **first-7-day activity** (`19.49` vs `17.04`), which should be tested via onboarding experiments rather than treated as proof that forcing a search click causes retention.

---

## 3. Prioritised Recommendations for the Product Team

| Priority | Action | Evidence Basis | Owner | Impact / Effort | Success Metric |
| :---: | :--- | :--- | :--- | :---: | :--- |
| **P0** | **Audit August email links, mobile deep-links, and iOS/Android releases** (check broken redirects, auth walls, and crash logs starting week of `2014-08-04`). | Mobile MAU `-24.8%`, Tablet `-28.0%`, email Click-to-Open `-15.2 pp` while Desktop stayed `-1.4%`. | Engineering + Growth | **High / Low** | Restore email Click-to-Open to `≥46%` & Mobile MAU to July baseline (`~1,780`). |
| **P1** | **Redesign Step 1→2 of onboarding (`create_user` → `enter_email`)** — test SSO/Google Workspace sign-up, copy clarity, and single-screen form; measure *why* 2,891 users leave before submitting email. | `79.9%` (`2,891 / 3,618`) of all onboarding abandonment occurs here, uniformly across all devices. | Product + UX | **High / Medium** | Raise `create_user` → `enter_email` from `60.4%` to `≥72%` (+~500 activated users/4mo). |
| **P2** | **Audit search autocomplete & ranking relevance** — log zero-result queries, boost top-match recency/social signals, and inspect why Result #1 trails Result #2. | Only `29.0%` of autocomplete users click a result; `45.7%` of clicks fall on Results #5–#10. | Search / Product | **Medium / Medium** | Raise `search_run → search_click` from `53.7%` to `≥65%` and Result #1 share from `14.5%` to `≥25%`. |
| **P3** | **Document `user_type` definitions and run targeted Week-1 activation nudges for Types 2 & 3** (prompting first `send_message` and digest setup during Days 1–7). | Type 1 retains `30.1%` at W4 vs. Type 2 (`15.2%`) and Type 3 (`13.7%`). | Product Analytics + Lifecycle | **Medium / Low** | Lift Week-4 retention of Types 2 & 3 by `+3–5 pp` in controlled A/B test. |
| **P4** | **Instrument proper lifecycle & billing tracking** — add explicit `session_id`, client `app_version`, `zero_result` search events, and subscription/cancellation status. | Removes major blind spots (`Inactivity ≠ Churn`, no app version for bug isolation). | Data Engineering | **High (long-term) / Medium** | Enable true churn reporting, release-level regression monitoring, and session depth KPIs. |

---

## 4. Limitations & Methodological Caveats

1. **No subscription, plan tier, or cancellation table:** Cannot measure customer churn, MRR, or NRR. All `31+ day` metrics measure **inactivity only**.
2. **Partial observation window:** `users` covers **20 months** (`Jan 2013 – Aug 2014`), whereas `events` and `emails` only cover **4 months** (`May – Aug 2014`). Multi-quarter cohort decay beyond Month 3 cannot be directly measured.
3. **Unlabelled `user_type` codes:** Values `1`, `2`, and `3` have no official lookup dictionary in the source dataset; segmentation reports them accurately as raw codes without inventing personas.
4. **No `session_id`, app version, or OS version:** Prevents session-duration metrics and direct verification of a specific August mobile build regression.
5. **Synthetic dataset characteristics:** The dataset originates from Mode Analytics' public tutorial schema. Notably, `activation_minutes` falls in a tight normal range (**`0.82–2.10 min`**, median `1.48 min`, std `0.17 min`) and onboarding completion is flat across devices—both cleaner than typical production SaaS telemetry. Insights demonstrate **end-to-end analytical methodology**, not live Yammer production metrics.
6. **Small segment variance:** Countries/languages with fewer than ~100 cohort users (e.g., `korean`, `n=48`) fluctuate sharply and were not used to drive primary recommendations.
