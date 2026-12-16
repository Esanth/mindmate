# MindMate: backlog traceability

Every one of the 15 P03 stories, each acceptance criterion (from the source workbook's Definition of Done),
where it is built, and how it is checked. Tests live in `tests/`; the latest run is in
[test-results.txt](test-results.txt) (92 passed, 7 Dec 2026).

Legend: **Auto** = automated test · **Demo** = verified by hand in the browser · **Team** = needs a person (see the open items at the end of this file)

## Sprint 1 (24 points)

### P03-US01 · E1 Mood Check-in · 3 pts · Must
*As a student, I want to record my mood on a five-point scale with an optional note, so that I can notice how I feel over time.*

| Acceptance criterion | Built in | Checked by |
|---|---|---|
| Signed in, submit a check-in → date, mood score and note saved against my account | `POST /api/checkins` (`app.py`), Check-in screen (`views/student.js → checkin`) | Auto: `test_checkins.py::test_all_five_scores_save_date_score_and_note_against_my_account` (all 5 values), `test_signed_in_required`, `test_note_is_optional_and_blank_note_is_stored_as_empty`, `test_invalid_scores_rejected` · Demo |
| Low mood score → app shows the Help contacts screen, gives no clinical advice | Score ≤ 2 returns `show_help`; frontend routes to `#/help?from=checkin` with `LOW_MOOD_MESSAGE` | Auto: `test_low_score_routes_to_help_without_advice`, safety scan · Demo (score 2 → Help) |

Design: five-point scale **plus** an optional tag from the six Canva emotions (Scared, Angry, Happy, Excited, Confused, Sad). The score drives the chart and Help routing; the emotion is extra context.

### P03-US02 · E3 Help and Resources · 2 pts · Must
*One screen with verified helpline numbers and counsellor contact details.*

| Acceptance criterion | Built in | Checked by |
|---|---|---|
| Open Help → Tele MANAS 14416 and campus counsellor details shown | `content.HELPLINES`, `content.CAMPUS_COUNSELLOR`, Help screen (`helpBody`). Help is reachable **before sign-in and before consent** | Auto: `test_help_lists_tele_manas_14416_and_campus_counsellor`, `test_help_content_is_available_without_signing_in` · Demo |
| Tap a number → dialler opens where supported | `tel:` links on every number, plus a Copy button and large printed number as fallback | Auto: `test_every_phone_number_has_a_dialable_tel_value`, `test_help_screen_renders_tel_links` · **Team**: tap-to-call on a real phone |

Each helpline records its source and the date checked. **Campus counsellor details are placeholders until verified (Team).**

### P03-US03 · E4 Privacy and Safety · 5 pts · Must
*My check-ins visible only to me.*

| Acceptance criterion | Built in | Checked by |
|---|---|---|
| Two students → each sees only their own records | Every check-in query is filtered by the signed-in user's id; deletes are owner-only | Auto: `test_each_student_sees_only_their_own_checkins`, `test_student_cannot_delete_another_students_checkin` |
| Counsellor signs in → cannot see student mood check-ins | Check-in endpoints are student-only (`require("student")`); no counsellor or coordinator endpoint selects from `checkins` | Auto: `test_counsellor_cannot_access_mood_checkins`, `test_coordinator_cannot_access_individual_records`, `test_signed_out_requests_are_rejected` |

Also: hashed passwords (scrypt), HttpOnly SameSite session cookie, CSRF header check, login rate limiting, strict Content-Security-Policy, fonts self-hosted (no third-party requests).

### P03-US04 · E3 Help and Resources · 3 pts · Must
*Short general self-care cards on sleep, study breaks and staying connected.*

| Acceptance criterion | Built in | Checked by |
|---|---|---|
| Eight cards exist → each has a title and under 80 words | `content.RESOURCE_CARDS` (3 sleep, 3 study breaks, 2 staying connected); Self-care screen with topic filter | Auto: `test_eight_resource_cards_with_title_and_under_80_words` |
| Published card contains no diagnosis, medication or treatment advice | Wording kept general | Auto: `test_no_clinical_language_in_any_content` · **Team**: PO approval |

### P03-US06 · E5 Quality and Launch · 3 pts · Must
*Test privacy rules and safety messages.*

| Acceptance criterion | Built in | Checked by |
|---|---|---|
| Tester runs privacy checklist → every check passes or is logged as a defect | [PRIVACY_SAFETY_CHECKLIST.md](PRIVACY_SAFETY_CHECKLIST.md), backed by `tests/test_privacy.py` | Auto: all pass · **Team**: Suman re-runs manually and logs defects in Jira |
| All screens reviewed → no screen offers diagnosis or treatment | Safety scanner over all content strings, the reminder email, the audio script and every frontend file | Auto: `test_no_clinical_language_in_any_content`, `test_no_clinical_language_in_frontend_code`, `test_scanner_catches_clinical_wording` |

### P03-US07 · E2 Counsellor Booking · 3 pts · Must
*See available counselling slots for the next two weeks.*

| Acceptance criterion | Built in | Checked by |
|---|---|---|
| Counsellor has published slots → open Book → only free future slots shown | Counsellor **Availability** screen publishes slots; `GET /api/slots` returns slots with start > now and ≤ now + 14 days, not actively booked. Book screen: two weekly pages (as in the Canva design) | Auto: `test_only_free_future_slots_in_next_two_weeks_are_shown` (past, starting-now, day-14 edge, day-15), `test_empty_availability`, `test_counsellor_publishes_and_removes_slots` · Demo |
| Slot booked by someone else → does not appear | Same query excludes slots with a non-cancelled booking; cancelled bookings free the slot again | Auto: same test (`taken`, `freed`) |

### P03-US10 · E3 Help and Resources · 2 pts · Should
*Clear answers about what happens in a counselling session.*

| Acceptance criterion | Built in | Checked by |
|---|---|---|
| FAQ has at least six questions → each answer under 60 words | `content.FAQS` (7 questions), FAQ accordion as in the design | Auto: `test_at_least_six_faqs_each_under_60_words_and_confidentiality_stated`, `test_faq_covers_what_happens_in_a_session` |
| FAQ reviewed by faculty → states sessions are confidential | First FAQ: confidentiality, with the safety/legal exception | Auto (statement present) · **Team**: faculty review |

### P03-US11 · E4 Privacy and Safety · 3 pts · Must
*Consent and disclaimer on first use.*

| Acceptance criterion | Built in | Checked by |
|---|---|---|
| First sign-in → disclaimer must be accepted before continuing | Server returns `consent_required` (403) on every student endpoint until accepted; the frontend shows only the consent screen (Help still reachable). Acceptance stored in `consents` with the disclaimer version, so changing the wording asks again | Auto: `test_disclaimer_must_be_accepted_before_continuing`, `test_new_signup_starts_without_consent_and_consent_is_stored` · Demo (S1003) |
| Disclaimer states app does not diagnose or treat, lists emergency contacts | `content.DISCLAIMER` (112, Tele MANAS 14416 / 1-800-891-4416, campus counsellor) | Auto: `test_disclaimer_says_not_clinical_and_lists_emergency_contacts` · **Team**: PO + institution approval |

## Sprint 2 (24 points)

### P03-US05 · E1 Mood Check-in · 3 pts · Should
*Chart of my mood over the last 30 days.*

| Acceptance criterion | Built in | Checked by |
|---|---|---|
| At least five check-ins → open My Trend → line chart of my scores | `GET /api/checkins?days=30` (own rows only); SVG line chart when ≥ 5, otherwise a "you have N so far" message. Also the mood calendar from the Canva design | Auto: `test_trend_returns_only_last_30_days`, `test_trend_threshold_is_five_checkins` · Demo (S1001 chart, S1002 message) |
| No labels suggest a diagnosis | Labels are score words only (Very low … Very good); note "not an assessment" | Auto: `test_trend_labels_are_neutral` |

### P03-US08 · E2 Counsellor Booking · 5 pts · Must
*Book a free slot privately.*

| Acceptance criterion | Built in | Checked by |
|---|---|---|
| Choose a free slot, confirm → slot reserved under my account | Confirm modal → `POST /api/bookings` in an immediate transaction | Auto: `test_booking_reserves_slot_under_my_account_and_shows_in_my_bookings` · Demo |
| Open My Bookings → can see and cancel it | My Bookings (upcoming / past & cancelled), Cancel with confirmation | Auto: `test_cancel_frees_the_slot_and_moves_booking_out_of_active`, `test_cannot_cancel_someone_elses_or_a_started_booking`, `test_bookings_are_private_to_the_student` |
| (Task) Prevent two students booking the same slot | Unique index `ux_one_active_booking_per_slot` plus API check | Auto: `test_two_students_cannot_book_the_same_slot`, `test_database_rejects_double_booking_even_without_the_api`, `test_cannot_book_past_or_out_of_window_or_missing_slots` |

### P03-US09 · E2 Counsellor Booking · 5 pts · Must
*Counsellor sees upcoming bookings and marks attendance.*

| Acceptance criterion | Built in | Checked by |
|---|---|---|
| Open My Schedule → date, time and student first name only | Counsellor "My Bookings" screen (as in the design); the query selects only first name | Auto: `test_counsellor_schedule_exposes_only_date_time_and_first_name`, `test_counsellor_sees_only_their_own_bookings` |
| Session over → mark Attended or No-show → status saved | Past Sessions tab; marking allowed once the session's end time has passed | Auto: `test_schedule_lists_upcoming_sorted_and_attendance_saves_after_session`, `test_session_in_progress_cannot_be_marked_yet`, `test_cancelled_bookings_do_not_appear_in_schedule` · Demo |

### P03-US12 · E5 Quality and Launch · 3 pts · Must
*Five peer testers use the app with a task script.*

| Acceptance criterion | Built in | Checked by |
|---|---|---|
| Five testers complete the script → summary of findings recorded | [PEER_TEST_SCRIPT.md](PEER_TEST_SCRIPT.md): task script plus anonymous questions, findings table filled in by the team (run outside the app) | **Team**: run the session |
| Tester finds clinical wording → corrected before review | All wording in `content.py`; the automated safety scan flags clinical terms | Auto: `test_no_clinical_language_in_any_content`, `test_no_clinical_language_in_frontend_code` · **Team**: fix and retest |

### P03-US13 · E4 Privacy and Safety · 3 pts · Could
*Only anonymous aggregate counts of check-ins and bookings.*

| Acceptance criterion | Built in | Checked by |
|---|---|---|
| Open the summary → only weekly totals shown | `GET /api/coordinator/summary`: 8 weeks of check-in and booking totals (bookings by session week, excluding cancellations). No individual endpoints for the coordinator | Auto: `test_summary_shows_only_weekly_totals_and_hides_counts_below_five`, `test_summary_counts_bookings_but_not_cancellations`, `test_coordinator_cannot_access_individual_records` |
| Fewer than five in a week → number hidden | Suppressed **on the server**: counts 0–4 are never sent to the browser | Auto: same test |

### P03-US14 · E3 Help and Resources · 3 pts · Could
*Short guided breathing audio.*

| Acceptance criterion | Built in | Checked by |
|---|---|---|
| Open Relax, press play → three-minute audio plays | `static/audio/breathing.wav` (exactly 3:00, original: synthesized voice + soft tone, made by `tools/make_breathing_audio.py`); breathing circle synced to `breathing.json` | Auto: `test_breathing_audio_is_three_minutes_and_has_a_schedule`, `test_audio_is_served` · Demo (played, seeked to end) |
| Audio ends → can return to Home | Done message and highlighted "Back to Home" | Demo · **Team**: playback on student phones |

### P03-US15 · E2 Counsellor Booking · 2 pts · Could
*Reminder before my session.*

| Acceptance criterion | Built in | Checked by |
|---|---|---|
| Booking tomorrow → when the day starts, reminder email received | `reminders.py` runs every 15 minutes (on the free host: during requests): from 00:00 on the day before, each active booking gets exactly one reminder, emailed through Gmail (`mailer.py`) to the address the student signed up with. Booking and cancelling also send a confirmation email. Every email is also listed under My Bookings → Emails | Auto: `test_reminder_sent_once_for_tomorrows_booking_with_correct_details`, `test_reminder_is_sent_from_the_start_of_the_day_before`, `test_no_reminder_for_bookings_not_tomorrow`, `test_inbox_is_private` · Demo |
| Cancel → no reminder sent | Only `status = 'booked'` bookings qualify, re-checked when the reminder is claimed; a cancellation email is sent instead | Auto: `test_no_reminder_for_cancelled_booking`, `test_booking_and_cancelling_email_the_student`, `test_an_email_failure_never_breaks_a_booking` |

Email contains only first name, date, time, counsellor and location: no mood data (checked in the test).

## Sprint exit checklists

| Sprint 1 exit item | Status |
|---|---|
| Signed-in student submits 1–5 mood with optional note | ✅ Auto + Demo |
| Low mood routes to Help, no clinical advice | ✅ Auto + Demo |
| Tele-MANAS 14416 and verified campus counsellor details; tap-to-call | ✅ Tele MANAS · ⚠️ campus details need verifying (Team) |
| Students see only their own check-ins; counsellors can't see them | ✅ Auto |
| Eight self-care cards, each < 80 words, non-clinical | ✅ Auto · PO approval (Team) |
| Privacy and safety checklist results recorded; defects linked to PBI | ✅ [checklist](PRIVACY_SAFETY_CHECKLIST.md) · Jira links (Team) |
| Only free future slots in the next two weeks | ✅ Auto + Demo |
| ≥ 6 FAQs, each < 60 words, confidentiality explained | ✅ Auto · faculty review (Team) |
| Consent blocks access until accepted; says no diagnosis/treatment; emergency contacts | ✅ Auto + Demo |

| Sprint 2 exit item | Status |
|---|---|
| ≥ 5 check-ins → 30-day line chart; non-diagnostic labels | ✅ Auto + Demo |
| Reserve a free slot privately, see it in My Bookings, cancel | ✅ Auto + Demo |
| No double-booking; cancelled bookings not active | ✅ Auto |
| Counsellor sees date, time, first name only; marks Attended / No-show | ✅ Auto + Demo |
| Five peer testers, feedback summarised, clinical wording fixed | ✅ tooling built · session (Team) |
| Coordinator sees anonymous weekly totals only; < 5 hidden | ✅ Auto + Demo |
| 3-minute breathing audio plays; return Home after it ends | ✅ Auto + Demo |
| Reminder sent for tomorrow's booking, not if cancelled | ✅ Auto + Demo |

## Added beyond the backlog (needed to make the stories work)

- **Counsellor Availability screen**: US07 assumes "the counsellor has published slots", so counsellors need a way to publish and remove them.
- **Student sign-up**: the design's login has Name / Roll Number / Password. Login uses roll number + password, and the name is collected once at sign-up (with an email for US15 reminders).
- **Delete my check-in**: a privacy convenience for students.
- **Mood calendar** on My Trend: from the Canva "Mood Chart" page.
- **Run reminder job now** (coordinator): for demonstrating US15; returns only a count.

## Design notes vs. Canva

- Counsellor title shows "Campus Counsellor" rather than the mock-up's "Clinical Psychologist" until the real details are verified.
- The dashboard adds a check-in card at the top, since the check-in is the app's core action and has no tile in the mock-up.
- Character illustrations are original SVGs in the style of the design, not the Canva assets.

## Open items for the team

1. **Srishti**: verify the campus counsellor's name, phone, email, room and hours; update `CAMPUS_COUNSELLOR` in `content.py` with `verified: True`, `source` and `checked_on`.
2. **Soma**: approve the self-care cards, FAQs (with faculty review) and disclaimer in `content.py`. Re-running `python -m pytest` after any wording change re-checks word limits and clinical language.
3. **Suman**: run [PRIVACY_SAFETY_CHECKLIST.md](PRIVACY_SAFETY_CHECKLIST.md) by hand; test tap-to-call and audio on real phones; run the five-person peer test.
4. **Jeevan**: link any defects to their PBI in Jira.
