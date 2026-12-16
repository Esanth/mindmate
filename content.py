"""All user-facing wellbeing content in one place, so the Content Manager and Product Owner
can review it and the automated safety scan (tests/test_safety_content.py) can check it.

RULE: nothing here may diagnose, prescribe, recommend treatment or suggest a clinical
interpretation. MindMate is not a clinical service.
"""

# ---------------------------------------------------------------- P03-US02 Help
# `verified` must be True with a source and date before release (Definition of Done).
HELPLINES = [
    {
        "id": "tele-manas",
        "name": "Tele MANAS (national mental health helpline)",
        "numbers": [
            {"label": "Short code", "display": "14416", "dial": "14416"},
            {"label": "Toll-free", "display": "1-800-891-4416", "dial": "18008914416"},
        ],
        "hours": "24 hours, every day",
        "description": "Free, confidential support from trained counsellors, in many Indian languages.",
        "source": "Ministry of Health and Family Welfare, Government of India - telemanas.mohfw.gov.in",
        "checked_on": "2026-11-29",
        "verified": True,
    },
    {
        "id": "emergency",
        "name": "National emergency number",
        "numbers": [{"label": "Emergency", "display": "112", "dial": "112"}],
        "hours": "24 hours, every day",
        "description": "If you or someone else is in immediate danger, call 112.",
        "source": "Emergency Response Support System, Government of India - 112.gov.in",
        "checked_on": "2026-11-29",
        "verified": True,
    },
]

# Campus counsellor. PLACEHOLDER VALUES: the team must replace these with the institution's
# current details and set verified=True before release (see docs/TRACEABILITY.md, US02).
CAMPUS_COUNSELLOR = {
    "name": "Dr. Meera Sharma",
    "title": "Campus Counsellor",
    "location": "Student Wellness Centre, Room 104",
    "hours": "Monday to Friday, 9:30 am - 5:30 pm",
    "phone": {"display": "+91 00000 00000", "dial": "+910000000000"},
    "email": "wellness@example.edu",
    "source": "PLACEHOLDER - replace with the institution's verified details",
    "checked_on": None,
    "verified": False,
}

HELP_INTRO = "If things feel difficult, you don't have to manage alone. These people are ready to listen."

LOW_MOOD_MESSAGE = (
    "Thank you for checking in. It sounds like today might be a hard day. "
    "You don't have to handle it alone. The people below are here to listen."
)

# ---------------------------------------------------------------- P03-US01 Mood check-in
MOOD_SCALE = [
    {"score": 1, "label": "Very low"},
    {"score": 2, "label": "Low"},
    {"score": 3, "label": "Okay"},
    {"score": 4, "label": "Good"},
    {"score": 5, "label": "Very good"},
]
LOW_MOOD_THRESHOLD = 2  # a score at or below this routes the student to Help

EMOTIONS = [
    {"id": "scared", "label": "Scared"},
    {"id": "angry", "label": "Angry"},
    {"id": "happy", "label": "Happy"},
    {"id": "excited", "label": "Excited"},
    {"id": "confused", "label": "Confused"},
    {"id": "sad", "label": "Sad"},
]

CHECKIN_SAVED_MESSAGE = "Saved. Thanks for taking a moment for yourself."

# ---------------------------------------------------------------- P03-US05 My Trend
TREND = {
    "title": "My Trend",
    "subtitle": "Your check-ins from the last 30 days",
    "y_axis": "Mood score (1 = very low, 5 = very good)",
    "x_axis": "Date",
    "min_checkins": 5,
    "not_enough": "Your chart appears once you have five check-ins in the last 30 days. You have {n} so far.",
    "reflection_prompt": "Looking back, what was going on during your better days? Is there anything you'd like more of?",
    "note": "This chart is only a record of your own check-ins, for your own reflection. It is not an assessment.",
}

