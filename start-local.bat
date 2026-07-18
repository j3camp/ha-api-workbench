@echo off
setlocal EnableExtensions

pushd "%~dp0" || exit /b 1

set "SETUP_ONLY=0"
set "REINSTALL=0"

:parse_args
if "%~1"=="" goto args_done
if /I "%~1"=="--setup-only" set "SETUP_ONLY=1"& shift& goto parse_args
if /I "%~1"=="--reinstall" set "REINSTALL=1"& shift& goto parse_args
if /I "%~1"=="-h" goto usage
if /I "%~1"=="--help" goto usage
echo Unknown option: %~1 1>&2
goto usage_error

:args_done
set "VENV_PYTHON=%CD%\.venv\Scripts\python.exe"

if exist "%VENV_PYTHON%" goto venv_ready

set "SYSTEM_PYTHON="
where py >nul 2>&1
if errorlevel 1 goto try_python
py -3 -c "import sys; raise SystemExit(sys.version_info ^< (3, 9))" >nul 2>&1
if not errorlevel 1 set "SYSTEM_PYTHON=py -3"

:try_python
if defined SYSTEM_PYTHON goto create_venv
where python >nul 2>&1
if errorlevel 1 goto python_missing
python -c "import sys; raise SystemExit(sys.version_info ^< (3, 9))" >nul 2>&1
if errorlevel 1 goto python_missing
set "SYSTEM_PYTHON=python"

:create_venv
echo Creating virtual environment in %CD%\.venv...
%SYSTEM_PYTHON% -m venv "%CD%\.venv"
if errorlevel 1 goto failed

:venv_ready
if "%REINSTALL%"=="1" goto install
"%VENV_PYTHON%" -c "import flask, flask_socketio, httpx, dotenv, websocket, ha_workbench" >nul 2>&1
if not errorlevel 1 goto dependencies_ready

:install
echo Installing HA API Workbench and runtime dependencies...
"%VENV_PYTHON%" -m pip install -e .
if errorlevel 1 goto failed

:dependencies_ready
if exist ".env" goto env_ready
copy /Y ".env.example" ".env" >nul
if errorlevel 1 goto failed
echo Created .env from .env.example.

:env_ready
if "%SETUP_ONLY%"=="1" goto setup_complete
echo Starting HA API Workbench ^(host and port are configured in .env^)...
"%VENV_PYTHON%" wsgi.py
set "EXIT_CODE=%ERRORLEVEL%"
popd
exit /b %EXIT_CODE%

:setup_complete
echo Local environment is ready.
popd
exit /b 0

:python_missing
echo Python 3.9 or newer is required. 1>&2
goto failed

:usage
echo Usage: start-local.bat [--setup-only] [--reinstall]
echo.
echo   --setup-only  Create the environment without starting the server.
echo   --reinstall   Reinstall the project and its runtime dependencies.
popd
exit /b 0

:usage_error
echo Usage: start-local.bat [--setup-only] [--reinstall] 1>&2

:failed
popd
exit /b 1
