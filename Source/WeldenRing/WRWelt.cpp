#include "WRWelt.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"
#include "WRKerzen.inc"

using namespace WR;
static UMaterialInterface* Mat(const TCHAR* N) { return LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/WR/Welt/Mat/%s.%s"), N, N)); }
static UStaticMesh* Netz(const TCHAR* N) { UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/WR/Welt/Netze/SM_%s.SM_%s"), N, N)); if (!M) UE_LOG(LogTemp, Error, TEXT("WR Netz fehlt: %s"), N); return M; }

AWRWelt::AWRWelt()
{
	PrimaryActorTick.bCanEverTick = false; RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Wurzel"));  RootComponent->SetMobility(EComponentMobility::Static);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> P(TEXT("/Engine/BasicShapes/Plane")), K(TEXT("/Engine/BasicShapes/Sphere")); Platte = P.Object; Kugel = K.Object;
	Mond = CreateDefaultSubobject<UDirectionalLightComponent>(TEXT("Mond")); Mond->SetupAttachment(RootComponent); Mond->SetMobility(EComponentMobility::Movable);
	Himmelslicht = CreateDefaultSubobject<USkyLightComponent>(TEXT("Himmelslicht")); Himmelslicht->SetupAttachment(RootComponent); Himmelslicht->SetMobility(EComponentMobility::Movable);
	Dunst = CreateDefaultSubobject<UExponentialHeightFogComponent>(TEXT("Dunst")); Dunst->SetupAttachment(RootComponent);
	Nach = CreateDefaultSubobject<UPostProcessComponent>(TEXT("Nach")); Nach->SetupAttachment(RootComponent); Nach->bUnbound = true;
}

void AWRWelt::S(const TCHAR* N, const FVector& O, float Gier, const FVector& G)
{
	TObjectPtr<UInstancedStaticMeshComponent>& C = Haufen.FindOrAdd(N);
	if (!C)
	{
		UStaticMesh* M = Netz(N); if (!M) return;
		C = NewObject<UInstancedStaticMeshComponent>(this); C->SetMobility(EComponentMobility::Static); C->SetStaticMesh(M); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetupAttachment(RootComponent);
		const FString T(N); if (T.StartsWith(TEXT("Glas_")) || T == TEXT("Spinnweb") || T == TEXT("Grasbueschel") || T.StartsWith(TEXT("Traum_Blumen")) || T == TEXT("Traum_Gras")) { C->SetCastShadow(false); C->bAffectDistanceFieldLighting = false; }
		if (T == TEXT("Grasbueschel")) C->SetCullDistances(5000, 7000);
		C->RegisterComponent(); Halten.Add(C);
	}
	const bool bFlach = !FCString::Strcmp(N, TEXT("Schild_frei")); // liegt auf dem Boden
	C->AddInstance(FTransform(FRotator(0, Gier, bFlach ? 84 : 0), O, G), true);
}
UStaticMeshComponent* AWRWelt::Einzeln(const TCHAR* N, const FVector& O, float Gier, const FVector& G)
{
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this); C->SetMobility(EComponentMobility::Movable); C->SetStaticMesh(Netz(N)); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetupAttachment(RootComponent); C->SetRelativeTransform(FTransform(FRotator(0, Gier, 0), O, G)); C->RegisterComponent(); return C;
}
UPointLightComponent* AWRWelt::Licht(const FVector& O, const FLinearColor& F, float Cd, float R, bool bSchatten, float Q)
{
	UPointLightComponent* L = NewObject<UPointLightComponent>(this); L->SetMobility(EComponentMobility::Movable); L->SetupAttachment(RootComponent); L->SetRelativeLocation(O); L->SetIntensityUnits(ELightUnits::Candelas); L->SetIntensity(Cd); L->SetLightColor(F); L->SetAttenuationRadius(R); L->SetSourceRadius(Q); L->SetSoftSourceRadius(Q * 2); L->SetCastShadows(bSchatten); L->SetVolumetricScatteringIntensity(bSchatten ? .9f : .4f); L->RegisterComponent(); return L;
}
void AWRWelt::Flamme(const FVector& O, float H, bool bKerze)
{
	(bKerze ? KerzenFlammen : Flammen)->AddInstance(FTransform(FRotator(0, 0, 90), O + FVector(0, 0, H * .5f - (bKerze ? .4f : 6)), FVector(H * (bKerze ? .55f : .8f) / 100, H / 100, 1)), true);
}
UPointLightComponent* AWRWelt::Leuchtfeuer(const FVector& O, float Gier, float Cd, float R)
{
	S(TEXT("Leuchtfeuer"), O, Gier); const FRotator G(0, Gier, 0); const struct { float X, Y, Z, H; } Fl[] = { { 0, 0, 17, 66 }, { 17, 7, 13, 46 }, { -15, 11, 13, 42 }, { -3, -18, 12, 38 }, { 8, 21, 11, 32 } }; for (const auto& f : Fl) Flamme(O + G.RotateVector(FVector(f.X, f.Y, f.Z)), f.H, false);
	Feuer.Add(O); return Licht(O + G.RotateVector(FVector(20, -16, 74)), FLinearColor(1, .40f, .12f), Cd, R, true, 16);
}
void AWRWelt::Kerzen(const FVector& O, float Gier, bool bA, float G)
{
	S(bA ? TEXT("Kerzen_A") : TEXT("Kerzen_B"), O, Gier, FVector(G)); const FTransform T(FRotator(0, Gier, 0), O, FVector(G));
	for (const FVector3f& K : bA ? MakeArrayView(KerzenA) : MakeArrayView(KerzenB)) Flamme(T.TransformPosition(FVector(K)), 8.5f, true);
}

void AWRWelt::Baue()
{
	FRandomStream Z(29); auto R = [&Z](float A, float B) { return Z.FRandRange(A, B); };
	auto Karten = [this](const TCHAR* M) { UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(this); C->SetStaticMesh(Platte); C->SetMaterial(0, Mat(M)); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetCastShadow(false); C->bAffectDistanceFieldLighting = false; C->bAffectDynamicIndirectLighting = false; C->SetupAttachment(RootComponent); C->SetBoundsScale(2); C->RegisterComponent(); return C; };
	Flammen = Karten(TEXT("MI_Flamme")); KerzenFlammen = Karten(TEXT("MI_Kerze")); FlammenMat = Flammen->CreateDynamicMaterialInstance(0);
	const FLinearColor Warm(1, .42f, .13f), Kerze(1, .52f, .20f);
	auto Fackel = [&](const FVector& O, float Cd, float Rad, bool bSaal, bool bSch, FLinearColor F) { UPointLightComponent* L = Licht(O, F, Cd, Rad, bSch, 12); Fackeln.Add({ L, Cd, Z.FRand() * 40, bSaal, O }); Feuer.Add(O); };

	// Dunkler Unterbau hinter Fugen und Ecken, damit nirgends der Himmel durchscheint
	{
		UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(this); C->SetMobility(EComponentMobility::Static); C->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"))); C->SetMaterial(0, Mat(TEXT("MI_Stein"))); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetupAttachment(RootComponent); C->RegisterComponent(); Halten.Add(C);
		auto Block = [C](const FVector& A, const FVector& B) { C->AddInstance(FTransform(FQuat::Identity, (A + B) / 2, (B - A) / 100), true); };
		Block(FVector(-150, -480, -70), FVector(4620, 480, -22)); Block(FVector(4420, -1760, -70), FVector(8620, 1760, -22));
		for (int32 q = -1; q <= 1; q += 2) // Sockel in den Waenden
		{
			auto Quer = [&](float X0, float X1, float Y0, float Y1, float Z1) { Block(FVector(X0, q > 0 ? Y0 : -Y1, -60), FVector(X1, q > 0 ? Y1 : -Y0, Z1)); };
			Quer(SaalX - 100, SaalX - 3, 275, SaalY + 100, 60); Quer(SaalEnde + 3, SaalEnde + 100, 275, SaalY + 100, 60); Quer(SaalX - 100, SaalEnde + 100, SaalY + 4, SaalY + 100, 40); Quer(-100, SaalX - 60, GruftY + 4, GruftY + 100, 40);
		}
		for (int32 q = -1; q <= 1; q += 2) for (const float X : { SaalX - 125, SaalEnde - 12 }) Block(FVector(X, q > 0 ? SaalY - 14 : -SaalY - 130, -20), FVector(X + 137, q > 0 ? SaalY + 130 : -SaalY + 14, 2500));
	}
	// ---- Gruft der Vergessenen ----
	static const TCHAR* Rechts[9] = { TEXT("Wand_A"), TEXT("Wand_Fenster"), TEXT("Wand_Nische"), TEXT("Wand_A"), TEXT("Wand_Fenster"), TEXT("Wand_Bruch"), TEXT("Wand_Nische"), TEXT("Wand_Fenster"), TEXT("Wand_A") };
	static const TCHAR* Links[9] = { TEXT("Wand_Nische"), TEXT("Wand_Fenster"), TEXT("Wand_A"), TEXT("Wand_Fenster"), TEXT("Wand_Nische"), TEXT("Wand_Fenster"), TEXT("Wand_A"), TEXT("Wand_Fenster"), TEXT("Wand_A") };
	for (int32 i = 0; i < 9; ++i)
	{
		const float X = i * 500;
		S(i % 2 ? TEXT("Boden_B") : TEXT("Boden_A"), FVector(X, 0, 0)); S(i == 5 ? TEXT("Gewoelbe_Bruch") : TEXT("Gewoelbe"), FVector(X, 0, 0));
		S(Rechts[i], FVector(X, GruftY, 0)); S(Links[i], FVector(X + 500, -GruftY, 0), 180);
		if (!FCString::Strcmp(Rechts[i], TEXT("Wand_Fenster"))) S(TEXT("Glas_Gruft"), FVector(X, GruftY, 0));
		if (!FCString::Strcmp(Links[i], TEXT("Wand_Fenster"))) S(TEXT("Glas_Gruft"), FVector(X + 500, -GruftY, 0), 180);
		if (!FCString::Strcmp(Rechts[i], TEXT("Wand_Nische"))) { S(TEXT("Statue_Trauernde"), FVector(X + 250, GruftY + 45, 60), 0, FVector(.78f)); Kerzen(FVector(X + 250, GruftY - 55, 0), R(0, 360), true); Licht(FVector(X + 250, GruftY - 60, 55), Kerze, 6, 420, false); }
		if (!FCString::Strcmp(Links[i], TEXT("Wand_Nische"))) { S(TEXT("Statue_Trauernde"), FVector(X + 250, -GruftY - 45, 60), 180, FVector(.78f)); Kerzen(FVector(X + 250, -GruftY + 55, 0), R(0, 360), true); Licht(FVector(X + 250, -GruftY + 60, 55), Kerze, 6, 420, false); }
	}
	for (int32 i = 0; i <= 9; ++i) for (int32 s = -1; s <= 1; s += 2) { const FVector O(i * 500, s * GruftY, 0); S(TEXT("Pfeiler"), O, s > 0 ? 0 : 180); if (i > 0 && i < 9) Hindernis(O, 62); }
	S(TEXT("Wand_A"), FVector(0, -380, 0), 90); S(TEXT("Wand_A"), FVector(-3, -60, 0), 90); // Rueckwand am Anfang, davor der eingestuerzte Zugang
	S(TEXT("Boden_A"), FVector(4080, 0, -1)); S(TEXT("Schutt"), FVector(70, 130, 0), 40, FVector(1.5f)); S(TEXT("Schutt"), FVector(60, -190, 0), 200, FVector(1.3f)); S(TEXT("Truemmer_1"), FVector(150, 210, 0), 70); S(TEXT("Truemmer_4"), FVector(140, -60, 0), 160); S(TEXT("Truemmer_2"), FVector(60, 20, 60), 10);
	for (int32 i = 0; i < 8; ++i)
	{
		const int32 s = i % 2 ? 1 : -1; const float X = 250 + i * 500 + (i % 3) * 14; if (i == 1 || i == 4) continue;
		const FVector O(i * 500 + 250, s * GruftY, 285); const bool bFenster = !FCString::Strcmp(s > 0 ? Rechts[i] : Links[i], TEXT("Wand_Fenster")) || !FCString::Strcmp(s > 0 ? Rechts[i] : Links[i], TEXT("Wand_Nische"));
		const FVector W(bFenster ? i * 500 + 500 : O.X, s * (GruftY - (bFenster ? 48 : 0)), 285); S(TEXT("Wandfackel"), W, s > 0 ? 0 : 180); Flamme(W + FVector(0, -s * 42, 6), 62, false); Fackel(W + FVector(0, -s * 58, 40), 62, 1150, false, true, Warm);
	}
	S(TEXT("Wandfackel"), FVector(4300, GruftY, 300), 0); Flamme(FVector(4300, GruftY - 42, 306), 62, false); S(TEXT("Wandfackel"), FVector(4300, -GruftY, 300), 180); Flamme(FVector(4300, -GruftY + 42, 306), 62, false);
	for (const float X : { 750.f, 1750.f, 3250.f, 4000.f }) { S(TEXT("Banner"), FVector(X, GruftY - 9, 720), 0); }
	for (const float X : { 1250.f, 3250.f, 4000.f }) S(TEXT("Banner"), FVector(X, -GruftY + 9, 720), 180);
	for (const FVector4f& K : { FVector4f(900, 160, 930, 1), FVector4f(930, 185, 930, .8f), FVector4f(2100, -140, 930, 1.1f), FVector4f(2900, 200, 930, .9f), FVector4f(3420, -190, 930, 1), FVector4f(3440, -160, 930, 1.2f) }) S(TEXT("Kette"), FVector(K.X, K.Y, K.Z), R(0, 360), FVector(1, 1, K.W));
	S(TEXT("Sarkophag"), FVector(1000, 262, 0), 0, FVector(.8f)); Kaesten.Add({ FVector2D(890, 205), FVector2D(1110, 350), 110 }); S(TEXT("Sarkophag"), FVector(2000, -262, 0), 180, FVector(.8f)); Kaesten.Add({ FVector2D(1890, -350), FVector2D(2110, -205), 110 }); S(TEXT("Sarkophag"), FVector(3750, 262, 0), 0, FVector(.8f)); Kaesten.Add({ FVector2D(3640, 205), FVector2D(3860, 350), 110 });
	S(TEXT("Schutt"), FVector(2760, 262, 0), 120, FVector(1.3f)); S(TEXT("Truemmer_3"), FVector(2690, 215, 0), 25); S(TEXT("Truemmer_5"), FVector(2850, 240, 0), 200); S(TEXT("Truemmer_2"), FVector(2620, 280, 0), 70); Hindernis(FVector(2760, 290, 0), 95, 80);
	S(TEXT("Statue_Bruch"), FVector(3010, -262, 0), 160); Hindernis(FVector(3010, -262, 0), 60, 200); S(TEXT("Truemmer_4"), FVector(3090, -215, 0), 40);
	for (const FVector4f& G : { FVector4f(700, 250, 200, 0), FVector4f(1420, -265, 20, 0), FVector4f(2350, 270, 160, 0), FVector4f(3560, -262, 340, 0) }) { const float s = G.Y > 0 ? 1 : -1; S(TEXT("Gerippe"), FVector(G.X, s * (GruftY - 4), 0), s > 0 ? 0 : 180); S(TEXT("Schild_frei"), FVector(G.X + 75, s * 285, 9), G.Z + 40); }
	for (const FVector4f& K : { FVector4f(1560, 285, 10, 0), FVector4f(2550, -290, 70, 0), FVector4f(3950, -280, 190, 0), FVector4f(260, -270, 30, 0) }) S(TEXT("Knochenhaufen"), FVector(K.X, K.Y, 0), K.Z);
	for (int32 i = 0; i < 26; ++i) { const int32 s = i % 2 ? 1 : -1; const float X = R(150, 4350); S(i % 5 == 0 ? TEXT("Schaedel") : i % 5 == 1 ? TEXT("Truemmer_4") : i % 5 == 2 ? TEXT("Truemmer_5") : i % 5 == 3 ? TEXT("Bruchschwert") : TEXT("Schaedel"), FVector(X, s * R(235, 300), i % 5 == 3 ? 3 : 0), R(0, 360), FVector(i % 5 == 1 || i % 5 == 2 ? R(.25f, .5f) : 1)); }
	for (int32 i = 0; i < 9; ++i) for (int32 s = -1; s <= 1; s += 2) if (Z.FRand() < .75f) S(TEXT("Spinnweb"), FVector(i * 500 + 40, s * (GruftY - 6), R(380, 520)), 0, FVector(R(.7f, 1.2f)));
	for (int32 i = 0; i < 12; ++i) { const int32 s = i % 2 ? 1 : -1; Kerzen(FVector(420 + i * 340 + R(-40, 40), s * R(285, 315), 0), R(0, 360), i % 3 != 0); }
	// Leuchtfeuer: Rastpunkt am Anfang
	Hindernis(Altar, 62, 100); AltarLicht = Leuchtfeuer(Altar, 60, 22, 700);

	// ---- Nebeltor ----
	S(TEXT("Torrahmen"), FVector(GruftX, 0, 0), -90); S(TEXT("Torrahmen"), FVector(SaalX, 0, 0), 90);
	for (int32 s = -1; s <= 1; s += 2)
	{
		S(s > 0 ? TEXT("Statue_Trauernde") : TEXT("Statue_Bruch"), FVector(4395, s * 285, 0), -90, FVector(1.35f)); Hindernis(FVector(4395, s * 285, 0), 70, 380);
		const FVector F(4180, s * 262, 0); S(TEXT("Feuerschale"), F, 0); Flamme(F + FVector(0, 0, 168), 105, false); Fackel(F + FVector(0, 0, 225), 80, 1250, false, true, Warm); Hindernis(F, 48, 180);
	}
	Wand = Einzeln(TEXT("Nebelwand"), FVector(GruftX + 14, 0, 0), -90); Wand->SetCastShadow(false); Wand->bAffectDistanceFieldLighting = false; NebelMat = Wand->CreateDynamicMaterialInstance(0);
	Licht(FVector(GruftX - 70, 0, 330), FLinearColor(.85f, .82f, .72f), 26, 900, false, 120);
	for (int32 s = -1; s <= 1; s += 2) Fluegel.Add(Einzeln(TEXT("Torfluegel"), FVector(SaalX - 14, s * 252, 0), 0, FVector(1, -s, 1)));

	// ---- Kathedrale ----
	S(TEXT("Stirn_Ein"), FVector(SaalX, -SaalY, 0), 90); S(TEXT("Stirn_Thron"), FVector(SaalEnde, SaalY, 0), -90); S(TEXT("Glas_Rose"), FVector(SaalEnde, SaalY, 0), -90);
	for (int32 k = 0; k < 5; ++k)
	{
		const float X = SaalX + 800 * k;
		for (int32 q = 0; q < 4; ++q) { const bool b = (k + q) % 2 == 0, d = Z.FRand() < .5f; S(b ? TEXT("Boden_Saal") : TEXT("Boden_Saal_B"), FVector(d ? X + 800 : X, -1200 + q * 800, 0), d ? 180 : 0); }
		S(TEXT("Saalwand"), FVector(X, SaalY, 0)); S(TEXT("Glas_Saal"), FVector(X, SaalY, 0));
		const bool bOffen = k == 2; S(bOffen ? TEXT("Saalwand_Bruch") : TEXT("Saalwand"), FVector(X + 800, -SaalY, 0), 180); if (!bOffen) S(TEXT("Glas_Saal"), FVector(X + 800, -SaalY, 0), 180);
		S(k == 1 || k == 2 ? TEXT("Gewoelbe_Saal_Bruch") : TEXT("Gewoelbe_Saal"), FVector(X, 0, 0));
		S(TEXT("Arkade"), FVector(X, 1100, 1300)); if (!bOffen) S(TEXT("Arkade"), FVector(X + 800, -1100, 1300), 180);
		S(TEXT("Gewoelbe_Seite"), FVector(X, 1350, 0)); if (!bOffen) S(TEXT("Gewoelbe_Seite"), FVector(X, -1350, 0));
	}
	for (int32 k = 0; k <= 5; ++k) for (int32 s = -1; s <= 1; s += 2)
	{
		const FVector O(SaalX + 800 * k, s * 1100, 0); const bool bBruch = false; S(bBruch ? TEXT("Saeule_Bruch") : TEXT("Saeule"), O, 30 * k); Hindernis(O, 118, 1300);
		if (k > 0 && k < 5)
		{
			const FVector F(O.X, s * 925, 0); S(TEXT("Feuerschale"), F, 0); Flamme(F + FVector(0, 0, 168), 115, false); Fackel(F + FVector(0, 0, 235), 150, 1700, true, true, Warm); Hindernis(F, 46, 180);
			for (int32 j = 0; j < 4; ++j) { const float a = R(0, 2 * PI); Kerzen(O + FVector(FMath::Cos(a) * R(150, 185), FMath::Sin(a) * R(150, 185), 0), R(0, 360), j != 0); }
			S(TEXT("Banner"), FVector(O.X, s * 975, 1060), s > 0 ? 0 : 180, FVector(1.35f, 1, 1.45f));
		}
	}
	S(TEXT("Ornament"), FVector(MitteX, 0, .5f));
	// Thron, Altar, Truemmer am Rand
	const FVector T(8250, 0, 0); ThronStueck = Einzeln(TEXT("Thron"), T, -90, FVector(1.15f)); ThronKasten = Kaesten.Num(); Kaesten.Add({ FVector2D(8010, -270), FVector2D(8385, 270), 500 });
	for (int32 s = -1; s <= 1; s += 2) { const FVector F(8060, s * 420, 0); S(TEXT("Feuerschale"), F, 0, FVector(1.15f)); Flamme(F + FVector(0, 0, 192), 130, false); Fackel(F + FVector(0, 0, 260), 165, 1700, true, true, Warm); Hindernis(F, 55, 200); for (int32 j = 0; j < 9; ++j) Kerzen(FVector(R(7990, 8330), s * R(290, 660), 0), R(0, 360), j % 3 != 0); }
	S(TEXT("Altar"), FVector(7780, -1340, 0), 90); Hindernis(FVector(7780, -1340, 0), 150, 140); for (int32 j = 0; j < 8; ++j) Kerzen(FVector(R(7600, 7960), -R(1130, 1480), 0), R(0, 360), j % 2 == 0); Licht(FVector(7700, -1230, 90), Kerze, 26, 900, false, 40);
	S(TEXT("Statue_Trauernde"), FVector(8440, 900, 0), -90, FVector(1.7f)); S(TEXT("Statue_Trauernde"), FVector(8440, -900, 0), -90, FVector(1.7f)); S(TEXT("Statue_Bruch"), FVector(4660, 900, 0), 90, FVector(1.7f)); S(TEXT("Statue_Trauernde"), FVector(4660, -900, 0), 90, FVector(1.7f));
	for (const float y : { 900.f, -900.f }) { Hindernis(FVector(8440, y, 0), 95, 480); Hindernis(FVector(4660, y, 0), 95, 480); }
	struct FT { const TCHAR* N; float X, Y, G, S, R; }; static const FT L[] = { { TEXT("Schutt"), 6560, -1440, 20, 2.2f, 170 }, { TEXT("Truemmer_1"), 6350, -1330, 80, 1.6f, 90 }, { TEXT("Truemmer_2"), 6760, -1300, 200, 1.7f, 95 }, { TEXT("Truemmer_3"), 6580, -1250, 300, 1.2f, 70 }, { TEXT("Saeule_Bruch"), 6980, -1420, 0, .55f, 80 }, { TEXT("Schutt"), 5750, 1430, 80, 1.8f, 140 }, { TEXT("Truemmer_5"), 5600, 1350, 30, 1.5f, 80 }, { TEXT("Truemmer_1"), 5930, 1360, 140, 1.3f, 75 }, { TEXT("Schutt"), 7500, 1450, 200, 1.6f, 125 }, { TEXT("Truemmer_4"), 7350, 1350, 10, 1.7f, 75 }, { TEXT("Truemmer_3"), 5150, -1450, 100, 1.5f, 85 }, { TEXT("Sarkophag"), 5150, 1400, 0, 1, 130 }, { TEXT("Sarkophag"), 7000, 1420, 0, 1, 130 }, { TEXT("Sarkophag"), 5900, -1430, 180, 1, 130 } };
	for (const FT& t : L) { S(t.N, FVector(t.X, t.Y, 0), t.G, FVector(t.S)); Hindernis(FVector(t.X, t.Y, 0), t.R, 120); }
	for (int32 i = 0; i < 10; ++i) S(TEXT("Grabplatte"), FVector(4950 + (i / 2) * 780 + R(-60, 60), (i % 2 ? 1 : -1) * R(700, 800), 1), R(-8, 8) + 90);
	for (int32 i = 0; i < 46; ++i) { const float a = R(0, 2 * PI), r = R(900, 1450); FVector O(MitteX + FMath::Cos(a) * r * 1.25f, FMath::Sin(a) * r, 0); if (FMath::Abs(O.Y) > 1500 || O.X > 7950 || O.X < 4700) continue; const int32 q = i % 6; S(q == 0 ? TEXT("Schaedel") : q == 1 ? TEXT("Bruchschwert") : q == 2 ? TEXT("Truemmer_1") : q == 3 ? TEXT("Truemmer_3") : q == 4 ? TEXT("Knochenhaufen") : TEXT("Schild_frei"), O + FVector(0, 0, q == 1 ? 3 : q == 5 ? 9 : 0), R(0, 360), FVector(q == 2 || q == 3 ? R(.2f, .42f) : 1)); }
	for (const FVector2f& K : { FVector2f(5355, 480), FVector2f(6155, -520), FVector2f(6955, 540), FVector2f(7755, -470), FVector2f(5400, -620), FVector2f(7000, -700) }) S(TEXT("Kette"), FVector(K.X, K.Y, 2050), R(0, 360), FVector(2, 2, 3.2f));
	for (const FVector& O : { FVector(5355, 1400, 90), FVector(6155, 1400, 90), FVector(6955, 1400, 90), FVector(7755, 1400, 90), FVector(5355, -1400, 90), FVector(6955, -1400, 90) }) Licht(O, Kerze, 14, 700, false, 40);
	for (int32 s = -1; s <= 1; s += 2) Fluegel.Add(Einzeln(TEXT("Torfluegel"), FVector(SaalEnde + 26, s * 252, 0), 0, FVector(1, -s, 1)));

	// ---- Landschaft hinter dem Thron ----
	S(TEXT("Boden_A"), FVector(8540, 0, -1)); S(TEXT("Gelaende"), FVector(8900, 0, -8));
	{ UStaticMeshComponent* Ri = Einzeln(TEXT("Riesenring"), FVector(44000, 600, 2900), 88, FVector(1.15f)); Ri->AddLocalRotation(FRotator(150, 0, 0)); for (int32 i = 0; i < Ri->GetNumMaterials(); ++i) if (Ri->GetMaterialSlotNames()[i].ToString().StartsWith(TEXT("Glut"))) Ri->CreateDynamicMaterialInstance(i)->SetScalarParameterValue(TEXT("Glut"), 45); } S(TEXT("Ruinenbogen"), FVector(12050, -560, -120), 90, FVector(1.4f)); S(TEXT("Ruinenbogen"), FVector(13600, 1500, -300), 105, FVector(1.4f)); S(TEXT("Ruinenbogen"), FVector(17000, -2600, -500), 60, FVector(1.8f));
	for (int32 i = 0; i < 16; ++i) S(TEXT("Baum"), FVector(R(12800, 21000), (i % 2 ? 1 : -1) * R(600, 4200), -60 - i * 12), R(0, 360), FVector(R(.9f, 1.8f)));
	for (int32 i = 0; i < 9; ++i) S(TEXT("Fels"), FVector(R(12000, 25000), (i % 2 ? 1 : -1) * R(2600, 7600), -500), R(0, 360), FVector(R(.8f, 2.2f)));
	for (int32 i = 0; i < 1500; ++i) { const float X = R(8950, 13500), Y = R(-1500, 1500); if (X < 11000 && FMath::Abs(Y) < 1000 && Z.FRand() < .82f) continue; S(TEXT("Grasbueschel"), FVector(X, Y, -4), R(0, 360), FVector(R(.9f, 1.7f))); }

	BaueHof(); BaueHub(); BaueMauer(); BaueArena(); BaueTraum();

	// ---- Licht und Luft ----
	Himmel = NewObject<UStaticMeshComponent>(this); Himmel->SetStaticMesh(Kugel); Himmel->SetCollisionEnabled(ECollisionEnabled::NoCollision); Himmel->SetCastShadow(false); Himmel->bAffectDistanceFieldLighting = false; Himmel->SetupAttachment(RootComponent); Himmel->SetRelativeScale3D(FVector(3000)); Himmel->SetRelativeLocation(FVector(6000, 0, 0)); Himmel->RegisterComponent(); Himmel->SetMaterial(0, Mat(TEXT("M_Himmel"))); HimmelMat = Himmel->CreateDynamicMaterialInstance(0);
	const FVector Strahl = FVector(.30, .60, -.74).GetSafeNormal(); Mond->SetWorldRotation(Strahl.Rotation()); Mond->SetIntensity(5.f); Mond->SetLightColor(FLinearColor(.56f, .70f, 1)); Mond->SetVolumetricScatteringIntensity(6); Mond->SetDynamicShadowDistanceMovableLight(12000); HimmelMat->SetVectorParameterValue(TEXT("Mond"), FLinearColor(-Strahl.X, -Strahl.Y, -Strahl.Z, 0));
	Himmelslicht->bRealTimeCapture = true; Himmelslicht->SetIntensity(1.0f); Himmelslicht->SetLowerHemisphereColor(FLinearColor(.004f, .005f, .008f)); Himmelslicht->RecaptureSky();
	Dunst->SetFogDensity(.018f); Dunst->SetFogHeightFalloff(.25f); Dunst->SetFogInscatteringColor(FLinearColor(.010f, .014f, .022f)); Dunst->SetVolumetricFog(true); Dunst->SetVolumetricFogDistance(7000); Dunst->SetVolumetricFogScatteringDistribution(.45f); Dunst->SetVolumetricFogExtinctionScale(1.5f); Dunst->SetVolumetricFogAlbedo(FColor(205, 212, 225)); Dunst->SetSecondFogDensity(.09f); Dunst->SetSecondFogHeightFalloff(2.2f); Dunst->SetSecondFogHeightOffset(-20);
	FPostProcessSettings& N = Nach->Settings;
	N.bOverride_AutoExposureMethod = true; N.AutoExposureMethod = AEM_Manual; N.bOverride_AutoExposureApplyPhysicalCameraExposure = true; N.AutoExposureApplyPhysicalCameraExposure = false; N.bOverride_AutoExposureBias = true; N.AutoExposureBias = 1.2f;
	N.bOverride_BloomIntensity = true; N.BloomIntensity = .55f; N.bOverride_VignetteIntensity = true; N.VignetteIntensity = .45f; N.bOverride_FilmGrainIntensity = true; N.FilmGrainIntensity = .12f;
	N.bOverride_ColorSaturation = true; N.ColorSaturation = FVector4(.93, .93, .93, 1); N.bOverride_ColorContrast = true; N.ColorContrast = FVector4(1.06, 1.06, 1.06, 1); N.bOverride_ColorGainShadows = true; N.ColorGainShadows = FVector4(.94, .99, 1.08, 1); N.bOverride_ColorGainHighlights = true; N.ColorGainHighlights = FVector4(1.04, 1.0, .95, 1);
	N.bOverride_AmbientOcclusionIntensity = true; N.AmbientOcclusionIntensity = .6f;
	Schritt(0, FVector::ZeroVector);
}

void AWRWelt::Schritt(float D, const FVector& Kamera)
{
	const double Zeit = GetWorld()->GetTimeSeconds();
	for (FFackel& F : Fackeln)
	{
		const float N = .5f + .5f * FMath::PerlinNoise1D(Zeit * 5.5 + F.Phase) + .22f * FMath::PerlinNoise1D(Zeit * 14 + F.Phase * 3), W = F.bSaal ? Wut : 0;
		const float Aus = W > .01f && W < .95f ? FMath::Max(.08f, .6f + .6f * FMath::PerlinNoise1D(Zeit * 11 + F.Phase)) : 1;
		F.L->SetIntensity(F.Staerke * .50f * (.72f + .5f * N) * Aus * (1 + W * .8f)); F.L->SetLightColor(FMath::Lerp(FLinearColor(1, .47f, .19f), FLinearColor(1, .24f, .07f), W)); // Das Licht bleibt stehen, sonst muesste jeder Schatten in jedem Bild neu gerechnet werden
	}
	AltarGlut = FMath::FInterpTo(AltarGlut, bAltar ? 1.f : .25f, D, 1.5f); AltarLicht->SetIntensity(34 * AltarGlut * (.85f + .2f * FMath::Sin(Zeit * 2.2)));
	if (Fluegel.Num() == 4)
	{
		Fluegel[0]->SetRelativeRotation(FRotator(0, FMath::Lerp(-84.f, 90.f, TorZu), 0)); Fluegel[1]->SetRelativeRotation(FRotator(0, FMath::Lerp(84.f, -90.f, TorZu), 0));
		Fluegel[2]->SetRelativeRotation(FRotator(0, FMath::Lerp(90.f, 6.f, AusgangAuf), 0)); Fluegel[3]->SetRelativeRotation(FRotator(0, FMath::Lerp(-90.f, -6.f, AusgangAuf), 0));
	}
	for (USpotLightComponent* L : Strahlen) L->SetVisibility(bHub);
	if (bMauer) { MauerLuft(); return; } if (bTraum) { TraumLuft(); return; }
	if (bHub) // geschlossene Halle: kuehle Lichtschaechte von oben, warmes Kerzenlicht unten
	{
		HimmelMat->SetScalarParameterValue(TEXT("Tag"), 0); HimmelMat->SetScalarParameterValue(TEXT("Hell"), .30f); Himmelslicht->SetIntensity(.25f); Mond->SetIntensity(0); Mond->SetVolumetricScatteringIntensity(0);
		Dunst->SetFogDensity(.012f); Dunst->SetSecondFogDensity(.10f); Dunst->SetFogInscatteringColor(FLinearColor(.003f, .009f, .010f)); return;
	}
	HimmelMat->SetScalarParameterValue(TEXT("Tag"), Tag); HimmelMat->SetScalarParameterValue(TEXT("Hell"), FMath::Lerp(.30f, .42f, Tag)); Himmelslicht->SetIntensity(FMath::Lerp(3.f, 1.f, Tag));
	Dunst->SetFogDensity(FMath::Lerp(.018f, .0024f, Tag)); Dunst->SetSecondFogDensity(FMath::Lerp(.09f, .03f, Tag));
	// Nach dem Sieg versinkt der Thron und gibt den Weg zum Tor frei
	ThronStueck->SetRelativeLocation(FVector(8250, 0, -720 * FMath::SmoothStep(0.f, .8f, AusgangAuf))); Kaesten[ThronKasten].H = AusgangAuf > .7f ? -1 : 500;
	const FVector A = FMath::Lerp(FVector(.30, .60, -.74), FVector(-.93, -.10, -.26), Tag).GetSafeNormal(); 
	Mond->SetWorldRotation(A.Rotation()); Mond->SetIntensity(FMath::Lerp(6.f, 7.f, Tag)); Mond->SetLightColor(FMath::Lerp(FLinearColor(.56f, .70f, 1), FLinearColor(1, .62f, .30f), Tag)); Mond->SetVolumetricScatteringIntensity(FMath::Lerp(6.f, 3.f, Tag));
	Dunst->SetFogInscatteringColor(FMath::Lerp(FMath::Lerp(FLinearColor(.010f, .014f, .022f), FLinearColor(.045f, .012f, .006f), Wut), FLinearColor(.20f, .115f, .05f), Tag));
}
void AWRWelt::Nebel(float St, float Auf, float Da, float HY, float HZ) { NebelMat->SetScalarParameterValue(TEXT("Hell"), .27f); NebelMat->SetScalarParameterValue(TEXT("Stoss"), St); NebelMat->SetScalarParameterValue(TEXT("Auf"), Auf); NebelMat->SetScalarParameterValue(TEXT("Da"), Da); NebelMat->SetScalarParameterValue(TEXT("HandX"), HY / 100); NebelMat->SetScalarParameterValue(TEXT("HandY"), 4.05f - HZ / 100); Wand->SetVisibility(Da > .01f); }

// ---------------------------------------------------------------- Vorderhof
/** Hof vor der Kathedrale: Mauern, Platten und Statuen im Gras. Nur Kulisse der Zwischenszene. */
void AWRWelt::BaueHof()
{
	FRandomStream Z(5);
	for (int32 i = 0; i < 4; ++i) for (int32 s = -1; s <= 1; ++s) if (s == 0 || Z.FRand() < .6f) S(i % 2 ? TEXT("Boden_B") : TEXT("Boden_A"), FVector(9040 + i * 500, s * 702, -3 - FMath::Abs(s) * 2));
	for (int32 i = 0; i < 4; ++i) { S(TEXT("Hof_Mauer"), FVector(8650 + i * 800, 1800, -40)); S(TEXT("Hof_Mauer"), FVector(9450 + i * 800, -1800, -40), 180); }
	for (const float Y : { -1800.f, 1000.f }) S(TEXT("Hof_Mauer"), FVector(11850, Y, -40), 90);
	for (int32 s = -1; s <= 1; s += 2)
	{
		S(TEXT("Statue_Trauernde"), FVector(9000, s * 640, 0), s > 0 ? 150 : 30, FVector(1.9f)); const FVector F(8950, s * 380, 0); S(TEXT("Feuerschale"), F, 0, FVector(1.2f)); Flamme(F + FVector(0, 0, 200), 135, false);
		UPointLightComponent* L = Licht(F + FVector(0, 0, 270), FLinearColor(1, .42f, .13f), 200, 2200, true, 12); Fackeln.Add({ L, 200, Z.FRand() * 40, false, F }); Feuer.Add(F + FVector(0, 0, 200));
		S(TEXT("Saeule_Bruch"), FVector(10900, s * 1150, -20), 40 * s, FVector(.7f)); S(TEXT("Schutt"), FVector(10250 + s * 300, s * 1480, 0), 70 * s, FVector(1.8f)); S(TEXT("Truemmer_2"), FVector(9500, s * 1350, 0), 110 * s, FVector(1.5f)); S(TEXT("Grabplatte"), FVector(10400, s * 900, 1), 90 + 6 * s);
	}
	for (int32 i = 0; i < 2; ++i) { UStaticMeshComponent* C = Einzeln(i ? TEXT("Schild_frei") : TEXT("Handschuh"), FVector::ZeroVector, 0); C->SetVisibility(false); Wuerfe.Add(C); }
}
void AWRWelt::Wurfteil(int32 Nr, const FTransform& T, bool bDa) { if (!Wuerfe.IsValidIndex(Nr)) return; Wuerfe[Nr]->SetVisibility(bDa); Wuerfe[Nr]->SetWorldTransform(T); }

// ---------------------------------------------------------------- Ringhort
/** Masse wie in Werkzeuge/bau/ringhort.py, in cm und Grad */
namespace RH { constexpr float RB = 700, RS = 1300, RT = 1900, Tief = 150, Hoch = 600, W0 = 25, W1 = 100, BX = 990, BH = 300, BE = 1860; static float Treppe(float W) { return Hoch * FMath::Clamp((W1 - W) / (W1 - W0), 0.f, 1.f); } static float Steg(float Y) { return BH + 22 * (1 - FMath::Square(Y / BE)); } static float Unter(float Y) { return -20 + 275 * FMath::Pow(FMath::Max(0.f, 1 - FMath::Square(Y / 1550)), .425f); } }
void AWRWelt::BaueHub()
{
	FRandomStream Z(11); auto R = [&Z](float A, float B) { return Z.FRandRange(A, B); }; const FLinearColor Kerze(1, .50f, .18f);
	auto Pol = [](float r, float w, float z) { const float a = FMath::DegreesToRadians(w); return Hub + FVector(FMath::Cos(a) * r, FMath::Sin(a) * r, z); };
	for (int32 i = 0; i < 24; ++i) S(i == 9 ? TEXT("Hub_Wandtor") : TEXT("Hub_Wand"), Hub, i * 15 + 7.5f); S(TEXT("Schmiede_Kammer"), Schmiede(0, 0), SchmiedeW); for (int32 i = 0; i < 12; ++i) S(TEXT("Hub_Boden"), Hub, i * 30);
	for (const TCHAR* N : { TEXT("Hub_Becken"), TEXT("Hub_Wasser"), TEXT("Hub_Treppe_a"), TEXT("Hub_Treppe_b"), TEXT("Hub_Empore"), TEXT("Hub_Bruecke") }) S(N, Hub);
	for (const TCHAR* N : { TEXT("Hub_Wand"), TEXT("Hub_Wandtor"), TEXT("Schmiede_Kammer"), TEXT("Hub_Treppe_a"), TEXT("Hub_Treppe_b"), TEXT("Hub_Empore") }) if (TObjectPtr<UInstancedStaticMeshComponent>* C = Haufen.Find(N)) if (*C) { (*C)->bCastShadowAsTwoSided = true; (*C)->MarkRenderStateDirty(); }
	{ UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(this); C->SetMobility(EComponentMobility::Static); C->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"))); C->SetMaterial(0, Mat(TEXT("MI_Hub"))); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetupAttachment(RootComponent); C->RegisterComponent(); Halten.Add(C); C->AddInstance(FTransform(FQuat::Identity, Hub + FVector(0, 0, -260), FVector(54, 54, 1)), true); }

	// Schreine: geneigte Ringsteine mit Kerzen davor
	for (const FRingstein& Q : Ringsteine)
	{
		const FVector O = Pol(Q.r, Q.W, Q.z); S(TEXT("Hub_Pfeiler"), O, Q.W + 180, FVector(Q.G)); Hindernis(O, Q.Radius(), 1900); const FVector V = Pol(Q.r - 260 * Q.G, Q.W, Q.z + .5f); for (int32 j = 0; j < 6; ++j) { const FVector K = V + FVector(R(-150, 150), R(-150, 150), 0) * Q.G; if (Q.z > 0 && FVector::Dist2D(K, Hub) < 1960) continue; Kerzen(K, R(0, 360), j % 2 == 0); }
		Licht(Pol(Q.r - 330 * Q.G, Q.W, Q.z + 130), Kerze, 62, 1100, Q.W == 122 || Q.W == -122, 30); Feuer.Add(V);
	}
	// Nische mit der Traeuernden und Kerzenbaenken
	S(TEXT("Statue_Trauernde"), Pol(2235, 0, 0), -90, FVector(.95f)); Hindernis(Pol(2235, 0, 0), 120, 300); Licht(Hub + FVector(1960, 0, 170), Kerze, 62, 1500, true, 30); Licht(Hub + FVector(2120, 0, 40), Kerze, 9, 500, false, 30);
	for (int32 s = -1; s <= 1; s += 2) { const FVector O = Hub + FVector(2080, s * 235, 0); S(TEXT("Hub_Kerzenbank"), O, 90); Hindernis(O, 85, 70); for (int32 j = 0; j < 5; ++j) Kerzen(O + FVector(R(-26, 20), R(-90, 90), 35), R(0, 360), j % 2 == 0, .9f); }
	for (int32 i = 0; i < 26; ++i) { const float W = R(-180, 180), r = i % 2 ? R(1780, 1860) : R(1310, 1370); if (FMath::Abs(W) < 28 && r > 1700) continue; const FVector O = Pol(r, W, 0); if (FMath::Abs(O.X - Hub.X - RH::BX) < 200 || FVector::Dist2D(O, HubTor) < 260 || FVector::Dist2D(O, HubStein) < 300 || FVector::Dist2D(O, Haendler) < 330 || FVector::Dist2D(O, Maiden) < 170 || FVector::Dist2D(O, Pol(1820, SchmiedeW, 0)) < 200) continue; Kerzen(O, R(0, 360), i % 3 != 0); if (i % 3 == 0) Licht(O + FVector(0, 0, 60), Kerze, 14, 500, false, 25); }
	for (int32 i = 0; i < 10; ++i) for (int32 s = -1; s <= 1; s += 2) if (i % 2 == 0) { const float W = 32 + i * 6.5f; Kerzen(Pol(2310, s * W, RH::Treppe(W) - 4), R(0, 360), false, .9f); if (i % 4 == 0) Licht(Pol(2240, s * W, RH::Treppe(W) + 90), Kerze, 34, 800, false, 25); }
	// Laternen und der grosse Verhuellte ueber dem Becken
	for (int32 i = 0; i < 9; ++i) { const float W = i * 40 + 20; const FVector O = Pol(1560, W, 1240 + 160 * (i % 3)); S(TEXT("Hub_Ampel"), O, W); Licht(O - FVector(0, 0, 380), Kerze, 42, 1500, false, 20); S(TEXT("Kette"), O + FVector(0, 0, 900), W, FVector(1, 1, 2)); }
	S(TEXT("Hub_Schmied"), Hub + FVector(330, 0, 1080), -90); Licht(Hub + FVector(60, 0, 1000), FLinearColor(1, .42f, .12f), 260, 1900, false, 60);
	// Teleportstein zur Hohen Mauer, seine Vorderseite schaut zur Hallenmitte
	{ const float W = FMath::RadiansToDegrees(FMath::Atan2(Hub.Y - HubStein.Y, Hub.X - HubStein.X)); const FVector V = FRotator(0, W, 0).Vector(); S(TEXT("Mauer_Teleportstein"), HubStein, W + 90); Hindernis(HubStein, 62, 300); Licht(HubStein + V * 120 + FVector(0, 0, 130), FLinearColor(.62f, .85f, .30f), 9, 750, false, 40); }
	// Rastpunkt
	Hindernis(HubAltar, 62, 100); Leuchtfeuer(HubAltar, 140, 24, 900); BaueSchmiede(); Hindernis(Maiden, 34, 200); Hindernis(Haendler, 92, 150); Licht(Haendler + FRotator(0, HaendlerGier, 0).RotateVector(FVector(95, -70, 92)), Kerze, 5, 650, true, 14); Licht(Maiden + FVector(-120, -40, 215), Kerze, 1.6f, 420, false, 25);

	// Leuchtende Zeichenkreise: ueber dem Becken, an den Waenden und Schreinen
	UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(this); C->SetStaticMesh(Platte); C->SetMaterial(0, Mat(TEXT("M_Zeichen"))); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetCastShadow(false); C->bAffectDistanceFieldLighting = false; C->bAffectDynamicIndirectLighting = false; C->NumCustomDataFloats = 2; C->SetupAttachment(RootComponent); C->RegisterComponent(); Halten.Add(C); int32 Nr = 0;
	auto Kreis = [&](const FVector& O, const FQuat& Q, float r, float Hell) { const int32 i = C->AddInstance(FTransform(Q, O, FVector(r / 50, r / 50, 1)), true); C->SetCustomDataValue(i, 0, ++Nr * 1.37f, false); C->SetCustomDataValue(i, 1, Hell, true); };
	Kreis(Hub + FVector(0, 0, -138), FQuat::Identity, 640, .62f); for (int32 i = 0; i < 9; ++i) { const float a = i * 40 + R(-12, 12), r = R(180, 420); Kreis(Pol(r, a, -134 + i * 3.f), FQuat(FRotator(0, R(0, 360), 0)), R(170, 330), R(.22f, .55f)); }
	for (const FRingstein& Q : Ringsteine) Kreis(Q.Ort(325) + FVector(0, 0, 3), FQuat(FRotator(0, Q.W, 0)), 125 * Q.G, .8f); // Zeichen am Boden: hier antwortet der Stein
	auto AnWand = [&](float r, float w, float z, float g, float h) { const FVector N = -FRotator(0, w, 0).Vector(); Kreis(Pol(r, w, z), FRotationMatrix::MakeFromZX(N, FVector::UpVector).ToQuat(), g, h); };
	for (int32 i = 0; i < 24; ++i) if (i % 2 == 0 || Z.FRand() < .35f) AnWand(2290, i * 15 + 7.5f + R(-3, 3), R(820, 1500), R(130, 300), R(.18f, .55f)); for (int32 i = 0; i < 12; ++i) AnWand(R(1500, 2200), R(-180, 180), R(1500, 2500), R(120, 260), R(.14f, .4f));
	for (const float W : { 122.f, 153.f, -122.f, -153.f }) AnWand(1660, W + 6, 620, 150, .42f); AnWand(1850, 0, 880, 330, .5f); AnWand(1870, 18, 760, 170, .4f); AnWand(1870, -19, 800, 200, .35f); Licht(Hub + FVector(0, 0, -40), FLinearColor(1, .48f, .14f), 55, 1100, false, 200); Licht(Hub + FVector(0, 0, 2100), FLinearColor(.36f, .80f, .90f), 420, 4600, false, 300);

	// Kuehles Licht faellt durch das Auge der Kuppel und die Fenster
	auto Strahl = [&](const FVector& O, const FVector& Hin, float Cd, float Winkel, bool bSch) { USpotLightComponent* L = NewObject<USpotLightComponent>(this); L->SetMobility(EComponentMobility::Movable); L->SetupAttachment(RootComponent); L->SetRelativeLocationAndRotation(O, (Hin - O).Rotation()); L->SetIntensityUnits(ELightUnits::Candelas); L->SetIntensity(Cd); L->SetLightColor(FLinearColor(.38f, .86f, .92f)); L->SetAttenuationRadius(7000); L->SetInnerConeAngle(Winkel * .55f); L->SetOuterConeAngle(Winkel); L->SetSourceRadius(60); L->SetCastShadows(bSch); L->SetVolumetricScatteringIntensity(7); L->RegisterComponent(); Strahlen.Add(L); };
	Strahl(Hub + FVector(-150, 60, 4600), Hub + FVector(120, 0, 0), 9500, 13, true); Strahl(Hub + FVector(-1500, -1100, 3000), Hub + FVector(900, 500, 0), 3000, 8, false); Strahl(Hub + FVector(-900, 1700, 3000), Hub + FVector(700, -900, 100), 2600, 7, false); Strahl(Hub + FVector(-300, -1900, 2900), Hub + FVector(1500, 500, 300), 2400, 7, false);
}
/** Kleine Kammer hinter der Hallenwand: Esse, Amboss, Trog, Blasebalg. Der Schmied selbst steht in WRVolk.cpp. */
void AWRWelt::BaueSchmiede()
{
	const FLinearColor Glut(1, .36f, .09f), Kerze(1, .50f, .18f);
	S(TEXT("Schmiede_Ofen"), Schmiede(640, -60), SchmiedeW + 90); Hindernis(Schmiede(660, -60), 105, 480); S(TEXT("Schmiede_Balg"), Schmiede(615, 132), SchmiedeW - 90); S(TEXT("Schmiede_Amboss"), Schmiede(360, 0), SchmiedeW + 90); Hindernis(Schmiede(360, 0), 46, 100); Hindernis(Schmiede(440, 0), 42, 200);
	S(TEXT("Schmiede_Trog"), Schmiede(400, 190), SchmiedeW); Hindernis(Schmiede(400, 190), 40, 70); S(TEXT("Schmiede_Werkzeug"), Schmiede(400, -308, 175), SchmiedeW); S(TEXT("Mauer_Fass"), Schmiede(175, 258), 40); Hindernis(Schmiede(175, 258), 42, 110); S(TEXT("Mauer_Kiste"), Schmiede(165, -255), SchmiedeW + 12); Hindernis(Schmiede(165, -255), 52, 90);
	for (int32 i = 0; i < 4; ++i) Flamme(Schmiede(622 + (i % 2) * 14, -94 + i * 22, 92), 40 + (i * 7) % 16, false); Licht(Schmiede(572, -40, 122), Glut, 58, 950, true, 26); Licht(Schmiede(150, 90, 205), Kerze, 34, 620, false, 20); Kerzen(Schmiede(140, 215, 0), 0, true); Kerzen(Schmiede(-120, 150, 0), 40, false); Kerzen(Schmiede(-120, -150, 0), 80, true); Licht(Schmiede(-50, 0, 170), Glut, 16, 650, false, 40); Feuer.Add(Schmiede(630, -60, 90));
}
float AWRWelt::Bodenhoehe(const FVector& P, EOrt Ort) const
{
	if (Ort == EOrt::Traum) return BodenTraum(P); if (Ort == EOrt::Mauer) return BodenMauer(P); if (Ort != EOrt::Hub) return 0;
	const FVector2D L(P.X - Hub.X, P.Y - Hub.Y); const float r = L.Size(), W = FMath::Abs(FMath::RadiansToDegrees(FMath::Atan2(L.Y, L.X)));
	if (P.Z > 170 && FMath::Abs(L.X - RH::BX) < 135 && r < RH::RT + 20) return RH::Steg(L.Y); // Bruecke
	if (r > RH::RT && W < RH::W1) return W < RH::W0 && P.Z < 250 ? 0 : RH::Treppe(W);            // Nische unter der Empore, sonst Treppe
	return r < RH::RB ? -RH::Tief + 2 : r < RH::RS ? -RH::Tief + (FMath::FloorToFloat((r - RH::RB) / 100) + 1) * 25 : 0;
}
/** P.Z ist die Hoehe des Bodens unter den Fuessen und entscheidet, auf welcher Ebene jemand steht. */
FVector AWRWelt::RausHub(FVector P, float R, bool* bT) const
{
	const FVector A = P;
	for (int32 k = 0; k < 3; ++k)
	{
		for (const FKreis& K : Kreise) { const FVector2D d = FVector2D(P) - K.M; const double l = d.Size(), m = K.R + R; if (l < m && !(P.Z > 300 && K.H < 400)) { const FVector2D n = l > .1 ? d / l : FVector2D(-1, 0); P.X = K.M.X + n.X * m; P.Y = K.M.Y + n.Y * m; } }
		double x = P.X - Hub.X, y = P.Y - Hub.Y; double r = FMath::Sqrt(x * x + y * y); const float W = FMath::Abs(FMath::RadiansToDegrees(FMath::Atan2(y, x)));
		auto Auf = [&](double n) { if (r > 1) { x *= n / r; y *= n / r; r = n; } }; const bool bSteg = P.Z > 170 && FMath::Abs(x - RH::BX) < 140 && FMath::Abs(P.Z - RH::BH) < 60;
		if (P.Z < 200) // Durchgang zur Schmiede und die Kammer dahinter
		{
			const FVector I = SchmiedeInnen(FVector(P.X, P.Y, 0)); double u = I.X, v = I.Y; const double s = v < 0 ? -1 : 1; bool bDrin = true;
			if (u > 60 && (FMath::Abs(v) > 98 || u > 95 + R)) { u = FMath::Clamp(u, 95. + R, 570. - R); v = FMath::Clamp(v, -310. + R, 310. - R); }
			else if (u > -64 && FMath::Abs(v) <= 98) v = FMath::Clamp(v, -98. + R, 98. - R);
			else if (u > -64 - R && FMath::Abs(v) < 98) { const FVector2D d(u + 64, v - s * 98); const double l = d.Size(); if (l < R && l > .1) { u = -64 + d.X / l * R; v = s * 98 + d.Y / l * R; } }
			else bDrin = false;
			if (bDrin) { const FVector N = Schmiede(float(u), float(v)); P.X = N.X; P.Y = N.Y; continue; }
		}
		if (r > 2360 - R) Auf(2360 - R);
		if (bSteg && r < RH::RT + 14 + R) { if (r < RH::RT - 20) x = FMath::Clamp(x, RH::BX - 84., RH::BX + 84.); }
		else if (P.Z > 45 || (A.Z > -10 && r > RH::RT + 5 && W < RH::W1 && !(W < RH::W0 && P.Z < 250))) { if (r < RH::RT + 12 + R) Auf(RH::RT + 12 + R); } // auf Treppe und Empore
		else if (W < 100.5f && RH::Treppe(W) > 28)
		{
			if (x > 0 && FMath::Abs(y) < 420 - R) { if (x > 1840) y = FMath::Clamp(y, -(x > 2130 ? 335. : 385.) + R, (x > 2130 ? 335. : 385.) - R); x = FMath::Min(x, 2330. - R); } else if (r > RH::RT - 18 - R) Auf(RH::RT - 18 - R);
			if (FMath::Abs(x - RH::BX) < 145 + R && FMath::Abs(y) > 1210 - R) { const double dx = 145 + R - FMath::Abs(x - RH::BX), dy = FMath::Abs(y) - (1210 - R); if (dy < dx) y = (y > 0 ? 1 : -1) * (1210 - R); else x = RH::BX + (x > RH::BX ? 1 : -1) * (145 + R); } // Widerlager der Bruecke
		}
		P.X = Hub.X + x; P.Y = Hub.Y + y;
	}
	if (bT) *bT = FVector::DistSquared2D(A, P) > .01; return P;
}
FVector AWRWelt::Raus(FVector P, float R, EOrt Ort, bool* bT) const
{
	if (Ort == EOrt::Traum) return RausTraum(P, R, bT); if (Ort == EOrt::Mauer) return RausMauer(P, R, bT); if (Ort == EOrt::Hub) return RausHub(P, R, bT); if (Ort == EOrt::Hof) return P;
	const FVector2D V = Ort == EOrt::Gruft ? FVector2D(130, -GruftY + 18) : Ort == EOrt::Saal ? FVector2D(SaalX + 20, -SaalY + 40) : FVector2D(SaalX + 20, -SaalY + 40), B = Ort == EOrt::Gruft ? FVector2D(GruftX - 20, GruftY - 18) : FVector2D(SaalEnde - 20, SaalY - 40);
	const FVector A = P;
	for (int32 k = 0; k < 3; ++k)
	{
		for (const FKreis& K : Kreise) { const FVector2D d = FVector2D(P) - K.M; const double l = d.Size(), m = K.R + R; if (l < m) { const FVector2D n = l > .1 ? d / l : FVector2D(-1, 0); P.X = K.M.X + n.X * m; P.Y = K.M.Y + n.Y * m; } }
		for (const FKasten& K : Kaesten) if (K.H > 0)
		{
			const FVector2D N(FMath::Clamp(P.X, K.Von.X, K.Bis.X), FMath::Clamp(P.Y, K.Von.Y, K.Bis.Y)), d = FVector2D(P) - N; const double l = d.Size();
			if (l > .01) { if (l < R) { P.X = N.X + d.X / l * R; P.Y = N.Y + d.Y / l * R; } }
			else { const double a[4] = { P.X - K.Von.X, K.Bis.X - P.X, P.Y - K.Von.Y, K.Bis.Y - P.Y }; int32 m = 0; for (int32 i = 1; i < 4; ++i) if (a[i] < a[m]) m = i; if (m == 0) P.X = K.Von.X - R; else if (m == 1) P.X = K.Bis.X + R; else if (m == 2) P.Y = K.Von.Y - R; else P.Y = K.Bis.Y + R; }
		}
		P.X = FMath::Clamp(P.X, V.X + R, B.X - R); P.Y = FMath::Clamp(P.Y, V.Y + R, B.Y - R);
	}
	if (bT) *bT = FVector::DistSquared2D(A, P) > .01;
	return P;
}
float AWRWelt::Sicht(const FVector& A, const FVector& B, EOrt Ort) const
{
	if (Ort == EOrt::Traum) return SichtTraum(A, B); if (Ort == EOrt::Mauer) return SichtMauer(A, B); float T = 1; const FVector D = B - A; constexpr float Rand = 22;
	auto Ebene = [&](double a, double d, double Grenze, bool bMax) { const double z = a + d; if (bMax ? z > Grenze : z < Grenze) if (FMath::Abs(d) > 1e-3) T = FMath::Min(T, float(FMath::Clamp((Grenze - a) / d, 0., 1.))); };
	if (Ort == EOrt::Gruft) { Ebene(A.X, D.X, 40, false); Ebene(A.X, D.X, GruftX - 30, true); Ebene(A.Y, D.Y, -GruftY + Rand + 14, false); Ebene(A.Y, D.Y, GruftY - Rand - 14, true); Ebene(A.Z, D.Z, 560, true); }
	else if (Ort == EOrt::Hub)
	{
		for (int32 i = 1; i <= 28; ++i) // in Schritten, weil hier Treppen, Bruecke und Empore uebereinander liegen
		{
			const float t = i / 28.f; const FVector Q = A + D * t; const FVector2D q(Q.X - Hub.X, Q.Y - Hub.Y); const float r = q.Size(), W = FMath::Abs(FMath::RadiansToDegrees(FMath::Atan2(q.Y, q.X))); const bool bNi = q.X > 0 && FMath::Abs(q.Y) < 370 && Q.Z < 400;
			bool bZu = r > 2330 || Q.Z < (r < RH::RB ? -132 : r < RH::RS ? -110 + (r - RH::RB) * .25f : 16) || (r > RH::RT - 25 && W < RH::W1 && !bNi && Q.Z < RH::Treppe(W) + 50); if (FMath::Abs(q.X - RH::BX) < 155 && FMath::Abs(q.Y) < RH::BE && Q.Z < RH::Steg(q.Y) + 28 && Q.Z > RH::Unter(q.Y) - 12) bZu = true;
			if (r > 2290) { const FVector I = SchmiedeInnen(Q); const double v = FMath::Abs(I.Y); if ((I.X > -130 && I.X <= 112 && v < 84 && Q.Z < 285) || (I.X > 112 && I.X < 690 && v < 292 && Q.Z < 200 + 290 * FMath::Sqrt(FMath::Max(0., 1 - FMath::Square(v / 300))))) bZu = Q.Z < 16; }
			if (bZu) { T = FMath::Min(T, FMath::Max(0.f, (i - 1.4f) / 28)); break; }
		}
	}
	else if (A.X < SaalEnde - 30) { Ebene(A.X, D.X, SaalX + Rand + 16, false); if (Ort == EOrt::Saal) Ebene(A.X, D.X, SaalEnde - Rand - 16, true); Ebene(A.Y, D.Y, -SaalY + 50, false); Ebene(A.Y, D.Y, SaalY - 50, true); Ebene(A.Z, D.Z, 1250, true); }
	else if (B.X < SaalEnde + 90) { Ebene(A.Y, D.Y, -215, false); Ebene(A.Y, D.Y, 215, true); }
	if (Ort != EOrt::Hub) Ebene(A.Z, D.Z, 14, false);
	const FVector2D a(A), d(D); const double dd = d.SizeSquared();
	if (dd > 1) for (const FKreis& K : Kreise)
	{
		const FVector2D m = a - K.M; const double r = K.R - 22 + Rand, b = m | d, c = m.SizeSquared() - r * r; if (c <= 0) continue; const double q = b * b - dd * c; if (q <= 0) continue; const double t = (-b - FMath::Sqrt(q)) / dd;
		if (t > 0 && t < T && A.Z + D.Z * t < K.H) T = float(t);
	}
	return FMath::Max(T, .06f);
}
void AWRWelt::SetzeGuete(int32 G)
{
	int32 i = 0; for (FFackel& F : Fackeln) { F.L->SetCastShadows(G >= 2 || (G == 1 && i % 2 == 0)); ++i; }
	Dunst->SetVolumetricFog(G >= 1);
}
