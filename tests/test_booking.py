"""P03-US07 slots, US08 booking, US09 counsellor schedule, US15 reminders."""
from datetime import timedelta

import reminders
from conftest import NOW, H


def ids(resp):
    return [s["id"] for s in resp.json["slots"]]


# ---------------------------------------------------------------- US07
def test_only_free_future_slots_in_next_two_weeks_are_shown(f):
    c = f.user("counsellor", "Dr Test")
    s1, s2 = f.user(), f.user()
    past = f.slot(c, NOW - timedelta(hours=2))
    now_exact = f.slot(c, NOW)                                  # starts now: not "future"
    soon = f.slot(c, NOW + timedelta(hours=3))
    day14 = f.slot(c, NOW + timedelta(days=14))                 # edge: exactly 14 days
    day15 = f.slot(c, NOW + timedelta(days=15))                 # outside window
    taken = f.slot(c, NOW + timedelta(days=2))
    freed = f.slot(c, NOW + timedelta(days=3))
    f.booking(taken, s2)
    f.booking(freed, s2, status="cancelled")
    shown = ids(f.client(s1).get("/api/slots"))
    assert soon in shown and day14 in shown and freed in shown
    for hidden in (past, now_exact, day15, taken):
        assert hidden not in shown


def test_empty_availability(f):
    assert f.client(f.user()).get("/api/slots").json["slots"] == []


def test_counsellor_publishes_and_removes_slots(f):
    c = f.user("counsellor", "Dr Test")
    cc = f.client(c)
    day = (NOW + timedelta(days=1)).date().isoformat()
    r = cc.post("/api/counsellor/slots", json={"date": day, "times": ["10:00", "11:00"], "duration": 50}, headers=H)
    assert r.status_code == 201 and len(r.json["created"]) == 2
    again = cc.post("/api/counsellor/slots", json={"date": day, "times": ["10:00"]}, headers=H).json
    assert again["created"] == [] and again["skipped"][0]["reason"] == "already published"
    past = cc.post("/api/counsellor/slots", json={"date": NOW.date().isoformat(), "times": ["08:00"]}, headers=H).json
    assert past["skipped"][0]["reason"] == "in the past"
    sid = r.json["created"][0]
    assert sid in ids(f.client(f.user()).get("/api/slots"))
    assert cc.delete(f"/api/counsellor/slots/{sid}", headers=H).status_code == 200


def test_booked_slot_cannot_be_removed(f):
    c = f.user("counsellor", "Dr Test")
    sid = f.slot(c, NOW + timedelta(days=1))
    f.booking(sid, f.user())
    assert f.client(c).delete(f"/api/counsellor/slots/{sid}", headers=H).status_code == 409


# ---------------------------------------------------------------- US08
def test_booking_reserves_slot_under_my_account_and_shows_in_my_bookings(f, conn):
    c, s = f.user("counsellor", "Dr Test"), f.user()
    sid = f.slot(c, NOW + timedelta(days=1))
    cs = f.client(s)
    r = cs.post("/api/bookings", json={"slot_id": sid}, headers=H)
    assert r.status_code == 201
    row = conn.execute("SELECT student_id, status FROM bookings WHERE slot_id = ?", (sid,)).fetchone()
    assert row["student_id"] == s["id"] and row["status"] == "booked"
    mine = cs.get("/api/bookings").json
    assert [b["id"] for b in mine["upcoming"]] == [r.json["booking"]["id"]]
    assert mine["upcoming"][0]["can_cancel"] is True
    assert sid not in ids(cs.get("/api/slots"))


def test_two_students_cannot_book_the_same_slot(f):
    c = f.user("counsellor", "Dr Test")
    sid = f.slot(c, NOW + timedelta(days=1))
    a, b = f.client(f.user()), f.client(f.user())
    assert a.post("/api/bookings", json={"slot_id": sid}, headers=H).status_code == 201
    r = b.post("/api/bookings", json={"slot_id": sid}, headers=H)
    assert r.status_code == 409 and r.json["error"] == "slot_taken"


def test_database_rejects_double_booking_even_without_the_api(f):
    import sqlite3
    import pytest
    c = f.user("counsellor", "Dr Test")
    sid = f.slot(c, NOW + timedelta(days=1))
    f.booking(sid, f.user())
    with pytest.raises(sqlite3.IntegrityError):
        f.booking(sid, f.user())


def test_cannot_book_past_or_out_of_window_or_missing_slots(f):
    c = f.user("counsellor", "Dr Test")
    cs = f.client(f.user())
    for sid in (f.slot(c, NOW - timedelta(days=1)), f.slot(c, NOW + timedelta(days=20)), 99999):
        assert cs.post("/api/bookings", json={"slot_id": sid}, headers=H).status_code == 409


def test_cancel_frees_the_slot_and_moves_booking_out_of_active(f):
    c, s = f.user("counsellor", "Dr Test"), f.user()
    sid = f.slot(c, NOW + timedelta(days=1))
    cs = f.client(s)
    bid = cs.post("/api/bookings", json={"slot_id": sid}, headers=H).json["booking"]["id"]
    r = cs.post(f"/api/bookings/{bid}/cancel", headers=H)
    assert r.status_code == 200 and r.json["booking"]["status"] == "cancelled"
    mine = cs.get("/api/bookings").json
    assert mine["upcoming"] == [] and mine["past"][0]["status"] == "cancelled"
    assert sid in ids(cs.get("/api/slots"))
    # another student can now book it
    assert f.client(f.user()).post("/api/bookings", json={"slot_id": sid}, headers=H).status_code == 201


