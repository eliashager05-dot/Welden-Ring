@echo off
rem Laedt Bilder und Musik aus Quellen neu ins Projekt und baut das Menuebild. Mit "set WR_NUR=material" nur das Menuebild.
call "%~dp0ue_pfad.bat" || exit /b 1
"%WR_UE%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "%~dp0..\WeldenRing.uproject" -run=pythonscript -script="%~dp0importieren.py" -unattended -nopause -nosplash -stdout -FullStdOutLogOutput -BELOWNORMAL -AllowCommandletRendering