# ---------------------------------------------------------------- P03-US04 Resources
# Each card: title + general guidance UNDER 80 words. No diagnosis, medication or treatment advice.
RESOURCE_CARDS = [
    {
        "id": "sleep-rhythm",
        "topic": "Sleep",
        "title": "Keep a steady sleep rhythm",
        "body": "Going to bed and waking up at roughly the same time each day, including weekends, "
                "helps your body know when to rest. If your schedule has drifted, try moving it back "
                "by about 15 minutes a night rather than all at once.",
    },
    {
        "id": "sleep-wind-down",
        "topic": "Sleep",
        "title": "Give yourself a wind-down",
        "body": "Try putting your phone and laptop away 30 minutes before bed. Use that time for "
                "something calm: a warm shower, light stretching, a few pages of a book, or writing "
                "tomorrow's to-do list so it is out of your head.",
    },
    {
        "id": "sleep-space",
        "topic": "Sleep",
        "title": "Make your sleep space comfortable",
        "body": "A cool, dark and quiet room makes rest easier. If you share a room, an eye mask or "
                "earplugs can help. Keep caffeine to earlier in the day, as tea, coffee and energy "
                "drinks can stay in your system for hours.",
    },
    {
        "id": "study-rhythm",
        "topic": "Study breaks",
        "title": "Study in focused blocks",
        "body": "Long, unbroken study sessions are tiring. Try 45 to 50 minutes of focused work, then "
                "a 10 minute break away from the screen. After three or four blocks, take a longer "
                "break of 20 to 30 minutes.",
    },
    {
        "id": "study-move",
        "topic": "Study breaks",
        "title": "Move between sessions",
        "body": "Use your breaks to get up and move: walk to the end of the corridor, step outside "
                "for some daylight, or stretch your neck, shoulders and back. A few minutes of movement "
                "can leave you feeling more refreshed than scrolling.",
    },
    {
        "id": "study-refuel",
        "topic": "Study breaks",
        "title": "Refuel and hydrate",
        "body": "Keep a water bottle on your desk and have regular meals, even on busy exam days. "
                "Simple snacks like fruit, nuts or curd can keep your energy steady between classes.",
    },
    {
        "id": "connect-reach-out",
        "topic": "Staying connected",
        "title": "Reach out to one person",
        "body": "When you are busy, it is easy to lose touch. Send a message to one friend or family "
                "member today, even just to say hello. Short, regular contact often matters more "
                "than long conversations.",
    },
    {
        "id": "connect-together",
        "topic": "Staying connected",
        "title": "Do things together",
        "body": "Join a study group, a club or a campus event, or share a meal with classmates. "
                "Spending time with others around a shared activity can make it easier to talk, "
                "and it reminds you that you are part of a community.",
    },
]
RESOURCE_MAX_WORDS = 80  # strictly fewer than this

# ---------------------------------------------------------------- P03-US10 FAQs
# At least six questions; each answer UNDER 60 words; must state that sessions are confidential.
FAQS = [
    {
        "q": "Is my counselling session confidential?",
        "a": "Yes. What you discuss stays between you and the counsellor. The only exception is if "
             "there is a serious risk to someone's safety, or the law requires it. The counsellor "
             "will explain this at your first session. MindMate shows the counsellor only your "
             "first name and booking time.",
    },
    {
        "q": "What happens during a counselling session?",
        "a": "You meet the counsellor privately for about 50 minutes. You can talk about whatever is "
             "on your mind: studies, relationships, stress or anything else. The counsellor listens "
             "and helps you think things through. You decide what you want to share.",
    },
    {
        "q": "Do I need to prepare anything?",
        "a": "No. You don't need to know exactly what to say. Some students find it helps to note "
             "down a few things they want to talk about, but it is fine to simply come as you are.",
    },
    {
        "q": "How do I reschedule or cancel a session?",
        "a": "Open My Bookings, choose the session and tap Cancel. You can then book a new time from "
             "Book Session. Please cancel as early as you can, so another student can use the slot.",
    },
    {
        "q": "Can the counsellor see my mood check-ins?",
        "a": "No. Your mood check-ins are visible only to you. The counsellor sees only your first "
             "name and the date and time of your booking.",
    },
    {
        "q": "Will anyone else know that I booked a session?",
        "a": "No one else sees your booking. The wellness cell sees only anonymous weekly totals, "
             "and any week with fewer than five bookings is hidden, so individual students cannot "
             "be identified.",
    },
    {
        "q": "Who can I reach out to for support in an emergency?",
        "a": "If you or someone else is in immediate danger, call 112. For free support any time, "
             "call Tele MANAS on 14416 or 1-800-891-4416. You can also contact the campus counsellor "
             "from the Help screen.",
    },
]
FAQ_MAX_WORDS = 60  # strictly fewer than this
FAQ_FOOTER = "Remember: you're never alone. Reach out, talk, and take the first step whenever you're ready."

