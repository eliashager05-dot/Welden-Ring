// Die Hohe Mauer, erste Karte: Startraum mit Aschebecken, Aussichtsplattform, Wehrgaenge, Hof, Halle und Terrasse. Alle Angaben in Metern, gemessen ab WR::Mauer.
#include "WRWelt.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"

using namespace WR;
static FVector Me(float X, float Y, float Z = 0) { return Mauer + FVector(X, Y, Z) * 100; }
static const FVector Sonne = FVector(.62, -.66, .42).GetSafeNormal(); // steht links ueber der Burg

void AWRWelt::BaueMauer()
{
	FRandomStream Z(41); auto R = [&Z](float A, float B) { return Z.FRandRange(A, B); }; const FLinearColor Warm(1, .47f, .17f);
	auto T = [this](const TCHAR* N, float X, float Y, float H, float G = 0, const FVector& Gr = FVector::OneVector) { S(N, Me(X, Y, H), G, Gr); };
	auto Weg = [this](float X0, float Y0, float X1, float Y1, float H) { MBoden.Add({ FVector2D(X0, Y0) * 100, FVector2D(X1, Y1) * 100, H * 100, H * 100, 0 }); };
	auto Rampe = [this](float X, float Yu, float Yo, float Hu, float Ho) { MBoden.Add({ FVector2D(X * 100 - 135, Yu * 100), FVector2D(X * 100 + 135, Yo * 100), Hu * 100, Ho * 100, 1 }); };
	auto Rund = [this](float X, float Y, float r, float H) { MBoden.Add({ FVector2D(X, Y) * 100, FVector2D(r * 100, 0), H * 100, H * 100, 2 }); };
	auto Dicht = [this](float X0, float Y0, float Z0, float X1, float Y1, float Z1) { MDicht.Add(FBox(FVector(FMath::Min(X0, X1), FMath::Min(Y0, Y1), Z0) * 100, FVector(FMath::Max(X0, X1), FMath::Max(Y0, Y1), Z1) * 100)); };
	auto Sperr = [this](float X0, float Y0, float X1, float Y1, float H) { MKasten.Add({ FVector2D(X0, Y0) * 100, FVector2D(X1, Y1) * 100, H * 100 }); return MKasten.Num() - 1; };
	auto Steht = [this](float X, float Y, float r, float H) { MKreise.Add({ FVector2D(X, Y) * 100, r * 100, H * 100 }); };
	auto Turm = [this](float X, float Y, float r, float Z0, float Z1) { MRund.Add({ FVector2D(X, Y) * 100, r * 100, Z0 * 100, Z1 * 100 }); };
	// Kante von A nach B, die Aussenseite liegt links der Laufrichtung. Die Stuecke werden auf die Laenge gestreckt.
	auto Kante = [&](const TCHAR* N, float X0, float Y0, float X1, float Y1, float H, float Stueck = 4)
	{
		const FVector2D D(X1 - X0, Y1 - Y0); const float L = D.Size(), G = FMath::RadiansToDegrees(FMath::Atan2(D.Y, D.X)); const int32 n = FMath::Max(1, FMath::RoundToInt(L / Stueck)); const FVector2D d = D / n;
		for (int32 i = 0; i < n; ++i) T(N ? N : Z.FRand() < .14f ? TEXT("Mauer_Zinne_Bruch") : TEXT("Mauer_Zinne"), X0 + d.X * i, Y0 + d.Y * i, H, G, FVector(L / n / Stueck, 1, 1));
	};
	auto Kurtine = [&](float X0, float Y0, float X1, float Y1, float H, int32 Reihen = 3, bool bStrebe = true)
	{
		for (int32 r = 0; r < Reihen; ++r) Kante(TEXT("Mauer_Wand"), X0, Y0, X1, Y1, H - 8 * r); const FVector2D D(X1 - X0, Y1 - Y0); const float L = D.Size(), G = FMath::RadiansToDegrees(FMath::Atan2(D.Y, D.X));
		if (bStrebe) for (float s = 6; s < L - 2; s += 8) for (int32 r = 0; r < 2; ++r) T(TEXT("Mauer_Strebe"), X0 + D.X / L * s, Y0 + D.Y / L * s, H - 8 * r, G);
	};
	auto Bruest = [&](const TCHAR* N, float X0, float Y0, float X1, float Y1, float H) { Kante(N, X0, Y0, X1, Y1, H); const FVector2D D = FVector2D(X1 - X0, Y1 - Y0).GetSafeNormal(); Dicht(X0, Y0, H - 1, X1 - D.Y * .7f, Y1 + D.X * .7f, H + (N ? 1.1f : 1.95f)); };
	auto Platten = [&](float X0, float Y0, float X1, float Y1, float H) { for (float X = X0; X < X1 - 1; X += 4) for (float Y = Y0; Y < Y1 - 1; Y += 4) { const bool d = Z.FRand() < .5f; T(Z.FRand() < .6f ? TEXT("Mauer_Boden_A") : TEXT("Mauer_Boden_B"), d ? X + 4 : X, Y + 2, H, d ? 180 : 0); } };
	// runde Plattform mit Zinnen; Offen: Himmelsrichtungen in 30-Grad-Schritten, die frei bleiben, Niedrig: nur eine Bruestung
	auto Platz = [&](float X, float Y, float H, std::initializer_list<int32> Offen, std::initializer_list<int32> Niedrig)
	{
		T(TEXT("Mauer_Plattform"), X, Y, H - .02f, R(0, 360)); T(TEXT("Mauer_Plattform"), X, Y, H - 12, R(0, 360)); Rund(X, Y, 6.25f, H);
		for (int32 i = 0; i < 12; ++i)
		{
			bool bO = false, bN = false; for (int32 o : Offen) bO |= o == i; for (int32 o : Niedrig) bN |= o == i; if (bO) continue; const float w = FMath::DegreesToRadians(i * 30.f); const FVector2D n(FMath::Cos(w), FMath::Sin(w)), d(-n.Y, n.X), A = FVector2D(X, Y) + n * 7.46f - d * 2;
			T(bN ? TEXT("Mauer_Bruestung") : Z.FRand() < .15f ? TEXT("Mauer_Zinne_Bruch") : TEXT("Mauer_Zinne"), A.X, A.Y, H, i * 30 + 90);
		}
	};
	// Treppe entlang y: unten bei Yu auf Hu, je 4 m Lauf 2 m Anstieg, mit Wangenmauern
	auto Treppe = [&](float X, float Yu, float Hu, int32 n, int32 Ri)
	{
		for (int32 i = 0; i < n; ++i)
		{
			const float Y0 = Yu + Ri * 4 * i, Y1 = Y0 + Ri * 4, H = Hu + 2 * i; T(TEXT("Mauer_Treppe"), X, Y0, H, Ri > 0 ? 90 : -90);
			for (int32 s = -1; s <= 1; s += 2) for (int32 r = 0; r < 3; ++r)
			{
				const float A = s * Ri > 0 ? Y0 : Y1, B = s * Ri > 0 ? Y1 : Y0; // Aussenseite links der Laufrichtung
				const bool bVor = s > 0; const float a0 = bVor ? FMath::Min(A, B) : FMath::Max(A, B), a1 = bVor ? FMath::Max(A, B) : FMath::Min(A, B); Kante(TEXT("Mauer_Wand"), X + s * 2.45f, a0, X + s * 2.45f, a1, H + 2.6f - 8 * r); if (r == 0) Kante(TEXT("Mauer_Wand"), X + s * 2.3f, a1, X + s * 2.3f, a0, H + 2.58f);
			}
			for (int32 s = -1; s <= 1; s += 2) Dicht(X + s * 2.f, Y0, H - 8, X + s * 2.8f, Y1, H + 2.5f);
		}
		Rampe(X, Yu, Yu + Ri * 4 * n, Hu, Hu + 2 * n);
	};
	auto Feuerschale = [&](float X, float Y, float H, float Cd, bool bSch) { const FVector O = Me(X, Y, H); S(TEXT("Feuerschale"), O); Flamme(O + FVector(0, 0, 168), 115, false); Fackeln.Add({ Licht(O + FVector(0, 0, 240), Warm, Cd, 1500, bSch, 14), Cd, Z.FRand() * 40, false, O }); Feuer.Add(O + FVector(0, 0, 170)); Steht(X, Y, .48f, H); };
	auto WandFackel = [&](float X, float Y, float H, float G, float Cd) { const FVector O = Me(X, Y, H), V = FRotator(0, G - 90, 0).Vector(); S(TEXT("Wandfackel"), O, G); Flamme(O + V * 42 + FVector(0, 0, 6), 62, false); if (Cd > 0) { Fackeln.Add({ Licht(O + V * 62 + FVector(0, 0, 40), Warm, Cd, 1100, false, 12), Cd, Z.FRand() * 40, false, O }); Feuer.Add(O); } };
	// Torwand quer zum Weg. Der Weg laeuft entlang x (bQuer) oder y
	auto Tor = [&](float X, float Y, float H, bool bQuer)
	{
		T(TEXT("Mauer_Tor"), bQuer ? X : X - 4, bQuer ? Y - 4 : Y, H, bQuer ? 90 : 0);
		for (int32 s = -1; s <= 1; s += 2) { const float A = s * 1.7f, B = s * 4.f; if (bQuer) { Sperr(X - .55f, Y + FMath::Min(A, B), X + .55f, Y + FMath::Max(A, B), H); Dicht(X - .5f, Y + A, H, X + .5f, Y + B, H + 6); } else { Sperr(X + FMath::Min(A, B), Y - .55f, X + FMath::Max(A, B), Y + .55f, H); Dicht(X + A, Y - .5f, H, X + B, Y + .5f, H + 6); } }
		if (bQuer) Dicht(X - .5f, Y - 4, H + 4, X + .5f, Y + 4, H + 6); else Dicht(X - 4, Y - .5f, H + 4, X + 4, Y + .5f, H + 6);
	};

	// ---- Startraum mit dem Aschebecken ----
	T(TEXT("Mauer_Raum"), 0, 0, 0); T(TEXT("Mauer_Aschebecken"), 0, 0, 0, 15); Rund(0, 0, 4.75f, 0); Weg(4, -1.2f, 8.4f, 1.2f, 0);
	for (int32 i = 0; i < 9; ++i) { const float a = 40 + i * 35 + R(-6, 6), r = R(4.2f, 4.9f); if (FMath::Abs(FMath::FindDeltaAngleDegrees(a, 0)) < 34) continue; Kerzen(Me(FMath::Cos(FMath::DegreesToRadians(a)) * r, FMath::Sin(FMath::DegreesToRadians(a)) * r, 0), R(0, 360), i % 2 == 0); }
	for (const float a : { 95.f, 180.f, 265.f }) { const FVector2D n(FMath::Cos(FMath::DegreesToRadians(a)), FMath::Sin(FMath::DegreesToRadians(a))); Licht(Me(n.X * 4.2f, n.Y * 4.2f, .8f), FLinearColor(1, .55f, .22f), 9, 750, false, 30); }
	T(TEXT("Mauer_Beter_A"), -3.9f, -2.2f, 0, 119); T(TEXT("Mauer_Beter_B"), -3.9f, 2.2f, 0, 61); Steht(-3.9f, -2.2f, .5f, 0); Steht(-3.9f, 2.2f, .5f, 0);
	Licht(Me(0, 0, 4.2f), FLinearColor(.80f, .80f, .62f), 26, 1100, false, 90); RaumLicht = Licht(Me(0, 0, 1.1f), FLinearColor(.75f, .85f, .40f), 0, 700, false, 80);
	for (int32 s = -1; s <= 1; s += 2) MTuer.Add(Einzeln(TEXT("Mauer_Tuer"), Me(6.0f, s * 1.7f, 0), s < 0 ? 90 : -90)); MTuerKasten = Sperr(5.85f, -1.7f, 6.15f, 1.7f, 0);

	// ---- Aussichtsplattform: von hier sieht man die ganze Burg ----
	Platz(14, 0, 0, { 3, 6, 9 }, { 11, 0, 1 }); Leuchtfeuer(MauerAltar[0], 40, 26, 800); Steht(MauerAltar[0].X / 100 - Mauer.X / 100, MauerAltar[0].Y / 100 - Mauer.Y / 100, .62f, 0);
	T(TEXT("Mauer_Fahne"), 9.2f, -5.2f, 0, 200); T(TEXT("Mauer_Fahne"), 18.6f, 5.4f, 0, 170); Steht(18.6f, 5.4f, .3f, 0); T(TEXT("Mauer_Strauch"), 18.8f, -4.6f, 0, 40); T(TEXT("Mauer_Strauch"), 9.3f, 5.8f, 0, 130);

	// ---- Linke Treppe und erster Wehrgang ----
	Treppe(14, -15.46f, -4, 2, 1); Weg(12.8f, -16.8f, 15.2f, -15.f, -4); Weg(12.8f, -7.6f, 15.2f, -5.f, 0);
	Platten(10, -63.46f, 18, -15.46f, -4); Weg(11.2f, -63.4f, 16.8f, -16.3f, -4); Weg(12.4f, -66, 15.6f, -62, -4);
	Bruest(nullptr, 18, -63.46f, 18, -15.46f, -4); Bruest(nullptr, 10, -15.46f, 10, -63.46f, -4); Kurtine(18, -63.46f, 18, -15.46f, -4); Kurtine(10, -15.46f, 10, -63.46f, -4); Kurtine(10, -15.46f, 18, -15.46f, -4, 3, false);
	for (const float X : { 10.7f, 17.3f }) { T(TEXT("Mauer_Tuermchen"), X, -15.6f, -4); Steht(X, -15.6f, 1.45f, -4); Turm(X, -15.6f, 1.6f, -4, 1.6f); }
	for (int32 i = 0; i < 9; ++i) for (int32 s = -1; s <= 1; s += 2) { if (Z.FRand() < .16f) continue; const float X = 14 + s * 2.65f, Y = -21 - i * 4.4f + R(-.4f, .4f); T(Z.FRand() < .5f ? TEXT("Mauer_Beter_A") : TEXT("Mauer_Beter_B"), X, Y, -4, (s < 0 ? 90 : 270) + R(-14, 14), FVector(R(.92f, 1.08f))); Steht(X, Y, .42f, -4); }
	T(TEXT("Mauer_Planken"), 12.2f, -27, -4, 4); T(TEXT("Mauer_Planken"), 12, -45, -4, -7); T(TEXT("Mauer_Leichenbaum"), 11.4f, -37, -4, 70); Steht(11.4f, -37, .5f, -4); T(TEXT("Mauer_Leichenbaum"), 16.8f, -57.5f, -4, 200, FVector(.9f)); Steht(16.8f, -57.5f, .5f, -4);
	T(TEXT("Mauer_Turm"), 5.2f, -39, -4); T(TEXT("Mauer_Turm"), 5.2f, -39, -13); Turm(5.2f, -39, 4.4f, -18, 4);
	Feuerschale(11.6f, -19.5f, -4, 90, true);

	// ---- Eckturm, links ein totes Ende, rechts weiter zur Burg ----
	Platz(14, -70.92f, -4, { 3, 0, 6 }, { 9 }); T(TEXT("Mauer_Spitzturm"), 14, -84.6f, -4, 30); T(TEXT("Mauer_Spitzturm"), 14, -84.6f, -13); Turm(14, -84.6f, 5, -18, 18); Feuerschale(18.2f, -74.6f, -4, 90, true); T(TEXT("Mauer_Strauch"), 9.6f, -75, -4, 90);
	Platten(-13.46f, -74.92f, 6.54f, -66.92f, -4); Weg(-12.2f, -73.7f, 6.6f, -68.1f, -4); Weg(5, -72.5f, 9, -69.3f, -4); Bruest(nullptr, -13.46f, -74.92f, 6.54f, -74.92f, -4); Bruest(nullptr, 6.54f, -66.92f, -13.46f, -66.92f, -4); Bruest(TEXT("Mauer_Bruestung"), -13.46f, -66.92f, -13.46f, -74.92f, -4);
	Kurtine(-13.46f, -74.92f, 6.54f, -74.92f, -4); Kurtine(6.54f, -66.92f, -13.46f, -66.92f, -4); Kurtine(-13.46f, -66.92f, -13.46f, -74.92f, -4); T(TEXT("Mauer_Leichenbaum"), -10.6f, -72.6f, -4, 20, FVector(1.1f)); Steht(-10.6f, -72.6f, .55f, -4); T(TEXT("Mauer_Kiste"), -2, -68.4f, -4, 12); T(TEXT("Mauer_Fass"), -3.4f, -68.6f, -4); T(TEXT("Mauer_Kiste"), -2.1f, -68.5f, -3.2f, 40, FVector(.8f)); Steht(-2, -68.4f, .7f, -4); Steht(-3.4f, -68.6f, .5f, -4);
	Platten(21.46f, -74.92f, 69.46f, -66.92f, -4); Weg(21.4f, -73.7f, 69.5f, -68.1f, -4); Weg(68, -72.5f, 72.5f, -69.3f, -4); Weg(19, -72.5f, 23, -69.3f, -4); Bruest(nullptr, 21.46f, -74.92f, 69.46f, -74.92f, -4); Bruest(nullptr, 69.46f, -66.92f, 21.46f, -66.92f, -4); Kurtine(21.46f, -74.92f, 69.46f, -74.92f, -4); Kurtine(69.46f, -66.92f, 21.46f, -66.92f, -4);
	Tor(45.46f, -70.92f, -4, true); T(TEXT("Mauer_Turm"), 45.46f, -79.4f, -4, 60); T(TEXT("Mauer_Turm"), 45.46f, -79.4f, -13); Turm(45.46f, -79.4f, 4.4f, -18, 4); T(TEXT("Mauer_Spitzturm"), 45.46f, -61.2f, -4); T(TEXT("Mauer_Spitzturm"), 45.46f, -61.2f, -13); Turm(45.46f, -61.2f, 5, -18, 18);
	WandFackel(44.9f, -73.6f, -1.5f, 90 + 180, 60); WandFackel(44.9f, -68.2f, -1.5f, 90 + 180, 0); T(TEXT("Mauer_Planken"), 27, -70.9f, -4, 2); T(TEXT("Mauer_Planken"), 56, -71.4f, -4, -5); T(TEXT("Mauer_Leichenbaum"), 33, -73.1f, -4, 140, FVector(.85f)); Steht(33, -73.1f, .45f, -4);
	for (int32 i = 0; i < 5; ++i) { const float X = 51 + i * 3.6f, s = i % 2 ? 1 : -1; T(i % 3 ? TEXT("Mauer_Beter_A") : TEXT("Mauer_Beter_B"), X, -70.92f + s * 2.6f, -4, (s < 0 ? 180 : 0) + R(-20, 20)); Steht(X, -70.92f + s * 2.6f, .42f, -4); }
	T(TEXT("Mauer_Kiste"), 38, -68.7f, -4, 20); Steht(38, -68.7f, .6f, -4); T(TEXT("Mauer_Fahne"), 24, -74.1f, -4, 0); T(TEXT("Mauer_Fahne"), 66, -74.1f, -4, 0);

	// ---- Zweiter Eckturm mit Rastpunkt, dahinter die Halle ----
	Platz(76.92f, -70.92f, -4, { 6, 0, 3 }, { 10, 11 }); T(TEXT("Mauer_Spitzturm"), 76.92f, -84.6f, -4); T(TEXT("Mauer_Spitzturm"), 76.92f, -84.6f, -13); Turm(76.92f, -84.6f, 5, -18, 18);
	{ const FVector O = MauerAltar[1], Q = (O - Mauer) / 100; Leuchtfeuer(O, 200, 26, 800); Steht(Q.X, Q.Y, .62f, -4); }
	{
		constexpr float X0 = 84.38f, X1 = 108.38f, Y0 = -76.92f, Y1 = -64.92f, H = -4; Platten(X0, Y0, X1, Y1, H); Weg(X0 + 1, Y0 + .9f, X1 - .9f, Y1 - .9f, H); Weg(82, -72.1f, 87, -69.7f, H);
		Kante(TEXT("Mauer_Innen_Fenster"), X0, Y0, X1, Y0, H); Kante(TEXT("Mauer_Innen_Fenster"), X1, Y1, X0, Y1, H); Kante(TEXT("Mauer_Innen_Fenster"), X1, Y0, X1, Y1, H); T(TEXT("Mauer_Tor"), X0, -74.92f, H, 90); T(TEXT("Mauer_Innen"), X0, Y0, H, 90, FVector(.5f, 1, 1)); T(TEXT("Mauer_Innen"), X0, -66.92f, H, 90, FVector(.5f, 1, 1));
		for (float X = X0; X < X1 - 1; X += 4) T(TEXT("Mauer_Dach"), X, -70.92f, H + 6); T(TEXT("Mauer_Giebel"), X0, -70.92f, H + 6, 90); T(TEXT("Mauer_Giebel"), X1, -70.92f, H + 6, 90); Kurtine(X0, Y0, X1, Y0, H); Kurtine(X1, Y0, X1, Y1, H); Kurtine(X1, Y1, X0, Y1, H); Kurtine(X0, Y1, X0, Y0, H, 3, false);
		Dicht(X0, Y0 - .5f, H, X1, Y0 + .4f, H + 6); Dicht(X0, Y1 - .4f, H, X1, Y1 + .5f, H + 6); Dicht(X1 - .4f, Y0, H, X1 + .5f, Y1, H + 6); for (int32 s = -1; s <= 1; s += 2) { Dicht(X0 - .5f, -70.92f + s * 1.7f, H, X0 + .5f, -70.92f + s * 6, H + 6); Sperr(X0 - .6f, -70.92f + (s > 0 ? 1.7f : -6), X0 + .6f, -70.92f + (s > 0 ? 6 : -1.7f), H); } Dicht(X0 - .5f, Y0, H + 4, X0 + .5f, Y1, H + 11); Dicht(X0, Y0, H + 6.2f, X1, Y1, H + 12);
		for (int32 i = 0; i < 3; ++i) for (int32 s = -1; s <= 1; s += 2) { if (i != 1) WandFackel(X0 + 4 + 8 * i, -70.92f + s * 5.75f, H + 2.6f, s > 0 ? 0 : 180, 75); const float X = X0 + 7.5f + 5 * i; if (Z.FRand() < .7f) { T(TEXT("Mauer_Tisch"), X, -70.92f + s * 4.7f, H, 90 + R(-9, 9)); Steht(X, -70.92f + s * 4.7f, .9f, H); } }
		for (int32 i = 0; i < 7; ++i) { const float X = R(X0 + 2, X1 - 2), Y = i % 2 ? Y0 + 1.1f : Y1 - 1.1f; T(i % 3 ? TEXT("Mauer_Fass") : TEXT("Mauer_Kiste"), X, Y, H, R(0, 360)); Steht(X, Y, .5f, H); } S(TEXT("Banner"), Me(X1 - .5f, -72.92f, H + 5.6f), 270); S(TEXT("Banner"), Me(X1 - .5f, -68.92f, H + 5.6f), 270); Feuerschale(X1 - 2.2f, -75, H, 120, true); Feuerschale(X1 - 2.2f, -66.8f, H, 120, false);
	}

	// ---- Hinunter in den Hof ----
	Treppe(76.92f, -51.46f, -10, 3, -1); Weg(75.7f, -66, 78.1f, -63.2f, -4); Weg(75.7f, -52, 78.1f, -49, -10);
	{
		constexpr float X0 = 60.92f, X1 = 92.92f, Y0 = -51.46f, Y1 = -19.46f, H = -10; Platten(X0, Y0, X1, Y1, H); Weg(X0 + .9f, Y0 + .9f, X1 - .9f, Y1 - .9f, H);
		auto Haus = [&](float Ax, float Ay, float Bx, float By) { const FVector2D D(Bx - Ax, By - Ay); const float L = D.Size(); const int32 n = FMath::Max(1, FMath::RoundToInt(L / 4)); for (int32 i = 0; i < n; ++i) Kante(Z.FRand() < .4f ? TEXT("Mauer_Innen_Fenster") : TEXT("Mauer_Innen"), Ax + D.X * i / n, Ay + D.Y * i / n, Ax + D.X * (i + 1) / n, Ay + D.Y * (i + 1) / n, H); const FVector2D e = D / L; Dicht(Ax - e.Y * .3f, Ay + e.X * .3f, H, Bx + e.Y * 9, By - e.X * 9, H + 9); };
		Haus(X0, Y0, 74.5f, Y0); Haus(79.34f, Y0, X1, Y0); Haus(X1, Y0, X1, -39.46f); Haus(X1, -31.46f, X1, Y1); Haus(X1, Y1, 79.34f, Y1); Haus(74.5f, Y1, X0, Y1); Haus(X0, Y1, X0, Y0); Tor(X1, -35.46f, H, true);
		// Haeuser hinter den Hofwaenden
		T(TEXT("Mauer_Haus_A"), 56, -44, H - 1, 90); T(TEXT("Mauer_Haus_B"), 56.4f, -28, H - 1, 90); T(TEXT("Mauer_Haus_B"), 67, -56.4f, H - 1, 0); T(TEXT("Mauer_Haus_A"), 88, -56.6f, H - 1, 180); T(TEXT("Mauer_Haus_A"), 66.6f, -14.4f, H - 1, 0); T(TEXT("Mauer_Haus_B"), 87, -14.8f, H - 1, 180); T(TEXT("Mauer_Haus_B"), 97.6f, -45.6f, H - 1, 90);
		Kurtine(X0, Y0, X1, Y0, H, 2, false); Kurtine(X1, Y0, X1, Y1, H, 2, false); Kurtine(X1, Y1, X0, Y1, H, 2, false); Kurtine(X0, Y1, X0, Y0, H, 2, false);
		T(TEXT("Mauer_Leichenbaum"), 71.5f, -36, H, 0, FVector(1.35f)); Steht(71.5f, -36, .7f, H); for (int32 i = 0; i < 6; ++i) { const float a = i * 60 + 20; T(i % 2 ? TEXT("Mauer_Beter_A") : TEXT("Mauer_Beter_B"), 71.5f + FMath::Cos(FMath::DegreesToRadians(a)) * 2.6f, -36 + FMath::Sin(FMath::DegreesToRadians(a)) * 2.6f, H, a - 90); Steht(71.5f + FMath::Cos(FMath::DegreesToRadians(a)) * 2.6f, -36 + FMath::Sin(FMath::DegreesToRadians(a)) * 2.6f, .42f, H); }
		Feuerschale(82.5f, -33, H, 130, true); Feuerschale(64, -48.2f, H, 100, false); WandFackel(74.2f, Y0 + .3f, H + 2.6f, 180, 0); WandFackel(79.6f, Y0 + .3f, H + 2.6f, 180, 60); WandFackel(X1 - .5f, -38.9f, H + 2.6f, 270, 60); WandFackel(X1 - .5f, -32, H + 2.6f, 270, 0);
		struct FD { const TCHAR* N; float X, Y, G, r; }; for (const FD& d : { FD{ TEXT("Mauer_Kiste"), 90.6f, -21.6f, 20, .7f }, FD{ TEXT("Mauer_Kiste"), 89.1f, -21.2f, 70, .7f }, FD{ TEXT("Mauer_Fass"), 90.8f, -23.4f, 0, .5f }, FD{ TEXT("Mauer_Fass"), 62.6f, -21.4f, 0, .5f }, FD{ TEXT("Mauer_Fass"), 63.8f, -21, 40, .5f }, FD{ TEXT("Mauer_Tisch"), 86.6f, -47.6f, 10, 1.f }, FD{ TEXT("Mauer_Kiste"), 62.4f, -31, 5, .7f }, FD{ TEXT("Truemmer_2"), 65, -27, 50, .6f }, FD{ TEXT("Mauer_Strauch"), 69, -31.5f, 0, 0 }, FD{ TEXT("Mauer_Strauch"), 74.6f, -39.5f, 90, 0 }, FD{ TEXT("Mauer_Strauch"), 84.5f, -21.4f, 160, 0 } }) { T(d.N, d.X, d.Y, H, d.G); if (d.r > 0) Steht(d.X, d.Y, d.r, H); }
	}
	// Durchgang und abgelegene Terrasse des Mauerwaechters
	{
		constexpr float H = -10; Platten(92.92f, -39.46f, 100.92f, -31.46f, H); Weg(91.5f, -36.6f, 95, -34.3f, H); Weg(94, -38.3f, 101.5f, -32.6f, H); Bruest(nullptr, 92.92f, -39.46f, 100.92f, -39.46f, H); Bruest(nullptr, 100.92f, -31.46f, 92.92f, -31.46f, H); Kurtine(92.92f, -39.46f, 100.92f, -39.46f, H, 2, false); Kurtine(100.92f, -31.46f, 92.92f, -31.46f, H, 2, false);
		constexpr float X0 = 100.92f, X1 = 124.92f, Y0 = -47.46f, Y1 = -23.46f; Platten(X0, Y0, X1, Y1, H); Weg(X0 + 1.2f, Y0 + 1.2f, X1 - 1.1f, Y1 - 1.2f, H); Weg(100, -38.3f, 103, -32.6f, H); Bruest(nullptr, X0, Y0, X1, Y0, H); Bruest(TEXT("Mauer_Bruestung"), X1, Y0, X1, Y1, H); Bruest(nullptr, X1, Y1, X0, Y1, H); Bruest(nullptr, X0, Y1, X0, -31.46f, H); Bruest(nullptr, X0, -39.46f, X0, Y0, H);
		Kurtine(X0, Y0, X1, Y0, H, 2); Kurtine(X1, Y0, X1, Y1, H, 2); Kurtine(X1, Y1, X0, Y1, H, 2); Kurtine(X0, Y1, X0, Y0, H, 2, false); for (const float Y : { Y0 + 1.2f, Y1 - 1.2f }) { T(TEXT("Mauer_Tuermchen"), X1 - 1.2f, Y, H); Steht(X1 - 1.2f, Y, 1.6f, H); Turm(X1 - 1.2f, Y, 1.6f, H, H + 5.6f); }
		Feuerschale(103.2f, -45.2f, H, 110, true); Feuerschale(103.2f, -25.8f, H, 110, false); T(TEXT("Mauer_Leichenbaum"), 121.6f, -35.4f, H, 90, FVector(1.2f)); Steht(121.6f, -35.4f, .6f, H); for (int32 i = 0; i < 4; ++i) { T(TEXT("Mauer_Fahne"), X0 + 5 + i * 5, i % 2 ? Y0 + .9f : Y1 - .9f, H, i % 2 ? 0 : 180); T(i % 2 ? TEXT("Knochenhaufen") : TEXT("Bruchschwert"), R(104, 120), R(-45, -26), H + .02f, R(0, 360)); }
	}

	// ---- Hinauf auf die rechte Mauer, zurueck zur Plattform ----
	Treppe(76.92f, -19.46f, -10, 3, 1); Weg(75.7f, -22, 78.1f, -18.8f, -10); Weg(75.7f, -8.4f, 78.1f, -5.8f, -4);
	{
		constexpr float X0 = 70, X1 = 82, Y0 = -7.46f, Y1 = 24.54f, H = -4; Platten(X0, Y0, X1, Y1, H); Weg(X0 + 1.2f, Y0 + 1, X1 - 1.2f, Y1 - 1.2f, H); Bruest(nullptr, X0, Y0, 74.6f, Y0, H); Bruest(nullptr, 79.3f, Y0, X1, Y0, H); Bruest(nullptr, X1, Y0, X1, 4, H); Bruest(nullptr, X1, 12, X1, Y1, H); Bruest(nullptr, X1, Y1, X0, Y1, H); Bruest(nullptr, X0, 15.46f, X0, Y0, H); Bruest(nullptr, X0, Y1, X0, 23.46f, H);
		Kurtine(X0, Y0, X1, Y0, H); Kurtine(X1, Y0, X1, Y1, H); Kurtine(X1, Y1, X0, Y1, H); Kurtine(X0, Y1, X0, Y0, H); Tor(X1, 8, H, true); for (int32 s = -1; s <= 1; s += 2) BurgTuer.Add(Einzeln(TEXT("Mauer_Tuer"), Me(X1, 8 + s * 1.7f, H), s < 0 ? 90 : -90)); Dicht(X1 - .3f, 6.3f, H, X1 + .3f, 9.7f, H + 4.2f); DBurg = MDicht.Num() - 1; KBurg = Sperr(X1 - .3f, 6.3f, X1 + .3f, 9.7f, H); // das Tor zur Burg, dahinter der Weg zum Glockenturm
		Platten(X1, 4, X1 + 28, 12, H); Bruest(nullptr, X1, 4, X1 + 28, 4, H); Bruest(nullptr, X1 + 28, 12, X1, 12, H); Kurtine(X1, 4, X1 + 28, 4, H); Kurtine(X1 + 28, 12, X1, 12, H);
		WandFackel(X1 - .55f, 5.3f, H + 2.6f, 270, 60); WandFackel(X1 - .55f, 10.7f, H + 2.6f, 270, 0); T(TEXT("Mauer_Spitzturm"), 87.2f, 30, H, 45); T(TEXT("Mauer_Spitzturm"), 87.2f, 30, H - 9); Turm(87.2f, 30, 5, -18, 18); T(TEXT("Mauer_Fahne"), 80.9f, -4, H, 90); T(TEXT("Mauer_Fahne"), 80.9f, 20, H, 90); T(TEXT("Mauer_Leichenbaum"), 72, 21.8f, H, 60); Steht(72, 21.8f, .5f, H); Feuerschale(79.5f, 22.3f, H, 100, true);
		T(TEXT("Mauer_Kiste"), 71.8f, 6, H, 14); Steht(71.8f, 6, .7f, H); T(TEXT("Mauer_Fass"), 71.7f, 7.6f, H); Steht(71.7f, 7.6f, .5f, H);
	}
	Platten(10, 15.46f, 70, 23.46f, -4); Weg(11.2f, 16.6f, 71.5f, 22.3f, -4); Bruest(nullptr, 18, 15.46f, 70, 15.46f, -4); Bruest(nullptr, 70, 23.46f, 10, 23.46f, -4); Bruest(nullptr, 10, 23.46f, 10, 15.46f, -4); Kurtine(10, 15.46f, 70, 15.46f, -4); Kurtine(70, 23.46f, 10, 23.46f, -4); Kurtine(10, 23.46f, 10, 15.46f, -4);
	Treppe(14, 15.46f, -4, 2, -1); Weg(12.8f, 15, 15.2f, 17.2f, -4); Weg(12.8f, 5, 15.2f, 7.6f, 0); for (const float X : { 10.8f, 17.2f }) { T(TEXT("Mauer_Tuermchen"), X, 15.8f, -4); Steht(X, 15.8f, 1.45f, -4); Turm(X, 15.8f, 1.6f, -4, 1.6f); }
	Tor(34, 19.46f, -4, true); MGitter = Einzeln(TEXT("Mauer_Gitter"), Me(34, 19.46f, -4), 90); MGitterKasten = Sperr(33.7f, 17.7f, 34.3f, 21.2f, -4); T(TEXT("Mauer_Turm"), 34, 27.9f, -4, 10); T(TEXT("Mauer_Turm"), 34, 27.9f, -13); Turm(34, 27.9f, 4.4f, -18, 4); T(TEXT("Mauer_Turm"), 5, 27, -4); T(TEXT("Mauer_Turm"), 5, 27, -13); WandFackel(34.55f, 16.8f, -1.4f, 90, 60); WandFackel(33.45f, 22.1f, -1.4f, -90, 60);
	T(TEXT("Mauer_Planken"), 48, 19.6f, -4, 5); T(TEXT("Mauer_Planken"), 24, 19.2f, -4, -3); for (int32 i = 0; i < 6; ++i) { const float X = 41 + i * 4.6f, s = i % 2 ? 1 : -1; T(i % 2 ? TEXT("Mauer_Beter_A") : TEXT("Mauer_Beter_B"), X, 19.46f + s * 2.6f, -4, s < 0 ? 180 : 0); Steht(X, 19.46f + s * 2.6f, .42f, -4); } T(TEXT("Mauer_Leichenbaum"), 27, 21.8f, -4, 0, FVector(.9f)); Steht(27, 21.8f, .5f, -4);

	// ---- Landschaft: Grund, Stadt, Ringmauer, Dom und Burg ----
	{ UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(this); C->SetMobility(EComponentMobility::Static); C->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"))); C->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/WR/Welt/Mat/MI_MauerGrund.MI_MauerGrund"))); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetupAttachment(RootComponent); C->RegisterComponent(); Halten.Add(C); C->AddInstance(FTransform(FQuat::Identity, Me(300, 0, -34.5f), FVector(2000, 2000, 10)), true); C->AddInstance(FTransform(FQuat::Identity, Me(76.92f, -35.46f, -14.4f), FVector(30, 31, 8)), true); }
	T(TEXT("Mauer_Burg"), 520, 30, -22); T(TEXT("Mauer_Dom"), 330, -250, -8, 32); for (int32 i = 0; i < 7; ++i) T(TEXT("Mauer_Ringmauer"), 236 + 20 * FMath::Abs(i - 3), -180 + i * 60, -30, 90 + (i - 3) * -9.f); for (const FVector4f& f : { FVector4f(250, 150, -28, 1), FVector4f(300, 260, -28, 1.2f), FVector4f(196, 95, -30, .8f), FVector4f(190, -120, -30, .8f), FVector4f(360, 170, -26, 1.1f), FVector4f(280, -90, -28, .9f), FVector4f(120, 210, -30, 1), FVector4f(130, -190, -30, 1) }) T(TEXT("Mauer_Fernturm"), f.X, f.Y, f.Z, R(0, 360), FVector(f.W));
	// Die Stadt steht auf Huegeln, die man nur an den Hoehen der Haeuser sieht: Unterbauten tragen sie, der Nebel verdeckt den Grund. Am begehbaren Teil bleiben die Huegel flach, damit der Blick frei ist
	FRandomStream Zh(97); auto Huegel = [&Zh](float X, float Y) { const float d = FVector2D(FMath::Max3(-22 - X, X - 134, 0.f), FMath::Max3(-98 - Y, Y - 44, 0.f)).Size(), h = -22 + 9 * FMath::Sin(X * .021f + .8f) * FMath::Cos(Y * .017f - .4f) + 6 * FMath::Sin(X * .047f - Y * .038f + 2.1f) + Zh.FRandRange(-3.5f, 3.5f) + FMath::Max(0.f, X - 180) * .045f; return FMath::Lerp(FMath::Clamp(h, -32.f, -24.5f), h, FMath::SmoothStep(6.f, 55.f, d)); };
	TArray<FVector2D> Steht_; auto Sockel = [&](bool bA, float X, float Y, float H, float G, float g) { T(bA ? TEXT("Mauer_Haus_Sockel_A") : TEXT("Mauer_Haus_Sockel_B"), X, Y, H - 30, G, FVector(g, g, 1)); Steht_.Add(FVector2D(X, Y)); };
	for (int32 i = 0; i < 330; ++i)
	{
		const float X = R(-90, 420), Y = R(-280, 280); if (X > -22 && X < 134 && Y > -98 && Y < 44) continue; if (FMath::Square((X - 520) / 120) + FMath::Square((Y - 30) / 180) < 1.1f) continue; const float g = R(.9f, 1.35f), hAlt = R(0, 4), w = int32(R(0, 4)) * 90 + R(-12, 12), k = R(.9f, 1.3f); const bool bA = Z.FRand() < .5f; if (X > 88 && X < 162 && Y > -10 && Y < 172) continue; /* hier steht der Glockenturm */ static const TCHAR* const Haus[2][3] = { { TEXT("Mauer_Haus_B"), TEXT("Mauer_Haus_B2"), TEXT("Mauer_Haus_B3") }, { TEXT("Mauer_Haus_A"), TEXT("Mauer_Haus_A2"), TEXT("Mauer_Haus_A3") } }; (void)hAlt; const float h = Huegel(X, Y); Sockel(bA, X, Y, h, w, g); T(Haus[bA][i % 3], X, Y, h, w, FVector(g, g, g * k)); // die Ausfuehrung haengt nur an der Nummer, die Lage bleibt
	}
	// Luecken und aeussere Viertel: dort war die Ebene leer
	for (int32 i = 0; i < 620; ++i)
	{
		auto Q = [&Zh](float A, float B) { return Zh.FRandRange(A, B); }; const float X = Q(-330, 430), Y = Q(-470, 470); bool bInnen = (X > -34 && X < 146 && Y > -112 && Y < 58) || (X > 78 && X < 172 && Y > -20 && Y < 182) || FMath::Square((X - 520) / 125) + FMath::Square((Y - 30) / 185) < 1.1f || FMath::Square((X - 318) / 60) + FMath::Square((Y + 250) / 90) < 1;
		for (const FVector2D& P : Steht_) bInnen |= FVector2D::DistSquared(P, FVector2D(X, Y)) < 17.5f * 17.5f; /* nur in die Luecken */ const float g = Q(.95f, 1.4f), w = int32(Q(0, 4)) * 90 + Q(-12, 12), k = Q(.9f, 1.4f); const int32 a = int32(Q(0, 2.99f)); const bool bA = Q(0, 1) < .6f; if (bInnen) continue;
		static const TCHAR* const Haus[2][3] = { { TEXT("Mauer_Haus_B"), TEXT("Mauer_Haus_B2"), TEXT("Mauer_Haus_B3") }, { TEXT("Mauer_Haus_A"), TEXT("Mauer_Haus_A2"), TEXT("Mauer_Haus_A3") } }; const float h = Huegel(X, Y) + 2; if (i % 9 == 0) T(TEXT("Mauer_Fernturm"), X, Y, h - 8, w, FVector(Q(.8f, 1.1f))); else { Sockel(bA, X, Y, h, w, g); T(Haus[bA][a], X, Y, h, w, FVector(g, g, g * k)); }
	}
	UE_LOG(LogTemp, Display, TEXT("Stadt: %d Haeuser"), Steht_.Num());
	Nebelmeer = NewObject<UStaticMeshComponent>(this); Nebelmeer->SetMobility(EComponentMobility::Movable); Nebelmeer->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"))); Nebelmeer->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/WR/Welt/Mat/M_Nebelmeer.M_Nebelmeer"))); Nebelmeer->SetCollisionEnabled(ECollisionEnabled::NoCollision); Nebelmeer->SetCastShadow(false); Nebelmeer->bAffectDistanceFieldLighting = false; Nebelmeer->SetTranslucentSortPriority(-10); Nebelmeer->SetupAttachment(RootComponent); Nebelmeer->SetWorldLocation(Me(300, 0, -18.5f)); Nebelmeer->SetWorldScale3D(FVector(6000, 6000, 1)); Nebelmeer->SetVisibility(false); Nebelmeer->RegisterComponent();
	for (int32 i = 0; i < 60; ++i) { const float X = R(-60, 200), Y = R(-170, 150); if ((X > -16 && X < 128 && Y > -92 && Y < 38) || (X > 88 && X < 156 && Y > 0)) continue; T(TEXT("Baum"), X, Y, -30, R(0, 360), FVector(R(1.4f, 2.6f))); }
	for (int32 i = 0; i < 26; ++i) { static const float L[][5] = { { 10.6f, -62, 17.4f, -17, -4 }, { -12.5f, -74, 6, -68, -4 }, { 22, -74, 69, -68, -4 }, { 62, -50, 92, -21, -10 }, { 102, -46, 123, -25, -10 }, { 71, -6, 81, 23, -4 }, { 20, 16.4f, 69, 22.6f, -4 } }; const float* l = L[i % 7]; const bool bX = Z.FRand() < .5f; const float X = i % 7 == 0 ? (bX ? l[0] : l[2]) + R(0, .5f) : R(l[0], l[2]), Y = i % 7 == 0 ? R(l[1], l[3]) : (bX ? l[1] : l[3]); T(TEXT("Mauer_Strauch"), X, Y, l[4], R(0, 360), FVector(R(.7f, 1.3f))); }
	BaueTurm();

	for (int32 i = 0; i < 2; ++i) { UDirectionalLightComponent* F = NewObject<UDirectionalLightComponent>(this); F->SetMobility(EComponentMobility::Movable); F->SetupAttachment(RootComponent); F->SetCastShadows(false); F->SetVolumetricScatteringIntensity(0); F->SetSpecularScale(.25f); F->SetLightColor(FLinearColor(.80f, .80f, .72f)); F->SetWorldRotation((i ? FVector(.68, .34, -.62) : FVector(-.42, -.38, -.82)).Rotation()); F->SetIntensity(0); F->SetVisibility(false); F->RegisterComponent(); Fuell[i] = F; } // von beiden Seiten, sonst bleiben die Flaechen im Gegenlicht schwarz
	HimmelMauer = UMaterialInstanceDynamic::Create(LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/WR/Welt/Mat/M_HimmelMauer.M_HimmelMauer")), this); HimmelMauer->SetVectorParameterValue(TEXT("Sonne"), FLinearColor(Sonne.X, Sonne.Y, Sonne.Z, 0));
}

