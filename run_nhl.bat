@echo off
echo Fetching NHL scores...
python tools\nhl_scores.py
if errorlevel 1 goto error

echo Fetching standings...
python tools\nhl_standings.py
if errorlevel 1 goto error

echo Generating report...
python tools\nhl_report.py
if errorlevel 1 goto error

echo Opening report...
start .tmp\nhl_report.html
goto done

:error
echo Something went wrong. Check the error above.
pause

:done
