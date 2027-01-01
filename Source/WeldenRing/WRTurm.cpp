// Astraler Glockenturm hinter dem Burgtor: Vorplatz, Freitreppe, Turm und die Halle von Lady Gwen mit der grossen Uhr. Alle Angaben in Metern, gemessen ab WR::Mauer.
#include "WRWelt.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"

using namespace WR;
static FVector Me(float X, float Y, float Z = 0) { return Mauer + FVector(X, Y, Z) * 100; }
static constexpr float TX = 118, TY = 88, TH = 20; // Mitte der Schwelle, Hoehe des Hallenbodens
static const FVector Uhr = FVector(TX, 132.2f, TH + 4.9f);

void AWRWelt::BaueTurm()
{
	const FLinearColor Kerze(1, .52f, .22f), Fahl(.80f, .84f, .62f); FRandomStream Z(77);
	auto T = [this](const TCHAR* N, float X, float Y, float H, float G = 0, const FVector& Gr = FVector::OneVector) { S(N, Me(X, Y, H), G, Gr); };
	auto Weg = [this](float X0, float Y0, float X1, float Y1, float H) { MBoden.Add({ FVector2D(X0, Y0) * 100, FVector2D(X1, Y1) * 100, H * 100, H * 100, 0 }); };
	auto Rampe = [this](float X0, float X1, float Yu, float Yo, float Hu, float Ho) { MBoden.Add({ FVector2D(X0, Yu) * 100, FVector2D(X1, Yo) * 100, Hu * 100, Ho * 100, 1 }); };
	auto Dicht = [this](float X0, float Y0, float Z0, float X1, float Y1, float Z1) { MDicht.Add(FBox(FVector(X0, Y0, Z0) * 100, FVector(X1, Y1, Z1) * 100)); return MDicht.Num() - 1; };
	auto Sperr = [this](float X0, float Y0, float X1, float Y1, float H) { MKasten.Add({ FVector2D(X0, Y0) * 100, FVector2D(X1, Y1) * 100, H * 100 }); return MKasten.Num() - 1; };
	auto Steht = [this](float X, float Y, float r, float H) { MKreise.Add({ FVector2D(X, Y) * 100, r * 100, H * 100 }); };
	// Stuecke von A nach B, die Aussenseite liegt links der Laufrichtung
	auto Reihe = [&](const TCHAR* N, float X0, float Y0, float X1, float Y1, float H, float Stueck = 4) { const FVector2D D(X1 - X0, Y1 - Y0); const float L = D.Size(), G = FMath::RadiansToDegrees(FMath::Atan2(D.Y, D.X)); const int32 n = FMath::Max(1, FMath::RoundToInt(L / Stueck)); for (int32 i = 0; i < n; ++i) T(N, X0 + D.X * i / n, Y0 + D.Y * i / n, H, G, FVector(L / n / 4, 1, 1)); };
	auto Mauerwerk = [&](float X0, float Y0, float X1, float Y1, float H, float Stueck = 4) { for (float h = H; h > -29; h -= 8) Reihe(TEXT("Mauer_Wand"), X0, Y0, X1, Y1, h, Stueck); };
	auto Platten = [&](float X0, float Y0, float X1, float Y1, float H) { for (float X = X0; X < X1 - 1; X += 4) for (float Y = Y0; Y < Y1 - 1; Y += 4) { const bool d = Z.FRand() < .5f; T(Z.FRand() < .6f ? TEXT("Mauer_Boden_A") : TEXT("Mauer_Boden_B"), d ? X + 4 : X, Y + 2, H, d ? 180 : 0); } };
	auto Bruest = [&](float X0, float Y0, float X1, float Y1, float H) { Reihe(TEXT("Turm_Gelaender"), X0, Y0, X1, Y1, H); Dicht(FMath::Min(X0, X1) - .2f, FMath::Min(Y0, Y1) - .2f, H - 1, FMath::Max(X0, X1) + .2f, FMath::Max(Y0, Y1) + .2f, H + 1.1f); };
	auto Laterne = [&](float X, float Y, float H, float Cd) { T(TEXT("Turm_Laterne"), X, Y, H); for (int32 i = 0; i < 3; ++i) Flamme(Me(X - .08f + .08f * i, Y - .05f * (i % 2 ? -1 : 1), H + 1.8f + .06f * i), 9, true); if (Cd > 0) Fackeln.Add({ Licht(Me(X, Y, H + 2.0f), Kerze, Cd, 900, false, 10), Cd, Z.FRand() * 40, false, Me(X, Y, H) }); Steht(X, Y, .34f, H); };
	auto Schale = [&](float X, float Y, float H, float Cd) { const FVector O = Me(X, Y, H); S(TEXT("Feuerschale"), O); Flamme(O + FVector(0, 0, 168), 115, false); Fackeln.Add({ Licht(O + FVector(0, 0, 240), FLinearColor(1, .47f, .17f), Cd, 1500, true, 14), Cd, Z.FRand() * 40, false, O }); Feuer.Add(O + FVector(0, 0, 170)); Steht(X, Y, .48f, H); };

	// ---- Bruecke hinter dem Tor und Vorplatz ----
	Weg(80.4f, 6.7f, 84, 9.3f, -4); Weg(82.8f, 5.0f, 111, 11.0f, -4); Weg(109, 5.0f, 113, 11.0f, -4); Weg(110.8f, .8f, 125.2f, 15.2f, -4); Weg(114.7f, 14, 121.3f, 16.1f, -4);
	Platten(110, 0, 126, 16, -4); Bruest(110, 0, 126, 0, -4); Bruest(126, 0, 126, 16, -4); Bruest(126, 16, 122, 16, -4); Bruest(114, 16, 110, 16, -4); Bruest(110, 16, 110, 12, -4); Bruest(110, 4, 110, 0, -4);
	Mauerwerk(110, 0, 126, 0, -4); Mauerwerk(126, 0, 126, 16, -4); Mauerwerk(126, 16, 110, 16, -4); Mauerwerk(110, 16, 110, 0, -4);
	Schale(111.6f, 1.6f, -4, 100); Schale(124.4f, 1.6f, -4, 90); T(TEXT("Statue_Trauernde"), 124.6f, 14.2f, -4, -45, FVector(1.2f)); Steht(124.6f, 14.2f, .7f, -4); T(TEXT("Statue_Trauernde"), 111.4f, 14.2f, -4, 45, FVector(1.2f)); Steht(111.4f, 14.2f, .7f, -4);
	for (int32 i = 0; i < 4; ++i) { const float X = 88 + i * 6, s = i % 2 ? 1 : -1; T(i % 3 ? TEXT("Mauer_Beter_A") : TEXT("Mauer_Beter_B"), X, 8 + s * 2.7f, -4, s < 0 ? 180 : 0); Steht(X, 8 + s * 2.7f, .42f, -4); }

	// ---- Freitreppe: drei Laeufe, dazwischen Absaetze mit Laternen und Trauernden ----
	auto Stufen = [&](float Y0, float H)
	{
		for (int32 i = 0; i < 4; ++i)
		{
			const float y = Y0 + 4 * i, h = H + 2 * i; T(TEXT("Turm_Treppe"), TX, y, h, 90); for (int32 s = -1; s <= 1; s += 2) T(TEXT("Turm_GelaenderS"), TX + s * 3.75f, y, h, 90);
			for (int32 k = 0; k < 2; ++k) { const float a = y + 2 * k, w = h + k + .2f; Mauerwerk(TX + 4, a, TX + 4, a + 2, w, 2); Mauerwerk(TX - 4, a + 2, TX - 4, a, w, 2); }
			for (int32 s = -1; s <= 1; s += 2) Dicht(TX + s * 3.75f - .25f, y, h - 2, TX + s * 3.75f + .25f, y + 4, h + 2.2f);
		}
		Rampe(TX - 3.3f, TX + 3.3f, Y0, Y0 + 16, H, H + 8);
	};
	auto Absatz = [&](float Y0, float Y1, float H, bool bStatue)
	{
		Platten(TX - 4, Y0, TX + 4, Y1, H); Weg(TX - 3.3f, Y0 - .1f, TX + 3.3f, Y1 + .1f, H); Bruest(TX + 3.75f, Y0, TX + 3.75f, Y1, H); Bruest(TX - 3.75f, Y1, TX - 3.75f, Y0, H); Mauerwerk(TX + 4, Y0, TX + 4, Y1, H - .02f); Mauerwerk(TX - 4, Y1, TX - 4, Y0, H - .02f);
		if (bStatue) for (int32 s = -1; s <= 1; s += 2) { Laterne(TX + s * 3.1f, Y0 + .7f, H, s > 0 ? 34 : 0); T(TEXT("Statue_Trauernde"), TX + s * 5.0f, (Y0 + Y1) / 2, H - .4f, s * -90, FVector(1.5f)); T(TEXT("Mauer_Tuermchen"), TX + s * 5.2f, (Y0 + Y1) / 2, H - 6.6f); }
	};
	Stufen(16, -4); Absatz(32, 36, 4, true); Stufen(36, 4); Absatz(52, 56, 12, true); Stufen(56, 12); Absatz(72, 88, 20, false);
	for (int32 s = -1; s <= 1; s += 2) { Laterne(TX + s * 3.2f, 73, TH, 40); Laterne(TX + s * 3.2f, 85.8f, TH, 40); T(TEXT("Statue_Trauernde"), TX + s * 3.0f, 80, TH, s * -90, FVector(1.35f)); Steht(TX + s * 3.0f, 80, .62f, TH); }
	{ const FVector O = MauerAltar[2], Q = (O - Mauer) / 100; Leuchtfeuer(O, 60, 26, 800); Steht(Q.X, Q.Y, .62f, TH); }

	// ---- Turm von aussen ----
	T(TEXT("Turm_Fassade"), TX, TY, TH); T(TEXT("Turm_Schaft"), TX, TY, TH); T(TEXT("Turm_Dachaussen"), TX, 81, TH, 0, FVector(1, 1.42f, 1));
	T(TEXT("Turm_Seite"), 133, 88, TH, 90, FVector(1.26f, 1, 1)); T(TEXT("Turm_Seite"), 103, 146, TH, -90, FVector(1.26f, 1, 1)); T(TEXT("Turm_Seite"), 133, 146, TH, 180, FVector(30 / 46.f, 1, 1));
	for (const float Y : { 101.f, 117.f, 133.f }) for (const float H : { 44.f, 24.f, 12.f }) { T(TEXT("Turm_Bogen"), 133, Y, H, 90); T(TEXT("Turm_Bogen"), 103, Y, H, -90); }
	Mauerwerk(103, 88, 133, 88, -8); Mauerwerk(133, 88, 133, 146, -8); Mauerwerk(133, 146, 103, 146, -8); Mauerwerk(103, 146, 103, 88, -8);
	Dicht(103, 87.2f, -8, 115.4f, 90.1f, 66); Dicht(120.6f, 87.2f, -8, 133, 90.1f, 66); Dicht(115.4f, 87.2f, 28.2f, 120.6f, 90.1f, 66); Dicht(103, 90, 0, 105.1f, 146, 48); Dicht(130.9f, 90, 0, 133, 146, 48);
	Licht(Me(TX, 82, TH + 7), Fahl, 30, 1600, false, 60); // Schein der Fensterrose auf dem Vorplatz

	// ---- Prachttuer ----
	Weg(116.1f, 86, 119.9f, 92, TH); T(TEXT("Turm_Schwelle"), TX, 90, TH); for (int32 i = 0; i < 2; ++i) TurmTuer.Add(Einzeln(TEXT("Turm_Fluegel"), Me(i ? 120.6f : 115.4f, 89.6f, TH), i ? 180 : 0)); KTurm = Sperr(115.4f, 89.3f, 120.6f, 89.9f, TH); DTurm = Dicht(115.4f, 89.4f, TH, 120.6f, 89.8f, TH + 8.6f);

	// ---- Halle ----
	for (int32 j = 0; j < 7; ++j) { const float Y = 90 + 6 * j; T(TEXT("Turm_Wand"), 131, Y + 6, TH, -90); T(TEXT("Turm_Wand"), 105, Y, TH, 90); T(TEXT("Turm_Decke"), TX, Y + 3, TH); for (int32 i = 0; i < 4; ++i) T(TEXT("Turm_Boden"), 105 + 6.5f * i, Y + 6, TH); }
	for (int32 j = 0; j < 8; ++j) { const float Y = 90 + 6 * j; T(TEXT("Turm_Binder"), TX, FMath::Clamp(Y, 90.4f, 131.6f), TH); for (int32 s = -1; s <= 1; s += 2) { T(TEXT("Turm_Pfosten"), TX + s * 12.4f, FMath::Clamp(Y, 90.6f, 131.4f), TH); Steht(TX + s * 12.4f, Y, .7f, TH); } }
	T(TEXT("Turm_Stirn"), TX, 90, TH, 180); T(TEXT("Turm_Rueck"), TX, 132, TH);
	Weg(106.1f, 91.1f, 129.9f, 130.0f, TH); Rampe(113.4f, 122.6f, 129.9f, 131.0f, TH, TH + .9f); Weg(113.4f, 130.9f, 122.6f, 131.7f, TH + .9f);
	T(TEXT("Turm_Glocke"), TX, 111, TH + 20.4f, 20, FVector(1.15f)); T(TEXT("Turm_Glocke"), 112.4f, 117, TH + 19.2f, 60, FVector(.72f)); T(TEXT("Turm_Glocke"), 123.6f, 117, TH + 19.2f, -40, FVector(.72f)); T(TEXT("Turm_Glocke"), 113.4f, 105, TH + 19.2f, 90, FVector(.55f)); T(TEXT("Turm_Glocke"), 122.6f, 105, TH + 19.2f, 0, FVector(.55f));
	auto Leuchter = [&](float X, float Y, float G, float Cd, bool bSch)
	{
		T(TEXT("Turm_Leuchter"), X, Y, TH, G); const FTransform F(FRotator(0, G, 0), Me(X, Y, TH)); for (int32 i = 0; i < 9; ++i) { const float x = -1.05f + i * .2625f, z = 1.32f + .26f * (1 - FMath::Square(x / 1.05f)) + .30f + .10f * ((i * 5) % 4) / 3; Flamme(F.TransformPosition(FVector(x, 0, z) * 100), 13, true); }
		if (Cd > 0) Fackeln.Add({ Licht(Me(X, Y, TH + 2.3f), Kerze, Cd, 1300, bSch, 26), Cd, Z.FRand() * 40, false, Me(X, Y, TH) }); Steht(X, Y, .5f, TH);
	};
	for (int32 i = 0; i < 5; ++i) for (int32 s = -1; s <= 1; s += 2) Leuchter(TX + s * 11.2f, 96 + 6.6f * i, 90, i % 2 == 0 ? 42 : 0, i == 2 && s < 0);
	Leuchter(114.4f, 128.6f, 12, 58, true); Leuchter(121.6f, 128.6f, -12, 46, false); for (const FVector2f& q : { FVector2f(116.1f, 128.3f), FVector2f(119.8f, 128.5f), FVector2f(113, 130.2f), FVector2f(123, 130.2f) }) Kerzen(Me(q.X, q.Y, TH), Z.FRand() * 360, q.X < TX);
	for (int32 s = -1; s <= 1; s += 2) for (int32 j = 0; j < 5; ++j) if (j != 2) { T(TEXT("Turm_Holzgelaender"), TX + s * 11.9f, s > 0 ? 95 + 7.2f * j + 6 : 95 + 7.2f * j, TH, s > 0 ? -90 : 90, FVector(.9f, 1, 1)); }
	T(TEXT("Turm_Sessel"), TX, GwenSitz.Y / 100 - Mauer.Y / 100 + .42f, TH); Steht(TX, GwenSitz.Y / 100 - Mauer.Y / 100 + .55f, .62f, TH); T(TEXT("Bruchschwert"), 109, 121, TH + .02f, 40); T(TEXT("Knochenhaufen"), 127.6f, 100, TH + .02f, 130);
	Licht(Me(TX, 127.5f, TH + 8), Fahl, 120, 3000, true, 160); for (int32 s = -1; s <= 1; s += 2) { Licht(Me(TX + s * 7, 114, TH + 13.5f), FLinearColor(.70f, .76f, .70f), 105, 3000, false, 200); Licht(Me(TX + s * 7, 99, TH + 13.5f), FLinearColor(.70f, .76f, .70f), 90, 2800, false, 200); } Licht(Me(TX - 2.2f, 121.2f, TH + 3.3f), FLinearColor(.90f, .94f, 1), 38, 800, false, 60); Licht(Me(TX + 2.8f, 122.5f, TH + 2.6f), FLinearColor(1, .74f, .46f), 12, 700, false, 40); // Licht von vorn auf den Sessel
	for (int32 s = -1; s <= 1; s += 2) for (const float Y : { 99.f, 111.f, 123.f }) Licht(Me(TX + s * 10.5f, Y, TH + 8.4f), FLinearColor(.78f, .84f, .74f), 60, 1700, false, 120); // fahles Fensterlicht

	// ---- Empore ueber dem Portal mit dem Haken ----
	T(TEXT("Turm_Empore"), TX, 90, TH + 11, 180); T(TEXT("Turm_Haken"), TX, 93.9f, TH + 15.2f, 180); Weg(TX - 3.9f, 91.0f, TX + 3.9f, 93.0f, TH + 11); Licht(Me(TX, 92.6f, TH + 14.4f), FLinearColor(1, .62f, .30f), 16, 900, false, 20); for (int32 s = -1; s <= 1; s += 2) Kerzen(Me(TX + s * 3.6f, 91.1f, TH + 11), Z.FRand() * 360, s > 0);

	// ---- Die Uhr: Kranz, zwoelf Zungen, zwei Zeiger; dahinter der Gang ins Sternenlicht ----
	UhrRing = Einzeln(TEXT("Turm_Uhr_Ring"), Mauer + Uhr * 100, 0); for (int32 i = 0; i < 12; ++i) UhrBlatt.Add(Einzeln(TEXT("Turm_Uhr_Blatt"), Mauer + Uhr * 100, 0)); UhrZeiger.Add(Einzeln(TEXT("Turm_Zeiger_A"), Mauer + Uhr * 100, 0)); UhrZeiger.Add(Einzeln(TEXT("Turm_Zeiger_B"), Mauer + Uhr * 100, 0));
	T(TEXT("Turm_Tunnel"), Uhr.X, Uhr.Y, Uhr.Z); { Sternentor = NewObject<UStaticMeshComponent>(this); Sternentor->SetMobility(EComponentMobility::Movable); Sternentor->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"))); Sternentor->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/WR/Welt/Mat/M_Sternentor.M_Sternentor"))); Sternentor->SetCollisionEnabled(ECollisionEnabled::NoCollision); Sternentor->SetCastShadow(false); Sternentor->SetupAttachment(RootComponent); Sternentor->SetRelativeTransform(FTransform(FRotator(0, 0, 90), Mauer + (Uhr + FVector(0, 8.7f, 0)) * 100, FVector(8.8f))); Sternentor->RegisterComponent(); }
	KUhr = Sperr(113, 131.75f, 123, 132.6f, TH + .9f); DUhr = Dicht(113.9f, 132, TH, 122.1f, 132.6f, TH + 9.2f); Weg(115.9f, 131.4f, 120.1f, 140.1f, TH + 1.1f);
	Dicht(105, 132, 18, 113.85f, 143, 48); Dicht(122.15f, 132, 18, 131, 143, 48); Dicht(113.85f, 132, TH + 9, 122.15f, 143, 48); Dicht(113.8f, 141, 18, 122.2f, 143, 48); UhrLicht = Licht(Me(TX, 138, TH + 5), FLinearColor(.42f, .60f, 1), 0, 2600, false, 120);
	Anker.Add(Me(TX, 93.9f, TH + 15.2f)); TurmSchritt(0);
}

