# P03-US06 · Privacy and safety test checklist

Owner: Suman (Tester). Each check has an automated test, and a manual step for the tester to repeat in the
browser using the [demo accounts](DEMO_ACCOUNTS.md). Record each result as Pass or Fail. Log every Fail as a Jira
bug linked to the PBI.

Automated results below are from `python -m pytest -v` on 7 Dec 2026: **92 passed, 0 failed**
([full output](test-results.txt)).

## Privacy

| # | Check | PBI | Manual steps | Automated test | Auto result | Manual result |
|---|---|---|---|---|---|---|
| P1 | Student A sees only their own check-ins | US03 | Sign in as S1001, note the check-ins on My Trend; sign in as S1002 and confirm none of S1001's appear | `test_each_student_sees_only_their_own_checkins` | Pass | |
| P2 | Student cannot delete another student's check-in | US03 | (API only) | `test_student_cannot_delete_another_students_checkin` | Pass | n/a |
| P3 | Counsellor cannot see mood check-ins | US03 | Sign in as COUNSELLOR; confirm there is no check-in / trend screen and that `/api/checkins` returns 403 | `test_counsellor_cannot_access_mood_checkins` | Pass | |
| P4 | Coordinator cannot see individual records | US13 | Sign in as COORDINATOR; only Summary and Help are available | `test_coordinator_cannot_access_individual_records` | Pass | |
| P5 | Students cannot open staff screens | US03 | As S1001, open `#/schedule` and `#/summary`: you are sent back to the dashboard | `test_students_cannot_use_staff_endpoints` | Pass | |
| P6 | Signed-out users can reach nothing but Help | US03 | Sign out, open `#/home`: you are sent to Login; `#/help` still works | `test_signed_out_requests_are_rejected`, `test_help_content_is_available_without_signing_in` | Pass | |
| P7 | Counsellor schedule shows date, time, first name only | US09 | As COUNSELLOR, check that no surnames, roll numbers or emails are visible | `test_counsellor_schedule_exposes_only_date_time_and_first_name` | Pass | |
| P8 | Counsellor sees only their own bookings | US09 | (needs a second counsellor account) | `test_counsellor_sees_only_their_own_bookings` | Pass | n/a |
| P9 | Bookings and reminders are private to the student | US08, US15 | As S1002, My Bookings shows none of S1001's sessions or reminders | `test_bookings_are_private_to_the_student`, `test_inbox_is_private` | Pass | |
| P10 | Weekly summary hides counts 0–4 and shows ≥ 5 | US13 | As COORDINATOR, quiet weeks show "Hidden (<5)" | `test_summary_shows_only_weekly_totals_and_hides_counts_below_five` | Pass | |
| P11 | Reminder email has no mood data | US15 | As S1001, open My Bookings → Reminders | `test_reminder_sent_once_for_tomorrows_booking_with_correct_details` | Pass | |
| P12 | Consent blocks the app until accepted | US11 | Sign in as S1003: only the disclaimer is shown until accepted | `test_disclaimer_must_be_accepted_before_continuing` | Pass | |
| P13 | Emails contain booking details only | US15 | Booking, cancellation and reminder emails hold first name, date, time, counsellor and place only; never check-in data | `test_emails_never_contain_mood_data` | Pass | |
| P14 | Wrong password rejected; repeated attempts blocked | US03 | Try a wrong password | `test_wrong_password_is_rejected_and_rate_limited` | Pass | |

## Safety wording

| # | Check | PBI | Manual steps | Automated test | Auto result | Manual result |
|---|---|---|---|---|---|---|
| S1 | No screen offers diagnosis, medication or treatment | US06 | Visit every screen as each role and read every message | `test_no_clinical_language_in_any_content`, `test_no_clinical_language_in_frontend_code` | Pass | |
| S2 | Low mood shows Help contacts and no advice | US01 | As a student, check in with score 1 or 2 | `test_low_score_routes_to_help_without_advice` | Pass | |
| S3 | Self-care cards are general and < 80 words | US04 | Read all 8 cards | `test_eight_resource_cards_with_title_and_under_80_words` | Pass | |
| S4 | Trend labels are non-diagnostic | US05 | Open My Trend as S1001 | `test_trend_labels_are_neutral` | Pass | |
| S5 | FAQ states sessions are confidential | US10 | Open FAQs | `test_at_least_six_faqs_each_under_60_words_and_confidentiality_stated` | Pass | |
| S6 | Disclaimer says no diagnosis/treatment and lists emergency contacts | US11 | Sign in as S1003 | `test_disclaimer_says_not_clinical_and_lists_emergency_contacts` | Pass | |
| S7 | Help shows Tele MANAS 14416; numbers are tappable | US02 | Open Help on a phone and tap 14416 (cancel before it connects) | `test_help_lists_tele_manas_14416_and_campus_counsellor`, `test_every_phone_number_has_a_dialable_tel_value` | Pass | |
| S8 | Campus counsellor details verified | US02 | Compare with the institution's official source | (manual only) | n/a | **Open: placeholder** |

## Defects found during build

| # | Found | Fix |
|---|---|---|
| D1 | Safety scan flagged the CSS class name `help-pill` and the phrase "You have no upcoming sessions" (false positives) | Tightened the scanner patterns; added tests proving it still catches real clinical phrases |
| D2 | Counsellor's past sessions showed "Confirmed" before being marked | Now shows "To mark" |
