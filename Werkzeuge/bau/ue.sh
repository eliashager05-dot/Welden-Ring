#!/bin/sh
# ue.sh skript.py : fuehrt ein Python-Skript im Unreal-Editor ohne Fenster aus und zeigt nur Wichtiges
P="$(cd "$(dirname "$0")/../.." && pwd -W)"; U="${WR_UE:-D:/Epic Games/Fortnite/UE_5.9}"
export TEMP='D:\WeldenRing_Cache\tmp' TMP='D:\WeldenRing_Cache\tmp'
case "$1,$WR_TEIL," in einbau.py,*drache,*) rm -f "$P/Content/WR/Welt/Drache/"SKM_Drache*.uasset;; esac # neue Knochen passen nicht auf das alte Skelett
"$U/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "$P/WeldenRing.uproject" -run=pythonscript -script="$P/Werkzeuge/bau/$1" -unattended -nopause -nosplash -stdout -FullStdOutLogOutput -BELOWNORMAL -AllowCommandletRendering $WR_ZUSATZ > "D:/WeldenRing_Cache/log/${3:-$1}.log" 2>&1
echo "Ende $?"; grep -E "WRI|LogPython: Error|Error:|Traceback|Fatal" "D:/WeldenRing_Cache/log/${3:-$1}.log" | sed -E 's/^\[[^]]*\]\[[^]]*\]//' | sort -u -k1,200 | head -${2:-60}
