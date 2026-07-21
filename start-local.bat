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
echo Unknown option: %1 1>&2
echo Usage: start-local.bat [--setup-only] [--reinstall] 1>&2
goto failed

:args_done
set "VENV_DIR=%CD%\.venv"
set "VENV_PYTHON=%VENV_DIR%\Scripts\python.exe"
set "RECREATE_VENV=0"

if not exist "%VENV_PYTHON%" goto prepare_venv
"%VENV_PYTHON%" -c "import sys; raise SystemExit(sys.version_info.major == 3 and sys.version_info.minor in range(9))" >nul 2>&1
if not errorlevel 1 goto venv_ready
set "RECREATE_VENV=1"

:prepare_venv
if exist "%VENV_DIR%\" set "RECREATE_VENV=1"
if not exist "%VENV_DIR%" goto find_python
if exist "%VENV_DIR%\pyvenv.cfg" goto find_python
if exist "%VENV_DIR%\" goto venv_unrecognized
echo .venv exists but is not a directory; move or remove it first. 1>&2
goto failed

:find_python
set "SYSTEM_PYTHON="
where py >nul 2>&1
if errorlevel 1 goto try_python
call py -3 -c "import sys; raise SystemExit(sys.version_info.major == 3 and sys.version_info.minor in range(9))" >nul 2>&1
if not errorlevel 1 set "SYSTEM_PYTHON=py -3"

:try_python
if defined SYSTEM_PYTHON goto create_venv
where python >nul 2>&1
if errorlevel 1 goto python_missing
call python -c "import sys; raise SystemExit(sys.version_info.major == 3 and sys.version_info.minor in range(9))" >nul 2>&1
if errorlevel 1 goto python_missing
set "SYSTEM_PYTHON=python"

:create_venv
if "%RECREATE_VENV%"=="1" goto recreate_venv
echo Creating virtual environment...
call %SYSTEM_PYTHON% -m venv "%VENV_DIR%"
if errorlevel 1 goto failed
goto validate_venv

:recreate_venv
echo Recreating unusable virtual environment...
call %SYSTEM_PYTHON% -m venv --clear "%VENV_DIR%"
if errorlevel 1 goto failed

:validate_venv
"%VENV_PYTHON%" -c "import sys; raise SystemExit(sys.version_info.major == 3 and sys.version_info.minor in range(9))" >nul 2>&1
if errorlevel 1 goto venv_invalid

:venv_ready
if "%REINSTALL%"=="1" goto install
"%VENV_PYTHON%" -c "import flask, flask_socketio, httpx, dotenv, websocket, ha_workbench" >nul 2>&1
if not errorlevel 1 goto dependencies_ready

:install
"%VENV_PYTHON%" -m pip --version >nul 2>&1
if errorlevel 1 goto bootstrap_pip
goto run_install

:bootstrap_pip
echo Bootstrapping pip in the virtual environment...
"%VENV_PYTHON%" -m ensurepip --upgrade
if errorlevel 1 goto failed

:run_install
echo Ensuring pip supports editable pyproject installs...
"%VENV_PYTHON%" -m pip install --upgrade "pip>=21.3"
if errorlevel 1 goto failed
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

:venv_invalid
echo The virtual environment was created but its Python is not usable. 1>&2
goto failed

:venv_unrecognized
echo .venv is not a recognizable virtual environment; move or remove it first. 1>&2
goto failed

:usage
echo Usage: start-local.bat [--setup-only] [--reinstall]
echo.
echo   --setup-only  Create the environment without starting the server.
echo   --reinstall   Reinstall the project and its runtime dependencies.
popd
exit /b 0

:failed
popd
exit /b 1
