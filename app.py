"""MindMate - student wellbeing check-in and counsellor booking.

Run:  python app.py        (see README.md)
"""
import hashlib
import os
import re
import secrets
import sqlite3
import threading
import time
from datetime import date, datetime, timedelta
from functools import wraps
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory, session
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.security import check_password_hash, generate_password_hash

import envfile  # noqa: F401  (must load before anything reads the environment)
import clock
import content
import db as dbmod
import mailer
import reminders

BASE = Path(__file__).resolve().parent
ISO = "%Y-%m-%dT%H:%M"

ROLLNO_RE = re.compile(r"^[A-Za-z0-9\-/]{3,20}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


def iso(dt: datetime) -> str:
    return dt.strftime(ISO)


def parse_iso(s: str) -> datetime:
    return datetime.strptime(s, ISO)


def err(code, message, status):
    return jsonify({"error": code, "message": message}), status


def create_app(test_config=None):
    app = Flask(__name__, static_folder=str(BASE / "static"), static_url_path="/static")
    instance = BASE / "instance"
    instance.mkdir(exist_ok=True)
    key_file = instance / "secret_key"
    if not key_file.exists():
        key_file.write_text(secrets.token_hex(32))
    # MINDMATE_ENV=production: behind an HTTPS proxy (e.g. PythonAnywhere). No background threads there,
    # so reminders run opportunistically during requests, plus a daily scheduled task (manage.py run-reminders).
    production = os.environ.get("MINDMATE_ENV") == "production"
    app.config.update(
        SECRET_KEY=os.environ.get("MINDMATE_SECRET_KEY") or key_file.read_text().strip(),
        DATABASE=os.environ.get("MINDMATE_DB") or str(instance / "mindmate.db"),
        PRODUCTION=production,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=production,
        PERMANENT_SESSION_LIFETIME=timedelta(hours=12),
        REMINDER_INTERVAL_SECONDS=15 * 60,
        START_REMINDER_THREAD=not production,
        REMINDERS_ON_REQUEST=production,
    )
    if test_config:
        app.config.update(test_config)
    if production:
        # Trust the host's one proxy for client IP (login rate limit) and https scheme.
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    conn = dbmod.connect(app.config["DATABASE"])
    dbmod.init_schema(conn)
    conn.close()
    app.teardown_appcontext(dbmod.close_db)

    failed_logins = {}  # (ip, login_id) -> [count, first_failure_epoch]
    ip_events = {}  # (kind, ip) -> [timestamps]: generous per-network caps (a whole class may share one Wi-Fi)

    def over_limit(kind, limit, seconds):
        """Record one event for this IP; True if it has had more than `limit` in the last `seconds`."""
        key = (kind, request.remote_addr or "?")
        now_t = time.time()
        recent = [t for t in ip_events.get(key, []) if now_t - t < seconds]
        recent.append(now_t)
        ip_events[key] = recent
        return len(recent) > limit

    # ------------------------------------------------------------ helpers
    def get_db():
        return dbmod.get_db()

    def current_user():
        uid = session.get("uid")
        if not uid:
            return None
        return get_db().execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()

    def has_consent(user) -> bool:
        if user["role"] != "student":
            return True
        row = get_db().execute(
            "SELECT 1 FROM consents WHERE user_id = ? AND version = ?",
            (user["id"], content.DISCLAIMER["version"]),
        ).fetchone()
        return row is not None

    def require(*roles, consent=True):
        """Authenticate, enforce role, and (for students) enforce first-use consent (US11)."""
        def deco(fn):
            @wraps(fn)
            def wrapper(*args, **kwargs):
                user = current_user()
                if user is None:
                    return err("not_signed_in", "Please sign in.", 401)
                if roles and user["role"] not in roles:
                    return err("forbidden", "You don't have access to this.", 403)
                if consent and not has_consent(user):
                    return err("consent_required", "Please read and accept the disclaimer first.", 403)
                return fn(user, *args, **kwargs)
            return wrapper
        return deco

    def body():
        data = request.get_json(silent=True)
        return data if isinstance(data, dict) else {}

    def user_public(u):
        return {
            "id": u["id"], "role": u["role"], "full_name": u["full_name"],
            "first_name": u["first_name"], "login_id": u["login_id"],
            "email": u["email"], "title": u["title"],
        }

    # ------------------------------------------------------------ security
    @app.before_request
    def csrf_guard():
        # JSON API + custom header: a cross-site form cannot set this header.
        if request.path.startswith("/api/") and request.method not in ("GET", "HEAD", "OPTIONS"):
            if request.headers.get("X-MindMate") != "1":
                return err("bad_request", "Missing request header.", 400)

    @app.after_request
    def security_headers(resp):
        resp.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data:; media-src 'self'; "
            "style-src 'self' 'unsafe-inline'; font-src 'self'; script-src 'self'; "
            "frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        )
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["Referrer-Policy"] = "no-referrer"
        if request.path.startswith("/api/"):
            resp.headers["Cache-Control"] = "no-store"
        if app.config["PRODUCTION"]:
            resp.headers["Strict-Transport-Security"] = "max-age=31536000"
        return resp

    reminder_state = {"last": 0.0, "lock": threading.Lock()}

    @app.before_request
    def reminders_on_request():
        """Production hosts without background threads: run the reminder job at most every 15 minutes."""
        if not app.config["REMINDERS_ON_REQUEST"]:
            return
        if time.time() - reminder_state["last"] < app.config["REMINDER_INTERVAL_SECONDS"]:
            return
        if not reminder_state["lock"].acquire(blocking=False):
            return
        try:
            reminder_state["last"] = time.time()
            reminders.run(get_db(), clock.now())
        except Exception as e:  # never break a page because of the reminder job
            app.logger.exception("reminder job failed: %s", e)
        finally:
            reminder_state["lock"].release()

    # ------------------------------------------------------------ pages
    @app.get("/")
    def index():
        resp = send_from_directory(app.static_folder, "index.html")
        resp.headers["Cache-Control"] = "no-cache"  # always check for a new page, so new versioned JS/CSS load
        return resp

    # ------------------------------------------------------------ content (public: Help must always be reachable)
    @app.get("/api/content")
    def get_content():
        return jsonify(content.public_content())

    # ------------------------------------------------------------ auth
    @app.post("/api/auth/signup")
    def signup():
        if over_limit("signup", 150, 3600):
            return err("too_many", "Too many sign-ups from this network. Please try again later.", 429)
        d = body()
        full_name = (d.get("full_name") or "").strip()
        roll = (d.get("roll_no") or "").strip().upper()
        email = (d.get("email") or "").strip().lower()
        pw = d.get("password") or ""
        if not full_name or len(full_name) > 80:
            return err("invalid", "Please enter your name.", 400)
        if not ROLLNO_RE.match(roll):
            return err("invalid", "Please enter a valid roll number (letters and numbers).", 400)
        if not EMAIL_RE.match(email):
            return err("invalid", "Please enter a valid email address (used only for booking emails).", 400)
        if len(pw) < 8:
            return err("invalid", "Password must be at least 8 characters.", 400)
        first = full_name.split()[0]
        try:
            cur = get_db().execute(
                "INSERT INTO users(role, full_name, first_name, login_id, email, pw_hash, created_at) "
                "VALUES ('student', ?, ?, ?, ?, ?, ?)",
                (full_name, first, roll, email, generate_password_hash(pw), iso(clock.now())),
            )
        except sqlite3.IntegrityError:
            return err("exists", "An account with this roll number already exists. Please sign in.", 409)
        session.clear()
        session.permanent = True
        session["uid"] = cur.lastrowid
        user = current_user()
        return jsonify({"user": user_public(user), "consent_required": not has_consent(user)}), 201

    @app.post("/api/auth/login")
    def login():
        d = body()
        login_id = (d.get("login_id") or "").strip().upper()
        pw = d.get("password") or ""
        # Lock one account after 10 wrong passwords (per network), plus a high cap per network, so one
        # student's typos never lock out the rest of a class sharing the same Wi-Fi.
        key = (request.remote_addr or "?", login_id)
        rec = failed_logins.get(key)
        if rec and rec[0] >= 10 and time.time() - rec[1] < 15 * 60:
            return err("too_many", "Too many attempts. Please wait 15 minutes and try again.", 429)
        if over_limit("login", 300, 15 * 60):
            return err("too_many", "Too many attempts from this network. Please wait a few minutes.", 429)
        user = get_db().execute("SELECT * FROM users WHERE login_id = ?", (login_id,)).fetchone()
        if user is None or not check_password_hash(user["pw_hash"], pw):
            if not rec or time.time() - rec[1] >= 15 * 60:
                failed_logins[key] = [1, time.time()]
            else:
                rec[0] += 1
            return err("bad_credentials", "That roll number / staff ID and password don't match.", 401)
        failed_logins.pop(key, None)
        session.clear()
        session.permanent = True
        session["uid"] = user["id"]
        return jsonify({"user": user_public(user), "consent_required": not has_consent(user)})

    @app.post("/api/auth/logout")
    def logout():
        session.clear()
        return jsonify({"ok": True})

    # ------------------------------------------------------------ forgotten password (emailed link, 30 minutes)
    def token_hash(token):
        return hashlib.sha256(token.encode()).hexdigest()

    @app.post("/api/auth/forgot")
    def forgot_password():
        if over_limit("forgot", 30, 3600):
            return err("too_many", "Too many requests. Please try again later.", 429)
        login_id = (body().get("login_id") or "").strip().upper()
        done = jsonify({"ok": True, "email_enabled": mailer.enabled(),
                        "message": "If that roll number has an account, we've emailed a reset link to its "
                                   "email address. It works for 30 minutes."})
        user = get_db().execute("SELECT * FROM users WHERE login_id = ? AND pw_hash <> '!disabled'",
                                (login_id,)).fetchone()
        if user is None or not user["email"] or not mailer.enabled():
            return done  # same answer either way: never reveal who has an account
        now = clock.now()
        token = secrets.token_urlsafe(32)
        conn = get_db()
        conn.execute("DELETE FROM password_resets WHERE user_id = ? OR expires_at < ?", (user["id"], iso(now)))
        conn.execute(
            "INSERT INTO password_resets(token_hash, user_id, created_at, expires_at) VALUES (?,?,?,?)",
            (token_hash(token), user["id"], iso(now), iso(now + timedelta(minutes=30))),
        )
        link = request.host_url.rstrip("/") + "/#/reset?token=" + token
        tpl = content.PASSWORD_RESET_EMAIL
        mailer.send(user["email"], tpl["subject"], tpl["body"].format(first_name=user["first_name"], link=link),
                    mailer.render_html("reset", user["first_name"], link=link))
        return done

    @app.post("/api/auth/reset")
    def reset_password():
        d = body()
        token = d.get("token") or ""
        pw = d.get("password") or ""
        if len(pw) < 8:
            return err("invalid", "Password must be at least 8 characters.", 400)
        conn = get_db()
        now = iso(clock.now())
        row = conn.execute(
            "SELECT * FROM password_resets WHERE token_hash = ? AND used_at IS NULL AND expires_at > ?",
            (token_hash(token), now),
        ).fetchone() if isinstance(token, str) and token else None
        if row is None:
            return err("bad_token", "This reset link has expired or was already used. Please ask for a new one.", 400)
        conn.execute("UPDATE password_resets SET used_at = ? WHERE token_hash = ?", (now, row["token_hash"]))
        conn.execute("UPDATE users SET pw_hash = ? WHERE id = ?", (generate_password_hash(pw), row["user_id"]))
        return jsonify({"ok": True})

    @app.get("/api/me")
    def me():
        user = current_user()
        if user is None:
            return jsonify({"user": None})
        return jsonify({"user": user_public(user), "consent_required": not has_consent(user)})

    # ------------------------------------------------------------ US11 consent
    @app.post("/api/consent")
    @require("student", consent=False)
    def accept_consent(user):
        if body().get("accept") is not True:
            return err("invalid", "Please tick the box to confirm you have read the disclaimer.", 400)
        get_db().execute(
            "INSERT OR IGNORE INTO consents(user_id, version, accepted_at) VALUES (?, ?, ?)",
            (user["id"], content.DISCLAIMER["version"], iso(clock.now())),
        )
        return jsonify({"ok": True, "version": content.DISCLAIMER["version"]})

    # ------------------------------------------------------------ US01 / US03 / US05 check-ins (student-only, own rows only)
    @app.get("/api/checkins")
    @require("student")
    def list_checkins(user):
        try:
            days = max(1, min(int(request.args.get("days", 30)), 366))
        except ValueError:
            days = 30
        since = (clock.now().date() - timedelta(days=days - 1)).isoformat()
        rows = get_db().execute(
            "SELECT id, checkin_date, created_at, score, emotion, note FROM checkins "
            "WHERE user_id = ? AND checkin_date >= ? ORDER BY created_at",
            (user["id"], since),
        ).fetchall()
        return jsonify({"since": since, "checkins": [dict(r) for r in rows]})

    @app.post("/api/checkins")
    @require("student")
    def create_checkin(user):
        d = body()
        score = d.get("score")
        if not isinstance(score, int) or isinstance(score, bool) or not 1 <= score <= 5:
            return err("invalid", "Please choose a mood from 1 to 5.", 400)
        emotion = d.get("emotion") or None
        if emotion is not None and emotion not in {e["id"] for e in content.EMOTIONS}:
            return err("invalid", "Unknown emotion.", 400)
        note = (d.get("note") or "").strip() or None
        if note and len(note) > 500:
            return err("invalid", "Please keep the note under 500 characters.", 400)
        now = clock.now()
        cur = get_db().execute(
            "INSERT INTO checkins(user_id, checkin_date, created_at, score, emotion, note) VALUES (?,?,?,?,?,?)",
            (user["id"], now.date().isoformat(), iso(now), score, emotion, note),
        )
        low = score <= content.LOW_MOOD_THRESHOLD
        return jsonify({
            "checkin": {"id": cur.lastrowid, "checkin_date": now.date().isoformat(), "created_at": iso(now),
                        "score": score, "emotion": emotion, "note": note},
            "show_help": low,  # US01: a low score routes to the Help contacts screen
            "message": content.LOW_MOOD_MESSAGE if low else content.CHECKIN_SAVED_MESSAGE,
        }), 201

    @app.delete("/api/checkins/<int:cid>")
    @require("student")
    def delete_checkin(user, cid):
        cur = get_db().execute("DELETE FROM checkins WHERE id = ? AND user_id = ?", (cid, user["id"]))
        if cur.rowcount == 0:
            return err("not_found", "Check-in not found.", 404)
        return jsonify({"ok": True})

    # ------------------------------------------------------------ US07 available slots
    def window():
        now = clock.now()
        return now, now + timedelta(days=content.BOOKING["window_days"])

    @app.get("/api/slots")
    @require("student")
    def free_slots(user):
        now, end = window()
        rows = get_db().execute(
            """SELECT s.id, s.starts_at, s.ends_at, s.location, u.full_name AS counsellor, u.title
               FROM slots s JOIN users u ON u.id = s.counsellor_id
               WHERE s.starts_at > ? AND s.starts_at <= ?
                 AND NOT EXISTS (SELECT 1 FROM bookings b WHERE b.slot_id = s.id AND b.status <> 'cancelled')
               ORDER BY s.starts_at""",
            (iso(now), iso(end)),
        ).fetchall()
        return jsonify({"from": iso(now), "to": iso(end), "slots": [dict(r) for r in rows]})

    # ------------------------------------------------------------ US08 booking (student)
    @app.post("/api/bookings")
    @require("student")
    def book(user):
        slot_id = body().get("slot_id")
        if not isinstance(slot_id, int):
            return err("invalid", "Please choose a slot.", 400)
        conn = get_db()
        now, end = window()
        conn.execute("BEGIN IMMEDIATE")
        try:
            slot = conn.execute("SELECT * FROM slots WHERE id = ?", (slot_id,)).fetchone()
            if slot is None or not (iso(now) < slot["starts_at"] <= iso(end)):
                conn.execute("ROLLBACK")
                return err("unavailable", "That slot is no longer available. Please choose another.", 409)
            try:
                cur = conn.execute(
                    "INSERT INTO bookings(slot_id, student_id, status, created_at) VALUES (?, ?, 'booked', ?)",
                    (slot_id, user["id"], iso(now)),
                )
            except sqlite3.IntegrityError:
                conn.execute("ROLLBACK")
                return err("slot_taken", "Sorry, someone has just booked that slot. Please choose another.", 409)
            conn.execute("COMMIT")
        except Exception:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
        delivery = mailer.booking_email(conn, cur.lastrowid, "booked", now)  # confirmation email (+ outbox copy)
        return jsonify({"booking": booking_row(cur.lastrowid, user["id"]), "email": delivery}), 201

    def booking_row(bid, student_id):
        r = get_db().execute(
            """SELECT b.id, b.status, b.created_at, b.cancelled_at, b.reminder_sent_at,
                      s.starts_at, s.ends_at, s.location, u.full_name AS counsellor, u.title
               FROM bookings b JOIN slots s ON s.id = b.slot_id JOIN users u ON u.id = s.counsellor_id
               WHERE b.id = ? AND b.student_id = ?""",
            (bid, student_id),
        ).fetchone()
        return dict(r) if r else None

    @app.get("/api/bookings")
    @require("student")
    def my_bookings(user):
        rows = get_db().execute(
            """SELECT b.id, b.status, b.created_at, b.cancelled_at, b.reminder_sent_at,
                      s.starts_at, s.ends_at, s.location, u.full_name AS counsellor, u.title
               FROM bookings b JOIN slots s ON s.id = b.slot_id JOIN users u ON u.id = s.counsellor_id
               WHERE b.student_id = ? ORDER BY s.starts_at""",
            (user["id"],),
        ).fetchall()
        now = iso(clock.now())
        items = [dict(r) for r in rows]
        upcoming = [b for b in items if b["status"] == "booked" and b["ends_at"] > now]
        past = [b for b in items if not (b["status"] == "booked" and b["ends_at"] > now)]
        past.reverse()
        for b in upcoming:
            b["can_cancel"] = b["starts_at"] > now
        return jsonify({"upcoming": upcoming, "past": past})

    @app.post("/api/bookings/<int:bid>/cancel")
    @require("student")
    def cancel_booking(user, bid):
        conn = get_db()
        b = booking_row(bid, user["id"])
        if b is None:
            return err("not_found", "Booking not found.", 404)
        if b["status"] != "booked" or b["starts_at"] <= iso(clock.now()):
            return err("cannot_cancel", "This booking can no longer be cancelled.", 409)
        cur = conn.execute(
            "UPDATE bookings SET status = 'cancelled', cancelled_at = ? WHERE id = ? AND student_id = ? AND status = 'booked'",
            (iso(clock.now()), bid, user["id"]),
        )
        delivery = mailer.booking_email(conn, bid, "cancelled", clock.now()) if cur.rowcount else None
        return jsonify({"booking": booking_row(bid, user["id"]), "email": delivery})

    # ------------------------------------------------------------ US15 the student's own booking emails
    @app.get("/api/inbox")
    @require("student")
    def inbox(user):
        rows = get_db().execute(
            "SELECT id, kind, to_email, subject, body, created_at, delivery FROM outbox WHERE user_id = ? ORDER BY created_at DESC, id DESC",
            (user["id"],),
        ).fetchall()
        return jsonify({"messages": [dict(r) for r in rows]})

    # ------------------------------------------------------------ US09 counsellor schedule
    @app.get("/api/counsellor/schedule")
    @require("counsellor")
    def schedule(user):
        rows = get_db().execute(
            # Only date/time and the student's FIRST NAME - never full name, roll no, email or mood data.
            """SELECT b.id, b.status, s.starts_at, s.ends_at, s.location, st.first_name AS student_first_name
               FROM bookings b JOIN slots s ON s.id = b.slot_id JOIN users st ON st.id = b.student_id
               WHERE s.counsellor_id = ? AND b.status <> 'cancelled'
               ORDER BY s.starts_at""",
            (user["id"],),
        ).fetchall()
        now = iso(clock.now())
        items = []
        for r in rows:
            item = dict(r)
            item["can_mark"] = r["ends_at"] <= now  # "Given a session is over"
            items.append(item)
        upcoming = [i for i in items if i["ends_at"] > now]
        past = [i for i in items if i["ends_at"] <= now]
        past.reverse()
        return jsonify({"upcoming": upcoming, "past": past,
                        "to_mark": sum(1 for i in past if i["status"] == "booked")})

    @app.post("/api/counsellor/bookings/<int:bid>/attendance")
    @require("counsellor")
    def mark_attendance(user, bid):
        status = body().get("status")
        if status not in ("attended", "no_show"):
            return err("invalid", "Status must be Attended or No-show.", 400)
        conn = get_db()
        r = conn.execute(
            """SELECT b.status, s.ends_at FROM bookings b JOIN slots s ON s.id = b.slot_id
               WHERE b.id = ? AND s.counsellor_id = ?""",
            (bid, user["id"]),
        ).fetchone()
        if r is None:
            return err("not_found", "Booking not found.", 404)
        if r["status"] == "cancelled":
            return err("cancelled", "This booking was cancelled.", 409)
        if r["ends_at"] > iso(clock.now()):
            return err("too_early", "You can mark attendance once the session is over.", 409)
        conn.execute("UPDATE bookings SET status = ?, marked_at = ? WHERE id = ?", (status, iso(clock.now()), bid))
        return jsonify({"ok": True, "status": status})

    # ------------------------------------------------------------ US07 counsellor publishes availability
    @app.get("/api/counsellor/slots")
    @require("counsellor")
    def my_slots(user):
        today = clock.now().date().isoformat()
        rows = get_db().execute(
            """SELECT s.id, s.starts_at, s.ends_at, s.location,
                      EXISTS(SELECT 1 FROM bookings b WHERE b.slot_id = s.id AND b.status <> 'cancelled') AS booked
               FROM slots s WHERE s.counsellor_id = ? AND s.starts_at >= ? ORDER BY s.starts_at""",
            (user["id"], today),
        ).fetchall()
        return jsonify({"slots": [dict(r) | {"booked": bool(r["booked"])} for r in rows]})

    @app.post("/api/counsellor/slots")
    @require("counsellor")
    def publish_slots(user):
        d = body()
        try:
            day = date.fromisoformat(d.get("date") or "")
        except ValueError:
            return err("invalid", "Please choose a date.", 400)
        times = d.get("times") or []
        duration = d.get("duration", 50)
        location = (d.get("location") or "Student Wellness Centre").strip()[:80]
        if not isinstance(times, list) or not times or not all(isinstance(t, str) and TIME_RE.match(t) for t in times):
            return err("invalid", "Please choose at least one start time.", 400)
        if not isinstance(duration, int) or not 15 <= duration <= 120:
            return err("invalid", "Duration must be between 15 and 120 minutes.", 400)
        now = clock.now()
        if day > now.date() + timedelta(days=60):
            return err("invalid", "You can publish up to 60 days ahead.", 400)
        created, skipped = [], []
        for t in sorted(set(times)):
            start = datetime.combine(day, datetime.strptime(t, "%H:%M").time())
            if start <= now:
                skipped.append({"time": t, "reason": "in the past"})
                continue
            try:
                cur = get_db().execute(
                    "INSERT INTO slots(counsellor_id, starts_at, ends_at, location, created_at) VALUES (?,?,?,?,?)",
                    (user["id"], iso(start), iso(start + timedelta(minutes=duration)), location, iso(now)),
                )
                created.append(cur.lastrowid)
            except sqlite3.IntegrityError:
                skipped.append({"time": t, "reason": "already published"})
        return jsonify({"created": created, "skipped": skipped}), 201

    @app.delete("/api/counsellor/slots/<int:sid>")
    @require("counsellor")
    def delete_slot(user, sid):
        conn = get_db()
        s = conn.execute("SELECT id FROM slots WHERE id = ? AND counsellor_id = ?", (sid, user["id"])).fetchone()
        if s is None:
            return err("not_found", "Slot not found.", 404)
        if conn.execute("SELECT 1 FROM bookings WHERE slot_id = ? AND status <> 'cancelled'", (sid,)).fetchone():
            return err("booked", "This slot is booked, so it can't be removed.", 409)
        conn.execute("DELETE FROM slots WHERE id = ?", (sid,))
        return jsonify({"ok": True})

    # ------------------------------------------------------------ US13 anonymous aggregate summary
    @app.get("/api/coordinator/summary")
    @require("coordinator")
    def summary(user):
        threshold = content.SUMMARY["threshold"]
        today = clock.now().date()
        this_monday = today - timedelta(days=today.weekday())
        conn = get_db()
        weeks = []
        for i in range(content.SUMMARY["weeks"] - 1, -1, -1):
            start = this_monday - timedelta(weeks=i)
            end = start + timedelta(days=7)
            n_checkins = conn.execute(
                "SELECT COUNT(*) FROM checkins WHERE checkin_date >= ? AND checkin_date < ?",
                (start.isoformat(), end.isoformat()),
            ).fetchone()[0]
            n_bookings = conn.execute(
                """SELECT COUNT(*) FROM bookings b JOIN slots s ON s.id = b.slot_id
                   WHERE b.status <> 'cancelled' AND s.starts_at >= ? AND s.starts_at < ?""",
                (start.isoformat(), end.isoformat()),
            ).fetchone()[0]

            def cell(n):  # raw counts below the threshold never leave the server
                return {"value": n, "hidden": False} if n >= threshold else {"value": None, "hidden": True}

            weeks.append({
                "week_start": start.isoformat(),
                "week_end": (end - timedelta(days=1)).isoformat(),
                "checkins": cell(n_checkins),
                "bookings": cell(n_bookings),
            })
        return jsonify({"threshold": threshold, "weeks": weeks})

    @app.post("/api/coordinator/run-reminders")
    @require("coordinator")
    def run_reminders_now(user):
        n = reminders.run(get_db(), clock.now())
        return jsonify({"sent": n})  # a count only, never message contents

    # ------------------------------------------------------------ background reminder job
    if app.config["START_REMINDER_THREAD"]:
        def loop():
            while True:
                try:
                    c = dbmod.connect(app.config["DATABASE"])
                    reminders.run(c, clock.now())
                    c.close()
                except Exception as e:  # keep the job alive
                    app.logger.exception("reminder job failed: %s", e)
                time.sleep(app.config["REMINDER_INTERVAL_SECONDS"])

        threading.Thread(target=loop, name="reminders", daemon=True).start()

    return app


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5050"))
    host = os.environ.get("HOST", "127.0.0.1")
    create_app().run(host=host, port=port, debug=False, use_reloader=False, threaded=True)
