@echo off
rem Startet die fertige Fassung. Ohne fertige Fassung wird das Projekt ueber die Engine gestartet.
cd /d "%~dp0"
if exist "Spiel\WeldenRing.exe" (
  start "" "Spiel\WeldenRing.exe" %*
  exit /b
)
call "%~dp0Werkzeuge\ue_pfad.bat" || goto fehlt
start "" "%WR_UE%\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0WeldenRing.uproject" -game -fullscreen %*
exit /b
:fehlt
pause
