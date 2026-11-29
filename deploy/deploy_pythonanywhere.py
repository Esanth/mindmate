"""Deploy (or update) MindMate on PythonAnywhere through its API. Standard library only.

Before running, in PowerShell (the token comes from PythonAnywhere → Account → API token):

    $env:PA_USERNAME = "yourname"
    $env:PA_API_TOKEN = "<paste your token>"        # never commit or share this
    # $env:PA_HOST = "eu.pythonanywhere.com"        # only if your account is on the EU site
    python deploy\\deploy_pythonanywhere.py

Safe to re-run: it uploads the app code again and reloads the site. It never touches the database
(instance/) on the server, so user data survives updates.
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP_FILES = ["app.py", "clock.py", "content.py", "db.py", "envfile.py", "manage.py", "reminders.py",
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


def main():
    ap =argparse.ArgumentParser()
    ap.add_argument("--python", default="3.10", help="Python version for the web app (3.10, 3.11, 3.12 or 3.13)")
    a = ap.parse_args()
    user, token = os.environ.get("PA_USERNAME"), os.environ.get("PA_API_TOKEN")
    if not user or not token:
        sys.exit("Set PA_USERNAME and PA_API_TOKEN first (see the top of this file).")
    host = os.environ.get("PA_HOST", "www.pythonanywhere.com")
    pa = PA(user, token, host)
    domain = f"{user}.pythonanywhere.com" if host.startswith("www.") else f"{user}.{host.split('.', 1)[0]}.pythonanywhere.com"
    home = f"/home/{user}/mindmate"
    pyver = "python" + a.python.replace(".", "")

    status, _ = pa.call("GET", "webapps/")
    if status == 401:
        sys.exit("PythonAnywhere rejected the API token. Check PA_USERNAME / PA_API_TOKEN (and PA_HOST for EU accounts).")

    # 1. Code and static files
    files = [ROOT / f for f in APP_FILES] + [p for p in (ROOT / "static").rglob("*") if p.is_file()]
    print(f"Uploading {len(files)} files to {home} ...")
    for p in files:
        pa.upload(f"{home}/{p.relative_to(ROOT).as_posix()}", p.read_bytes())
    pa.upload(f"{home}/mindmate.env", f"MINDMATE_ENV=production\nMINDMATE_TZ={TIMEZONE}\n".encode())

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
    pa.call("PATCH", f"webapps/{domain}/", data={"source_directory": home, "force_https": "true"})
    status, statics = pa.call("GET", f"webapps/{domain}/static_files/")
    if not any(s.get("url") == "/static/" for s in (statics if isinstance(statics, list) else [])):
        pa.call("POST", f"webapps/{domain}/static_files/", data={"url": "/static/", "path": f"{home}/static/"})

    # 3. Daily reminder task (backstop; the site also checks every 15 minutes while it's being used)
    cmd = f"python{a.python} {home}/manage.py run-reminders"
    status, tasks = pa.call("GET", "schedule/")
    if not any(t.get("command") == cmd for t in (tasks if isinstance(tasks, list) else [])):
        status, resp = pa.call("POST", "schedule/", data={"command": cmd, "enabled": "true", "interval": "daily",
                                                           "hour": REMINDER_UTC[0], "minute": REMINDER_UTC[1]})
        if status not in (200, 201):
            print(f"Note: could not create the scheduled task ({status}): {resp}. Add it in the Tasks tab: {cmd}")

    # 4. Reload
    status, resp = pa.call("POST", f"webapps/{domain}/reload/")
    if status != 200:
        sys.exit(f"Reload failed ({status}): {resp}\nCheck the error log in the Web tab.")
    print(f"\nDone: https://{domain}\n")
    print("Next, in a PythonAnywhere Bash console, create the staff accounts (see docs/DEPLOY.md):")
    print(f"  cd ~/mindmate && python{a.python} manage.py check")


if __name__ == "__main__":
    main()
