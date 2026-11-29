"""P03-US03, US06, US09, US11, US13: privacy rules and role-based access."""
import json
from datetime import timedelta

from conftest import NOW, H


# ---------------------------------------------------------------- US03: check-ins visible only to their owner
def test_each_student_sees_only_their_own_checkins(f):
    a, b = f.user(name="Asha One"), f.user(name="Bina Two")
    ca, cb = f.client(a), f.client(b)
    ca.post("/api/checkins", json={"score": 4, "note": "asha private note"}, headers=H)
    cb.post("/api/checkins", json={"score": 2, "note": "bina private note"}, headers=H)
    ra, rb = ca.get("/api/checkins").json["checkins"], cb.get("/api/checkins").json["checkins"]
    assert [c["note"] for c in ra] == ["asha private note"]
    assert [c["note"] for c in rb] == ["bina private note"]


def test_student_cannot_delete_another_students_checkin(f):
    a, b = f.user(), f.user()
    cid = f.checkin(a, NOW.date())
    assert f.client(b).delete(f"/api/checkins/{cid}", headers=H).status_code == 404
    assert len(f.client(a).get("/api/checkins").json["checkins"]) == 1


def test_counsellor_cannot_access_mood_checkins(f):
    s, c = f.user(), f.user("counsellor", "Dr Test")
    f.checkin(s, NOW.date(), score=1, note="secret-note-xyz")
    cc = f.client(c)
    assert cc.get("/api/checkins").status_code == 403
    assert cc.post("/api/checkins", json={"score": 3}, headers=H).status_code == 403
    # and no counsellor endpoint leaks check-in data
    for path in ("/api/counsellor/schedule", "/api/counsellor/slots", "/api/me"):
        body = cc.get(path).get_data(as_text=True)
        assert "secret-note-xyz" not in body and '"score"' not in body


def test_coordinator_cannot_access_individual_records(f):
    s, coord = f.user(), f.user("coordinator", "Coord Person")
    f.checkin(s, NOW.date(), note="secret-note-xyz")
    cc = f.client(coord)
    for path in ("/api/checkins", "/api/bookings", "/api/inbox", "/api/slots", "/api/counsellor/schedule"):
        assert cc.get(path).status_code == 403, path
    assert "secret-note-xyz" not in cc.get("/api/coordinator/summary").get_data(as_text=True)


def test_students_cannot_use_staff_endpoints(f):
    cs = f.client(f.user())
    for path in ("/api/counsellor/schedule", "/api/counsellor/slots", "/api/coordinator/summary", "/api/coordinator/feedback"):
        assert cs.get(path).status_code == 403, path
    assert cs.post("/api/coordinator/run-reminders", headers=H).status_code == 403


def test_signed_out_requests_are_rejected(f):
    c = f.client()
    for path in ("/api/checkins", "/api/slots", "/api/bookings", "/api/inbox", "/api/counsellor/schedule", "/api/coordinator/summary"):
        assert c.get(path).status_code == 401, path


def test_state_changing_requests_need_the_api_header(f):
    c = f.client(f.user())
    assert c.post("/api/checkins", json={"score": 3}).status_code == 400  # no X-MindMate header


def test_wrong_password_is_rejected_and_rate_limited(f):
    u = f.user()
    c = f.client()
    for _ in range(10):
        assert c.post("/api/auth/login", json={"login_id": u["login"], "password": "nope"}, headers=H).status_code == 401
    assert c.post("/api/auth/login", json={"login_id": u["login"], "password": "nope"}, headers=H).status_code == 429


# ---------------------------------------------------------------- US09: counsellor sees date, time and FIRST NAME only
def test_counsellor_schedule_exposes_only_date_time_and_first_name(f):
    c = f.user("counsellor", "Dr Test")
    s = f.user(name="Aditi Sharma", email="aditi@example.edu")
    f.checkin(s, NOW.date(), note="mood note")
    f.booking(f.slot(c, NOW + timedelta(days=1)), s)
    rows = f.client(c).get("/api/counsellor/schedule").json["upcoming"]
    assert len(rows) == 1
    assert rows[0]["student_first_name"] == "Aditi"
    assert set(rows[0]) <= {"id", "status", "starts_at", "ends_at", "location", "student_first_name", "can_mark"}
    blob = json.dumps(rows)
    for leak in ("Sharma", "aditi@example.edu", s["login"], "mood note"):
        assert leak not in blob


