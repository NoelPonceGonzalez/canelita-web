@echo off
rem Abre Blender con el puente de Canelita. Deja esta ventana y Blender abiertos mientras Claude trabaja.
set "B=C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
if not exist "%B%" for /f "delims=" %%i in ('where blender 2^>nul') do set "B=%%i"
if not exist "%B%" (
  echo No encuentro blender.exe. Dile a Claude en que carpeta esta instalado Blender.
  pause
  exit /b 1
)
echo Abriendo Blender con el puente...
"%B%" --python "%~dp0puente.py"
