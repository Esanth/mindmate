# Putting MindMate online (PythonAnywhere)

Result: MindMate at `https://<yourname>.pythonanywhere.com`, reachable from any phone or laptop, with HTTPS.
Takes about 15 minutes. The free "Beginner" plan is enough for the course demo.

## 1. Create the account and API token (you do this, ~3 min)

1. Sign up at **pythonanywhere.com** → *Pricing & signup* → *Create a Beginner account*. Your username becomes the
   web address, so pick something like `mindmate-p03`. (If you choose the EU site, note that.)
2. Go to **Account → API token → Create a new API token**. Copy it. **Treat it like a password**: don't paste it in chat,
   Jira, WhatsApp or any file in this project.

## 2. Deploy from this PC (~2 min)

In PowerShell:

```powershell
cd D:\Cook\mindmate
$env:PA_USERNAME = "<your PythonAnywhere username, exactly as shown top-right on the site>"
$env:PA_API_TOKEN = [System.Net.NetworkCredential]::new('', (Read-Host -AsSecureString "PythonAnywhere API token")).Password
python deploy\deploy_pythonanywhere.py
```

(The token is hidden as you paste it and stays out of your command history. A `403 You do not have permission`
error means `PA_USERNAME` doesn't match the account the token belongs to. EU accounts: also run `$env:PA_HOST = "eu.pythonanywhere.com"`.)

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

**For a class demo site only**, you can load the demo data instead (its password is public in DEMO_ACCOUNTS.md):
`python3.10 manage.py seed-demo --i-understand`, then `python3.10 manage.py prepare-live --i-understand` so students
sign up with their own accounts while the demo counsellor and coordinator accounts stay.

## 4. Check it

- Open the address on your phone: login page, then sign up as a test student, accept the disclaimer, check in.
- Help → tap 14416 opens the dialler.
- `python3.10 manage.py check` should show India time (`MINDMATE_TZ=Asia/Kolkata`).

## Emails (booking confirmations, cancellations, reminders, password resets)

1. Use a Gmail account for the project (a new one such as `mindmate.yourteam@gmail.com` is best).
2. In that Google account turn on **2-Step Verification**, then open **App passwords** (search for it in the Google
   Account settings), create one called "MindMate" and copy the 16-letter password. It is not the normal Gmail password.
3. Run the deploy with `--email` (same PowerShell window as step 2):
   `python deploy\deploy_pythonanywhere.py --email`. It asks for the Gmail address and the app password at a hidden
   prompt, checks that Gmail accepts it, and saves both only in `~/mindmate/mindmate.env` on the server.
4. `python3.10 manage.py check` on the server shows `Email: ON`. Book a slot as a test student: the email arrives
   within a minute (check Spam the first time).

Later deploys keep the email settings. `--no-email` switches emails off again. Without email, every email still
appears in the student's **My Bookings → Emails** list. Gmail allows about 500 emails a day.

## Updating after changes

Re-run step 2. It replaces the code and reloads, and never touches the database (`~/mindmate/instance/`), so accounts,
check-ins and bookings are kept.

## Good to know

- **Free plan limits**: free web apps must be renewed every 3 months (a button in the *Web* tab; PythonAnywhere emails
  a reminder). Free accounts can only send email through Gmail, which is what MindMate uses (see *Emails* below).
- **Reminders**: the site checks for due reminders every 15 minutes while it's being used (free accounts have no
  scheduled tasks). The coordinator's **Run reminder job now** button sends any due reminders straight away.
- **Backups**: download `~/mindmate/instance/mindmate.db` from the *Files* tab now and then.
- **Real student data**: before real students use it, the Product Owner should confirm with the institution that
  hosting mood check-ins on PythonAnywhere (UK/EU-hosted servers) is acceptable, and the campus counsellor details in
  `content.py` must be verified (see TRACEABILITY.md).
- **Security**: passwords are hashed, cookies are HTTPS-only and HttpOnly, HSTS is on, and the app runs with a strict
  Content-Security-Policy. The secret key is generated on the server in `instance/secret_key`.
