@echo off
setlocal
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
if exist "%~dp0python\pythonw.exe" (
    start "" /D "%~dp0" "%~dp0python\pythonw.exe" "%~dp0main.py" %*
    exit /b 0
)
if exist "%~dp0python\python.exe" (
    start "" /D "%~dp0" "%~dp0python\python.exe" "%~dp0main.py" %*
    exit /b 0
)
start "" /D "%~dp0" pythonw.exe "%~dp0main.py" %*
