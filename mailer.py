"""Email for MindMate: booking confirmations, cancellations, day-before reminders and password resets.

Every booking email is also kept in the `outbox` table, so students can see it in My Bookings -> Emails even
when real email is not set up. Real email is sent when these environment variables are set (for example in
mindmate.env on the server):

    MINDMATE_SMTP_HOST       smtp.gmail.com
    MINDMATE_SMTP_PORT       587
    MINDMATE_SMTP_USER       the Gmail address
    MINDMATE_SMTP_PASSWORD   a Google app password (not the normal Gmail password)
    MINDMATE_SMTP_FROM       optional, e.g. "MindMate <the Gmail address>"

PythonAnywhere free accounts may only send through Gmail's SMTP server, which is why Gmail is the default.
"""
import html
import logging
import os
import smtplib
from datetime import datetime
from email.message import EmailMessage
from email.utils import formataddr, parseaddr

import content

log = logging.getLogger("mindmate.mail")
ISO = "%Y-%m-%dT%H:%M"


def enabled() -> bool:
    return content._email_enabled()


def fmt_date(d: datetime) -> str:
    return d.strftime("%A, %d %B %Y").replace(" 0", " ")


def fmt_time(d: datetime) -> str:
    return d.strftime("%I:%M %p").lstrip("0")


def site_url():
    """The site's address for buttons in emails: the current request's host, else MINDMATE_PUBLIC_URL."""
    try:
        from flask import has_request_context, request
        if has_request_context():
            return request.host_url.rstrip("/")
    except ImportError:
        pass
    return (os.environ.get("MINDMATE_PUBLIC_URL") or "").rstrip("/") or None


def render_html(kind, first_name, details=None, link=None):
    """Branded HTML email (table layout + inline styles, so it looks right in Gmail, Outlook and phone apps)."""
    t = content.EMAIL_HTML[kind]
    e = html.escape
    name = e(first_name or "there")
    rows = ""
    if details:
        cancelled = kind == "cancelled"
        strike = "text-decoration:line-through;color:#8b8299;" if cancelled else ""
        for label, value in details:
            rows += (f'<tr><td style="padding:6px 0;width:96px;color:#7b7190;font-size:13px;vertical-align:top">{e(label)}</td>'
                     f'<td style="padding:6px 0;font-size:15px;font-weight:600;color:#2f2544;{strike}">{e(value)}</td></tr>')
        rows = (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:20px 0;'
                f'background:#f7f2fe;border:1px solid #e6dbf8;border-left:4px solid {t["accent"]};border-radius:12px">'
                f'<tr><td style="padding:14px 18px"><table role="presentation" width="100%" cellpadding="0" cellspacing="0">'
                f'{rows}</table></td></tr></table>')
    button = ""
    if link:
        button = (f'<table role="presentation" cellpadding="0" cellspacing="0" style="margin:8px 0 4px"><tr>'
                  f'<td style="border-radius:999px;background:#7a58c4"><a href="{e(link, quote=True)}" '
                  f'style="display:inline-block;padding:12px 26px;color:#ffffff;font-weight:700;font-size:15px;'
                  f'text-decoration:none;border-radius:999px">{e(t["button"])} &rarr;</a></td></tr></table>')
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light"><title>MindMate</title></head>
<body style="margin:0;padding:0;background:#f3eefb;font-family:'Segoe UI',Roboto,Helvetica,Arial,sans-serif;color:#2f2544">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f3eefb"><tr><td align="center" style="padding:24px 12px">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;background:#ffffff;border-radius:18px;overflow:hidden;box-shadow:0 4px 18px rgba(80,50,140,.10)">
<tr><td style="background:#7a58c4;background-image:linear-gradient(135deg,#7a58c4,#9b7ddb);padding:22px 28px">
  <span style="font-size:22px;font-weight:800;color:#ffffff;letter-spacing:.3px">Mind<span style="color:#e4d8ff">Mate</span></span>
  <div style="font-size:13px;color:#ece4ff;margin-top:2px">Take a moment. You're not alone.</div></td></tr>
