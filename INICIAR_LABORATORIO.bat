@echo off
setlocal EnableExtensions DisableDelayedExpansion
title IA en Salud - Silvana + Compis - VERSION 4
cd /d "%~dp0"
if not exist "iniciar_laboratorio.py" goto :incompleto
if not exist "index.html" goto :incompleto
if not exist ".venv\Scripts\python.exe" call "%~dp0INSTALAR.bat" --sin-pausa
if not exist ".venv\Scripts\python.exe" goto :fallo
echo.
echo VERSION 4 - Comprobando la carpeta, el index y sus graficos...
"%~dp0.venv\Scripts\python.exe" -B -u "%~dp0iniciar_laboratorio.py" %*
if errorlevel 1 goto :fallo
exit /b 0
:incompleto
echo Extrae la carpeta completa Tableros_Silvana_Compis_v4 antes de iniciar.
:fallo
echo.
echo No se pudo iniciar. Revisa el mensaje anterior y logs\arranque_v4.txt.
pause
exit /b 1

