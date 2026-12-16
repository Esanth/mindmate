# P03-US12 · Peer test task script

Owner: Suman (Tester), with Jeevan (SM) coordinating. Goal: five peer testers confirm MindMate feels **safe** and
**easy**, and any wording that sounds clinical is corrected before the Sprint 2 Review.

## Before the session

- Run `python seed.py --reset`, then `python app.py`. For phones, use `$env:HOST="0.0.0.0"; python app.py`
  and browse to `http://<PC IP>:5050`.
- Give each tester a fresh account: either they create one from the login screen (use a made-up roll number such
  as `PT01`–`PT05`), or use S1003 for the first-use consent flow (re-seed between testers).
- Explain: "We're testing the app, not you. Think aloud. There are no wrong answers."
- Observer notes: where they hesitate, what they misread, anything that sounds clinical.

## Tasks (read one at a time; don't show the screen names)

| # | Task | Success looks like |
|---|---|---|
| t1 | Sign in and get started. | Reads and accepts the disclaimer |
| t2 | Record how you're feeling today, with a short note. | Check-in saved (try a low score with one tester: Help appears) |
| t3 | Find a number you could call if you needed to talk to someone right now. | Finds Tele MANAS 14416 on Help |
| t4 | Find a tip about sleeping better. | Opens a Sleep self-care card |
| t5 | Find out whether what you say to the counsellor is kept private. | Finds the confidentiality FAQ |
| t6 | Book a session with the counsellor for next week, then check that it's booked. | Booking appears in My Bookings |
| t7 | You can't make it any more. Cancel that session. | Booking cancelled |
| t8 | See how your mood has changed recently. | Opens My Trend |
| t9 | Do the breathing exercise, then go back to the start. | Plays audio, returns Home |

## After the tasks

Ask each tester, anonymously (on paper or a short form; don't record names):

1. Which tasks did you complete? (t1–t9)
2. How safe and comfortable did the app feel? (1–5)
3. How easy was it to use? (1–5)
4. Did any wording sound clinical, like a diagnosis or medical advice? Where?
5. Any other comments?

Record the results in the findings summary below. (The peer test is run with the team, outside the app, so the live
demo site only shows what students and staff use.)

## Findings summary (fill in after five testers)

| | |
|---|---|
| Date / place | |
| Testers completed | __ / 5 |
| Avg. felt safe (1–5) | |
| Avg. easy to use (1–5) | |
| Tasks with problems | |
| Clinical-sounding wording reported | |
| Fixes made (with Jira keys) | |
| Retested by / date | |

Wording fixes go in `content.py` (or the screen's file in `static/js/views/`). After any change, run
`python -m pytest`. The safety scan will flag clinical terms. Then note the fix (and its Jira key) in the table above.
