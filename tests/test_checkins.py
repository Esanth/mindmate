"""P03-US01 mood check-in and P03-US05 My Trend."""
from datetime import timedelta

import pytest

import content
from conftest import NOW, H


def test_signed_in_required(f):
    assert f.client().post("/api/checkins", json={"score": 3}, headers=H).status_code == 401


@pytest.mark.parametrize("score", [1, 2, 3, 4, 5])
def test_all_five_scores_save_date_score_and_note_against_my_account(f, conn, score):
    s = f.user()
    r = f.client(s).post("/api/checkins", json={"score": score, "note": "  a note  "}, headers=H)
    assert r.status_code == 201
    row = conn.execute("SELECT * FROM checkins WHERE id = ?", (r.json["checkin"]["id"],)).fetchone()
    assert row["user_id"] == s["id"]
    assert row["score"] == score
    assert row["checkin_date"] == NOW.date().isoformat()
    assert row["note"] == "a note"


def test_note_is_optional_and_blank_note_is_stored_as_empty(f, conn):
    c = f.client(f.user())
    r1 = c.post("/api/checkins", json={"score": 3}, headers=H)
    r2 = c.post("/api/checkins", json={"score": 3, "note": "   "}, headers=H)
    assert r1.status_code == r2.status_code == 201
    assert r1.json["checkin"]["note"] is None and r2.json["checkin"]["note"] is None


def test_optional_emotion_tag(f):
    c = f.client(f.user())
    assert c.post("/api/checkins", json={"score": 4, "emotion": "happy"}, headers=H).status_code == 201
    assert c.post("/api/checkins", json={"score": 4, "emotion": "elated"}, headers=H).status_code == 400


@pytest.mark.parametrize("bad", [0, 6, -1, "3", 3.5, True, None])
def test_invalid_scores_rejected(f, bad):
    assert f.client(f.user()).post("/api/checkins", json={"score": bad}, headers=H).status_code == 400


def test_overlong_note_rejected(f):
    assert f.client(f.user()).post("/api/checkins", json={"score": 3, "note": "x" * 501}, headers=H).status_code == 400


@pytest.mark.parametrize("score,low", [(1, True), (2, True), (3, False), (4, False), (5, False)])
def test_low_score_routes_to_help_without_advice(f, score, low):
    r = f.client(f.user()).post("/api/checkins", json={"score": score}, headers=H).json
    assert r["show_help"] is low
    if low:
        assert r["message"] == content.LOW_MOOD_MESSAGE


def test_trend_returns_only_last_30_days(f):
    s = f.user()
    f.checkin(s, NOW.date() - timedelta(days=29), score=2)
    f.checkin(s, NOW.date() - timedelta(days=30), score=5)  # outside window
    f.checkin(s, NOW.date(), score=4)
    data = f.client(s).get("/api/checkins?days=30").json
    assert data["since"] == (NOW.date() - timedelta(days=29)).isoformat()
    assert [c["score"] for c in data["checkins"]] == [2, 4]


def test_trend_threshold_is_five_checkins():
    assert content.TREND["min_checkins"] == 5


def test_student_can_delete_own_checkin(f):
    s = f.user()
    cid = f.checkin(s, NOW.date())
    c = f.client(s)
    assert c.delete(f"/api/checkins/{cid}", headers=H).status_code == 200
    assert c.get("/api/checkins").json["checkins"] == []
