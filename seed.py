"""Create demo data for MindMate.

    python seed.py          # only if the database is empty
    python seed.py --reset  # wipe and recreate

Demo accounts are listed in docs/DEMO_ACCOUNTS.md. They are for local demos and testing only.
"""
import random
import sys
from datetime import datetime, time, timedelta
from pathlib import Path

from werkzeug.security import generate_password_hash

import clock
import content
import db as dbmod

BASE = Path(__file__).resolve().parent
DB_PATH = BASE / "instance" / "mindmate.db"
DEMO_PASSWORD = "mindmate123"
ISO = "%Y-%m-%dT%H:%M"

STAFF = [
    ("counsellor", "Dr. Meera Sharma", "COUNSELLOR", "meera.sharma@example.edu", "Campus Counsellor"),
    ("coordinator", "Wellness Cell Coordinator", "COORDINATOR", "wellness@example.edu", "Wellness Cell"),
]
# Names taken from the Canva design's counsellor view.
STUDENTS = [
    ("Aditi Sharma", "S1001"), ("Riya Mehta", "S1002"), ("Sneha Iyer", "S1003"),
    ("Arjun Nair", "S1004"), ("Kavya Reddy", "S1005"), ("Rahul Verma", "S1006"),
    ("Priya Das", "S1007"), ("Vikram Rao", "S1008"), ("Ananya Gupta", "S1009"), ("Karan Singh", "S1010"),
]
SLOT_TIMES = ["10:00", "11:00", "15:00", "16:00", "17:00"]


def top_up_slots(conn, now=None, days=21):
    """Make sure the counsellor has weekday slots for the next `days` days (never duplicates a slot)."""
    now = now or clock.now()
    row = conn.execute("SELECT id FROM users WHERE login_id = 'COUNSELLOR'").fetchone()
    if row is None:
        return 0
    added = 0
    for i in range(days + 1):
        day = now.date() + timedelta(days=i)
        if day.weekday() >= 5:
            continue
        for t in SLOT_TIMES:
            start = datetime.combine(day, datetime.strptime(t, "%H:%M").time())
            if start <= now or conn.execute("SELECT 1 FROM slots WHERE counsellor_id = ? AND starts_at = ?",
                                            (row["id"], start.strftime(ISO))).fetchone():
                continue
            conn.execute(
                "INSERT INTO slots(counsellor_id, starts_at, ends_at, location, created_at) VALUES (?,?,?,?,?)",
                (row["id"], start.strftime(ISO), (start + timedelta(minutes=50)).strftime(ISO),
                 content.CAMPUS_COUNSELLOR["location"], now.strftime(ISO)),
            )
            added += 1
    return added


def prepare_live(conn, now=None, wipe_students=False):
    """Get a demo site ready for real people to sign up.

    - Staff demo accounts (COUNSELLOR, COORDINATOR) stay, so the counsellor and coordinator views can be shown.
    - Demo students can no longer sign in (their password is replaced with an unusable one), but their example
      check-ins and bookings stay so the counsellor schedule and coordinator summary still have something to show.
      With wipe_students=True every student account and all its data is deleted instead.
    - Slots are topped up for the next three weeks so new students always have times to book.
    Returns (students_removed, demo_logins_disabled, slots_added)."""
    now = now or clock.now()
    removed = disabled = 0
    if wipe_students:
        removed = conn.execute("DELETE FROM users WHERE role = 'student'").rowcount
    else:
        demo = [roll for _, roll in STUDENTS] + ["S2001", "S2002", "S2003", "S2004", "S2005"]
        marks = ",".join("?" * len(demo))
        removed = conn.execute(f"DELETE FROM users WHERE role = 'student' AND login_id IN ({marks}) "
                               "AND login_id LIKE 'S2%'", demo).rowcount  # old 'fresh' demo students
        disabled = conn.execute(
            f"UPDATE users SET pw_hash = '!disabled' WHERE role = 'student' AND login_id IN ({marks})", demo).rowcount
    added = top_up_slots(conn, now)
    return removed, disabled, added