# ---------------------------------------------------------------- P03-US11 Consent / disclaimer
DISCLAIMER = {
    "version": "2026-11-v1",
    "title": "Before you start",
    "points": [
        "MindMate is a student wellbeing app. It is not a clinical service and not an emergency service.",
        "MindMate does not diagnose or treat any condition, and it does not replace a doctor, "
        "counsellor or emergency help.",
        "Your mood check-ins are private and visible only to you. If you book a session, the counsellor "
        "sees only your first name and the booking time.",
        "The wellness cell sees only anonymous weekly totals, never individual students.",
    ],
    "emergency_heading": "Emergency contacts",
    "emergency": [
        "Emergency (immediate danger): 112",
        "Tele MANAS, free and 24 hours: 14416 or 1-800-891-4416",
        "Campus counsellor: see the Help screen",
    ],
    "checkbox": "I have read and understood this, and I agree to use MindMate on this basis.",
    "accept": "Accept and continue",
    "decline": "Not now (sign out)",
}

# ---------------------------------------------------------------- P03-US14 Relax
RELAX = {
    "title": "Relax",
    "subtitle": "A three-minute guided breathing exercise",
    "intro": "Find a comfortable position. Follow the circle and the voice: breathe in as it grows, "
             "hold, and breathe out slowly as it shrinks.",
    "done": "Nice work. You've finished the breathing exercise.",
    "audio": "/static/audio/breathing.wav",
    "schedule": "/static/audio/breathing.json",
}

# The spoken guidance in the audio file (tools/make_breathing_audio.py reads this).
BREATHING_SCRIPT = {
    "intro": "Welcome. This is a three minute breathing exercise to help you relax. "
             "Sit comfortably, let your shoulders drop, and gently close your eyes if you like.",
    "inhale": "Breathe in",
    "hold": "Hold",
    "exhale": "Breathe out",
    "outro": "Well done. Take a moment to notice how you feel. "
             "When you are ready, open your eyes and return to your day.",
}

# ---------------------------------------------------------------- P03-US07/08 Booking labels
BOOKING = {
    "title": "Book a Counsellor Session",
    "subtitle": "Choose a free slot in the next 2 weeks",
    "empty": "There are no free slots in the next two weeks right now. Please check again soon, "
             "or contact the campus counsellor from the Help screen.",
    "confirm": "Confirm booking",
    "privacy": "Your booking is private. The counsellor sees only your first name and the time.",
    "window_days": 14,
}

# ---------------------------------------------------------------- P03-US15 Reminder email
BOOKING_EMAILS = {
    "booked": {
        "subject": "Booked: your MindMate session on {date}",
        "body": (
            "Hi {first_name},\n\n"
            "Your counselling session is booked for {date} at {time} "
            "with {counsellor} ({location}).\n\n"
            "We will email you a reminder the day before. If you can no longer make it, please cancel in "
            "MindMate under My Bookings so another student can use the slot.\n\n"
            "- MindMate"
        ),
    },
    "cancelled": {
        "subject": "Cancelled: your MindMate session on {date}",
        "body": (
            "Hi {first_name},\n\n"
            "Your counselling session on {date} at {time} with {counsellor} has been cancelled, "
            "and the slot is free for other students.\n\n"
            "You can book another time whenever you like under Book a session in MindMate.\n\n"
            "- MindMate"
        ),
    },
    "reminder": {
        "subject": "Reminder: your MindMate session tomorrow",
        "body": (
            "Hi {first_name},\n\n"
            "This is a reminder that you have a counselling session tomorrow, {date}, at {time} "
            "with {counsellor} ({location}).\n\n"
            "If you can no longer make it, please cancel in MindMate under My Bookings so another "
            "student can use the slot.\n\n"
            "- MindMate"
        ),
    },
}
REMINDER_EMAIL = BOOKING_EMAILS["reminder"]

