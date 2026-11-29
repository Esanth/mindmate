# MindMate: AppSheet build guide

For Esanth (Builder). This kit rebuilds MindMate in AppSheet with the same data model, wording and privacy rules
as the web app in this repository. Work through it top to bottom. Each section names the P03 story it delivers.

**Files**

| File | Use |
|---|---|
| `MindMate_AppSheet_Data.xlsx` | All tables, pre-filled with the approved content (helplines, 8 self-care cards, 7 FAQs, disclaimer, labels), sample slots, and the weekly-summary formulas. Regenerate with `python tools/make_appsheet_kit.py` after changing `content.py`. |
| `breathing.wav` | The 3-minute guided breathing audio (P03-US14). |

Throughout, **ROLE** means this expression. Paste it in full wherever ROLE appears:

```
LOOKUP(USEREMAIL(), "Users", "Email", "Role")
```

and **HAS_CONSENT** means:

```
ISNOTBLANK(FILTER("Consents", AND([StudentEmail] = USEREMAIL(), [Version] = "2026-11-v1")))
```

(If the disclaimer wording changes, bump the version in the `Disclaimer` sheet and in this expression, so everyone is asked again.)

---

## 1. Create the app

1. Upload `MindMate_AppSheet_Data.xlsx` to Google Drive → right-click → **Open with Google Sheets** → **File → Save as Google Sheets**.
2. In the Google Sheet: **Extensions → AppSheet → Create an app**.
3. **Data → Add table** for every sheet: Users, Consents, CheckIns, Slots, Bookings, BookingOwners, MoodScale, Emotions, Helplines,
   Resources, FAQs, Disclaimer, Content, WeeklySummary, PeerTestTasks, Feedback.
4. **Security → Require sign-in: ON**. Under **Users**, allow only your institution's domain (or the list of emails in the Users sheet).
5. In the `Users` sheet, replace the sample emails with real ones. Add **one row for yourself** with Role `Admin`.
   This account is only for the builder and the automation bots.
6. **Settings → Theme & Brand**: primary color `#7A58C4`, light theme, app name "MindMate".
7. **Do not share the Google Sheet** with counsellors, coordinators or students. AppSheet enforces the rules below,
   but anyone with the sheet can read every row.

> Add `Admin` to the Role enum (Users → Role → Enum values: Student, Counsellor, Coordinator, Admin).

## 2. Column settings

Set these in **Data → Columns**. Anything not listed can keep AppSheet's defaults.

**Users**: `Email` Email, **key**. `Role` Enum (Student, Counsellor, Coordinator, Admin). Table: **Read-only**.

**Consents**: `ConsentID` Text key, Initial value `UNIQUEID()`, hidden. `StudentEmail` Email, Initial `USEREMAIL()`, Editable `FALSE`.
`Version` Text, Initial `"2026-11-v1"`. `AcceptedAt` DateTime, Initial `NOW()`. Table updates: **Adds only**.

**CheckIns** (P03-US01)
| Column | Type | Settings |
|---|---|---|
| CheckInID | Text, key | Initial `UNIQUEID()`, hidden |
| StudentEmail | Email | Initial `USEREMAIL()`, Editable `FALSE`, Show `FALSE` |
| Date | Date | Initial `TODAY()`, Editable `FALSE` |
| MoodScore | Enum, base type Number | Values 1,2,3,4,5 · Input mode **Buttons** · Required · Display name "How would you rate your mood? (1 = very low, 5 = very good)" |
| Emotion | Ref → Emotions | Optional · Input mode Buttons · Display name "What type of emotion are you feeling today? (optional)" |
| Note | LongText | Optional · Valid if `LEN([Note]) <= 500` |
| CreatedAt | DateTime | Initial `NOW()`, hidden |
| MoodLabel *(virtual)* | Text | App formula `LOOKUP([MoodScore], "MoodScale", "Score", "Label")` |

Table updates: **Adds and deletes** (no edits).

