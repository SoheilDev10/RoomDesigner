@echo off
setlocal
cd /d "%~dp0"

echo Checking Python 3.14...
py -3.14 --version
if errorlevel 1 goto error

echo Creating virtual environment...
py -3.14 -m venv .venv
if errorlevel 1 goto error

echo Upgrading pip...
.venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 goto error

echo Installing dependencies...
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto error

echo.
echo Setup completed successfully!
pause
exit /b 0

:error
echo.
echo Installation failed!
pause
exit /b 1