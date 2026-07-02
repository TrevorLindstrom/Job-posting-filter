@echo off
REM Double-click this ONCE to install what the assistant needs.
cd /d "%~dp0"
echo Installing components (this can take a minute)...
python -m pip install --user -r requirements.txt
if not exist ".env" copy ".env.example" ".env" >nul
echo.
echo Done. Next:
echo   1) Open the ".env" file and paste in your keys.
echo   2) Put your resume in the "resume" folder.
echo   3) Double-click start.bat
pause