**Slots** (P03-US07)
| Column | Type | Settings |
|---|---|---|
| SlotID | Text, key | Initial `UNIQUEID()` |
| CounsellorEmail | Ref → Users | Initial `USEREMAIL()`, Editable `FALSE` |
| Start | DateTime | Required · Valid if `[Start] > NOW()` |
| End | DateTime | Initial `[Start] + "000:50:00"` |
| Location | Text | Initial `"Student Wellness Centre, Room 104"` |
| IsBooked | Yes/No | Initial `FALSE`, Editable `FALSE` |
| PendingBookingID | Text | hidden (used by the Book action) |

**Bookings** (P03-US08/09). **There is no student email in this table**, because counsellors can read it.
| Column | Type | Settings |
|---|---|---|
| BookingID | Text, key | |
| SlotID | Ref → Slots | |
| SessionStart | DateTime | App formula `[SlotID].[Start]` |
| StudentFirstName | Text | |
| Status | Enum | Booked, Cancelled, Attended, No-show |
| CreatedAt / CancelledAt / MarkedAt / ReminderSentAt | DateTime | |

**BookingOwners**: `BookingID` Ref → Bookings (key), `StudentEmail` Email. Hidden from all views.

**Helplines**: `Phone` type **Phone** (this gives the tap-to-call action automatically). `Verified` Yes/No. Table: **Read-only**.
**Resources, FAQs, Disclaimer, Content, MoodScale, Emotions, PeerTestTasks**: Read-only.
**WeeklySummary**: `WeekStart` Date key; `CheckIns`, `Bookings` **Text** (they hold a number or "Hidden (<5)"). Read-only.
**Feedback**: `FeedbackID` key `UNIQUEID()`; `CreatedAt` Initial `NOW()`; `TasksCompleted` EnumList, ref values from PeerTestTasks;
`FeltSafe`, `EasyToUse` Enum Number 1–5 (Buttons, required); `Status` Enum open/fixed, Initial "open".

## 3. Security filters (P03-US03, US09, US13)

**Security → Security filters.** These decide which rows ever reach a user's device, so they are the core of the
privacy stories. Use exactly these:

| Table | Security filter |
|---|---|
| CheckIns | `AND(ROLE = "Student", [StudentEmail] = USEREMAIL(), HAS_CONSENT)` |
| Consents | `OR([StudentEmail] = USEREMAIL(), ROLE = "Admin")` |
| Slots | `OR(AND(ROLE = "Student", HAS_CONSENT), AND(ROLE = "Counsellor", [CounsellorEmail] = USEREMAIL()), ROLE = "Admin")` |
| BookingOwners | `OR([StudentEmail] = USEREMAIL(), ROLE = "Admin")` |
| Bookings | `OR(AND(ROLE = "Student", IN([BookingID], SELECT(BookingOwners[BookingID], [StudentEmail] = USEREMAIL()))), AND(ROLE = "Counsellor", [SlotID].[CounsellorEmail] = USEREMAIL()), ROLE = "Admin")` |
| WeeklySummary | `IN(ROLE, LIST("Coordinator", "Admin"))` |
| Feedback | `IN(ROLE, LIST("Coordinator", "Admin"))` (testers can still add rows) |
| Users | `OR([Email] = USEREMAIL(), [Role] = "Counsellor", ROLE = "Admin")` |

Result: a counsellor's device never receives a mood check-in or a student email. A coordinator's device receives
only weekly totals. Coordinators never get CheckIns or Bookings rows; the totals are computed by Google Sheets
formulas in `WeeklySummary` (P03-US13).

## 4. Slices