<tr><td style="padding:28px 28px 8px">
  <span style="display:inline-block;padding:4px 12px;border-radius:999px;background:{t["accent_bg"]};color:{t["accent"]};font-size:12px;font-weight:700;letter-spacing:.4px;text-transform:uppercase">{e(t["badge"])}</span>
  <h1 style="margin:14px 0 8px;font-size:22px;line-height:1.3;color:#2f2544">{e(t["heading"]).replace("{first_name}", name)}</h1>
  <p style="margin:0;font-size:15px;line-height:1.55;color:#4a3f60">{e(t["intro"]).replace("{first_name}", name)}</p>
  {rows}
  <p style="margin:0 0 18px;font-size:14px;line-height:1.55;color:#4a3f60">{e(t["after"])}</p>
  {button}
</td></tr>
<tr><td style="padding:18px 28px 0"><div style="border-top:1px solid #eee7f8"></div></td></tr>
<tr><td style="padding:14px 28px 26px;font-size:12px;line-height:1.6;color:#8b8299">
  {e(content.EMAIL_HELP_LINE)}<br>{e(content.EMAIL_FOOTER.strip().lstrip("-").strip())}</td></tr>
</table></td></tr></table></body></html>"""


def send(to_email: str, subject: str, body: str, html_body: str = None) -> str:
    """Send one email (plain text, plus a branded HTML version when given).
    Returns 'smtp', 'smtp-failed' or 'outbox' (email not set up)."""
    if not enabled() or not to_email:
        return "outbox"
    user = os.environ["MINDMATE_SMTP_USER"]
    sender = os.environ.get("MINDMATE_SMTP_FROM") or formataddr(("MindMate", user))
    try:
        msg = EmailMessage()
        msg["From"] = sender
        msg["To"] = to_email
        msg["Subject"] = subject
        msg["Reply-To"] = parseaddr(sender)[1] or user
        msg.set_content(body + content.EMAIL_FOOTER)
        if html_body:
            msg.add_alternative(html_body, subtype="html")
        with smtplib.SMTP(os.environ["MINDMATE_SMTP_HOST"], int(os.environ.get("MINDMATE_SMTP_PORT", "587")), timeout=12) as s:
            s.starttls()
            s.login(user, os.environ.get("MINDMATE_SMTP_PASSWORD", ""))
            s.send_message(msg)
        return "smtp"
    except Exception as e:  # never let email break a booking
        log.warning("email to %s failed: %s", to_email, e)
        return "smtp-failed"


def booking_email(conn, booking_id: int, kind: str, now: datetime) -> str:
    """Email the student about a booking ('booked', 'cancelled' or 'reminder') and keep a copy in the outbox.

    Only appointment details go in the email: never mood or check-in data."""
    r = conn.execute(
        """SELECT b.id AS booking_id, st.id AS user_id, st.first_name, st.email,
                  s.starts_at, s.location, c.full_name AS counsellor
           FROM bookings b JOIN slots s ON s.id = b.slot_id
           JOIN users st ON st.id = b.student_id JOIN users c ON c.id = s.counsellor_id
           WHERE b.id = ?""",
        (booking_id,),
    ).fetchone()
    if r is None:
        return "outbox"
    start = datetime.strptime(r["starts_at"], ISO)
    tpl = content.BOOKING_EMAILS[kind]
    subject = tpl["subject"].format(date=fmt_date(start), time=fmt_time(start))
    body = tpl["body"].format(first_name=r["first_name"], date=fmt_date(start), time=fmt_time(start),
                              counsellor=r["counsellor"], location=r["location"])
    base = site_url()
    html_body = render_html(kind, r["first_name"], [
        ("Date", fmt_date(start)), ("Time", fmt_time(start)), ("Counsellor", r["counsellor"]), ("Where", r["location"]),
    ], base + "/" + content.EMAIL_HTML[kind]["path"] if base else None)
    delivery = send(r["email"], subject, body, html_body)
    conn.execute(
        "INSERT INTO outbox(user_id, booking_id, kind, to_email, subject, body, created_at, delivery) VALUES (?,?,?,?,?,?,?,?)",
        (r["user_id"], r["booking_id"], kind, r["email"], subject, body, now.strftime(ISO), delivery),
    )
    return delivery
