"""Build appsheet-kit/MindMate_AppSheet_Data.xlsx from content.py, so the AppSheet build uses the
same approved wording as the web app.   python tools/make_appsheet_kit.py
"""
import sys
from datetime import date, timedelta
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import content  # noqa: E402

HEAD = PatternFill("solid", fgColor="EFE6FC")
BOLD = Font(bold=True, color="2F2544")


def sheet(wb, name, headers, rows=(), widths=None, note=None):
    ws = wb.create_sheet(name)
    ws.append(headers)
    for c in ws[1]:
        c.font, c.fill = BOLD, HEAD
    for r in rows:
        ws.append(list(r))
    for i, h in enumerate(headers, 1):
        w = (widths or {}).get(h, max(12, min(60, len(h) + 4)))
        ws.column_dimensions[get_column_letter(i)].width = w
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "A2"
    if note:
        ws.cell(row=1, column=len(headers) + 2, value=note).font = Font(italic=True, color="74698A")
    return ws


def main():
    wb = Workbook()
    wb.remove(wb.active)

    # ------------------------------------------------------------ people & privacy
    sheet(wb, "Users", ["Email", "Role", "FullName", "FirstName", "RollNo"], [
        ["counsellor@your-college.edu", "Counsellor", "Dr. Meera Sharma", "Meera", ""],
        ["wellness@your-college.edu", "Coordinator", "Wellness Cell", "Wellness", ""],
        ["student1@your-college.edu", "Student", "Aditi Sharma", "Aditi", "S1001"],
        ["student2@your-college.edu", "Student", "Riya Mehta", "Riya", "S1002"],
    ], {"Email": 34, "FullName": 24}, note="Replace with real Google/Microsoft sign-in emails. Role: Student | Counsellor | Coordinator")
    sheet(wb, "Consents", ["ConsentID", "StudentEmail", "Version", "AcceptedAt"], widths={"StudentEmail": 34, "AcceptedAt": 20})
    sheet(wb, "CheckIns", ["CheckInID", "StudentEmail", "Date", "MoodScore", "Emotion", "Note", "CreatedAt"],
          widths={"StudentEmail": 34, "Note": 50, "CreatedAt": 20})

    # ------------------------------------------------------------ booking
    start = date.today() + timedelta(days=1)
    slots = []
    n = 1
    for i in range(14):
        d = start + timedelta(days=i)
        if d.weekday() >= 5:
            continue
        for t in ("10:00", "11:00", "15:00", "16:00", "17:00"):
            h = int(t[:2])
            slots.append([f"SL{n:04d}", "counsellor@your-college.edu", f"{d.isoformat()} {t}:00",
                          f"{d.isoformat()} {h}:50:00", content.CAMPUS_COUNSELLOR["location"], "FALSE"])
            n += 1
    sheet(wb, "Slots", ["SlotID", "CounsellorEmail", "Start", "End", "Location", "IsBooked"], slots,
          {"CounsellorEmail": 34, "Start": 20, "End": 20, "Location": 34},
          note="Sample slots for the next 2 weeks. IsBooked is maintained by the Book / Cancel actions.")
    sheet(wb, "Bookings", ["BookingID", "SlotID", "SessionStart", "StudentFirstName", "Status", "CreatedAt", "CancelledAt", "MarkedAt", "ReminderSentAt"],
          widths={"SessionStart": 20, "CreatedAt": 20, "CancelledAt": 20, "MarkedAt": 20, "ReminderSentAt": 20},
          note="No student email here: counsellors can read this table. The owner is in BookingOwners.")
    sheet(wb, "BookingOwners", ["BookingID", "StudentEmail"], widths={"StudentEmail": 34},
          note="Visible only to the student who owns the booking (security filter).")

    # ------------------------------------------------------------ content (from content.py)
    sheet(wb, "MoodScale", ["Score", "Label"], [[m["score"], m["label"]] for m in content.MOOD_SCALE])
    sheet(wb, "Emotions", ["EmotionID", "Label"], [[e["id"], e["label"]] for e in content.EMOTIONS])
    hl = []
    for h in content.HELPLINES:
        for num in h["numbers"]:
            hl.append([f'{h["id"]}-{num["dial"]}', h["name"], num["label"], num["display"], num["dial"], h["hours"],
                       h["description"], h["source"], h["checked_on"], "TRUE" if h["verified"] else "FALSE"])
    cc = content.CAMPUS_COUNSELLOR
    hl.append(["campus", f'{cc["name"]} ({cc["title"]})', "Campus counsellor", cc["phone"]["display"], cc["phone"]["dial"],
               cc["hours"], f'{cc["location"]} · {cc["email"]}', cc["source"], cc["checked_on"] or "", "FALSE"])
    sheet(wb, "Helplines", ["ID", "Name", "Label", "Display", "Phone", "Hours", "Description", "Source", "CheckedOn", "Verified"], hl,
          {"Name": 34, "Description": 50, "Source": 50}, note="Campus row is a PLACEHOLDER: verify and set Verified = TRUE before release.")
    sheet(wb, "Resources", ["CardID", "Topic", "Title", "Body", "WordCount"],
          [[c["id"], c["topic"], c["title"], c["body"], len(c["body"].split())] for c in content.RESOURCE_CARDS],
          {"Title": 30, "Body": 80}, note="Each Body must be under 80 words.")
    sheet(wb, "FAQs", ["FAQID", "Order", "Question", "Answer", "WordCount"],
          [[f"FAQ{i + 1}", i + 1, q["q"], q["a"], len(q["a"].split())] for i, q in enumerate(content.FAQS)],
          {"Question": 40, "Answer": 80}, note="Each Answer must be under 60 words.")
    d = content.DISCLAIMER
    sheet(wb, "Disclaimer", ["Version", "Title", "Text", "Emergency", "Checkbox"],
          [[d["version"], d["title"], "\n\n".join(d["points"]), "\n".join(d["emergency"]), d["checkbox"]]],
          {"Text": 80, "Emergency": 50, "Checkbox": 40})
    sheet(wb, "Content", ["Key", "Text"], [
        ["LowMoodMessage", content.LOW_MOOD_MESSAGE],
        ["HelpIntro", content.HELP_INTRO],
        ["TrendNote", content.TREND["note"]],
        ["TrendNotEnough", content.TREND["not_enough"].replace("{n}", "<<COUNT>>")],
        ["ReflectionPrompt", content.TREND["reflection_prompt"]],
        ["BookingPrivacy", content.BOOKING["privacy"]],
        ["RelaxIntro", content.RELAX["intro"]],
        ["RelaxDone", content.RELAX["done"]],
        ["ReminderSubject", content.REMINDER_EMAIL["subject"]],
        ["ReminderBody", content.REMINDER_EMAIL["body"].replace("{first_name}", "<<[StudentFirstName]>>")
            .replace("{date}", '<<TEXT([SessionStart], "DDDD, D MMMM YYYY")>>').replace("{time}", '<<TEXT([SessionStart], "h:mm AM/PM")>>')
            .replace("{counsellor}", "<<[SlotID].[CounsellorEmail].[FullName]>>").replace("{location}", "<<[SlotID].[Location]>>")],
        ["FAQFooter", content.FAQ_FOOTER],
    ], {"Key": 20, "Text": 90})

    # ------------------------------------------------------------ US13: weekly summary computed by Sheets formulas
    ws = sheet(wb, "WeeklySummary", ["WeekStart", "WeekEnd", "CheckIns", "Bookings"],
               widths={"WeekStart": 14, "WeekEnd": 14, "CheckIns": 16, "Bookings": 16},
               note="Formulas count rows in CheckIns/Bookings; counts under 5 show 'Hidden (<5)'. Coordinators see only this sheet.")
    monday = date.today() - timedelta(days=date.today().weekday()) - timedelta(weeks=4)
    for i in range(30):
        r = i + 2
        ws.cell(row=r, column=1, value=monday + timedelta(weeks=i)).number_format = "yyyy-mm-dd"
        ws.cell(row=r, column=2, value=f"=A{r}+6").number_format = "yyyy-mm-dd"
        ws.cell(row=r, column=3, value=f'=IF(COUNTIFS(CheckIns!C:C,">="&A{r},CheckIns!C:C,"<"&(A{r}+7))<5,"Hidden (<5)",'
                                       f'COUNTIFS(CheckIns!C:C,">="&A{r},CheckIns!C:C,"<"&(A{r}+7)))')
        ws.cell(row=r, column=4, value=f'=IF(COUNTIFS(Bookings!C:C,">="&A{r},Bookings!C:C,"<"&(A{r}+7),Bookings!E:E,"<>Cancelled")<5,"Hidden (<5)",'
                                       f'COUNTIFS(Bookings!C:C,">="&A{r},Bookings!C:C,"<"&(A{r}+7),Bookings!E:E,"<>Cancelled"))')

    # ------------------------------------------------------------ US12 (the web app runs the peer test offline; the kit keeps a form)
    tasks = ["Sign in and accept the consent screen", "Record a mood check-in with a note",
             "Find the Tele MANAS number on the Help screen", "Read one self-care card",
             "Find out whether sessions are confidential (FAQs)", "Book a counselling slot, then find it in My Bookings",
             "Cancel that booking", "Open My Trend", "Play the breathing exercise and return Home"]
    sheet(wb, "PeerTestTasks", ["TaskID", "Task"], [[f"t{i + 1}", t] for i, t in enumerate(tasks)], {"Task": 60})
    sheet(wb, "Feedback", ["FeedbackID", "CreatedAt", "TesterLabel", "TasksCompleted", "FeltSafe", "EasyToUse", "ClinicalWording", "Comments", "Status"],
          widths={"ClinicalWording": 50, "Comments": 50, "TasksCompleted": 30}, note="No email column: feedback is anonymous.")

    out = ROOT / "appsheet-kit" / "MindMate_AppSheet_Data.xlsx"
    out.parent.mkdir(exist_ok=True)
    wb.save(out)
    print("wrote", out)


if __name__ == "__main__":
    main()
