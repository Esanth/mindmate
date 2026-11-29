"""P03-US02, US04, US06, US10, US11, US14: content rules and the no-clinical-advice safety scan."""
import json
import re
import wave
from pathlib import Path

import content
from conftest import H

ROOT = Path(__file__).resolve().parent.parent

# Words that would suggest diagnosis, medication or treatment. Any match in user-facing text fails.
BANNED = [
    r"diagnos", r"disorder", r"depress", r"medicat", r"medicine", r"prescri", r"dosage", r"\bdose\b",
    r"treatment", r"therap", r"symptom", r"illness", r"patholog", r"psychiatr", r"\bcure", r"(?<![-\w])pills?(?![-\w])",
    r"clinically", r"you (may |might |probably |seem to )?(suffer|have (a|an) (condition|problem))",
    r"mental illness", r"anxiety disorder",
]
# The only places such words may appear: statements that the app does NOT do these things,
# and the peer-test question asking testers to report clinical-sounding wording.
ALLOWED = [
    "does not diagnose or treat",
    "like a diagnosis or medical advice",
]


def scan(text: str):
    t = text.lower()
    for a in ALLOWED:
        t = t.replace(a, "")
    return [p for p in BANNED if re.search(p, t)]


def all_strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from all_strings(v)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            yield from all_strings(v)


def words(s):
    return len(s.split())


# ---------------------------------------------------------------- US06: safety scan of every screen's text
def test_no_clinical_language_in_any_content():
    everything = [content.public_content(), content.REMINDER_EMAIL, content.BREATHING_SCRIPT]
    hits = {s: scan(s) for s in all_strings(everything) if scan(s)}
    assert hits == {}, hits


def test_no_clinical_language_in_frontend_code():
    files = list((ROOT / "static" / "js").rglob("*.js")) + [ROOT / "static" / "index.html"]
    hits = {}
    for p in files:
        found = scan(p.read_text(encoding="utf-8"))
        if found:
            hits[str(p.relative_to(ROOT))] = found
    assert hits == {}, hits


def test_scanner_catches_clinical_wording():
    assert scan("You may have depression; consider medication.")
    assert scan("This chart shows symptoms")
    assert scan("You may have a condition")
    assert scan("Take two pills")
    assert not scan("You have no upcoming sessions.")
    assert not scan('<a class="help-pill">')
    assert not scan("MindMate does not diagnose or treat any condition.")


# ---------------------------------------------------------------- US04: eight self-care cards
def test_eight_resource_cards_with_title_and_under_80_words():
    cards = content.RESOURCE_CARDS
    assert len(cards) == 8
    assert {c["topic"] for c in cards} == {"Sleep", "Study breaks", "Staying connected"}
    for c in cards:
        assert c["title"].strip()
        assert words(c["body"]) < content.RESOURCE_MAX_WORDS == 80, c["id"]


# ---------------------------------------------------------------- US10: FAQs
def test_at_least_six_faqs_each_under_60_words_and_confidentiality_stated():
    faqs = content.FAQS
    assert len(faqs) >= 6
    for f in faqs:
        assert words(f["a"]) < content.FAQ_MAX_WORDS == 60, f["q"]
    conf = [f for f in faqs if "confidential" in f["q"].lower()]
    assert conf and conf[0]["a"].lower().startswith("yes")


def test_faq_covers_what_happens_in_a_session():
    assert any("what happens" in f["q"].lower() for f in content.FAQS)


# ---------------------------------------------------------------- US11: disclaimer
def test_disclaimer_says_not_clinical_and_lists_emergency_contacts():
    d = content.DISCLAIMER
    text = " ".join(d["points"]).lower()
    assert "does not diagnose or treat" in text
    assert "not a clinical service" in text
    em = " ".join(d["emergency"])
    assert "112" in em and "14416" in em
    assert d["version"]


# ---------------------------------------------------------------- US02: help screen
def test_help_lists_tele_manas_14416_and_campus_counsellor():
    tm = next(h for h in content.HELPLINES if h["id"] == "tele-manas")
    assert any(n["dial"] == "14416" for n in tm["numbers"])
    assert tm["verified"] and tm["source"] and tm["checked_on"]
    cc = content.CAMPUS_COUNSELLOR
    assert cc["name"] and cc["phone"]["dial"] and cc["email"]


def test_every_phone_number_has_a_dialable_tel_value():
    nums = [n for h in content.HELPLINES for n in h["numbers"]] + [content.CAMPUS_COUNSELLOR["phone"]]
    for n in nums:
        assert re.fullmatch(r"\+?\d{3,15}", n["dial"]), n


def test_help_screen_renders_tel_links():
    js = (ROOT / "static" / "js" / "views" / "student.js").read_text(encoding="utf-8")
    assert 'href="tel:${esc(n.dial)}"' in js and 'href="tel:${esc(cc.phone.dial)}"' in js


# ---------------------------------------------------------------- US05: chart labels
def test_trend_labels_are_neutral():
    assert not scan(json.dumps(content.TREND))
    assert "not an assessment" in content.TREND["note"]


# ---------------------------------------------------------------- US14: three-minute audio
def test_breathing_audio_is_three_minutes_and_has_a_schedule():
    wav = ROOT / "static" / "audio" / "breathing.wav"
    with wave.open(str(wav)) as w:
        seconds = w.getnframes() / w.getframerate()
    assert abs(seconds - 180) < 0.5
    sched = json.loads((ROOT / "static" / "audio" / "breathing.json").read_text())
    assert sched[0]["phase"] == "intro" and sched[-1]["phase"] == "outro" and sched[-1]["end"] == 180


def test_audio_is_served(app):
    r = app.test_client().get("/static/audio/breathing.wav")
    assert r.status_code == 200 and r.mimetype in ("audio/wav", "audio/x-wav")
    r.close()


# ---------------------------------------------------------------- US12: anonymous peer feedback
def test_peer_feedback_is_anonymous_and_summarised_for_coordinator(f, conn):
    student, coord = f.user(name="Tester Person"), f.user("coordinator", "Coord Person")
    cs = f.client(student)
    for i in range(5):
        r = cs.post("/api/feedback", json={"tester_label": f"Tester {i + 1}", "felt_safe": 5, "easy_to_use": 4,
                                           "tasks_completed": ["t1", "t2", "bogus"],
                                           "clinical_wording": "Trend page felt clinical" if i == 0 else ""}, headers=H)
        assert r.status_code == 201
    cols = [r[1] for r in conn.execute("PRAGMA table_info(feedback)")]
    assert "user_id" not in cols
    s = f.client(coord).get("/api/coordinator/feedback").json
    assert s["count"] == 5 and s["avg_felt_safe"] == 5.0 and s["avg_easy_to_use"] == 4.0
    assert s["tasks"]["t1"]["completed"] == 5 and s["tasks"]["t3"]["completed"] == 0
    assert len(s["clinical_reports"]) == 1 and s["clinical_reports"][0]["status"] == "open"
    fid = s["clinical_reports"][0]["id"]
    assert f.client(coord).post(f"/api/coordinator/feedback/{fid}/status", json={"status": "fixed"}, headers=H).status_code == 200
    assert f.client(student).get("/api/coordinator/feedback").status_code == 403


def test_peer_feedback_requires_ratings(f):
    assert f.client(f.user()).post("/api/feedback", json={"felt_safe": 9, "easy_to_use": 1}, headers=H).status_code == 400
