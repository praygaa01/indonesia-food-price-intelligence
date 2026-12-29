@echo off
cd /d "%~dp0"
echo Cleaning and analysing. This takes a few minutes. Please leave this window open.
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -q -r requirements.txt > reports\pipeline_log.txt 2>&1
".venv\Scripts\python.exe" -m pytest -q tests >> reports\pipeline_log.txt 2>&1
".venv\Scripts\python.exe" -u src\run_pipeline.py >> reports\pipeline_log.txt 2>&1
type reports\pipeline_log.txt
pause
