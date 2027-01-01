@echo off
setlocal
cd /d "%~dp0"
set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHONIOENCODING=utf-8"
if exist "%LocalAppData%\Programs\Python\Python311\python.exe" (
  "%LocalAppData%\Programs\Python\Python311\python.exe" "%~dp0app.py" %*
  exit /b %errorlevel%
)
where python.exe >nul 2>nul
if not errorlevel 1 (
  python.exe "%~dp0app.py" %*
  exit /b %errorlevel%
)
echo Python 3.11 with Tcl/Tk is required for this development build.
echo This launcher does not install software or contact a server.
pause
exit /b 1

