@echo off
rem Hace carrera_japon_4k.mp4 (20 s). Si se corta, abrelo de nuevo: retoma donde quedo.
cd /d "%~dp0"
title Video 4K de la carrera - no cerrar
set "B="
for /d %%D in ("%ProgramFiles%\Blender Foundation\Blender *") do if exist "%%D\blender.exe" set "B=%%D\blender.exe"
if not defined B echo No encuentro Blender. Instala la version 5.3 desde blender.org & pause & exit /b 1
echo Usando %B%
if "%~1"=="" (set "TAM=100") else (set "TAM=%~1")
if "%~2"=="" (set "RANGO=1-480") else (set "RANGO=%~2")
echo Cada linea CUADRO es una imagen lista de 480, con lo que tardo.
"%B%" -b --factory-startup --python-exit-code 1 --python carrera.py -- %TAM% 32 "%~dp0cuadros_%TAM%_j" %RANGO% | findstr /b "MOTOR CUADRO"
if not exist "cuadros_%TAM%_j\0480.jpg" echo Todavia no estan las 480 imagenes. & goto fin
"%B%" -b --factory-startup --python-exit-code 1 --python armar.py -- "%~dp0cuadros_%TAM%_j" "%~dp0carrera_japon_4k.mp4" 3840 2160 HIGH > armar.log 2>&1
if errorlevel 1 (echo Fallo al unir el video: mira armar.log) else echo LISTO: %~dp0carrera_japon_4k.mp4
:fin
if "%~1"=="" pause
