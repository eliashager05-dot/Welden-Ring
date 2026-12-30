#include "WRWelt.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SkyLightComponent.h"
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
		const FString T(N); if (T.StartsWith(TEXT("Glas_")) || T == TEXT("Spinnweb") || T == TEXT("Grasbueschel")) { C->SetCastShadow(false); C->bAffectDistanceFieldLighting = false; }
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
	// Aschealtar: Rastpunkt am Anfang
	S(TEXT("Aschealtar"), Altar, 60); Hindernis(Altar, 62, 100); AltarLicht = Licht(Altar + FVector(0, 0, 120), FLinearColor(1, .36f, .10f), 34, 700, true, 14); Flamme(Altar + FVector(0, 0, 78), 34, false);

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

	// ---- Tal hinter dem Thron ----
	S(TEXT("Boden_A"), FVector(8540, 0, -1)); S(TEXT("Gelaende"), FVector(8900, 0, -8));
	{ UStaticMeshComponent* Ri = Einzeln(TEXT("Riesenring"), FVector(44000, 600, 2900), 88, FVector(1.15f)); Ri->AddLocalRotation(FRotator(150, 0, 0)); for (int32 i = 0; i < Ri->GetNumMaterials(); ++i) if (Ri->GetMaterialSlotNames()[i].ToString().StartsWith(TEXT("Glut"))) Ri->CreateDynamicMaterialInstance(i)->SetScalarParameterValue(TEXT("Glut"), 45); } S(TEXT("Ruinenbogen"), FVector(10350, -560, -120), 90, FVector(1.4f)); Hindernis(FVector(10350, -480, 0), 95, 900); Hindernis(FVector(10350, 480, 0), 95, 900); S(TEXT("Ruinenbogen"), FVector(13600, 1500, -300), 105, FVector(1.4f)); S(TEXT("Ruinenbogen"), FVector(17000, -2600, -500), 60, FVector(1.8f));
	for (int32 i = 0; i < 16; ++i) S(TEXT("Baum"), FVector(R(9800, 21000), (i % 2 ? 1 : -1) * R(600, 4200), -60 - i * 12), R(0, 360), FVector(R(.9f, 1.8f)));
	for (int32 i = 0; i < 9; ++i) S(TEXT("Fels"), FVector(R(12000, 25000), (i % 2 ? 1 : -1) * R(2600, 7600), -500), R(0, 360), FVector(R(.8f, 2.2f)));
	for (int32 i = 0; i < 1500; ++i) { const float X = R(9000, 13500), Y = R(-1500, 1500); S(TEXT("Grasbueschel"), FVector(X, Y, Bodenhoehe(FVector(X, Y, 0), EOrt::Tal) - 4), R(0, 360), FVector(R(.9f, 1.7f))); }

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
	HimmelMat->SetScalarParameterValue(TEXT("Tag"), Tag); HimmelMat->SetScalarParameterValue(TEXT("Hell"), FMath::Lerp(.30f, .42f, Tag)); Himmelslicht->SetIntensity(FMath::Lerp(3.f, 1.f, Tag));
	Dunst->SetFogDensity(FMath::Lerp(.018f, .0024f, Tag)); Dunst->SetSecondFogDensity(FMath::Lerp(.09f, .03f, Tag));
	// Nach dem Sieg versinkt der Thron und gibt den Weg zum Tor frei
	ThronStueck->SetRelativeLocation(FVector(8250, 0, -720 * FMath::SmoothStep(0.f, .8f, AusgangAuf))); Kaesten[ThronKasten].H = AusgangAuf > .7f ? -1 : 500;
	const FVector A = FMath::Lerp(FVector(.30, .60, -.74), FVector(-.93, -.10, -.26), Tag).GetSafeNormal(); 
	Mond->SetWorldRotation(A.Rotation()); Mond->SetIntensity(FMath::Lerp(6.f, 7.f, Tag)); Mond->SetLightColor(FMath::Lerp(FLinearColor(.56f, .70f, 1), FLinearColor(1, .62f, .30f), Tag)); Mond->SetVolumetricScatteringIntensity(FMath::Lerp(6.f, 3.f, Tag));
	Dunst->SetFogInscatteringColor(FMath::Lerp(FMath::Lerp(FLinearColor(.010f, .014f, .022f), FLinearColor(.045f, .012f, .006f), Wut), FLinearColor(.20f, .115f, .05f), Tag));
}
void AWRWelt::Nebel(float St, float Auf, float Da, float HY, float HZ) { NebelMat->SetScalarParameterValue(TEXT("Hell"), .27f); NebelMat->SetScalarParameterValue(TEXT("Stoss"), St); NebelMat->SetScalarParameterValue(TEXT("Auf"), Auf); NebelMat->SetScalarParameterValue(TEXT("Da"), Da); NebelMat->SetScalarParameterValue(TEXT("HandX"), HY / 100); NebelMat->SetScalarParameterValue(TEXT("HandY"), 4.05f - HZ / 100); Wand->SetVisibility(Da > .01f); }

float AWRWelt::Bodenhoehe(const FVector& P, EOrt Ort) const
{
	return 0;
}
FVector AWRWelt::Raus(FVector P, float R, EOrt Ort, bool* bT) const
{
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
		if (Ort == EOrt::Tal && P.X > SaalEnde - 60) { P.X = FMath::Min(P.X, 11800.); P.Y = P.X < SaalEnde + 70 ? FMath::Clamp(P.Y, -230. + R, 230. - R) : FMath::Clamp(P.Y, -900., 900.); continue; }
		P.X = FMath::Clamp(P.X, V.X + R, B.X - R); P.Y = FMath::Clamp(P.Y, V.Y + R, B.Y - R);
	}
	if (bT) *bT = FVector::DistSquared2D(A, P) > .01;
	return P;
}
float AWRWelt::Sicht(const FVector& A, const FVector& B, EOrt Ort) const
{
	float T = 1; const FVector D = B - A; constexpr float Rand = 22;
	auto Ebene = [&](double a, double d, double Grenze, bool bMax) { const double z = a + d; if (bMax ? z > Grenze : z < Grenze) if (FMath::Abs(d) > 1e-3) T = FMath::Min(T, float(FMath::Clamp((Grenze - a) / d, 0., 1.))); };
	if (Ort == EOrt::Gruft) { Ebene(A.X, D.X, 40, false); Ebene(A.X, D.X, GruftX - 30, true); Ebene(A.Y, D.Y, -GruftY + Rand + 14, false); Ebene(A.Y, D.Y, GruftY - Rand - 14, true); Ebene(A.Z, D.Z, 560, true); }
	else if (A.X < SaalEnde - 30) { Ebene(A.X, D.X, SaalX + Rand + 16, false); if (Ort == EOrt::Saal) Ebene(A.X, D.X, SaalEnde - Rand - 16, true); Ebene(A.Y, D.Y, -SaalY + 50, false); Ebene(A.Y, D.Y, SaalY - 50, true); Ebene(A.Z, D.Z, 1250, true); }
	else if (B.X < SaalEnde + 90) { Ebene(A.Y, D.Y, -215, false); Ebene(A.Y, D.Y, 215, true); }
	Ebene(A.Z, D.Z, 14, false);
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
