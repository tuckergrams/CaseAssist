@echo off
REM ───────────────────────────────────────────────────────────
REM CaseAssist launcher
REM ───────────────────────────────────────────────────────────
cd /d "%~dp0"

echo Installing / updating dependencies (quick on subsequent runs)...
python -m pip install --quiet flask anthropic python-dotenv

echo.
echo Starting CaseAssist at http://127.0.0.1:5000/
echo Press Ctrl+C in this window to stop the server.
echo.

python -u main.py

echo.
echo Server stopped.
pause