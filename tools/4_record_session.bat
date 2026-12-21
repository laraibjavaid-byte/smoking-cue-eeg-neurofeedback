@echo off
cd /d "%~dp0"
echo Records band power, contact quality, PsychoPy markers and feedback to ..\data\ (CSV).
echo Start this AFTER 3_run_bridge.bat and BEFORE the PsychoPy experiment.
echo It stops by itself at the end of the experiment (or press Ctrl+C).
echo.
set /p PID=Participant ID (same as in PsychoPy):
set /p SES=Session (e.g. 001):
"C:\Program Files\PsychoPy\python.exe" lsl_session_recorder.py --participant "%PID%" --session "%SES%"
echo.
echo Recording finished. Files are in the data folder.
pause
