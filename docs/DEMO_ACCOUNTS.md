# Demo accounts

## On the live site (class demo)

**Students create their own accounts** on the sign-up page (name, roll number, email, password). Their booking
emails (confirmation, cancellation, day-before reminder) go to the email address they signed up with.

The staff views use shared demo accounts, password **`mindmate123`** (public, so only for the demo):

| Sign in as | Staff ID | What it shows |
|---|---|---|
| Counsellor (Dr. Meera Sharma) | `COUNSELLOR` | My Bookings (first names only), past sessions to mark Attended / No-show, Availability. New student bookings appear here. |
| Wellness cell coordinator | `COORDINATOR` | Anonymous weekly summary (weeks under 5 hidden), "Run reminder job now" |

Before the demo, on PythonAnywhere (**Consoles → Bash**):

```bash
cd ~/mindmate && python3.10 manage.py prepare-live --i-understand
```

This switches off the example student logins below (their example check-ins and bookings stay, so the counsellor
and coordinator screens are not empty), removes the old S2001–S2005 accounts, and tops up the counsellor's slots for
the next three weeks. Add `--wipe-students` to delete every student account and all student data instead (for example
after the demo). `python3.10 manage.py add-slots` only tops up slots.

## Local copy only (`python seed.py`)

| Sign in as | Roll number | What it shows |
|---|---|---|
| Student (Aditi) | `S1001` | A month of check-ins (My Trend chart), an upcoming session |
| Student (Riya) | `S1002` | Only 3 check-ins, so My Trend shows the "five check-ins needed" message |
| Student (Sneha) | `S1003` | Has **not** accepted the disclaimer yet, so you see the first-use consent screen |
| Students | `S1004` … `S1010` | Background data so the weekly summary has real totals |

Roll numbers are not case-sensitive.
