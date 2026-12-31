#pragma once
#include "CoreMinimal.h"

/** Bilder der Anzeige. Die Reihenfolge gilt auch fuer die Namen in WRAnzeige.cpp. */
enum class EWRBild : uint8 { Schwert, Schild, Flasche, Krone, Grossschwert, Kraut, Traene, Splitter, Medaillon, Koeder, Zahl };

/** Etwas, das in einem Feld des Ausruestungskreuzes liegen kann. */
struct FWRGegenstand
{
	const TCHAR* Name; EWRBild Bild; bool bZweihand = false; // Zweihand: das linke Feld zeigt die Hauptwaffe verblasst
};

namespace WRDinge
{
	inline constexpr FWRGegenstand Schwert{ TEXT("Ritterschwert"), EWRBild::Schwert }, Schild{ TEXT("Ritterschild"), EWRBild::Schild }, Flasche{ TEXT("Flasche"), EWRBild::Flasche }, Grossschwert{ TEXT("Das Großschwert des Eidlosen"), EWRBild::Grossschwert, true }, Kraut{ TEXT("Aschenkraut"), EWRBild::Kraut }, Traene{ TEXT("Blasse Träne"), EWRBild::Traene }, Splitter{ TEXT("Seelensplitter"), EWRBild::Splitter }, Medaillon{ TEXT("Homeward-Medaillon"), EWRBild::Medaillon }, Koeder{ TEXT("Vogelköder"), EWRBild::Koeder };
}

/** Was der Ritter gerade traegt: rechts, links, unten, oben. Leere Felder sind nullptr. */
struct FWRAusruestung
{
	const FWRGegenstand* Haupt = nullptr; const FWRGegenstand* Neben = nullptr; const FWRGegenstand* Verbrauch = nullptr; const FWRGegenstand* Zauber = nullptr;
	int32 VerbrauchZahl = 0;
};
