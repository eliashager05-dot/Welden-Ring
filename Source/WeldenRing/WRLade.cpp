#include "WRLade.h"
#include "Engine/Texture2D.h"
#include "MoviePlayer.h"
#include "Rendering/DrawElements.h"
#include "Styling/CoreStyle.h"

// Lage und Groesse: Mitte des Zeichens vom rechten und unteren Rand, Bildpunkte je Logo-Einheit. Bilder aus Werkzeuge/bau/ladezeichen.py
static constexpr float Rand = 150, Mass = 89, SichtSchlange = 1.9f, SichtSchwert = 2.4f, Tempo = 150; // Tempo in Grad je Sekunde
static constexpr int32 Reihe = 8, Zahl = Reihe * Reihe;

/** Eine Uhr fuer alle Ladebilder, damit die Schlange beim Wechsel nicht springt. Stockt das Spiel, wartet sie kurz, statt einen Satz zu machen */
static float Winkel()
{
	static double Letzte = 0; static float W = 0, Uhr = 0; const double J = FPlatformTime::Seconds(); const float D = FMath::Clamp(float(J - Letzte), 0.f, .05f); Letzte = J; Uhr += D;
	W = FMath::Fmod(W + D * Tempo * (1 + .35f * FMath::Sin(Uhr * 2.1f)), 360.f); return W; // mal holt sie auf, mal faellt sie zurueck
}

void FWRLadezeichen::Lade()
{
	auto Hole = [this](int32 i, const TCHAR* N, FSlateBrush& P) { UTexture2D* T = LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("/Game/WR/Menue/%s.%s"), N, N)); if (!T) UE_LOG(LogTemp, Error, TEXT("WR Bild fehlt: %s"), N); Halter[i].Reset(T); P.SetResourceObject(T); P.ImageSize = FVector2D(256, 256); P.DrawAs = ESlateBrushDrawType::Image; };
	Hole(0, TEXT("T_Ladeschlange"), Schlange); Hole(1, TEXT("T_Ladeschwert"), Schwert);
}

int32 FWRLadezeichen::Male(FSlateWindowElementList& L, int32 E, const FGeometry& G, float S, float B, float A) const
{
	const float W = Winkel(); if (A < .003f || !Halter[0] || !Halter[1]) return E;
	auto Lage = [&](float g, float dx, float dy) { return G.ToPaintGeometry(FVector2f(g * S, g * S), FSlateLayoutTransform(FVector2f((B - Rand - g / 2 + dx) * S, (1080 - Rand - g / 2 + dy) * S))); };
	// Das naechstgelegene der 64 Bilder, der kleine Rest wird gedreht: so bleibt das Licht oben links stehen und die Bewegung fliesst
	const int32 i = FMath::RoundToInt(W * Zahl / 360), n = i % Zahl; const float Rest = FMath::DegreesToRadians(W - i * 360.f / Zahl), f = 1.f / Reihe; const FVector2f U((n % Reihe) * f, (n / Reihe) * f);
	Schlange.SetUVRegion(FBox2f(U, U + FVector2f(f, f)));
	FSlateDrawElement::MakeRotatedBox(L, E, Lage(Mass * SichtSchlange, 0, 0), &Schlange, ESlateDrawEffect::None, Rest, TOptional<FVector2f>(), FSlateDrawElement::RelativeToElement, FLinearColor(1, 1, 1, A));
	FSlateDrawElement::MakeBox(L, ++E, Lage(Mass * SichtSchwert, 2, 3), &Schwert, ESlateDrawEffect::None, FLinearColor(0, 0, 0, .6f * A)); // Schatten auf der Schlange
	FSlateDrawElement::MakeBox(L, ++E, Lage(Mass * SichtSchwert, 0, 0), &Schwert, ESlateDrawEffect::None, FLinearColor(1, 1, 1, A));
	return E;
}

int32 FWRLadezeichen::Gemalt = 0;
void FWRLadezeichen::Kartenwechsel()
{
	FLoadingScreenAttributes A; A.bAutoCompleteWhenLoadingCompletes = true; A.bMoviesAreSkippable = false; A.MinimumLoadingScreenDisplayTime = -1; A.WidgetLoadingScreen = SNew(SWRLadebild); GetMoviePlayer()->SetupLoadingScreen(A);
}

int32 SWRLadebild::OnPaint(const FPaintArgs&, const FGeometry& G, const FSlateRect&, FSlateWindowElementList& L, int32 E, const FWidgetStyle&, bool) const
{
	const float S = G.GetLocalSize().Y / 1080; if (S <= 0) return E; ++FWRLadezeichen::Gemalt; FSlateDrawElement::MakeBox(L, E, G.ToPaintGeometry(), FCoreStyle::Get().GetBrush("GenericWhiteBox"), ESlateDrawEffect::None, FLinearColor::Black);
	return Zeichen.Male(L, E + 1, G, S, G.GetLocalSize().X / S, 1);
}
