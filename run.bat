@echo off
cd /d "%~dp0"
python -m pip install -q -r requirements.txt
if not exist instance\mindmate.db python seed.py
start "" http://127.0.0.1:5050
python app.py
