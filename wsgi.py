"""WSGI entry point for a production host (PythonAnywhere, gunicorn, etc.).

Production settings come from environment variables; on PythonAnywhere the generated
/var/www/<user>_pythonanywhere_com_wsgi.py sets them and imports `application` from here.
"""
import os
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
os.environ.setdefault("MINDMATE_ENV", "production")
os.environ.setdefault("MINDMATE_TZ", "Asia/Kolkata")

from app import create_app  # noqa: E402

application = create_app()
