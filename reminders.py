"""P03-US15: the day before a session, send the student a reminder email.

Runs every 15 minutes (a background thread locally; on PythonAnywhere it runs during requests, at most every
15 minutes) and on demand. From the start of the day before the session, every active booking without a
reminder gets exactly one. Cancelled bookings are skipped, so a booking cancelled before the job runs never
gets a reminder. Delivery is handled by mailer.py (real email when set up, always a copy in the outbox).
"""
from datetime import datetime, timedelta

import mailer


def run(conn, now: datetime) -> int:
    """Send due reminders. Returns how many were sent."""
    tomorrow = (now.date() + timedelta(days=1)).isoformat()
    rows = conn.execute(
        """SELECT b.id FROM bookings b JOIN slots s ON s.id = b.slot_id
           WHERE b.status = 'booked' AND b.reminder_sent_at IS NULL AND substr(s.starts_at, 1, 10) = ?""",
        (tomorrow,),
    ).fetchall()
    sent = 0
    stamp = now.strftime("%Y-%m-%dT%H:%M")
    for r in rows:
        # Claim the booking first so two runs can never send twice; re-check it is still active.
        cur = conn.execute(
            "UPDATE bookings SET reminder_sent_at = ? WHERE id = ? AND status = 'booked' AND reminder_sent_at IS NULL",
            (stamp, r["id"]),
        )
        if cur.rowcount == 0:
            continue
        mailer.booking_email(conn, r["id"], "reminder", now)
        sent += 1
    return sent