/** Schaltet zwischen der Mauer und allen uebrigen Orten um: Himmelskugel, Nebel in Sonnenrichtung, Schattenweite */
void AWRWelt::SetzeMauer(bool b)
{
	SetzeTraum(false); if (bMauer == b) return; bMauer = b; if (!b) bArena = false; for (UDirectionalLightComponent* F : Fuell) F->SetLightColor(FLinearColor(.80f, .80f, .72f)); if (Nebelmeer) Nebelmeer->SetVisibility(b); for (UDirectionalLightComponent* F : Fuell) F->SetVisibility(b); Himmel->SetWorldLocation(b ? Mauer + FVector(25000, 0, 0) : FVector(6000, 0, 0)); Himmel->SetMaterial(0, b ? HimmelMauer : HimmelMat); Mond->SetDynamicShadowDistanceMovableLight(b ? 26000 : 12000);
	Himmelslicht->SetWorldLocation(b ? Mauer + FVector(3000, 0, 1500) : FVector::ZeroVector); Dunst->SetWorldLocation(b ? Mauer + FVector(0, 0, -2400) : FVector::ZeroVector); Dunst->SetFogHeightFalloff(b ? .035f : .25f); Dunst->SetSecondFogHeightFalloff(b ? .5f : 2.2f); Dunst->SetSecondFogHeightOffset(b ? 0 : -20); Dunst->SetDirectionalInscatteringColor(b ? FLinearColor(.34f, .24f, .11f) : FLinearColor::Black); Dunst->SetDirectionalInscatteringExponent(b ? 5 : 4); Dunst->SetFogMaxOpacity(b ? .82f : 1); Dunst->SetStartDistance(b ? 1800 : 0); Mond->ContactShadowLength = b ? .02f : 0; Mond->MarkRenderStateDirty(); Dunst->SetDirectionalInscatteringStartDistance(b ? 4000 : 10000); Himmelslicht->SetLowerHemisphereColor(b ? FLinearColor(.10f, .085f, .055f) : FLinearColor(.004f, .005f, .008f));
}
void AWRWelt::MauerLuft()
{
	HimmelMauer->SetScalarParameterValue(TEXT("Hell"), .46f); Himmelslicht->SetIntensity(3.f); Mond->SetWorldRotation((-Sonne).Rotation()); Mond->SetIntensity(6.0f); Mond->SetLightColor(FLinearColor(1, .84f, .62f)); Mond->SetVolumetricScatteringIntensity(1.2f);
	Dunst->SetFogDensity(.017f); Dunst->SetSecondFogDensity(.035f); Dunst->SetFogInscatteringColor(FLinearColor(.31f, .256f, .163f));
	// in Startraum und Halle kommt kaum Himmelslicht an
	if (const APlayerController* P = GetWorld()->GetFirstPlayerController(); P && P->PlayerCameraManager) { const FVector L = (P->PlayerCameraManager->GetCameraLocation() - Mauer) / 100; const bool bDrin = (L.Size2D() < 6.2 && L.Z > -1 && L.Z < 9) || (L.X > 84.6 && L.X < 108.4 && L.Y > -77 && L.Y < -65 && L.Z > -5 && L.Z < 3) || ImTurm(P->PlayerCameraManager->GetCameraLocation()); FuellMass = FMath::FInterpTo(FuellMass, bDrin ? .05f : 1.f, GetWorld()->GetDeltaSeconds(), 3); }
	Fuell[0]->SetIntensity(1.6f * FuellMass); Fuell[1]->SetIntensity(1.7f * FuellMass);
	// Tuer im Startraum: MauerTuer 0 zu bis 1 offen. Fallgitter: MauerGitter 0 zu bis 1 oben
	for (int32 i = 0; i < 2; ++i) MTuer[i]->SetRelativeRotation(FRotator(0, (i ? -90 : 90) + (i ? 1 : -1) * 86 * MauerTuer, 0)); MKasten[MTuerKasten].H = MauerTuer > .6f ? 1e6f : 0; MGitter->SetRelativeLocation(Me(34, 19.46f, -4 + 3.9f * MauerGitter)); MKasten[MGitterKasten].H = MauerGitter > .7f ? 1e6f : -400; RaumLicht->SetIntensity(20 * AscheGlimmen); TurmSchritt(GetWorld()->GetDeltaSeconds());
	if (bArena) ArenaLuft();
}

