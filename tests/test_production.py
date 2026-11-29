"""Production settings used on PythonAnywhere."""
from datetime import datetime, timedelta

import clock
from app import create_app
from conftest import NOW, H


def test_timezone_setting_controls_now(monkeypatch):
    clock.set_now(None)
    monkeypatch.setenv("MINDMATE_TZ", "Asia/Kolkata")
    from zoneinfo import ZoneInfo
    expected = datetime.now(ZoneInfo("Asia/Kolkata")).replace(tzinfo=None, second=0, microsecond=0)
    assert abs(clock.now() - expected) <= timedelta(minutes=1)


def test_production_mode_secures_cookies_and_adds_hsts(tmp_path, monkeypatch):
    monkeypatch.setenv("MINDMATE_ENV", "production")
    app = create_app({"DATABASE": str(tmp_path / "p.db")})
    assert app.config["SESSION_COOKIE_SECURE"] is True
    assert app.config["START_REMINDER_THREAD"] is False and app.config["REMINDERS_ON_REQUEST"] is True
    r = app.test_client().get("/api/content", headers={"X-Forwarded-Proto": "https", "X-Forwarded-For": "1.2.3.4"})
    assert "max-age" in r.headers["Strict-Transport-Security"]


def test_rate_limit_uses_forwarded_client_ip_in_production(tmp_path, monkeypatch, f):
    monkeypatch.setenv("MINDMATE_ENV", "production")
    app = create_app({"DATABASE": f.app.config["DATABASE"]})
    u = f.user()
    c = app.test_client()
    bad = {"login_id": u["login"], "password": "nope"}
    for _ in range(11):
        c.post("/api/auth/login", json=bad, headers=H | {"X-Forwarded-For": "9.9.9.9"})
    # a different student behind the same proxy is NOT locked out
    r = c.post("/api/auth/login", json={"login_id": u["login"], "password": "test-password-1"},
               headers=H | {"X-Forwarded-For": "8.8.8.8"})
    assert r.status_code == 200


def test_reminders_run_during_requests_in_production(f, conn, monkeypatch):
    monkeypatch.setenv("MINDMATE_ENV", "production")
    app = create_app({"DATABASE": f.app.config["DATABASE"]})
    c = f.user("counsellor", "Dr Test")
    f.booking(f.slot(c, NOW + timedelta(days=1)), f.user())
    app.test_client().get("/api/content")
    assert conn.execute("SELECT COUNT(*) FROM outbox").fetchone()[0] == 1


def test_envfile_does_not_override_real_environment(tmp_path, monkeypatch):
    import os
    import envfile
    p = tmp_path / "mindmate.env"
    p.write_text("# comment\nMINDMATE_TZ=Asia/Kolkata\nMINDMATE_X_TEST = from-file\n")
    monkeypatch.setenv("MINDMATE_TZ", "UTC")
    monkeypatch.delenv("MINDMATE_X_TEST", raising=False)
    envfile.load(p)
    assert os.environ["MINDMATE_TZ"] == "UTC" and os.environ["MINDMATE_X_TEST"] == "from-file"
    monkeypatch.delenv("MINDMATE_X_TEST")
