@echo off
cd /d "%~dp0"
echo Building FileBox - this takes a few minutes the first time.
where py >nul 2>nul || (echo Python isnt installed. Get it from python.org, tick "Add to PATH", then run this again. & pause & exit /b 1)
if not exist .venv py -3 -m venv .venv
.venv\Scripts\python -m pip install --upgrade pip >nul
.venv\Scripts\python -m pip install -r requirements.txt pyinstaller || (echo Install failed. & pause & exit /b 1)
.venv\Scripts\pyinstaller --noconfirm filebox.spec || (echo Build failed. & pause & exit /b 1)
.venv\Scripts\pyinstaller --noconfirm filebox-portable.spec || (echo Portable build failed. & pause & exit /b 1)
echo.
echo Done. dist\FileBox\FileBox.exe is the app, dist\FileBox-Portable.exe is the portable copy.
start "" "dist\FileBox\FileBox.exe"
