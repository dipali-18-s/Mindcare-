@echo off
cd /d "%~dp0"
echo ==========================================
echo   MindCare - one click setup and start
echo ==========================================

where python >nul 2>nul
if errorlevel 1 (
  echo Python was not found. Install Python 3.10 to 3.12 from python.org and tick "Add python.exe to PATH".
  pause
  exit /b 1
)

if not exist venv\Scripts\python.exe (
  echo Creating virtual environment - first time only...
  python -m venv venv
  if errorlevel 1 (
    echo Could not create the virtual environment.
    pause
    exit /b 1
  )
)

call venv\Scripts\activate.bat

if not exist venv\.deps_installed (
  echo Installing packages - first time only, this can take 5 to 10 minutes...
  python -m pip install --upgrade pip
  pip install -r requirements.txt
  if errorlevel 1 (
    echo Package installation failed. Check your internet connection and run this file again.
    pause
    exit /b 1
  )
  echo done> venv\.deps_installed
)

if not exist .env copy .env.example .env >nul

powershell -NoProfile -Command "try { $c = New-Object Net.Sockets.TcpClient('127.0.0.1',3306); $c.Close(); exit 0 } catch { exit 1 }"
if errorlevel 1 (
  echo.
  echo MySQL is not running.
  echo Open XAMPP Control Panel, click Start next to MySQL, then double-click this file again.
  pause
  exit /b 1
)

echo Preparing the database...
python -m database.init_db
if errorlevel 1 (
  echo Database setup failed. Read the message above.
  pause
  exit /b 1
)

echo.
echo Starting MindCare. The first start trains the models and takes 10 to 30 seconds.
echo Your browser will open at http://127.0.0.1:5000  - keep this window open while you use the site.
start "" cmd /c "timeout /t 25 /nobreak >nul & start http://127.0.0.1:5000"
python app.py
pause
