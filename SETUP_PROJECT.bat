@echo off
cd /d "%~dp0"
set "UV_CACHE_DIR=%CD%\cache\uv"
set "UV_PYTHON_INSTALL_DIR=%CD%\cache\python"
set "PIP_CACHE_DIR=%CD%\cache\pip"
set "HF_HOME=%CD%\cache\huggingface"
set "TEMP=%CD%\cache\tmp"
set "TMP=%TEMP%"
if not exist "%TEMP%" mkdir "%TEMP%"
if not exist ".venv\Scripts\python.exe" py -3.11 -m venv .venv
if errorlevel 1 exit /b 1
uv pip install --python ".venv\Scripts\python.exe" -r requirements.txt
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -c "from backend.services import bootstrap; bootstrap()"
if errorlevel 1 exit /b 1



