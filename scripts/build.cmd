@echo off
chcp 65001 >nul
set PYTHONUTF8=1
cd /d "%~dp0.."
title Build Cline Usage

rem ---- choose Python (ASCII only on purpose) ----
rem order: CLINE_PYTHON env -> active virtualenv -> AutoClaw bundled -> "python" on PATH
set "PY="
if defined CLINE_PYTHON set "PY=%CLINE_PYTHON%"
if not defined PY if defined VIRTUAL_ENV if exist "%VIRTUAL_ENV%\Scripts\python.exe" set "PY=%VIRTUAL_ENV%\Scripts\python.exe"
if not defined PY if exist "%ProgramFiles%\AutoClaw\resources\python\python.exe" set "PY=%ProgramFiles%\AutoClaw\resources\python\python.exe"
if not defined PY (
  python -c "print(1)" >nul 2>nul
  if not errorlevel 1 set "PY=python"
)
if not defined PY (
  echo [ERROR] Python not found. Install from https://www.python.org/downloads/
  pause
  exit /b 1
)

echo Using: %PY%
"%PY%" -c "import sys,struct;print('Python',sys.version.split()[0],str(struct.calcsize('P')*8)+'-bit')"

rem optional: set PYINSTALLER_SPEC=pyinstaller==5.13.2  (fallback for old Windows such as Windows 7)
set "PYI=pyinstaller"
if defined PYINSTALLER_SPEC set "PYI=%PYINSTALLER_SPEC%"
"%PY%" -m pip install --quiet --disable-pip-version-check %PYI% pytest
if errorlevel 1 goto :fail
"%PY%" scripts\build_exe.py %*
if errorlevel 1 goto :fail
echo.
echo Done. See dist\
pause
exit /b 0

:fail
echo.
echo [ERROR] build failed - see messages above.
pause
exit /b 1
