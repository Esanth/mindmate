"""SQLite storage. Times are stored as local ISO strings: 'YYYY-MM-DDTHH:MM'."""
import sqlite3

from flask import current_app, g

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id          INTEGER PRIMARY KEY,
    role        TEXT NOT NULL CHECK (role IN ('student', 'counsellor', 'coordinator')),
    full_name   TEXT NOT NULL,
    first_name  TEXT NOT NULL,
    login_id    TEXT NOT NULL UNIQUE,          -- roll number for students, staff ID for staff (upper-case)
    email       TEXT,
    title       TEXT,                          -- e.g. counsellor's job title
    pw_hash     TEXT NOT NULL,
    created_at  TEXT NOT NULL
);

-- P03-US11: first-use consent, stored per user and per disclaimer version
CREATE TABLE IF NOT EXISTS consents (
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    version     TEXT NOT NULL,
    accepted_at TEXT NOT NULL,
    PRIMARY KEY (user_id, version)
);

-- P03-US01 / US03: mood check-ins, always owned by exactly one student
CREATE TABLE IF NOT EXISTS checkins (
    id           INTEGER PRIMARY KEY,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    checkin_date TEXT NOT NULL,                -- YYYY-MM-DD
    created_at   TEXT NOT NULL,
    score        INTEGER NOT NULL CHECK (score BETWEEN 1 AND 5),
    emotion      TEXT CHECK (emotion IS NULL OR emotion IN ('scared','angry','happy','excited','confused','sad')),
    note         TEXT
);
CREATE INDEX IF NOT EXISTS ix_checkins_user_date ON checkins(user_id, checkin_date);

-- P03-US07: counsellor-published availability
CREATE TABLE IF NOT EXISTS slots (
    id            INTEGER PRIMARY KEY,
    counsellor_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    starts_at     TEXT NOT NULL,
    ends_at       TEXT NOT NULL,
    location      TEXT NOT NULL,
    created_at    TEXT NOT NULL,
    UNIQUE (counsellor_id, starts_at)
);

-- P03-US08 / US09 / US15: bookings
CREATE TABLE IF NOT EXISTS bookings (
    id               INTEGER PRIMARY KEY,
    slot_id          INTEGER NOT NULL REFERENCES slots(id) ON DELETE CASCADE,
    student_id       INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    status           TEXT NOT NULL CHECK (status IN ('booked','cancelled','attended','no_show')),
    created_at       TEXT NOT NULL,
    cancelled_at     TEXT,
    marked_at        TEXT,
    reminder_sent_at TEXT
);
-- A slot can have at most one non-cancelled booking: the database itself prevents double-booking.
CREATE UNIQUE INDEX IF NOT EXISTS ux_one_active_booking_per_slot
    ON bookings(slot_id) WHERE status <> 'cancelled';

-- P03-US08 / US15: emails about a booking (confirmation, cancellation, day-before reminder).
-- Always kept here so the student can see them in My Bookings; also emailed when SMTP is set up.
CREATE TABLE IF NOT EXISTS outbox (
    id          INTEGER PRIMARY KEY,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    booking_id  INTEGER NOT NULL REFERENCES bookings(id) ON DELETE CASCADE,
    kind        TEXT NOT NULL DEFAULT 'reminder',   -- 'booked', 'cancelled' or 'reminder'
    to_email    TEXT,
    subject     TEXT NOT NULL,
    body        TEXT NOT NULL,
    created_at  TEXT NOT NULL,
    delivery    TEXT NOT NULL               -- 'outbox' (email not set up), 'smtp' or 'smtp-failed'
);

-- Forgot password: one-time links sent by email. Only a hash of the token is stored.
CREATE TABLE IF NOT EXISTS password_resets (
    token_hash  TEXT PRIMARY KEY,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at  TEXT NOT NULL,
    expires_at  TEXT NOT NULL,
    used_at     TEXT
);
"""


def connect(path):
    conn = sqlite3.connect(path, isolation_level=None, timeout=10)  # autocommit; explicit BEGIN where needed
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_schema(conn):
    conn.executescript(SCHEMA)
    # Databases created before booking emails existed: add the outbox.kind column.
    if "kind" not in [r[1] for r in conn.execute("PRAGMA table_info(outbox)")]:
        conn.execute("ALTER TABLE outbox ADD COLUMN kind TEXT NOT NULL DEFAULT 'reminder'")


def get_db():
    if "db" not in g:
        g.db = connect(current_app.config["DATABASE"])
    return g.db


def close_db(_exc=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()
