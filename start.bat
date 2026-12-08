@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\activate.bat (
  py -3 -m venv .venv || python -m venv .venv
)
call .venv\Scripts\activate.bat
pip install -q -r requirements.txt
if not exist .env copy .env.example .env >nul
python app.py
pause