// ---------------------------------------------------------------- Boden, Hindernisse, Kamera
static float FeldHoehe(const FVector2D& Von, const FVector2D& Bis, float Z0, float Z1, const FVector2D& P) { return FMath::Abs(Bis.Y - Von.Y) < 1 ? Z0 : FMath::Lerp(Z0, Z1, FMath::Clamp(float((P.Y - Von.Y) / (Bis.Y - Von.Y)), 0.f, 1.f)); }
/** Das Aschebecken ist rund und gestuft */
static float Becken(const FVector2D& P) { const float r = P.Size(); return r < 155 ? 59 : r < 198 ? 64 : r < 255 ? 30 : 0; }
float AWRWelt::BodenMauer(const FVector& P) const
{
	const FVector2D L(P.X - Mauer.X, P.Y - Mauer.Y); const float Z = P.Z - Mauer.Z; float B = -1e6f, Nah = 1e9f, Ers = Z;
	for (const FBoden& F : MBoden)
	{
		float h, d; if (F.Art == 2) { h = F.Z0; d = FMath::Max(0.f, float(FVector2D::Distance(L, F.Von)) - float(F.Bis.X)); } else { h = F.Art == 1 ? FeldHoehe(F.Von, F.Bis, F.Z0, F.Z1, L) : F.Z0; const FVector2D N(FMath::Clamp(L.X, F.Von.X, F.Bis.X), FMath::Clamp(L.Y, FMath::Min(F.Von.Y, F.Bis.Y), FMath::Max(F.Von.Y, F.Bis.Y))); d = FVector2D::Distance(L, N); }
		if (h > Z + 80 || h < Z - 200) continue; if (d < 2) B = FMath::Max(B, h); else if (d < Nah) { Nah = d; Ers = h; }
	}
	if (B < -1e5f) B = Ers; if (L.SizeSquared() < FMath::Square(260.)) B = FMath::Max(B, Becken(L)); return Mauer.Z + B;
}
/** P.Z ist die Hoehe des Bodens unter den Fuessen. Wer die begehbaren Flaechen verlaesst, wird auf ihren Rand zurueckgesetzt. */
FVector AWRWelt::RausMauer(FVector P, float R, bool* bT) const
{
	const FVector A = P; FVector2D L(P.X - Mauer.X, P.Y - Mauer.Y); const float Z = P.Z - Mauer.Z;
	for (int32 k = 0; k < 3; ++k)
	{
		for (const FKreis& K : MKreise) { if (FMath::Abs(K.H - Z) > 220) continue; const FVector2D d = L - K.M; const double l = d.Size(), m = K.R + R; if (l < m) L = K.M + (l > .1 ? d / l : FVector2D(-1, 0)) * m; }
		for (const FKasten& K : MKasten)
		{
			if (FMath::Abs(K.H - Z) > 220) continue; const FVector2D N(FMath::Clamp(L.X, K.Von.X, K.Bis.X), FMath::Clamp(L.Y, K.Von.Y, K.Bis.Y)), d = L - N; const double l = d.Size();
			if (l > .01) { if (l < R) L = N + d / l * R; } else { const double a[4] = { L.X - K.Von.X, K.Bis.X - L.X, L.Y - K.Von.Y, K.Bis.Y - L.Y }; int32 m = 0; for (int32 i = 1; i < 4; ++i) if (a[i] < a[m]) m = i; if (m == 0) L.X = K.Von.X - R; else if (m == 1) L.X = K.Bis.X + R; else if (m == 2) L.Y = K.Von.Y - R; else L.Y = K.Bis.Y + R; }
		}
		double Best = 1e18; FVector2D Neu = L;
		for (const FBoden& F : MBoden)
		{
			FVector2D N; if (F.Art == 2) { const FVector2D d = L - F.Von; const double l = d.Size(); N = l > F.Bis.X ? F.Von + d / l * F.Bis.X : L; } else N = FVector2D(FMath::Clamp(L.X, F.Von.X, F.Bis.X), FMath::Clamp(L.Y, FMath::Min(F.Von.Y, F.Bis.Y), FMath::Max(F.Von.Y, F.Bis.Y)));
			const float h = F.Art == 1 ? FeldHoehe(F.Von, F.Bis, F.Z0, F.Z1, N) : F.Z0; if (FMath::Abs(h - Z) > 85) continue; const double d = FVector2D::DistSquared(L, N); if (d < Best) { Best = d; Neu = N; } if (d < .01) break;
		}
		L = Neu;
	}
	P.X = Mauer.X + L.X; P.Y = Mauer.Y + L.Y; if (bT) *bT = FVector::DistSquared2D(A, P) > .01; return P;
}
float AWRWelt::SichtMauer(const FVector& A, const FVector& B) const
{
	const FVector a = A - Mauer, d = B - A; const int32 N = FMath::Clamp(int32(d.Size() / 14), 8, 160); TArray<const FBox*, TInlineAllocator<64>> K; const FBox U = FBox(TArray<FVector>{ a, a + d }).ExpandBy(20); for (const FBox& b : MDicht) if (b.Intersect(U)) K.Add(&b);
	TArray<const FSaeule*, TInlineAllocator<16>> C; for (const FSaeule& s : MRund) if (FVector2D(U.GetCenter()).Equals(s.M, U.GetExtent().Size2D() + s.R + 40)) C.Add(&s);
	for (int32 i = 1; i <= N; ++i)
	{
		const FVector Q = a + d * (double(i) / N); const FVector2D q(Q); bool bZu = false; for (const FBox* b : K) if (b->ExpandBy(12).IsInside(Q)) { bZu = true; break; }
		if (!bZu) for (const FSaeule* s : C) if (Q.Z > s->Z0 && Q.Z < s->Z1 && FVector2D::DistSquared(q, s->M) < FMath::Square(s->R + 12)) { bZu = true; break; }
		if (bArena && Q.Z < 190 && FVector2D::DistSquared(q, FVector2D(OsricOrt - Mauer)) > FMath::Square(1660.)) bZu = true;
		const float r = q.Size(); if (r < 660 && Q.Z > -100 && Q.Z < 700) { const bool bLoch = Q.X > 0 && FMath::Abs(Q.Y) < 150 && Q.Z < 380; if ((r > 512 && !bLoch) || Q.Z > 560 || (r < 200 && Q.Z < 74)) bZu = true; if (r > 560 && r < 625 && bLoch && MauerTuer < .5f) bZu = true; }
		if (!bZu && Q.Z < 3400) for (const FBoden& F : MBoden) { if (F.Art == 2 ? FVector2D::DistSquared(q, F.Von) > FMath::Square(F.Bis.X + 110) : q.X < F.Von.X - 110 || q.X > F.Bis.X + 110 || q.Y < FMath::Min(F.Von.Y, F.Bis.Y) - (F.Art ? 0 : 110) || q.Y > FMath::Max(F.Von.Y, F.Bis.Y) + (F.Art ? 0 : 110)) continue; const float h = F.Art == 1 ? FeldHoehe(F.Von, F.Bis, F.Z0, F.Z1, q) : F.Z0; if (Q.Z < h + 16 && Q.Z > h - 160) { bZu = true; break; } }
		if (bZu) return FMath::Max(.04f, (i - 1.3f) / N);
	}
	return 1;
}
