#pragma once
#include "CoreMinimal.h"
#include "Styling/SlateBrush.h"
#include "UObject/StrongObjectPtr.h"

class UTexture2D;

/** Masse der Anzeige bezogen auf 1080 Zeilen. Zeichnung und Fuellung der Balken lesen dieselben Werte. */
namespace WRMass
{
	struct FLeiste { float X, Y, H; };                    // linke Kante, obere Kante, Hoehe der Rinne im Bild der Werte
	inline constexpr FLeiste Leben{ 94, 29, 17 }, Mana{ 94, 57, 10 }, Ausdauer{ 94, 77, 12 };
	inline constexpr float LebenB = 474, ManaB = 294, AusdauerB = 354, KoenigB = 960, KoenigH = 15;
	inline constexpr float WerteX = 34, WerteY = 18, WerteB = 600, WerteH = 118;          // Lage und Groesse des Bildes oben links
	inline constexpr float KreuzX = 200, KreuzY = 878, KreuzR = 144, KreuzBild = 340;     // Mitte, halbe Diagonale und Bildgroesse des Kreuzes
	inline constexpr float TasteX = -73, TasteY = 112, TasteR = 34;                       // kleine Raute mit der Taste, von der Mitte aus
	inline constexpr float KoenigRand = 20;
}

/** Rahmen der Anzeige. Das Programm malt sie selbst, genau in der Aufloesung des Bildschirms, deshalb gibt es dafuer keine Bilddateien. */
class FWRZierrat
{
public:
	/** Malt neu, wenn sich die Pixel je Masseinheit geaendert haben. */
	void Fuer(float PixelJeMass);
	FSlateBrush Werte, Kreuz, Leer, Fuellung, Koenig;
private:
	float Stand = 0; TStrongObjectPtr<UTexture2D> Halter[5];
};
