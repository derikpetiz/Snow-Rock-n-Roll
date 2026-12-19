@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Ambiente Python nao encontrado. Rode setup.bat primeiro.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" build_exe.py %*
if errorlevel 1 (
  echo ERRO ao gerar o executavel.
  pause
  exit /b 1
)
echo.
echo Pronto: dist\Snow Rock 'n' Roll\Snow Rock 'n' Roll.exe
pause