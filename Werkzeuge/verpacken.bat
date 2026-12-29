@echo off
rem Baut die eigenstaendige Windows-Fassung nach Spiel\
call "%~dp0ue_pfad.bat" || exit /b 1
for %%i in ("%~dp0..") do set "WR_P=%%~fi"
call "%WR_UE%\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun "-project=%WR_P%\WeldenRing.uproject" -noP4 -platform=Win64 -clientconfig=Shipping -build -cook -stage -pak -iostore -compressed -prereqs -nodebuginfo -archive "-archivedirectory=D:\WeldenRing_Cache\paket" -unattended -utf8output "-ubtargs=-NoUBA -MaxParallelActions=2" || exit /b 1
robocopy "D:\WeldenRing_Cache\paket\Windows" "%WR_P%\Spiel" /E /NFL /NDL /NJH /NJS /NP
if %ERRORLEVEL% GEQ 8 exit /b 1
if not exist "%WR_P%\Spiel\WeldenRing\Binaries\Win64\WeldenRing-Win64-Shipping.exe" echo Error: Spiel unvollstaendig kopiert && exit /b 1
echo Fertig: %WR_P%\Spiel\WeldenRing.exe
