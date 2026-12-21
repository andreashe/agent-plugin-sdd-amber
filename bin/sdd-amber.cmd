@echo off
rem sdd-amber launcher for cmd.exe and PowerShell (same behavior as the shell launcher bin/sdd-amber).
rem Hooks are registered in shell form and use bin/sdd-amber; this file serves interactive use.
rem
rem  - `hook <name>`: exits 0 at once when no .amber\amber.json is found walking up from %CLAUDE_PROJECT_DIR% or the
rem    current directory. The extra pre-tool fast path of the shell launcher is not repeated here.
rem  - Interpreter: first of python3, python, py -3 that reports Python 3.9 or newer.
rem  - No interpreter: normal subcommands print one line to stderr and exit 2; hooks exit 0 silently, except
rem    `hook session-start`, which prints the line to stdout.
rem  - Test-only: SDD_AMBER_PYTHON_CANDIDATES (one command) replaces the interpreter list.
setlocal EnableExtensions DisableDelayedExpansion

if /i "%~1"=="hook" (
  set "FOUND="
  call :walk "%CLAUDE_PROJECT_DIR%"
  if not defined FOUND call :walk "%CD%"
  if not defined FOUND exit /b 0
)

set "PY="
if defined SDD_AMBER_PYTHON_CANDIDATES (
  call :probe %SDD_AMBER_PYTHON_CANDIDATES%
) else (
  call :probe python3
  if not defined PY call :probe python
  if not defined PY call :probe py -3
)

if not defined PY (
  if /i "%~1"=="hook" (
    if /i "%~2"=="session-start" echo sdd-amber needs Python 3.9 or newer on PATH
    exit /b 0
  )
  >&2 echo sdd-amber needs Python 3.9 or newer on PATH
  exit /b 2
)

set "PYTHONPATH=%~dp0..\scripts"
set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHONUTF8=1"
%PY% -m sdd_amber %*
exit /b %ERRORLEVEL%

:probe
%* -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>nul
if not errorlevel 1 set "PY=%*"
exit /b 0

:walk
set "WDIR=%~1"
if "%WDIR%"=="" exit /b 0
:walkloop
if exist "%WDIR%\.amber\amber.json" (
  set "FOUND=%WDIR%"
  exit /b 0
)
for %%I in ("%WDIR%\..") do set "WPARENT=%%~fI"
if /i "%WPARENT%"=="%WDIR%" exit /b 0
set "WDIR=%WPARENT%"
goto walkloop
