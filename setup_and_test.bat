@echo off
cd /d "%~dp0"
set LOG=reports\setup_log.txt
echo Setting up. Progress is saved in %LOG%. Please leave this window open.
echo START %date% %time% > %LOG%
echo === 1 of 3: Creating the Python environment ===
if not exist ".venv\Scripts\python.exe" py -3 -m venv .venv >> %LOG% 2>&1
if not exist ".venv\Scripts\python.exe" python -m venv .venv >> %LOG% 2>&1
if not exist ".venv\Scripts\python.exe" goto nopython
".venv\Scripts\python.exe" --version >> %LOG% 2>&1
echo === 2 of 3: Installing libraries, this can take several minutes ===
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt >> %LOG% 2>&1
if errorlevel 1 goto nolibs
echo === 3 of 3: Running the tests ===
".venv\Scripts\python.exe" -m pytest -q tests >> %LOG% 2>&1
".venv\Scripts\python.exe" src\access_test.py >> %LOG% 2>&1
type reports\access_test_result.txt
goto end
:nopython
echo Python was not found. Install it from python.org and tick "Add python.exe to PATH".
echo ERROR: Python not found >> %LOG%
goto end
:nolibs
echo Library installation failed. See %LOG%
echo ERROR: library installation failed >> %LOG%
:end
echo FINISHED >> %LOG%
pause
