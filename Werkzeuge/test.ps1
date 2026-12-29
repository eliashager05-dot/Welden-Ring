# test.ps1 [-X 1920 -Y 1080] [-Exe pfad] : spielt Vorspann und Menue ohne Fenster durch, macht Bilder und schreibt ein Protokoll
param([int]$X = 1920, [int]$Y = 1080, [string]$Exe = "", [int]$Max = 240)
$c = 'D:\WeldenRing_Cache'; $z = "$c\test\${X}x$Y" + $(if ($Exe) { '_paket' }); $env:TEMP = $env:TMP = "$c\tmp"
New-Item -ItemType Directory -Force $z | Out-Null
Remove-Item "$z\*.png", "$z\protokoll.txt" -ErrorAction SilentlyContinue
$a = @("-WRTest=$($z.Replace('\','/'))", '-RenderOffscreen', "-ResX=$X", "-ResY=$Y", '-windowed', '-unattended', '-nosplash', "-abslog=$c\log\test_$X.txt")
if (-not $Exe) {
  $p = "$(Split-Path $PSScriptRoot)\WeldenRing.uproject"
  $ue = if ($env:WR_UE) { $env:WR_UE } else { 'D:\claude enginse und so\unreal engine\UE_5.9' }
  $Exe = "$ue\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"; $a = @("`"$p`"", '-game') + $a
}
# Das eigentliche Programm direkt starten: der kleine Starter oeffnet bei Fehlern ein Fenster
if ($Exe -like "*\WeldenRing.exe") { $Exe = "$(Split-Path $Exe)\WeldenRing\Binaries\Win64\WeldenRing-Win64-Shipping.exe" }
if (-not (Test-Path $Exe)) { "FEHLT: $Exe"; exit 1 }
$t = Get-Date; $q = Start-Process $Exe -ArgumentList $a -PassThru -WindowStyle Hidden; $q.PriorityClass = "BelowNormal"
if (-not $q.WaitForExit($Max * 1000)) { taskkill /PID $q.Id /T /F | Out-Null; "ABGEBROCHEN nach $Max s" }
if (Test-Path "$z\protokoll.txt") { Get-Content "$z\protokoll.txt" -Encoding UTF8 } else { 'KEIN PROTOKOLL' }
if (Test-Path "$c\log\test_$X.txt") { Select-String "$c\log\test_$X.txt" -Pattern 'Fatal|Assert|Ensure|LogWR: Error|Failed to (find|load)' | Select-Object -First 8 | ForEach-Object { $_.Line } }
"Dauer {0:N0} s, Bilder in $z" -f ((Get-Date) - $t).TotalSeconds
