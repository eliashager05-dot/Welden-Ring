# rolltest.ps1 -Exe pfad [-Nur 2,9] [-Saat 7] : ein Testspieler verteidigt sich nur mit der Rolle. Laeuft ohne Fenster schneller als in Echtzeit,
# mehrere Laeufe gleichzeitig. -Nur: Nummern der Angriffe (2 Dreifach, 9 Hinrichtung, 1 Vernichtung, -1 alle)
param([string]$Exe, [int[]]$Nur = @(2, 9, -1), [int[]]$Saat = @(7), [int]$Max = 80, [string]$Ziel = 'D:\WeldenRing_Cache\test\rolle')
if ($Exe -like "*\WeldenRing.exe") { $Exe = "$(Split-Path $Exe)\WeldenRing\Binaries\Win64\WeldenRing-Win64-Shipping.exe" }
if (-not (Test-Path $Exe)) { "FEHLT: $Exe"; exit 1 }
$laeufe = foreach ($s in $Saat) { foreach ($n in $Nur) {
  $z = "$Ziel\n${n}_s$s"; New-Item -ItemType Directory -Force "$z\m" | Out-Null; Remove-Item "$z\protokoll.txt", "$z\m\protokoll.txt" -ErrorAction SilentlyContinue; $u = $z.Replace('\', '/')
  $a = @("-WRTest=$u/m", '-WRWeiter', "-WRKampf=$u", '-WRBot=rolle', "-WRNur=$n", "-WRSaat=$s", '-WROhneBild', '-RenderOffscreen', '-unattended', '-nosplash', '-windowed', '-ResX=320', '-ResY=180')
  $p = Start-Process $Exe -ArgumentList $a -PassThru -WindowStyle Hidden; $p.PriorityClass = 'BelowNormal'; [pscustomobject]@{ P = $p; Z = $z }
} }
$bis = (Get-Date).AddSeconds($Max)
foreach ($l in $laeufe) {
  $rest = [int]($bis - (Get-Date)).TotalMilliseconds; if ($rest -lt 1) { $rest = 1 }
  $aus = if (-not $l.P.WaitForExit($rest)) { Stop-Process -Id $l.P.Id -Force; 'ABGEBROCHEN' } else { 'beendet' }
  "==== $(Split-Path $l.Z -Leaf) $aus"; if (Test-Path "$($l.Z)\protokoll.txt") { Get-Content "$($l.Z)\protokoll.txt" -Encoding UTF8 } else { 'KEIN PROTOKOLL' }
}
