@echo off
rem Baut die eigenstaendige Windows-Fassung nach Spiel\
call "%~dp0ue_pfad.bat" || exit /b 1
for %%i in ("%~dp0..") do set "WR_P=%%~fi"
call "%WR_UE%\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun "-project=%WR_P%\WeldenRing.uproject" -noP4 -platform=Win64 -clientconfig=Shipping -build -cook -stage -pak -iostore -compressed -prereqs -nodebuginfo -archive "-archivedirectory=D:\WeldenRing_Cache\paket" -unattended -utf8output "-ubtargs=-NoUBA -MaxParallelActions=2"