PASSWORD_RESET_EMAIL = {
    "subject": "Reset your MindMate password",
    "body": (
        "Hi {first_name},\n\n"
        "Someone asked to reset the password for your MindMate account. To choose a new password, "
        "open this link within 30 minutes:\n\n{link}\n\n"
        "If this wasn't you, you can ignore this email and your password stays the same.\n\n"
        "- MindMate"
    ),
}

# Words for the branded HTML version of each email (mailer.py builds the layout). Plain text stays the fallback.
EMAIL_HTML = {
    "booked": {"badge": "Booked", "heading": "You're booked, {first_name}",
               "intro": "Your counselling session is confirmed. Here are the details.",
               "after": "We'll send you a reminder the day before. If you can no longer make it, please cancel in "
                        "My Bookings so another student can use the slot.",
               "button": "View My Bookings", "path": "#/bookings", "accent": "#2d7443", "accent_bg": "#e2f3e5"},
    "cancelled": {"badge": "Cancelled", "heading": "Session cancelled",
                  "intro": "Hi {first_name}, this session has been cancelled and the slot is free for other students.",
                  "after": "You can book another time whenever you like.",
                  "button": "Book another time", "path": "#/book", "accent": "#8a5a00", "accent_bg": "#fdf1d8"},
    "reminder": {"badge": "Tomorrow", "heading": "See you tomorrow, {first_name}",
                 "intro": "A friendly reminder about your counselling session tomorrow.",
                 "after": "If you can no longer make it, please cancel in My Bookings so another student can use the slot.",
                 "button": "View My Bookings", "path": "#/bookings", "accent": "#7a58c4", "accent_bg": "#efe6fc"},
    "reset": {"badge": "Password", "heading": "Reset your password",
              "intro": "Hi {first_name}, someone asked to reset the password for your MindMate account. "
                       "The button below works for 30 minutes.",
              "after": "If this wasn't you, you can ignore this email and your password stays the same.",
              "button": "Choose a new password", "accent": "#7a58c4", "accent_bg": "#efe6fc"},
}
EMAIL_HELP_LINE = "Need to talk to someone now? Tele MANAS 14416 (free, 24 hours) · Emergency 112"

EMAIL_FOOTER = (
    "\n\n--\nThis is an automatic email from MindMate, a student wellbeing project. "
    "It only contains appointment details, never anything you wrote in a check-in."
)

# ---------------------------------------------------------------- P03-US13 Coordinator summary
SUMMARY = {
    "title": "Anonymous weekly summary",
    "subtitle": "Weekly totals only. Any week with fewer than 5 is hidden so no individual can be identified.",
    "threshold": 5,
    "weeks": 8,
}


def _email_enabled():
    import os
    return bool(os.environ.get("MINDMATE_SMTP_HOST") and os.environ.get("MINDMATE_SMTP_USER"))


def public_content():
    """Everything the frontend needs, in one payload."""
    return {
        "helplines": HELPLINES,
        "campus_counsellor": CAMPUS_COUNSELLOR,
        "help_intro": HELP_INTRO,
        "low_mood_message": LOW_MOOD_MESSAGE,
        "mood_scale": MOOD_SCALE,
        "low_mood_threshold": LOW_MOOD_THRESHOLD,
        "emotions": EMOTIONS,
        "checkin_saved": CHECKIN_SAVED_MESSAGE,
        "trend": TREND,
        "resources": RESOURCE_CARDS,
        "faqs": FAQS,
        "faq_footer": FAQ_FOOTER,
        "disclaimer": DISCLAIMER,
        "relax": RELAX,
        "booking": BOOKING,
        "email_enabled": _email_enabled(),
        "summary": SUMMARY,
    }
