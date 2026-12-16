# MindMate

Student wellbeing check-in and counsellor booking (project P03). Students record private mood
check-ins, find verified help contacts and book the campus counsellor. MindMate never gives
clinical advice.

**Repository:** https://github.com/Esanth/mindmate · **Jira:** project AGT2 (apdg2team2.atlassian.net)

This is the web-app build of the full P03 product backlog (all 15 stories, 48 points). An AppSheet
version can be built from the kit in [`appsheet-kit/`](appsheet-kit/README.md).

## Run it

Requirements: Python 3.11+ (tested on 3.13).

```powershell
cd D:\Cook\mindmate
python -m pip install -r requirements.txt
python seed.py          # first time only: creates demo accounts and data
python app.py           # then open http://127.0.0.1:5050
```

Demo sign-ins are in [docs/DEMO_ACCOUNTS.md](docs/DEMO_ACCOUNTS.md). `python seed.py --reset` wipes and
recreates the demo data (dates are relative to today).

To open it from a phone on the same Wi-Fi: `$env:HOST="0.0.0.0"; python app.py`, then browse to
`http://<this-PC's-IP>:5050`. Tap-to-call on the Help screen works on a phone.

## Put it online

See [docs/DEPLOY.md](docs/DEPLOY.md): PythonAnywhere, about 15 minutes, with a one-command deploy script
(`deploy/deploy_pythonanywhere.py`) and `manage.py` for creating staff accounts on the server.

## Tests

```powershell
python -m pytest -v
```

92 automated tests cover privacy isolation, role access, the consent gate, booking rules, double-booking
prevention, reminders, the weekly-summary threshold, content word limits and a scan of every screen for
clinical wording. Latest results: [docs/test-results.txt](docs/test-results.txt).

## Where things are

| Path | What |
|---|---|
| `app.py` | Flask server: auth, roles, consent gate, all API endpoints |
| `db.py` | SQLite schema (double-booking is blocked by a unique index) |
| `content.py` | **All wellbeing wording**: helplines, self-care cards, FAQs, disclaimer, labels, email text |
| `mailer.py` | Booking confirmation / cancellation / reminder and password-reset emails (Gmail SMTP; copy kept in the outbox) |
| `reminders.py` | Day-before reminder job (runs every 15 min) |
| `seed.py` | Demo data, and `prepare-live` (students sign up; staff demo accounts stay) |
| `static/` | Frontend (plain JS modules, no build step), fonts, breathing audio |
| `tools/make_breathing_audio.py` | Regenerates the 3-minute breathing audio from `content.BREATHING_SCRIPT` |
| `tests/` | Automated tests |
| `docs/` | Traceability matrix, privacy/safety checklist, peer-test script (run offline), demo accounts |
| `appsheet-kit/` | Google Sheets data + step-by-step AppSheet build guide |

## Emails (P03-US15)

Students get an email when they book, when they cancel, and the day before a session, at the address they
signed up with. Every email is also listed under **My Bookings → Emails**, so it works without an email
account too. Forgotten passwords are reset with an emailed link (valid 30 minutes). On the server, run the
deploy with `--email` (see [docs/DEPLOY.md](docs/DEPLOY.md#emails-booking-confirmations-cancellations-reminders-password-resets)).
Locally, set these before `python app.py`:

```powershell
$env:MINDMATE_SMTP_HOST="smtp.gmail.com"; $env:MINDMATE_SMTP_PORT="587"
$env:MINDMATE_SMTP_USER="you@gmail.com"; $env:MINDMATE_SMTP_PASSWORD="<app password>"
$env:MINDMATE_SMTP_FROM="MindMate <you@gmail.com>"
```

## Before release (needs the team, not code)

These are listed in the Definition of Done but need people, not code. See
[docs/TRACEABILITY.md](docs/TRACEABILITY.md#open-items-for-the-team).

- **Campus counsellor details are placeholders.** Srishti must verify them and update `CAMPUS_COUNSELLOR` in
  `content.py` (set `verified: True`, `source`, `checked_on`). The Help screen shows a "to be verified" badge until then.
- Soma (PO) approves the self-care cards, FAQs (with faculty review) and disclaimer wording in `content.py`.
- Suman runs the five-person peer test with [docs/PEER_TEST_SCRIPT.md](docs/PEER_TEST_SCRIPT.md).