| Slice | Table | Row filter | Columns |
|---|---|---|---|
| MyLast30 | CheckIns | `[Date] >= TODAY() - 29` | all |
| FreeSlots | Slots | `AND([Start] > NOW(), [Start] <= NOW() + "336:00:00", NOT([IsBooked]))` | Start, End, Location, CounsellorEmail |
| MyUpcoming (student) | Bookings | `AND([Status] = "Booked", [SessionStart] > NOW())` | SessionStart, SlotID, Status |
| MyPast (student) | Bookings | `OR([Status] <> "Booked", [SessionStart] <= NOW())` | SessionStart, Status |
| CounsellorUpcoming | Bookings | `AND([Status] <> "Cancelled", [SlotID].[End] > NOW())` | **SessionStart, StudentFirstName, Status only** |
| CounsellorPast | Bookings | `AND([Status] <> "Cancelled", [SlotID].[End] <= NOW())` | **SessionStart, StudentFirstName, Status only** |
| MySlots | Slots | `[Start] >= TODAY()` | all |
| ClinicalReports | Feedback | `ISNOTBLANK([ClinicalWording])` | all |
| Weeks | WeeklySummary | `[WeekStart] <= TODAY()` | all |

## 5. Actions

**Book (P03-US08).** On **Slots**, create these actions. Only the last one is shown as a button.

1. `Reserve slot`: *Data: set the values of some columns in this row*: `IsBooked = TRUE`, `PendingBookingID = UNIQUEID()`. Hidden.
2. `Create booking`: *Data: add a new row to another table using values from this row*. Table Bookings:
   `BookingID = [PendingBookingID]`, `SlotID = [SlotID]`, `StudentFirstName = LOOKUP(USEREMAIL(), "Users", "Email", "FirstName")`,
   `Status = "Booked"`, `CreatedAt = NOW()`. Hidden.
3. `Record owner`: *add a new row to another table*. Table BookingOwners: `BookingID = [PendingBookingID]`, `StudentEmail = USEREMAIL()`. Hidden.
4. **`Confirm booking`**: *Grouped: execute a sequence of actions*: 1, 2, 3, then `Go to My Bookings` (`LINKTOVIEW("My Bookings")`).
   Prominence: **Display prominently**. Only if: `AND(ROLE = "Student", NOT([IsBooked]), [Start] > NOW())`.
   **Needs confirmation**: ON, text: *"Book this session? The counsellor sees only your first name and the time."*

**Cancel (P03-US08).** On **Bookings**:
1. `Free slot` on **Slots**: set `IsBooked = FALSE`, `PendingBookingID = ""`. Hidden.
2. **`Cancel booking`**: Grouped: (a) set `Status = "Cancelled"`, `CancelledAt = NOW()`; (b) *Data: execute an action on a set of rows*:
   table Slots, rows `LIST([SlotID])`, action `Free slot`. Only if: `AND(ROLE = "Student", [Status] = "Booked", [SessionStart] > NOW())`. Needs confirmation.

**Attendance (P03-US09).** On **Bookings**:
- **`Mark Attended`**: set `Status = "Attended"`, `MarkedAt = NOW()`. Only if `AND(ROLE = "Counsellor", [SlotID].[End] <= NOW(), [Status] <> "Cancelled")`.
- **`Mark No-show`**: same, with `"No-show"`.

**Check-in routing (P03-US01).** On **CheckIns**: `After check-in`, *App: go to another view within this app*:
`IF([MoodScore] <= 2, "Help after check-in", "Home")`. Hidden.

**Consent (P03-US11).** On **Users**:
- `Accept disclaimer`: *add a new row to another table*: Consents with `StudentEmail = USEREMAIL()`, `Version = "2026-11-v1"`, `AcceptedAt = NOW()`.
- **`Accept and continue`**: Grouped: `Accept disclaimer`, then `LINKTOVIEW("Home")`. Only if `AND(ROLE = "Student", NOT(HAS_CONSENT))`.
- **`Continue`**: `LINKTOVIEW(IF(ROLE = "Counsellor", "My Schedule", IF(ROLE = "Coordinator", "Weekly Summary", "Home")))`. Only if `OR(ROLE <> "Student", HAS_CONSENT)`.

