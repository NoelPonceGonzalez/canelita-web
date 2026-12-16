@echo off
rem Arranca Canelita en este ordenador y se reinicia solo cuando cambia el servidor o el .env
cd /d "%~dp0servidor"
for /f "tokens=1 delims=v." %%a in ('node -v') do set NODEMAJOR=%%a
if %NODEMAJOR% GEQ 20 (
  node --watch-path=. server.mjs
) else (
  node server.mjs
)
pause
