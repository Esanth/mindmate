"""Booking emails (US15), forgotten passwords, fair login limits and getting a demo site ready for sign-ups."""
from datetime import timedelta

import pytest

import db as dbmod
import mailer
import seed
from conftest import H, NOW


class FakeSMTP:
    sent = []

    def __init__(self, host, port, timeout=None):
        self.host, self.port = host, port

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def starttls(self):
        pass

    def login(self, user, pw):
        assert user == "mindmate.demo@gmail.com" and pw == "app-pass"

    def send_message(self, msg):
        FakeSMTP.sent.append(msg)


@pytest.fixture
def smtp(monkeypatch):
    FakeSMTP.sent = []
    monkeypatch.setenv("MINDMATE_SMTP_HOST", "smtp.gmail.com")
    monkeypatch.setenv("MINDMATE_SMTP_USER", "mindmate.demo@gmail.com")
    monkeypatch.setenv("MINDMATE_SMTP_PASSWORD", "app-pass")
    monkeypatch.setattr(mailer.smtplib, "SMTP", FakeSMTP)
    return FakeSMTP.sent


@pytest.fixture
def no_smtp(monkeypatch):
    for k in ("MINDMATE_SMTP_HOST", "MINDMATE_SMTP_USER", "MINDMATE_SMTP_PASSWORD"):
        monkeypatch.delenv(k, raising=False)


def _setup(f):
    c = f.user("counsellor", "Dr. Test Counsellor")
    s = f.user(name="Asha Student", email="asha@student.test")
    return c, s, f.slot(c, NOW + timedelta(days=3, hours=2))


def test_booking_and_cancelling_email_the_student(f, conn, smtp):
    _, s, slot = _setup(f)
    cs = f.client(s)
    r = cs.post("/api/bookings", json={"slot_id": slot}, headers=H)
    assert r.status_code == 201 and r.json["email"] == "smtp"
    r = cs.post(f"/api/bookings/{r.json['booking']['id']}/cancel", headers=H)
    assert r.status_code == 200 and r.json["email"] == "smtp"
    assert [m["To"] for m in smtp] == ["asha@student.test"] * 2
    assert smtp[0]["Subject"].startswith("Booked") and smtp[1]["Subject"].startswith("Cancelled")
    body = smtp[0].get_body(("plain",)).get_content()
    assert "Asha" in body and "Dr. Test Counsellor" in body and "never anything you wrote" in body
    inbox = cs.get("/api/inbox").json["messages"]
    assert sorted(m["kind"] for m in inbox) == ["booked", "cancelled"]
    assert all(m["delivery"] == "smtp" and m["to_email"] == "asha@student.test" for m in inbox)


def test_cancelling_twice_sends_one_email(f, conn, smtp):
    _, s, slot = _setup(f)
    cs = f.client(s)
    bid = cs.post("/api/bookings", json={"slot_id": slot}, headers=H).json["booking"]["id"]
    assert cs.post(f"/api/bookings/{bid}/cancel", headers=H).status_code == 200
    assert cs.post(f"/api/bookings/{bid}/cancel", headers=H).status_code == 409
    assert len(smtp) == 2


def test_without_email_setup_bookings_still_work_and_keep_a_copy(f, conn, no_smtp):
    _, s, slot = _setup(f)
    r = f.client(s).post("/api/bookings", json={"slot_id": slot}, headers=H)
    assert r.status_code == 201 and r.json["email"] == "outbox"
    assert tuple(conn.execute("SELECT kind, delivery FROM outbox").fetchone()) == ("booked", "outbox")


def test_an_email_failure_never_breaks_a_booking(f, conn, smtp, monkeypatch):
    def broken(*a, **k):
        raise OSError("network down")
    monkeypatch.setattr(mailer.smtplib, "SMTP", broken)
    _, s, slot = _setup(f)
    r = f.client(s).post("/api/bookings", json={"slot_id": slot}, headers=H)
    assert r.status_code == 201 and r.json["email"] == "smtp-failed"
    assert conn.execute("SELECT status FROM bookings").fetchone()[0] == "booked"


def test_emails_never_contain_mood_data(f, conn, smtp):
    _, s, slot = _setup(f)
    f.checkin(s, NOW.date(), score=1, note="private-note-123")
    f.client(s).post("/api/bookings", json={"slot_id": slot}, headers=H)
    assert "private-note-123" not in smtp[0].as_string()


def test_old_outbox_table_gets_kind_column(tmp_path):
    c = dbmod.connect(str(tmp_path / "old.db"))
    c.execute("""CREATE TABLE outbox(id INTEGER PRIMARY KEY, user_id INTEGER, booking_id INTEGER, to_email TEXT,
                 subject TEXT, body TEXT, created_at TEXT, delivery TEXT)""")
    c.execute("INSERT INTO outbox(user_id, subject) VALUES (1, 'old reminder')")
    dbmod.init_schema(c)
    assert c.execute("SELECT kind FROM outbox").fetchone()[0] == "reminder"


# ---------------------------------------------------------------- forgotten password
def _reset_link(smtp):
    body = smtp[-1].get_body(("plain",)).get_content()
    return body.split("token=")[1].split()[0]


