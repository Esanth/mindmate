"""MindMate admin commands (run on the server, e.g. in a PythonAnywhere Bash console).

    python manage.py check                       # show time zone, current time, database, content status
    python manage.py create-user --role counsellor --login COUNS01 --name "Dr. Meera Sharma" --email meera@college.edu --title "Campus Counsellor"
    python manage.py create-user --role coordinator --login WELLNESS --name "Wellness Cell" --email wellness@college.edu
    python manage.py set-password --login COUNS01
    python manage.py list-users [--role counsellor]
    python manage.py run-reminders               # send due reminder emails (schedule daily)
    python manage.py seed-demo --i-understand    # demo data with a PUBLIC password - testing only
    python manage.py prepare-live --i-understand # before a class demo: students sign up themselves (see docs)
    python manage.py add-slots                   # top up the counsellor's slots for the next three weeks

Passwords are always typed at a hidden prompt, never passed on the command line.
"""
import argparse
import getpass
import sys
from pathlib import Path

from werkzeug.security import generate_password_hash

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))

import clock  # noqa: E402
import content  # noqa: E402
import db as dbmod  # noqa: E402
import reminders  # noqa: E402
from app import create_app  # noqa: E402

ROLES = ("student", "counsellor", "coordinator")


def connection():
    app = create_app({"START_REMINDER_THREAD": False, "REMINDERS_ON_REQUEST": False})
    return dbmod.connect(app.config["DATABASE"]), app.config["DATABASE"]


def ask_password():
    while True:
        pw = getpass.getpass("New password (min 8 characters): ")
        if len(pw) < 8:
            print("Too short.")
            continue
        if pw != getpass.getpass("Repeat password: "):
            print("Passwords don't match.")
            continue
        return pw


def cmd_check(_):
    conn, path = connection()
    n = {r: conn.execute("SELECT COUNT(*) FROM users WHERE role = ?", (r,)).fetchone()[0] for r in ROLES}
    print(f"Database:     {path}")
    print(f"Current time: {clock.now():%Y-%m-%d %H:%M} (MINDMATE_TZ={__import__('os').environ.get('MINDMATE_TZ') or 'system local'})")
    print(f"Users:        {n}")
    print(f"Slots ahead:  {conn.execute('SELECT COUNT(*) FROM slots WHERE starts_at > ?', (clock.now().strftime('%Y-%m-%dT%H:%M'),)).fetchone()[0]}")
    print(f"Email:        {'ON via ' + __import__('os').environ['MINDMATE_SMTP_HOST'] if content._email_enabled() else 'OFF (set MINDMATE_SMTP_* in mindmate.env)'}")
    cc = content.CAMPUS_COUNSELLOR
    print(f"Campus counsellor details verified: {'yes' if cc['verified'] else 'NO - placeholder in content.py'}")
    demo = conn.execute("SELECT COUNT(*) FROM users WHERE login_id IN ('S1001','COUNSELLOR','COORDINATOR') "
                        "AND pw_hash <> '!disabled'").fetchone()[0]
    if demo:
        print("WARNING: demo accounts with the public demo password exist in this database.")


def cmd_create_user(a):
    conn, _ = connection()
    login = a.login.strip().upper()
    if conn.execute("SELECT 1 FROM users WHERE login_id = ?", (login,)).fetchone():
        sys.exit(f"A user with login {login} already exists.")
    name = a.name.strip()
    pw = ask_password()
    conn.execute(
        "INSERT INTO users(role, full_name, first_name, login_id, email, title, pw_hash, created_at) VALUES (?,?,?,?,?,?,?,?)",
        (a.role, name, a.first_name or name.replace("Dr. ", "").split()[0], login, a.email, a.title,
         generate_password_hash(pw), clock.now().strftime("%Y-%m-%dT%H:%M")),
    )
    print(f"Created {a.role} {login}. They sign in with '{login}' and the password you just set.")


def cmd_set_password(a):
    conn, _ = connection()
    login = a.login.strip().upper()
    if not conn.execute("SELECT 1 FROM users WHERE login_id = ?", (login,)).fetchone():
        sys.exit(f"No user {login}.")
    conn.execute("UPDATE users SET pw_hash = ? WHERE login_id = ?", (generate_password_hash(ask_password()), login))
    print("Password updated.")


def cmd_list_users(a):
    conn, _ = connection()
    q, args = "SELECT role, login_id, full_name, email FROM users", ()
    if a.role:
        q, args = q + " WHERE role = ?", (a.role,)
    for r in conn.execute(q + " ORDER BY role, login_id", args):
        print(f"{r['role']:<12} {r['login_id']:<14} {r['full_name']:<28} {r['email'] or ''}")


def cmd_run_reminders(_):
    conn, _ = connection()
    print(f"{clock.now():%Y-%m-%d %H:%M}: sent {reminders.run(conn, clock.now())} reminder(s)")


def cmd_seed_demo(a):
    if not a.i_understand:
        sys.exit("Demo accounts use the password published in docs/DEMO_ACCOUNTS.md. "
                 "Only use this for a test site. Re-run with --i-understand.")
    import seed
    conn, _ = connection()
    if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]:
        sys.exit("The database already has users; demo data is only added to an empty database.")
    conn.execute("BEGIN")
    seed.seed(conn)
    conn.execute("COMMIT")
    print("Demo data added.")


def cmd_prepare_live(a):
    if not a.i_understand:
        sys.exit("This stops the demo student accounts from signing in (or, with --wipe-students, deletes every "
                 "student and their data), keeps the staff demo accounts, and adds slots. Re-run with --i-understand.")
    import seed
    conn, _ = connection()
    conn.execute("BEGIN IMMEDIATE")
    removed, disabled, added = seed.prepare_live(conn, wipe_students=a.wipe_students)
    conn.execute("COMMIT")
    if a.wipe_students:
        print(f"Deleted {removed} student account(s) and all their data.")
    else:
        print(f"Demo student logins switched off: {disabled}. Old fresh-demo students removed: {removed}.")
    print(f"Slots added: {added}. Students can now create their own accounts on the sign-up page.")
    print("Email: " + ("ON" if content._email_enabled() else "OFF (booking emails are only kept in the app)"))


def cmd_add_slots(_):
    import seed
    conn, _ = connection()
    print(f"Slots added: {seed.top_up_slots(conn)}")


def main():
    p = argparse.ArgumentParser(description="MindMate admin")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check").set_defaults(fn=cmd_check)
    c = sub.add_parser("create-user")
    c.add_argument("--role", choices=ROLES, required=True)
    c.add_argument("--login", required=True, help="roll number or staff ID")
    c.add_argument("--name", required=True)
    c.add_argument("--first-name")
    c.add_argument("--email")
    c.add_argument("--title")
    c.set_defaults(fn=cmd_create_user)
    s = sub.add_parser("set-password")
    s.add_argument("--login", required=True)
    s.set_defaults(fn=cmd_set_password)
    lu = sub.add_parser("list-users")
    lu.add_argument("--role", choices=ROLES)
    lu.set_defaults(fn=cmd_list_users)
    sub.add_parser("run-reminders").set_defaults(fn=cmd_run_reminders)
    sd = sub.add_parser("seed-demo")
    sd.add_argument("--i-understand", action="store_true")
    sd.set_defaults(fn=cmd_seed_demo)
    pl = sub.add_parser("prepare-live")
    pl.add_argument("--i-understand", action="store_true")
    pl.add_argument("--wipe-students", action="store_true", help="delete every student account and its data")
    pl.set_defaults(fn=cmd_prepare_live)
    sub.add_parser("add-slots").set_defaults(fn=cmd_add_slots)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
