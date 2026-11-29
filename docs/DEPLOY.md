# Putting MindMate online (PythonAnywhere)

Result: MindMate at `https://<yourname>.pythonanywhere.com`, reachable from any phone or laptop, with HTTPS.
Takes about 15 minutes. The free "Beginner" plan is enough for the course demo and peer testing.

## 1. Create the account and API token (you do this, ~3 min)

1. Sign up at **pythonanywhere.com** → *Pricing & signup* → *Create a Beginner account*. Your username becomes the
   web address, so pick something like `mindmate-p03`. (If you choose the EU site, note that.)
2. Go to **Account → API token → Create a new API token**. Copy it. **Treat it like a password**: don't paste it in chat,
   Jira, WhatsApp or any file in this project.

## 2. Deploy from this PC (~2 min)

In PowerShell:

```powershell
cd D:\Cook\mindmate
$env:PA_USERNAME = "mindmate-p03"
$env:PA_API_TOKEN = Read-Host "PythonAnywhere API token"
python deploy\deploy_pythonanywhere.py
```

(`Read-Host` keeps the token out of your command history. EU accounts: also run `$env:PA_HOST = "eu.pythonanywhere.com"`.)

The script uploads the app, creates the web app (Python 3.10), points it at the code, turns on forced HTTPS, maps
`/static/`, adds a daily reminder task, and reloads the site. It prints the address when done.

## 3. Create the real staff accounts (~3 min)

On pythonanywhere.com open **Consoles → Bash**, then:

```bash
cd ~/mindmate
python3.10 manage.py check
python3.10 manage.py create-user --role counsellor --login COUNS01 --name "Dr. Meera Sharma" --email counsellor@your-college.edu --title "Campus Counsellor"
python3.10 manage.py create-user --role coordinator --login WELLNESS --name "Wellness Cell" --email wellness@your-college.edu
```

Each command asks for a password at a hidden prompt. Give those passwords to the counsellor and coordinator privately.
Students create their own accounts from the login page.

Then sign in as the counsellor and publish slots on **Availability**. Students only see slots once they're published.

**For a peer-testing site only**, you can load the demo data instead (its password is public in DEMO_ACCOUNTS.md, so never
do this where real students sign up): `python3.10 manage.py seed-demo --i-understand`.

## 4. Check it

- Open the address on your phone: login page, then sign up as a test student, accept the disclaimer, check in.
- Help → tap 14416 opens the dialler.
- `python3.10 manage.py check` should show India time (`MINDMATE_TZ=Asia/Kolkata`).

## Updating after changes

Re-run step 2. It replaces the code and reloads, and never touches the database (`~/mindmate/instance/`), so accounts,
check-ins and bookings are kept.

## Good to know

- **Free plan limits**: free web apps must be renewed every 3 months (a button in the *Web* tab; PythonAnywhere emails
  a reminder), and outbound internet access is restricted, so real **SMTP email may not work on the free plan**.
  Reminders still go to each student's in-app outbox (My Bookings → Reminders), which meets the demo needs.
- **Reminders**: the site checks for due reminders every 15 minutes while it's being used, plus a scheduled task daily at
  00:05 India time (18:35 UTC in the *Tasks* tab).
- **Backups**: download `~/mindmate/instance/mindmate.db` from the *Files* tab now and then.
- **Real student data**: before real students use it, the Product Owner should confirm with the institution that
  hosting mood check-ins on PythonAnywhere (UK/EU-hosted servers) is acceptable, and the campus counsellor details in
  `content.py` must be verified (see TRACEABILITY.md).
- **Security**: passwords are hashed, cookies are HTTPS-only and HttpOnly, HSTS is on, and the app runs with a strict
  Content-Security-Policy. The secret key is generated on the server in `instance/secret_key`.