def test_forgot_password_emails_a_one_time_link(f, conn, smtp):
    s = f.user(login="R100", email="r100@student.test")
    c = f.client()
    r = c.post("/api/auth/forgot", json={"login_id": "r100"}, headers=H)
    assert r.status_code == 200 and smtp[-1]["To"] == "r100@student.test"
    token = _reset_link(smtp)
    assert conn.execute("SELECT token_hash FROM password_resets").fetchone()[0] != token  # only the hash is stored
    assert c.post("/api/auth/reset", json={"token": token, "password": "short"}, headers=H).status_code == 400
    assert c.post("/api/auth/reset", json={"token": token, "password": "brand-new-pass"}, headers=H).status_code == 200
    assert c.post("/api/auth/reset", json={"token": token, "password": "again-new-pass"}, headers=H).status_code == 400
    assert c.post("/api/auth/login", json={"login_id": "R100", "password": "brand-new-pass"}, headers=H).status_code == 200


def test_forgot_password_does_not_reveal_accounts(f, smtp):
    f.user(login="R101")
    c = f.client()
    known = c.post("/api/auth/forgot", json={"login_id": "R101"}, headers=H).json
    unknown = c.post("/api/auth/forgot", json={"login_id": "NOPE"}, headers=H).json
    assert known == unknown and len(smtp) == 1


def test_reset_links_expire(f, conn, smtp):
    import clock
    f.user(login="R102")
    c = f.client()
    c.post("/api/auth/forgot", json={"login_id": "R102"}, headers=H)
    token = _reset_link(smtp)
    clock.set_now(NOW + timedelta(minutes=31))
    assert c.post("/api/auth/reset", json={"token": token, "password": "brand-new-pass"}, headers=H).status_code == 400
    assert c.post("/api/auth/reset", json={"token": "made-up", "password": "brand-new-pass"}, headers=H).status_code == 400


# ---------------------------------------------------------------- a class on one Wi-Fi
def test_one_students_typos_do_not_lock_out_the_class(f):
    a, b = f.user(login="A1"), f.user(login="B1")
    c = f.client()
    for _ in range(10):
        c.post("/api/auth/login", json={"login_id": "A1", "password": "wrong-pass"}, headers=H)
    assert c.post("/api/auth/login", json={"login_id": "A1", "password": "test-password-1"}, headers=H).status_code == 429
    assert c.post("/api/auth/login", json={"login_id": "B1", "password": "test-password-1"}, headers=H).status_code == 200


def test_many_students_can_sign_up_from_one_network(app):
    c = app.test_client()
    for i in range(40):
        r = c.post("/api/auth/signup", json={"full_name": f"Student {i}", "roll_no": f"CL{i:03d}",
                                             "email": f"cl{i}@student.test", "password": "password-123"}, headers=H)
        assert r.status_code == 201, r.json


# ---------------------------------------------------------------- getting the demo site ready for sign-ups
def _seeded(conn):
    conn.execute("BEGIN")
    seed.seed(conn, NOW)
    conn.execute("COMMIT")


def test_prepare_live_keeps_staff_and_switches_off_demo_students(app, conn):
    _seeded(conn)
    bookings_before = conn.execute("SELECT COUNT(*) FROM bookings").fetchone()[0]
    removed, disabled, added = seed.prepare_live(conn, NOW + timedelta(days=10))
    assert disabled == len(seed.STUDENTS) and added > 0
    c = app.test_client()
    assert c.post("/api/auth/login", json={"login_id": "S1001", "password": seed.DEMO_PASSWORD}, headers=H).status_code == 401
    assert c.post("/api/auth/login", json={"login_id": "COUNSELLOR", "password": seed.DEMO_PASSWORD}, headers=H).status_code == 200
    assert conn.execute("SELECT COUNT(*) FROM bookings").fetchone()[0] == bookings_before  # schedule still has examples
    # Running it again adds no duplicate slots.
    assert seed.prepare_live(conn, NOW + timedelta(days=10))[2] == 0


def test_prepare_live_can_wipe_all_students(app, conn):
    _seeded(conn)
    seed.prepare_live(conn, NOW, wipe_students=True)
    assert conn.execute("SELECT COUNT(*) FROM users WHERE role = 'student'").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM checkins").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM users WHERE role <> 'student'").fetchone()[0] == 2


def test_a_new_signup_can_book_straight_away(app, conn, no_smtp):
    _seeded(conn)
    seed.prepare_live(conn, NOW)
    c = app.test_client()
    r = c.post("/api/auth/signup", json={"full_name": "New Person", "roll_no": "23CS999",
                                         "email": "new@student.test", "password": "password-123"}, headers=H)
    assert r.status_code == 201 and r.json["consent_required"] is True
    assert c.get("/api/slots").status_code == 403  # disclaimer first
    assert c.post("/api/consent", json={"accept": True}, headers=H).status_code == 200
    slots = c.get("/api/slots").json["slots"]
    assert slots
    assert c.post("/api/bookings", json={"slot_id": slots[0]["id"]}, headers=H).status_code == 201
    assert c.get("/api/inbox").json["messages"][0]["kind"] == "booked"


def test_emails_have_a_branded_html_version(f, conn, smtp):
    _, s, slot = _setup(f)
    f.client(s).post("/api/bookings", json={"slot_id": slot}, headers=H)
    page = smtp[0].get_body(("html",)).get_content()
    assert "Mind<span" in page and "You&#x27;re booked, Asha" in page and "Dr. Test Counsellor" in page
    assert 'href="http://localhost/#/bookings"' in page and "14416" in page


def test_html_email_escapes_names(f, conn, smtp):
    c = f.user("counsellor", "Dr. <b>Bold</b>")
    s = f.user(name="<script>x</script> Kid")
    f.client(s).post("/api/bookings", json={"slot_id": f.slot(c, NOW + timedelta(days=2))}, headers=H)
    page = smtp[0].get_body(("html",)).get_content()
    assert "<script>" not in page and "<b>Bold</b>" not in page
