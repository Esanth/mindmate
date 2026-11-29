"""Load KEY=VALUE lines from mindmate.env (next to this file) into the environment, if it exists.

The deploy script writes it on the server (MINDMATE_ENV=production, MINDMATE_TZ=Asia/Kolkata), so the
website, `manage.py` in a console and the scheduled reminder task all use the same settings.
Real environment variables always win. There is no mindmate.env on a development machine.
"""
import os
from pathlib import Path


def load(path: Path):
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


load(Path(__file__).resolve().parent / "mindmate.env")
