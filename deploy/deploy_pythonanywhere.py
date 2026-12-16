"""Deploy (or update) MindMate on PythonAnywhere through its API. Standard library only.

Before running, in PowerShell (the token comes from PythonAnywhere → Account → API token):

    $env:PA_USERNAME = "yourname"
    $env:PA_API_TOKEN = "<paste your token>"        # never commit or share this
    # $env:PA_HOST = "eu.pythonanywhere.com"        # only if your account is on the EU site
    python deploy\\deploy_pythonanywhere.py

To switch on real emails (booking confirmations, cancellations, reminders, password resets), run it once with
--email. It asks for a Gmail address and a Google app password (hidden prompt) and stores them only in
mindmate.env on the server. Later runs without --email keep the saved email settings.

Safe to re-run: it uploads the app code again and reloads the site. It never touches the database
(instance/) on the server, so user data survives updates.
"""
import argparse
import getpass
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP_FILES = ["app.py", "clock.py", "content.py", "db.py", "envfile.py", "mailer.py", "manage.py", "reminders.py",
             "seed.py", "wsgi.py", "requirements.txt"]
TIMEZONE = "Asia/Kolkata"
REMINDER_UTC = (18, 35)  # 00:05 India time, the start of the day before a session


class PA:
    def __init__(self, user, token, host):
        self.user, self.token = user, token
        self.base = f"https://{host}/api/v0/user/{user}/"

    def call(self, method, path, data=None, files=None):
        url = self.base + path
        headers = {"Authorization": f"Token {self.token}"}
        body = None
        if files:
            boundary = uuid.uuid4().hex
            parts = []
            for name, (filename, content) in files.items():
                parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"; filename="{filename}"\r\n'
                             "Content-Type: application/octet-stream\r\n\r\n".encode() + content + b"\r\n")
            body = b"".join(parts) + f"--{boundary}--\r\n".encode()
            headers["Content-Type"] = f"multipart/form-data; boundary={boundary}"
        elif data is not None:
            body = urllib.parse.urlencode(data).encode()
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        req = urllib.request.Request(url, data=body, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                raw = r.read()
                return r.status, (json.loads(raw) if raw[:1] in (b"{", b"[") else raw.decode(errors="replace"))
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode(errors="replace")

    def upload(self, remote_path, content: bytes):
        status, resp = self.call("POST", f"files/path{remote_path}", files={"content": (Path(remote_path).name, content)})
        if status not in (200, 201):
            sys.exit(f"Upload of {remote_path} failed ({status}): {resp}")


def asset_version():
    """A short fingerprint of the frontend files: it changes whenever any of them changes."""
    h = hashlib.sha256()
    for p in sorted((ROOT / "static").rglob("*")):
        if p.is_file():
            h.update(p.relative_to(ROOT).as_posix().encode() + p.read_bytes())
    return h.hexdigest()[:10]


def stamp(path, version):
    """Add ?v=<version> to the page's CSS/JS links and to every JS import, so browsers fetch the new files after
    each deploy instead of reusing old cached copies. Every import gets the same version, so each module still
    loads once."""
    data = path.read_bytes()
    js_import = re.compile(r'((?:from|import)\s+"[^"?]+[.]js)"')
    if path.suffix == ".js":
        text = js_import.sub(lambda m: m.group(1) + "?v=" + version + '"', data.decode("utf-8"))
        return text.encode("utf-8")
    if path.name == "index.html":
        text = re.sub(r'(/static/(?:js/app\.js|css/app\.css))"', lambda m: f'{m.group(1)}?v={version}"', data.decode("utf-8"))
        return text.encode("utf-8")
    return data


def env_file(pa, home, a):
    """Build mindmate.env. Email settings are asked for with --email, otherwise kept from the server's copy."""
    lines = ["MINDMATE_ENV=production", f"MINDMATE_TZ={TIMEZONE}"]
    if a.email:
        print("\nEmail setup (Gmail). You need a Google app password: Google Account > Security > 2-Step Verification"
              " > App passwords. It is NOT your normal Gmail password.")
        # deploy.ps1 collects these with PowerShell's hidden prompt (pasting works there); otherwise ask here.
        address = os.environ.get("GMAIL_ADDRESS") or input("Gmail address to send from: ")
        address = address.strip()
        app_pw = os.environ.get("GMAIL_APP_PASSWORD") or getpass.getpass("Google app password (hidden): ")
        app_pw = app_pw.replace(" ", "").strip()
        if "@" not in address or len(app_pw) < 16:
            sys.exit("That doesn't look like a Gmail address and a 16-letter app password. Nothing was changed.")
        check_smtp(address, app_pw)
        smtp = ["MINDMATE_SMTP_HOST=smtp.gmail.com", "MINDMATE_SMTP_PORT=587", f"MINDMATE_SMTP_USER={address}",
                f"MINDMATE_SMTP_PASSWORD={app_pw}", f"MINDMATE_SMTP_FROM=MindMate <{address}>"]
    elif a.no_email:
        smtp = []
    else:
        status, old = pa.call("GET", f"files/path{home}/mindmate.env")
        smtp = [ln for ln in (old.splitlines() if status == 200 and isinstance(old, str) else [])
                if ln.startswith("MINDMATE_SMTP_")]
    sender = next((ln.split("=", 1)[1] for ln in smtp if ln.startswith("MINDMATE_SMTP_USER=")), None)
    print(f"Emails: ON (sent from {sender})" if sender else "Emails: OFF (run again with --email to switch them on)")
    return "\n".join(lines + smtp) + "\n"


def check_smtp(address, app_pw):
    """Log in to Gmail once from this computer so a wrong app password is caught now, not during the demo."""
    import smtplib
    try:
        with smtplib.SMTP("smtp.gmail.com", 587, timeout=20) as s:
            s.starttls()
            s.login(address, app_pw)
        print("Gmail accepted the app password.")
    except smtplib.SMTPAuthenticationError:
        sys.exit("Gmail rejected that address / app password. Create a new app password and try again.")
    except OSError as e:
        print(f"(Could not test the Gmail login from this computer: {e}. Continuing.)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--python", default="3.10", help="Python version for the web app (3.10, 3.11, 3.12 or 3.13)")
    ap.add_argument("--email", action="store_true", help="set up (or change) the Gmail account used to send emails")
    ap.add_argument("--no-email", action="store_true", help="switch real emails off again")
    a = ap.parse_args()
    user, token = os.environ.get("PA_USERNAME"), os.environ.get("PA_API_TOKEN")
    if not user or not token:
        sys.exit("Set PA_USERNAME and PA_API_TOKEN first (see the top of this file).")
    host = os.environ.get("PA_HOST", "www.pythonanywhere.com")
    pa = PA(user, token, host)
    # PythonAnywhere domains (and their /var/www WSGI file names) are always lowercase, even for "Esanth".
    site = user.lower()
    domain = f"{site}.pythonanywhere.com" if host.startswith("www.") else f"{site}.{host.split('.', 1)[0]}.pythonanywhere.com"
    home = f"/home/{user}/mindmate"
    pyver = "python" + a.python.replace(".", "")

    status, _ = pa.call("GET", "webapps/")
    if status == 401:
        sys.exit("PythonAnywhere rejected the API token. Check PA_USERNAME / PA_API_TOKEN (and PA_HOST for EU accounts).")

    env = env_file(pa, home, a)  # ask for / check email settings before changing anything

    # 1. Code and static files
    files = [ROOT / f for f in APP_FILES] + [p for p in (ROOT / "static").rglob("*") if p.is_file()]
    print(f"Uploading {len(files)} files to {home} ...")
    version = asset_version()
    for p in files:
        pa.upload(f"{home}/{p.relative_to(ROOT).as_posix()}", stamp(p, version))
    pa.upload(f"{home}/mindmate.env", env.encode())

    # 2. Web app (create once), WSGI file, static mapping, HTTPS
    status, apps = pa.call("GET", "webapps/")
    if not any(w.get("domain_name") == domain for w in (apps if isinstance(apps, list) else [])):
        print(f"Creating web app {domain} ({pyver}) ...")
        status, resp = pa.call("POST", "webapps/", data={"domain_name": domain, "python_version": pyver})
        if status not in (200, 201):
            sys.exit(f"Could not create the web app ({status}): {resp}\n"
                     "Free accounts can have one web app; if you already have one, delete it in the Web tab first.")
    wsgi = (f"import sys\nsys.path.insert(0, {home!r})\n"
            f"import envfile  # loads mindmate.env\nfrom wsgi import application  # noqa\n")
    pa.upload(f"/var/www/{domain.replace('.', '_')}_wsgi.py", wsgi.encode())
    status, resp = pa.call("PATCH", f"webapps/{domain}/", data={"source_directory": home, "force_https": "true"})
    if status != 200:
        print(f"Note: could not update web app settings ({status}): {resp}")
    status, statics = pa.call("GET", f"webapps/{domain}/static_files/")
    if not any(s.get("url") == "/static/" for s in (statics if isinstance(statics, list) else [])):
        pa.call("POST", f"webapps/{domain}/static_files/", data={"url": "/static/", "path": f"{home}/static/"})

    # 3. Daily reminder task (backstop; the site also checks every 15 minutes while it's being used)
    cmd = f"python{a.python} {home}/manage.py run-reminders"
    status, tasks = pa.call("GET", "schedule/")
    if not any(t.get("command") == cmd for t in (tasks if isinstance(tasks, list) else [])):
        status, resp = pa.call("POST", "schedule/", data={"command": cmd, "enabled": "true", "interval": "daily",
                                                           "hour": REMINDER_UTC[0], "minute": REMINDER_UTC[1]})
        if status in (402, 403):
            print("Reminders: checked every 15 minutes while the site is in use (free plan, no daily timer).")
        elif status not in (200, 201):
            print(f"Note: could not create the scheduled task ({status}): {resp}. Add it in the Tasks tab: {cmd}")

    # 4. Reload
    status, resp = pa.call("POST", f"webapps/{domain}/reload/")
    if status != 200:
        sys.exit(f"Reload failed ({status}): {resp}\nCheck the error log in the Web tab.")
    print(f"\nDone: https://{domain} is updated. Nothing else to do.")


if __name__ == "__main__":
    main()