**System actions to hide.** Set *Only if* to `FALSE` for Edit/Delete on Helplines, Resources, FAQs, Bookings and Users,
and set Slots *Edit*/*Delete* to `AND(ROLE = "Counsellor", NOT([IsBooked]))`.

**Peer testing (P03-US12).** On Feedback: **`Mark fixed`**: set `Status = "fixed"`. Only if `ROLE = "Coordinator"`.

## 6. Views

Set each view's **Show if** so that each role sees only its own menu.

| View | Type / data | Show if | Story |
|---|---|---|---|
| **Start** (starting view) | Detail on Users slice `[Email] = USEREMAIL()`; show a virtual column with the disclaimer text (`LOOKUP("2026-11-v1", "Disclaimer", "Version", "Text")`) and emergency contacts; actions *Accept and continue* / *Continue* | always | US11 |
| **Home** | Dashboard: *Check-in* form button, *My Upcoming* (deck), *Book* link, *FAQs* link, *Need help?* (Help deck), mini chart of MyLast30 | `AND(ROLE = "Student", HAS_CONSENT)` | design |
| **Check-in** | Form on CheckIns. Behavior: **Form Saved event action = `After check-in`**. Below the form, show the Content row "Only you can see your check-ins". | same | US01 |
| **Help** | Deck on Helplines, primary header Name, summary Display, secondary Hours; Phone column shows **Call** | always (also for counsellors and coordinators) | US02 |
| **Help after check-in** | Dashboard: Detail of Content row `LowMoodMessage` + Help deck | `ROLE = "Student"` (not in menu) | US01 |
| **Self-care** | Card view on Resources, group by Topic | student | US04 |
| **FAQs** | Deck on FAQs sorted by Order; footer = Content `FAQFooter` | always | US10 |
| **Book Session** | Calendar or deck on **FreeSlots**, group by `DATE([Start])`; row action *Confirm booking*. Empty state: Content `BookingPrivacy` text | student | US07/08 |
| **My Bookings** | Deck on MyUpcoming (action *Cancel booking*) + MyPast | student | US08 |
| **My Trend** | Chart on **MyLast30**: type **Line**, X = Date, Y = MoodScore. Chart title "Your check-ins from the last 30 days"; footer Content `TrendNote` | `AND(ROLE = "Student", COUNT(MyLast30[CheckInID]) >= 5)` | US05 |
| **My Trend (not yet)** | Detail of Content `TrendNotEnough` | `AND(ROLE = "Student", COUNT(MyLast30[CheckInID]) < 5)` | US05 |
| **Relax** | Detail of Content row `RelaxAudioUrl` (see §8) with a **Play** action (*External: go to a website*, the audio URL) and a **Home** action (`LINKTOVIEW("Home")`) | student | US14 |
| **My Schedule** | Table on **CounsellorUpcoming**, sorted by SessionStart, columns Date/Time/Student/Status (design: "My Bookings") | `ROLE = "Counsellor"` | US09 |
| **Past Sessions** | Table on **CounsellorPast**, actions *Mark Attended* / *Mark No-show* inline | `ROLE = "Counsellor"` | US09 |
| **Availability** | Form + deck on **MySlots** | `ROLE = "Counsellor"` | US07 |
| **Weekly Summary** | Table on **Weeks** (WeekStart, WeekEnd, CheckIns, Bookings) | `ROLE = "Coordinator"` | US13 |
| **Peer Testing** | Dashboard: Feedback table, ClinicalReports deck (*Mark fixed*), bar chart of FeltSafe/EasyToUse | `ROLE = "Coordinator"` | US12 |
| **Give feedback** | Form on Feedback | always | US12 |

Navigation: primary bar for students: Home · Check-in · Book Session · My Bookings · Help. Menu: My Trend, Self-care, FAQs, Relax, Give feedback.

## 7. Automation

**Session reminders (P03-US15).** Automation → Bots → New bot "Session reminders".
- **Event**: Schedule, **daily at 00:05** (the start of the day before the session), *For each row in table* **Bookings**,
  filter condition: `AND([Status] = "Booked", DATE([SessionStart]) = TODAY() + 1, ISBLANK([ReminderSentAt]))`.
- **Step 1: Send an email**: To: `LOOKUP([BookingID], "BookingOwners", "BookingID", "StudentEmail")`;
  Subject and body: copy `ReminderSubject` / `ReminderBody` from the Content sheet (the body already contains AppSheet `<<...>>` templates).
  The email contains only first name, date, time, counsellor and location: **never mood data**.
- **Step 2: Run a data action**: set `ReminderSentAt = NOW()`.
- **Run as**: the Admin account (so the bot can read BookingOwners).
- Cancelled bookings fail the filter, so they never get a reminder.

**Double-booking guard (P03-US08).** AppSheet syncs in the background, so two phones could book the same slot before
syncing. Add a bot "Prevent double booking": Event *Data change → Adds only* on **Bookings**; condition
`COUNT(SELECT(Bookings[BookingID], AND([SlotID] = [_THISROW].[SlotID], [Status] <> "Cancelled", [CreatedAt] < [_THISROW].[CreatedAt]))) > 0`;
steps: set this row `Status = "Cancelled"`, then email its owner: "Sorry, that slot was just taken. Please choose another time."
Also set **Behavior → Offline → Delayed sync: OFF** so bookings sync immediately.

## 8. Relax audio (P03-US14)

Upload `breathing.wav` (3:00) to Google Drive, share as *Anyone with the link: Viewer*, and add a row to the
Content sheet: Key `RelaxAudioUrl`, Text = the Drive link (column type **Url**). Tapping **Play** opens the audio in the
phone's player. The **Home** action returns to the home screen afterwards. (AppSheet has no built-in audio player; this
is the supported route.)

## 9. Test it against the acceptance criteria

Create two student test accounts, one counsellor and one coordinator (Users sheet), then check:

| Story | Test |
|---|---|
| US01 | Student submits scores 1–5, with and without a note; rows appear in the sheet with Date/Score/Note and their email. Score 1 or 2 opens *Help after check-in*. |
| US02 | Help shows 14416 and the campus counsellor; tapping a number opens the dialler on a phone. |
| US03 | Student A cannot see Student B's check-ins. The counsellor's app has no check-in view, and **Settings → Test as** that counsellor shows no CheckIns rows. |
| US04 | 8 cards, each under 80 words (WordCount column). |
| US05 | Student with ≥ 5 check-ins sees a line chart; with fewer, sees the "not yet" message. |
| US06 | Run `docs/PRIVACY_SAFETY_CHECKLIST.md` against the AppSheet app using **Test as** for each role. |
| US07 | Book Session shows only future, unbooked slots in the next 14 days. |
| US08 | Book → appears in My Bookings → Cancel → slot appears in Book Session again. Two testers booking the same slot: the second booking is cancelled by the guard bot. |
| US09 | Counsellor sees date, time, first name and status only; Mark Attended / No-show only after the session ends. |
| US10 | ≥ 6 FAQs, each under 60 words, first one confirms confidentiality. |
| US11 | New student lands on Start and sees nothing else until *Accept and continue*. |
| US12 | Five testers complete `docs/PEER_TEST_SCRIPT.md` and the *Give feedback* form; coordinator sees the summary. |
| US13 | Coordinator sees only WeeklySummary; weeks under 5 show "Hidden (<5)". |
| US14 | Play opens the 3-minute audio; Home returns to the home screen. |
| US15 | Booking for tomorrow → email arrives after 00:05; a cancelled one gets none. Use **Automation → Run** to test without waiting. |

## Known AppSheet limitations

- **Offline double-booking** can't be fully prevented on the device. The guard bot above resolves it right after sync.
- **Students can update Slots rows**, because the Book action has to set `IsBooked`. The Edit action is hidden, but a
  determined user with the AppSheet API could still change a slot. The web app doesn't have this gap.
- **The app owner (Admin) and anyone with access to the Google Sheet can read all data.** Keep the sheet unshared.
