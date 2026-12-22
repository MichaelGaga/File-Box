@echo off
cd /d "%~dp0"
where py >nul 2>nul || (echo Python isnt installed. Get it from python.org, tick "Add to PATH", then run this again. & pause & exit /b 1)
if not exist .venv py -3 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt >nul
start "" .venv\Scripts\pythonw run.py
