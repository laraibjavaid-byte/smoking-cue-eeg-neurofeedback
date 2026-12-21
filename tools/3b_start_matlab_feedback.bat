@echo off
cd /d "%~dp0"
echo Starts the MATLAB feedback receiver and restarts it automatically if MATLAB crashes.
echo Start this AFTER 3_run_bridge.bat and BEFORE the recorder / PsychoPy. Leave this window open.
echo MATLAB's messages are saved in ..\data\matlab_logs\
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0matlab_feedback_watchdog.ps1"
echo.
echo The MATLAB feedback receiver has stopped. Read any message above.
pause