def test_counsellor_sees_only_their_own_bookings(f):
    c1, c2 = f.user("counsellor", "Dr One"), f.user("counsellor", "Dr Two")
    s = f.user()
    bid = f.booking(f.slot(c1, NOW - timedelta(days=1)), s)
    cc2 = f.client(c2)
    assert cc2.get("/api/counsellor/schedule").json["past"] == []
    assert cc2.post(f"/api/counsellor/bookings/{bid}/attendance", json={"status": "attended"}, headers=H).status_code == 404


# ---------------------------------------------------------------- US11: first-use consent gate
def test_disclaimer_must_be_accepted_before_continuing(f):
    s = f.user(consent=False)
    c = f.client(s)
    assert c.get("/api/me").json["consent_required"] is True
    for path in ("/api/checkins", "/api/slots", "/api/bookings"):
        r = c.get(path)
        assert r.status_code == 403 and r.json["error"] == "consent_required", path
    assert c.post("/api/consent", json={"accept": False}, headers=H).status_code == 400
    assert c.post("/api/consent", json={"accept": True}, headers=H).status_code == 200
    assert c.get("/api/me").json["consent_required"] is False
    assert c.get("/api/checkins").status_code == 200


def test_new_signup_starts_without_consent_and_consent_is_stored(f, conn):
    c = f.client()
    r = c.post("/api/auth/signup", json={"full_name": "New Student", "roll_no": "r900", "email": "n@example.edu", "password": "longenough"}, headers=H)
    assert r.status_code == 201 and r.json["consent_required"] is True
    c.post("/api/consent", json={"accept": True}, headers=H)
    row = conn.execute("SELECT c.version FROM consents c JOIN users u ON u.id = c.user_id WHERE u.login_id = 'R900'").fetchone()
    assert row is not None


def test_help_content_is_available_without_signing_in(f):
    r = f.client().get("/api/content")
    assert r.status_code == 200 and "14416" in r.get_data(as_text=True)


# ---------------------------------------------------------------- US13: anonymous weekly totals, < 5 hidden
def test_summary_shows_only_weekly_totals_and_hides_counts_below_five(f, conn):
    coord = f.user("coordinator", "Coord Person")
    monday = NOW.date()  # NOW is a Monday
    students = [f.user(name=f"S{i} X") for i in range(6)]
    for s in students[:5]:  # exactly 5 this week -> shown
        f.checkin(s, monday)
    for s in students[:4]:  # 4 last week -> hidden
        f.checkin(s, monday - timedelta(days=7))
    weeks = f.client(coord).get("/api/coordinator/summary").json["weeks"]
    this_week, last_week = weeks[-1], weeks[-2]
    assert this_week["week_start"] == monday.isoformat()
    assert this_week["checkins"] == {"value": 5, "hidden": False}
    assert last_week["checkins"] == {"value": None, "hidden": True}
    for w in weeks:  # 0-4 never revealed
        for k in ("checkins", "bookings"):
            assert w[k]["value"] is None or w[k]["value"] >= 5
    blob = json.dumps(weeks)
    for s in students:
        assert s["name"] not in blob and s["login"] not in blob


def test_summary_counts_bookings_but_not_cancellations(f):
    coord, c = f.user("coordinator", "Coord Person"), f.user("counsellor", "Dr Test")
    for i in range(6):
        status = "cancelled" if i == 0 else "booked"
        f.booking(f.slot(c, NOW + timedelta(hours=i + 1)), f.user(), status)
    this_week = f.client(coord).get("/api/coordinator/summary").json["weeks"][-1]
    assert this_week["bookings"] == {"value": 5, "hidden": False}