def seed(conn, now=None):
    rnd = random.Random(42)
    now = now or clock.now()
    pw = generate_password_hash(DEMO_PASSWORD)
    stamp = now.strftime(ISO)
    ids = {}
    for role, name, login, email, title in STAFF:
        ids[login] = conn.execute(
            "INSERT INTO users(role, full_name, first_name, login_id, email, title, pw_hash, created_at) VALUES (?,?,?,?,?,?,?,?)",
            (role, name, name.split()[0] if role != "counsellor" else "Meera", login, email, title, pw, stamp),
        ).lastrowid
    for name, roll in STUDENTS:
        ids[roll] = conn.execute(
            "INSERT INTO users(role, full_name, first_name, login_id, email, pw_hash, created_at) VALUES ('student',?,?,?,?,?,?)",
            (name, name.split()[0], roll, f"{roll.lower()}@students.example.edu", pw, stamp),
        ).lastrowid
    # Everyone except S1003 (Sneha) has accepted the disclaimer, so Sneha demonstrates the first-use flow.
    for name, roll in STUDENTS:
        if roll != "S1003":
            conn.execute("INSERT INTO consents(user_id, version, accepted_at) VALUES (?,?,?)",
                         (ids[roll], content.DISCLAIMER["version"], stamp))

    # Mood check-ins: Aditi has a full month (chart demo), Riya has 3 (below the 5 threshold),
    # the others are spread so some weeks show totals and some are hidden (< 5) in the summary.
    emotions = [e["id"] for e in content.EMOTIONS]
    notes = [None, None, "Long day of classes.", "Finished my assignment!", "Didn't sleep much.",
             "Went for a walk with friends.", None, "Exam tomorrow."]

    def add_checkin(uid, day, score):
        created = datetime.combine(day, time(rnd.randint(8, 21), rnd.choice([0, 15, 30, 45])))
        if created > now:
            created = now
        conn.execute(
            "INSERT INTO checkins(user_id, checkin_date, created_at, score, emotion, note) VALUES (?,?,?,?,?,?)",
            (uid, day.isoformat(), created.strftime(ISO), score, rnd.choice(emotions + [None]), rnd.choice(notes)),
        )

    for back in range(29, -1, -1):
        if rnd.random() < 0.7:
            add_checkin(ids["S1001"], now.date() - timedelta(days=back), max(1, min(5, round(3.4 + rnd.gauss(0, 1)))))
    for back in (9, 5, 2):
        add_checkin(ids["S1002"], now.date() - timedelta(days=back), rnd.choice([3, 4, 4, 5]))
    others = ["S1004", "S1005", "S1006", "S1007", "S1008", "S1009", "S1010"]
    for week in range(1, 8):
        busy = week % 3 != 0  # every third week is quiet, so its total is hidden in the summary
        for roll in others[: (6 if busy else 2)]:
            day = now.date() - timedelta(weeks=week) + timedelta(days=rnd.randint(-3, 3))
            add_checkin(ids[roll], day, rnd.randint(2, 5))

    # Counsellor availability: weekdays, from 2 weeks ago to 3 weeks ahead.
    counsellor = ids["COUNSELLOR"]
    slot_ids_by_start = {}
    start_day = now.date() - timedelta(days=14)
    for i in range(36):
        day = start_day + timedelta(days=i)
        if day.weekday() >= 5:
            continue
        for t in SLOT_TIMES:
            start = datetime.combine(day, datetime.strptime(t, "%H:%M").time())
            sid = conn.execute(
                "INSERT INTO slots(counsellor_id, starts_at, ends_at, location, created_at) VALUES (?,?,?,?,?)",
                (counsellor, start.strftime(ISO), (start + timedelta(minutes=50)).strftime(ISO),
                 content.CAMPUS_COUNSELLOR["location"], stamp),
            ).lastrowid
            slot_ids_by_start[start] = sid

    def book(roll, start, status="booked"):
        sid = slot_ids_by_start.get(start)
        if sid is None:
            return
        conn.execute("INSERT INTO bookings(slot_id, student_id, status, created_at) VALUES (?,?,?,?)",
                     (sid, ids[roll], status, stamp))

    past = sorted(s for s in slot_ids_by_start if s + timedelta(minutes=50) <= now)
    future = sorted(s for s in slot_ids_by_start if s > now)
    # Past sessions: some already marked, the latest ones still waiting for the counsellor to mark.
    for k, start in enumerate(past[::3]):
        roll = others[k % len(others)]
        status = "booked" if start >= past[-1] - timedelta(days=3) else rnd.choice(["attended", "attended", "no_show"])
        book(roll, start, status)
    # Upcoming: Aditi, Riya and Sneha's names appear in the counsellor view (as in the design).
    if future:
        book("S1001", future[2] if len(future) > 2 else future[0])
        for roll, idx in (("S1002", 6), ("S1004", 9), ("S1005", 13)):
            if len(future) > idx:
                book(roll, future[idx])



def main():
    DB_PATH.parent.mkdir(exist_ok=True)
    if "--reset" in sys.argv and DB_PATH.exists():
        DB_PATH.unlink()
    conn = dbmod.connect(str(DB_PATH))
    dbmod.init_schema(conn)
    if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]:
        print("Database already has data; use --reset to recreate it.")
        return
    conn.execute("BEGIN")
    seed(conn)
    conn.execute("COMMIT")
    print(f"Seeded demo data into {DB_PATH}. Accounts: see docs/DEMO_ACCOUNTS.md")


if __name__ == "__main__":
    main()
