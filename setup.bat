@echo off
setlocal
REM Cria um ambiente isolado com Python 3.12 e instala as dependencias.
cd /d "%~dp0"
set "PY312="
if exist "%APPDATA%\uv\python\cpython-3.12.16-windows-x86_64-none\python.exe" set "PY312=%APPDATA%\uv\python\cpython-3.12.16-windows-x86_64-none\python.exe"
if not defined PY312 (
  py -3.12 --version >nul 2>&1
  if not errorlevel 1 set "PY312=py -3.12"
)
if not defined PY312 goto :nopy
if not exist ".venv\Scripts\python.exe" (
  %PY312% -m venv .venv
  if errorlevel 1 goto :fail
)
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install --only-binary=:all: -r requirements.txt
if errorlevel 1 goto :fail
exit /b 0
:nopy
echo.
echo Python 3.12 nao encontrado. Instale Python 3.12 ou o runtime uv.
echo https://www.python.org/downloads/
exit /b 1
:fail
echo.
echo ERRO na instalacao. Copie as mensagens acima e me mande.
exit /b 1