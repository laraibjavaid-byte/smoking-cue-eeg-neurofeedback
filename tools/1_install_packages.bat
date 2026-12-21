@echo off
echo Installing the two Python add-ons (needs internet)...
echo.
if not exist "C:\Program Files\PsychoPy\python.exe" (
  echo PsychoPy was not found at C:\Program Files\PsychoPy\python.exe
  echo Edit the PsychoPy path in the tools\*.bat files to match your installation.
  pause
  exit /b
)
"C:\Program Files\PsychoPy\python.exe" -m pip install pylsl websocket-client
echo.
echo If you see "Successfully installed" or "already satisfied" above, it worked.
echo If you see "Access is denied", close this window, right-click this file and choose "Run as administrator".
pause
