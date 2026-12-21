@echo off
cd /d "%~dp0"

REM Keep the quote marks that are already around each line. Paste ONLY the code between the = sign and the closing quote.
REM ===== EDIT THESE TWO LINES ONCE: right-click this file, choose Edit, paste your codes, save =====
set "EMOTIV_CLIENT_ID=PASTE_CLIENT_ID_HERE"
set "EMOTIV_CLIENT_SECRET=PASTE_CLIENT_SECRET_HERE"
REM ================================================================================================

if "%EMOTIV_CLIENT_ID%"=="PASTE_CLIENT_ID_HERE" (
  echo You have not pasted your Emotiv codes into this file yet.
  echo Right-click 3_run_bridge.bat, choose Edit, replace the two PASTE lines, save, and run again.
  pause
  exit /b
)

echo Make sure the EMOTIV Launcher is open and the headset is connected.
echo Leave this window open for the whole session. Press Ctrl+C at the end to stop.
echo.
"C:\Program Files\PsychoPy\python.exe" cortex_to_lsl.py
echo.
echo The bridge stopped. Read any message above.
pause
