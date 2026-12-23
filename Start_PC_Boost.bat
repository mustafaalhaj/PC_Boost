@echo off
setlocal
set "APP_DIR=%~dp0"
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"

if not exist "%APP_DIR%main.py" (
    chcp 65001 >nul
    echo [PC Boost] Please extract the full ZIP folder first before running Start_PC_Boost.bat.
    echo [PC Boost] يرجى فك ضغط كامل المجلد أولاً قبل تشغيل Start_PC_Boost.bat.
    pause
    exit /b 1
)

if exist "%APP_DIR%python\pythonw.exe" (
    start "" /D "%APP_DIR%" "%APP_DIR%python\pythonw.exe" "%APP_DIR%main.py" %*
    exit /b 0
)

if exist "%APP_DIR%python\python.exe" (
    start "" /D "%APP_DIR%" "%APP_DIR%python\python.exe" "%APP_DIR%main.py" %*
    exit /b 0
)

where pythonw.exe >nul 2>&1
if %errorlevel%==0 (
    start "" /D "%APP_DIR%" pythonw.exe "%APP_DIR%main.py" %*
    exit /b 0
)

echo [PC Boost] Bundled python\pythonw.exe not found. Make sure you extracted the entire repository folder.
pause
exit /b 1
