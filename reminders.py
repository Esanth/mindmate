"""P03-US15: the day before a session, send the student a reminder email.

Runs every 15 minutes in the background (and on demand). From the start of the day before the
session, any active booking without a reminder gets exactly one. Cancelled bookings are skipped,
so a booking cancelled before the job runs never gets a reminder.

Delivery: every reminder is written to the `outbox` table (students see it in My Bookings ->
Reminders). If SMTP is configured through environment variables, it is also emailed:
    MINDMATE_SMTP_HOST, MINDMATE_SMTP_PORT (587), MINDMATE_SMTP_USER, MINDMATE_SMTP_PASSWORD,
    MINDMATE_SMTP_FROM
"""
import os
import smtplib
from datetime import datetime, timedelta
from email.message import EmailMessage

import content


def _fmt_date(d: datetime) -> str:
    return d.strftime("%A, %d %B %Y").replace(" 0", " ")


def _fmt_time(d: datetime) -> str:
    return d.strftime("%I:%M %p").lstrip("0")


def _smtp_send(to_email, subject, body) -> str:
    host = os.environ.get("MINDMATE_SMTP_HOST")
    if not host or not to_email:
        return "outbox"
    try:
        msg = EmailMessage()
        msg["From"] = os.environ.get("MINDMATE_SMTP_FROM", os.environ.get("MINDMATE_SMTP_USER", ""))
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.set_content(body)
        with smtplib.SMTP(host, int(os.environ.get("MINDMATE_SMTP_PORT", "587")), timeout=20) as s:
            s.starttls()
            if os.environ.get("MINDMATE_SMTP_USER"):
                s.login(os.environ["MINDMATE_SMTP_USER"], os.environ.get("MINDMATE_SMTP_PASSWORD", ""))
            s.send_message(msg)
        return "smtp"
    except Exception:
        return "smtp-failed"


def run(conn, now: datetime) -> int:
    """Send due reminders. Returns how many were sent."""
    tomorrow = (now.date() + timedelta(days=1)).isoformat()
    rows = conn.execute(
        """SELECT b.id AS booking_id, st.id AS user_id, st.first_name, st.email,
                  s.starts_at, s.location, c.full_name AS counsellor
           FROM bookings b
           JOIN slots s ON s.id = b.slot_id
           JOIN users st ON st.id = b.student_id
           JOIN users c ON c.id = s.counsellor_id
           WHERE b.status = 'booked' AND b.reminder_sent_at IS NULL
             AND substr(s.starts_at, 1, 10) = ?""",
        (tomorrow,),
    ).fetchall()
    sent = 0
    stamp = now.strftime("%Y-%m-%dT%H:%M")
    for r in rows:
        start = datetime.strptime(r["starts_at"], "%Y-%m-%dT%H:%M")
        # Only what is needed for the appointment - never mood or check-in details.
        body = content.REMINDER_EMAIL["body"].format(
            first_name=r["first_name"], date=_fmt_date(start), time=_fmt_time(start),
            counsellor=r["counsellor"], location=r["location"],
        )
        subject = content.REMINDER_EMAIL["subject"]
        conn.execute("BEGIN IMMEDIATE")
        # Claim the booking first so two runs can never send twice; re-check it is still active.
        cur = conn.execute(
            "UPDATE bookings SET reminder_sent_at = ? WHERE id = ? AND status = 'booked' AND reminder_sent_at IS NULL",
            (stamp, r["booking_id"]),
        )
        if cur.rowcount == 0:
            conn.execute("ROLLBACK")
            continue
        delivery = _smtp_send(r["email"], subject, body)
        conn.execute(
            "INSERT INTO outbox(user_id, booking_id, to_email, subject, body, created_at, delivery) VALUES (?,?,?,?,?,?,?)",
            (r["user_id"], r["booking_id"], r["email"], subject, body, stamp, delivery),
        )
        conn.execute("COMMIT")
        sent += 1
    return sent
