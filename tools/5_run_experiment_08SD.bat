@echo off
cd /d "%~dp0.."
title 5 - NFT experiment (0.8 SD green zone)
echo Starts the NFT experiment with the 0.8 SD green zone: phase2_3_NFT_08SD_lastrun.py
echo Start this LAST, after the bridge, MATLAB (3b) and the recorder (4). Type the participant ID in the dialog.
echo.
if not exist "phase2_3_NFT_08SD_lastrun.py" (echo ERROR: phase2_3_NFT_08SD_lastrun.py not found in %cd% & pause & exit /b 1)
"C:\Program Files\PsychoPy\python.exe" phase2_3_NFT_08SD_lastrun.py
echo.
echo The experiment has ended. Read any message above.
pause
