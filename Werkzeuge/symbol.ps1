# Baut das Programmsymbol (das W aus dem Schriftzug) und das schwarze Ladebild vor dem Vorspann
Add-Type -AssemblyName System.Drawing
$r = Split-Path $PSScriptRoot
$q = New-Object System.Drawing.Bitmap "$r\Quellen\T_Schriftzug.png"
$teile = foreach ($n in 256, 128, 64, 48, 32, 16) {
  $b = New-Object System.Drawing.Bitmap $n, $n; $g = [System.Drawing.Graphics]::FromImage($b)
  $g.InterpolationMode = 'HighQualityBicubic'; $g.PixelOffsetMode = 'HighQuality'; $g.Clear([System.Drawing.Color]::FromArgb(255, 6, 8, 11))
  $g.DrawImage($q, (New-Object System.Drawing.Rectangle 0, 0, $n, $n), (New-Object System.Drawing.Rectangle 126, 180, 430, 430), 'Pixel'); $g.Dispose()
  $s = New-Object IO.MemoryStream
  if ($n -eq 256) { $b.Save($s, [System.Drawing.Imaging.ImageFormat]::Png) } else {
    $w = New-Object IO.BinaryWriter $s
    $w.Write([int]40); $w.Write([int]$n); $w.Write([int](2 * $n)); $w.Write([int16]1); $w.Write([int16]32); 1..6 | ForEach-Object { $w.Write([int]0) }
    for ($y = $n - 1; $y -ge 0; $y--) { for ($x = 0; $x -lt $n; $x++) { $w.Write([int]$b.GetPixel($x, $y).ToArgb()) } }
    $w.Write((New-Object byte[] ([int][Math]::Ceiling($n / 32) * 4 * $n))); $w.Flush()
  }
  [pscustomobject]@{ N = $n; D = $s.ToArray() }
}
New-Item -ItemType Directory -Force "$r\Build\Windows", "$r\Content\Splash" | Out-Null
$f = New-Object IO.BinaryWriter ([IO.File]::Create("$r\Build\Windows\Application.ico"))
$f.Write([int16]0); $f.Write([int16]1); $f.Write([int16]$teile.Count); $o = 6 + 16 * $teile.Count
foreach ($t in $teile) { $k = [byte]($t.N % 256); $f.Write($k); $f.Write($k); $f.Write([int16]0); $f.Write([int16]1); $f.Write([int16]32); $f.Write([int]$t.D.Length); $f.Write([int]$o); $o += $t.D.Length }
foreach ($t in $teile) { $f.Write([byte[]]$t.D) }; $f.Close()
$b = New-Object System.Drawing.Bitmap 600, 200; $g = [System.Drawing.Graphics]::FromImage($b); $g.Clear([System.Drawing.Color]::Black)
foreach ($n in 'Splash', 'EdSplash') { $b.Save("$r\Content\Splash\$n.bmp", [System.Drawing.Imaging.ImageFormat]::Bmp) }
"Symbol und Ladebild fertig"
