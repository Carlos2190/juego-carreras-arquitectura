@echo off
rem Enciende el juego en el navegador y muestra la direccion para el celular.
title Gran Carrera - no cerrar mientras juegas
cd /d "%~dp0"
python vista_web\servir.py 2>nul
if errorlevel 1 echo No se pudo encender. Revisa que Python este instalado y que el juego web este armado (CONTINUAR.md).
pause
