@echo off
setlocal
set "PY=%USERPROFILE%\.local\share\systemview\venv\Scripts\python.exe"
set "DUOPY=%USERPROFILE%\.local\share\desktop-duo\venv\Scripts\python.exe"
if exist "%~dp0..\..\desktop-duo\scripts\duo.py" if exist "%DUOPY%" set "PY=%DUOPY%"
if not exist "%PY%" (
  echo Run install.ps1 or invoke svu.py directly with Python 3.10+. 1>&2
  exit /b 1
)
"%PY%" -I -B -X utf8 "%~dp0svtool.py" %*
exit /b %errorlevel%
