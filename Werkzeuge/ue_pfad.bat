@echo off
rem Sucht Unreal Engine 5.9 und setzt WR_UE. Zwischendateien liegen auf D:, weil C: wenig Platz hat.
if not exist "D:\WeldenRing_Cache\tmp" mkdir "D:\WeldenRing_Cache\tmp"
if not exist "D:\WeldenRing_Cache\log" mkdir "D:\WeldenRing_Cache\log"
set "TEMP=D:\WeldenRing_Cache\tmp"
set "TMP=D:\WeldenRing_Cache\tmp"
if defined WR_UE if exist "%WR_UE%\Engine\Binaries\Win64\UnrealEditor.exe" exit /b 0
set "WR_UE=D:\claude enginse und so\unreal engine\UE_5.9"
if exist "%WR_UE%\Engine\Binaries\Win64\UnrealEditor.exe" exit /b 0
for /f "tokens=2,*" %%a in ('reg query "HKLM\SOFTWARE\EpicGames\Unreal Engine\5.9" /v InstalledDirectory 2^>nul ^| "%SystemRoot%\System32\find.exe" "REG_SZ"') do set "WR_UE=%%b"
if exist "%WR_UE%\Engine\Binaries\Win64\UnrealEditor.exe" exit /b 0
echo Unreal Engine 5.9 nicht gefunden. Bitte WR_UE auf den Engine-Ordner setzen.
exit /b 1
