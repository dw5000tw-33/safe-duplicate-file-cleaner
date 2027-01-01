@echo off
setlocal
cd /d "%~dp0"
set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHONIOENCODING=utf-8"
if exist "%LocalAppData%\Programs\Python\Python311\python.exe" (
 "%LocalAppData%\Programs\Python\Python311\python.exe" "%~dp0launch_demo.py"
 exit /b
)
where python.exe >nul 2>nul
if not errorlevel 1 (
 python.exe "%~dp0launch_demo.py"
 exit /b
)
echo Python 3.11 with Tk is required. No installation or network use was attempted.
pause
exit /b 1

