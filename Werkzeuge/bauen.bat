@echo off
rem Baut den C++-Teil fuer den Editor. Nur zwei Vorgaenge gleichzeitig, der PC hat 16 GB RAM.
call "%~dp0ue_pfad.bat" || exit /b 1
"%WR_UE%\Engine\Build\BatchFiles\Build.bat" WeldenRingEditor Win64 Development -Project="%~dp0..\WeldenRing.uproject" -WaitMutex -NoHotReload -NoUBA -MaxParallelActions=2
