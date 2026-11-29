import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from werkzeug.security import generate_password_hash

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import clock  # noqa: E402
import content  # noqa: E402
import db as dbmod  # noqa: E402
from app import create_app  # noqa: E402

NOW = datetime(2026, 12, 7, 9, 0)  # a Monday morning
PW = "test-password-1"
_HASH = generate_password_hash(PW)
H = {"X-MindMate": "1"}


@pytest.fixture
def app(tmp_path):
    clock.set_now(NOW)
    app = create_app({"DATABASE": str(tmp_path / "test.db"), "START_REMINDER_THREAD": False, "TESTING": True})
    yield app
    clock.set_now(None)


@pytest.fixture
def conn(app):
    c = dbmod.connect(app.config["DATABASE"])
    yield c
    c.close()


class Factory:
    def __init__(self, app, conn):
        self.app, self.conn = app, conn

    def user(self, role="student", name="Test Student", login=None, consent=True, email=None):
        login = (login or f"{role[:3]}{self.conn.execute('SELECT COUNT(*) FROM users').fetchone()[0] + 1}").upper()
        uid = self.conn.execute(
            "INSERT INTO users(role, full_name, first_name, login_id, email, title, pw_hash, created_at) VALUES (?,?,?,?,?,?,?,?)",
            (role, name, name.split()[0], login, email or f"{login.lower()}@example.edu",
             "Campus Counsellor" if role == "counsellor" else None, _HASH, "2026-01-01T00:00"),
        ).lastrowid
        if consent and role == "student":
            self.conn.execute("INSERT INTO consents(user_id, version, accepted_at) VALUES (?,?,?)",
                              (uid, content.DISCLAIMER["version"], "2026-01-01T00:00"))
        return {"id": uid, "login": login, "name": name}

    def client(self, user=None):
        c = self.app.test_client()
        if user:
            r = c.post("/api/auth/login", json={"login_id": user["login"], "password": PW}, headers=H)
            assert r.status_code == 200, r.json
        return c

    def slot(self, counsellor, start: datetime, minutes=50, location="Room 1"):
        return self.conn.execute(
            "INSERT INTO slots(counsellor_id, starts_at, ends_at, location, created_at) VALUES (?,?,?,?,?)",
            (counsellor["id"], start.strftime("%Y-%m-%dT%H:%M"), (start + timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M"),
             location, "2026-01-01T00:00"),
        ).lastrowid

    def booking(self, slot_id, student, status="booked"):
        return self.conn.execute(
            "INSERT INTO bookings(slot_id, student_id, status, created_at) VALUES (?,?,?,?)",
            (slot_id, student["id"], status, "2026-01-01T00:00"),
        ).lastrowid

    def checkin(self, student, day, score=3, note=None):
        return self.conn.execute(
            "INSERT INTO checkins(user_id, checkin_date, created_at, score, note) VALUES (?,?,?,?,?)",
            (student["id"], day.isoformat(), f"{day.isoformat()}T12:00", score, note),
        ).lastrowid


@pytest.fixture
def f(app, conn):
    return Factory(app, conn)
