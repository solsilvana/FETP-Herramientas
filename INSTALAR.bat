@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0"
echo Preparando un entorno propio para la VERSION 4.
py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3,11) else 1)"
if errorlevel 1 goto :python_falta
if not exist ".venv\Scripts\python.exe" py -3 -m venv ".venv"
if errorlevel 1 goto :fallo
".venv\Scripts\python.exe" -m pip install -r "%~dp0requirements.txt"
if errorlevel 1 goto :fallo
echo Instalacion terminada.
if /i not "%~1"=="--sin-pausa" pause
exit /b 0
:python_falta
echo Se necesita Python 3.11 o posterior y su lanzador py.
echo Instala Python desde python.org y vuelve a abrir la version 4.
:fallo
echo No se pudo completar la instalacion. Conserva el mensaje de error.
if /i not "%~1"=="--sin-pausa" pause
exit /b 1

