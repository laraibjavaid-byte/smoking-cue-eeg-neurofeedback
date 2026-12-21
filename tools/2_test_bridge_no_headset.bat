@echo off
cd /d "%~dp0"
echo Starting the bridge in TEST mode (fake data, no headset needed).
echo You should see: SIMULATING band power...
echo Close this window or press Ctrl+C to stop.
echo.
"C:\Program Files\PsychoPy\python.exe" cortex_to_lsl.py --simulate
echo.
echo The bridge stopped. Read any message above.
pause