/** Fluegel des Burgtors und der Prachttuer, Lauf der Uhr. UhrAuf: 0 geschlossen, bis .45 dreht sich alles, danach ziehen sich die Zungen zurueck */
void AWRWelt::TurmSchritt(float D)
{
	for (int32 i = 0; i < 2; ++i) { BurgTuer[i]->SetRelativeRotation(FRotator(0, (i ? -90 : 90) + (i ? 1 : -1) * 86 * TorBurg, 0)); TurmTuer[i]->SetRelativeRotation(FRotator(0, (i ? 180 : 0) + (i ? -1 : 1) * 84 * TorTurm, 0)); }
	auto Zu = [this](int32 K, int32 B, bool bZu, float H, const FBox& Q) { MKasten[K].H = bZu ? H * 100 : 1e6f; MDicht[B] = bZu ? FBox(Q.Min * 100, Q.Max * 100) : FBox(FVector(0, 0, -9e5), FVector(1, 1, -8e5)); };
	Zu(KBurg, DBurg, TorBurg < .6f, -4, FBox(FVector(81.7f, 6.3f, -4), FVector(82.3f, 9.7f, .2f))); Zu(KTurm, DTurm, TorTurm < .6f, TH, FBox(FVector(115.4f, 89.4f, TH), FVector(120.6f, 89.8f, TH + 8.6f))); Zu(KUhr, DUhr, UhrAuf < .98f, TH + .9f, FBox(FVector(113.9f, 132, TH), FVector(122.1f, 132.6f, TH + 9.2f)));
	const float Dreh = FMath::SmoothStep(0.f, .55f, UhrAuf), Auf = FMath::SmoothStep(.50f, 1.f, UhrAuf); UhrZeit += D * (UhrAuf > 0 && UhrAuf < 1 ? 1 : 0); const FVector M = Mauer + Uhr * 100;
	const float Kranz = 210 * FMath::Square(Dreh) + 60 * Auf + (UhrAuf <= 0 ? 0 : 0), Ticken = FMath::FloorToFloat(GetWorld()->GetTimeSeconds()) * .1f; UhrRing->SetRelativeRotation(FRotator(Kranz, 0, 0));
	for (int32 i = 0; i < 12; ++i) { const float a = 30.f * i - 90 * Dreh; UhrBlatt[i]->SetRelativeLocationAndRotation(M + FRotator(a, 0, 0).Vector() * 425 * Auf + FVector(0, 6 + 26 * FMath::Min(1.f, Auf * 6), 0), FRotator(a, 0, 0)); }
	const float w[2] = { 52 + Ticken, -64 + Ticken / 12 }, E = FMath::SmoothStep(.0f, .50f, UhrAuf); // am Ende stehen beide Zeiger auf zwoelf und fahren nach oben aus der Oeffnung
	for (int32 i = 0; i < 2; ++i) UhrZeiger[i]->SetRelativeLocationAndRotation(M + FVector(0, -30 - 7 * (1 - i), 470 * Auf + (i ? 130 * Auf : 0)), FRotator(FMath::Lerp(w[i], (i ? 720.f : -2160.f), E * E * (3 - 2 * E)), 0, 0));
	Sternentor->SetVisibility(UhrAuf > .4f); UhrLicht->SetIntensity(170 * Auf);
}
