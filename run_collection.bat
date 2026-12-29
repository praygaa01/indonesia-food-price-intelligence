@echo off
cd /d "%~dp0"
echo Downloading PIHPS prices. Progress is saved in reports\collection_log.txt.
echo Please leave this window open. If it stops, run this file again: finished years are skipped.
".venv\Scripts\python.exe" -u src\data_collection.py > reports\collection_log.txt 2>&1
if errorlevel 1 (echo STOPPED WITH AN ERROR >> reports\collection_log.txt) else (echo FINISHED >> reports\collection_log.txt)
type reports\collection_log.txt
pause
