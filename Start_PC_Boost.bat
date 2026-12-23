@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0" || goto :err_dir
set "PYTHONHOME="
set "PYTHONPATH="
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"

if not exist "main.py" goto :err_extract
if "%~1"=="--analyze" goto :run_console
if "%~1"=="--uninstall" goto :run_console
if exist "python\pythonw.exe" goto :run_pyw
if exist "python\python.exe" goto :run_py
goto :err_py

:run_pyw
start "" "python\pythonw.exe" "main.py" %*
exit /b 0

:run_py
start "" "python\python.exe" "main.py" %*
exit /b 0

:run_console
if not exist "python\python.exe" goto :err_py
"python\python.exe" "main.py" %*
exit /b %errorlevel%

:err_extract
echo [PC Boost] Please extract the entire ZIP archive first before running Start_PC_Boost.bat.
pause
exit /b 1

:err_py
echo [PC Boost] Bundled python folder not found. Please extract the full PC_Boost archive.
pause
exit /b 1

:err_dir
echo [PC Boost] Unable to access the application directory.
pause
exit /b 1