def test_cannot_cancel_someone_elses_or_a_started_booking(f):
    c, s, other = f.user("counsellor", "Dr Test"), f.user(), f.user()
    bid = f.booking(f.slot(c, NOW + timedelta(days=1)), s)
    assert f.client(other).post(f"/api/bookings/{bid}/cancel", headers=H).status_code == 404
    started = f.booking(f.slot(c, NOW - timedelta(minutes=10)), s)
    assert f.client(s).post(f"/api/bookings/{started}/cancel", headers=H).status_code == 409


def test_bookings_are_private_to_the_student(f):
    c, a, b = f.user("counsellor", "Dr Test"), f.user(), f.user()
    f.booking(f.slot(c, NOW + timedelta(days=1)), a)
    assert f.client(b).get("/api/bookings").json == {"upcoming": [], "past": []}


# ---------------------------------------------------------------- US09
def test_schedule_lists_upcoming_sorted_and_attendance_saves_after_session(f, conn):
    c = f.user("counsellor", "Dr Test")
    s1, s2 = f.user(name="Riya Mehta"), f.user(name="Sneha Iyer")
    later = f.booking(f.slot(c, NOW + timedelta(days=2)), s1)
    sooner = f.booking(f.slot(c, NOW + timedelta(days=1)), s2)
    over = f.booking(f.slot(c, NOW - timedelta(hours=2)), s1)
    cc = f.client(c)
    sched = cc.get("/api/counsellor/schedule").json
    assert [b["id"] for b in sched["upcoming"]] == [sooner, later]
    assert sched["to_mark"] == 1 and sched["past"][0]["can_mark"] is True
    assert cc.post(f"/api/counsellor/bookings/{sooner}/attendance", json={"status": "attended"}, headers=H).status_code == 409
    for status in ("attended", "no_show"):
        assert cc.post(f"/api/counsellor/bookings/{over}/attendance", json={"status": status}, headers=H).status_code == 200
        assert conn.execute("SELECT status FROM bookings WHERE id = ?", (over,)).fetchone()[0] == status
    assert cc.post(f"/api/counsellor/bookings/{over}/attendance", json={"status": "cancelled"}, headers=H).status_code == 400


def test_session_in_progress_cannot_be_marked_yet(f):
    c = f.user("counsellor", "Dr Test")
    bid = f.booking(f.slot(c, NOW - timedelta(minutes=20)), f.user())  # ends in 30 minutes
    assert f.client(c).post(f"/api/counsellor/bookings/{bid}/attendance", json={"status": "attended"}, headers=H).status_code == 409


def test_cancelled_bookings_do_not_appear_in_schedule(f):
    c = f.user("counsellor", "Dr Test")
    f.booking(f.slot(c, NOW + timedelta(days=1)), f.user(), status="cancelled")
    assert f.client(c).get("/api/counsellor/schedule").json["upcoming"] == []


# ---------------------------------------------------------------- US15
def test_reminder_sent_once_for_tomorrows_booking_with_correct_details(f, conn):
    c = f.user("counsellor", "Dr Test")
    s = f.user(name="Aditi Sharma", email="aditi@example.edu")
    f.checkin(s, NOW.date(), score=1, note="private-mood-note")
    tomorrow = NOW.replace(hour=15) + timedelta(days=1)
    bid = f.booking(f.slot(c, tomorrow, location="Wellness Room"), s)
    assert reminders.run(conn, NOW) == 1
    assert reminders.run(conn, NOW + timedelta(hours=3)) == 0  # no duplicates
    msg = conn.execute("SELECT * FROM outbox WHERE booking_id = ?", (bid,)).fetchone()
    assert msg["to_email"] == "aditi@example.edu" and msg["user_id"] == s["id"]
    assert "Aditi" in msg["body"] and "3:00 PM" in msg["body"] and "Wellness Room" in msg["body"]
    assert "Tuesday, 8 December 2026" in msg["body"]
    assert "private-mood-note" not in msg["body"] and "mood" not in msg["body"].lower()
    inbox = f.client(s).get("/api/inbox").json["messages"]
    assert len(inbox) == 1 and inbox[0]["subject"].startswith("Reminder")


def test_no_reminder_for_cancelled_booking(f, conn):
    c = f.user("counsellor", "Dr Test")
    s = f.user()
    sid = f.slot(c, NOW + timedelta(days=1))
    cs = f.client(s)
    bid = cs.post("/api/bookings", json={"slot_id": sid}, headers=H).json["booking"]["id"]
    cs.post(f"/api/bookings/{bid}/cancel", headers=H)
    assert reminders.run(conn, NOW) == 0
    assert conn.execute("SELECT COUNT(*) FROM outbox WHERE kind = 'reminder'").fetchone()[0] == 0


def test_no_reminder_for_bookings_not_tomorrow(f, conn):
    c = f.user("counsellor", "Dr Test")
    s = f.user()
    f.booking(f.slot(c, NOW + timedelta(hours=4)), s)   # today
    f.booking(f.slot(c, NOW + timedelta(days=2)), s)    # day after tomorrow
    assert reminders.run(conn, NOW) == 0


def test_reminder_is_sent_from_the_start_of_the_day_before(f, conn):
    c = f.user("counsellor", "Dr Test")
    f.booking(f.slot(c, NOW.replace(hour=9) + timedelta(days=1)), f.user())
    assert reminders.run(conn, NOW.replace(hour=0, minute=5)) == 1


def test_inbox_is_private(f, conn):
    c, a, b = f.user("counsellor", "Dr Test"), f.user(), f.user()
    f.booking(f.slot(c, NOW + timedelta(days=1)), a)
    reminders.run(conn, NOW)
    assert f.client(b).get("/api/inbox").json["messages"] == []
