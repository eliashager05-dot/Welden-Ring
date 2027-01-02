# Rohfassung der Koenigszeilen mit der eingebauten Windows-Stimme "Stefan". Zeilen in den PowerShell-5.1-Prompt kopieren.
$z='D:\WeldenRing_Cache\bau\stimme'; New-Item -ItemType Directory -Force $z | Out-Null
Add-Type -AssemblyName System.Runtime.WindowsRuntime
[void][Windows.Media.SpeechSynthesis.SpeechSynthesizer,Windows.Media.SpeechSynthesis,ContentType=WindowsRuntime]; [void][Windows.Media.SpeechSynthesis.SpeechSynthesisStream,Windows.Media.SpeechSynthesis,ContentType=WindowsRuntime]
$m=([System.WindowsRuntimeSystemExtensions].GetMethods() | ? { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
$s=New-Object Windows.Media.SpeechSynthesis.SpeechSynthesizer; $s.Voice=[Windows.Media.SpeechSynthesis.SpeechSynthesizer]::AllVoices | ? { $_.DisplayName -match 'Stefan' }
$t=@('Vladek, gibt''s die noch?','Nee, die sind alle tot.','Och, Mensch.','Und Arnold auch, ne?','Arnold ist auch tot.','Och, Mensch!')
for($i=0;$i -lt 6;$i++){ $x="<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='de-DE'><prosody rate='1.0' pitch='-35%'>$([Security.SecurityElement]::Escape($t[$i]))</prosody></speak>"; $r=$m.MakeGenericMethod([Windows.Media.SpeechSynthesis.SpeechSynthesisStream]).Invoke($null,@($s.SynthesizeSsmlToStreamAsync($x))).Result; $e=[System.IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($r); $f=[IO.File]::Create("$z\roh$($i+1).wav"); $e.CopyTo($f); $f.Close() }
# Osric (osric1-7.wav, danach "stimme.py osric"): dieselbe Schleife mit rate 0.84, pitch -25% und diesen Zeilen
# Ich ... hatte einen Namen. | Halte dich nicht zurück, Jäger. Ich täte es auch nicht. | Sag dem Alten ... die Uhr geht nach. | Dieser Griff. Den hat der Alte dir gezeigt. | Die Seuche nahm mir alles. Nur den Mond nicht. | Schneller. Das Tier in mir schläft nicht lange. | Gut. So haben wir früher gejagt.
