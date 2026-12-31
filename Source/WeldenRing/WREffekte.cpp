#include "WREffekte.h"
#include "Components/DecalComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"

static constexpr int32 Vorrat = 1400;
static float Z(float A, float B) { return FMath::FRandRange(A, B); }
static UMaterialInterface* Mat(const TCHAR* N) { return LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/WR/Welt/Mat/%s.%s"), N, N)); }

AWREffekte::AWREffekte()
{
	PrimaryActorTick.bCanEverTick = false; RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Wurzel"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> P(TEXT("/Engine/BasicShapes/Plane")), R(TEXT("/Engine/BasicShapes/Cylinder")); Platte = P.Object; Rohr = R.Object;
	Karten = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Karten")); Karten->SetupAttachment(RootComponent); Karten->SetCollisionEnabled(ECollisionEnabled::NoCollision); Karten->SetCastShadow(false); Karten->bAffectDistanceFieldLighting = false; Karten->bAffectDynamicIndirectLighting = false; Karten->NumCustomDataFloats = 6;
}

void AWREffekte::Baue()
{
	Karten->SetStaticMesh(Platte); Karten->SetMaterial(0, Mat(TEXT("M_Teilchen")));
	FTeil Tot; FMemory::Memzero(Tot); Tot.Leben = -1; Liste.Init(Tot, Vorrat); Lagen.Init(FTransform(FQuat::Identity, FVector(0, 0, -5000), FVector(.0001)), Vorrat); Werte.SetNumZeroed(Vorrat * 6);
	Karten->AddInstances(Lagen, false, true);
	for (int32 i = 0; i < 5; ++i) { UPointLightComponent* L = NewObject<UPointLightComponent>(this); L->SetupAttachment(RootComponent); L->SetIntensityUnits(ELightUnits::Candelas); L->SetIntensity(0); L->SetAttenuationRadius(900); L->SetCastShadows(false); L->RegisterComponent(); L->SetVisibility(false); Lichter.Add(L); LichtStand.Add(FVector4f(0, 0, 0, 0)); }
	for (int32 i = 0; i < 28; ++i) { UDecalComponent* D = NewObject<UDecalComponent>(this); D->SetupAttachment(RootComponent); D->DecalSize = FVector(30, 50, 50); D->SetVisibility(false); D->RegisterComponent(); Flecken.Add(D); }
	auto Flaeche = [this](UStaticMesh* M, const TCHAR* Ma, TArray<TObjectPtr<UStaticMeshComponent>>& L, TArray<TObjectPtr<UMaterialInstanceDynamic>>& LM) { UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this); C->SetupAttachment(RootComponent); C->SetStaticMesh(M); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetCastShadow(false); C->bAffectDistanceFieldLighting = false; C->SetVisibility(false); C->RegisterComponent(); UMaterialInstanceDynamic* D = UMaterialInstanceDynamic::Create(Mat(Ma), this); for (int32 i = 0; i < C->GetNumMaterials(); ++i) C->SetMaterial(i, D); L.Add(C); LM.Add(D); };
	for (int32 i = 0; i < 4; ++i) Flaeche(Platte, TEXT("M_Zone"), Zonen, ZonenMat);
	Flaeche(Platte, TEXT("M_Welle"), Wellen, WellenMat); Flaeche(Rohr, TEXT("M_Welle"), Wellen, WellenMat); WellenMat[1]->SetScalarParameterValue(TEXT("Ring"), 1); WellenMat[1]->SetScalarParameterValue(TEXT("Kacheln"), 40);
}

void AWREffekte::Neu(const FTeil& T) { Liste[Naechster] = T; Naechster = (Naechster + 1) % Vorrat; }

void AWREffekte::Schritt(float D, const FVector& Kamera, const FVector& Mitte)
{
	if (D > 0)
	{
		AscheRest += D * (34 * AscheDichte + 60 * GlutDichte);
		while (AscheRest >= 1)
		{
			AscheRest -= 1; const bool bG = Z(0, 1) < GlutDichte / (GlutDichte + AscheDichte * .55f + .01f); const FVector O = Mitte + FVector(Z(-1100, 1100), Z(-900, 900), Z(20, 620));
			Neu({ O, FVector(Z(-14, 14), Z(-14, 14), bG ? Z(15, 60) : Z(-34, -12)), bG ? FLinearColor(7, 1.3f, .12f) : FLinearColor(.10f, .10f, .11f), 0, Z(4, 8), bG ? Z(.8f, 2.f) : Z(1.2f, 3.2f), bG ? .4f : 1.5f, 0, .1f, bG ? 0.f : .8f, Z(0, 360), 1, 2, false });
		}
	}
	const float DD = FMath::Min(D, .05f); const double Zeit = GetWorld()->GetTimeSeconds();
	for (int32 i = 0; i < Vorrat; ++i)
	{
		FTeil& T = Liste[i]; float* W = &Werte[i * 6];
		if (T.Leben <= 0) { Lagen[i].SetScale3D(FVector(.0001)); W[3] = 0; continue; }
		T.Alter += D; if (T.Alter >= T.Leben) { T.Leben = -1; Lagen[i].SetScale3D(FVector(.0001)); W[3] = 0; continue; }
		T.V.Z -= T.Schwere * DD; T.V *= FMath::Exp(-T.Bremse * DD); if (T.Art == 2) T.V += FVector(FMath::Sin(Zeit * 1.3 + i), FMath::Cos(Zeit * 1.1 + i * 2), 0) * 22 * DD;
		T.P += T.V * DD;
		if (T.bBoden && T.P.Z < Grund + 1.5) { T.P.Z = Grund + 1.5; T.V.Z = FMath::Abs(T.V.Z) * .3; T.V *= .6; }
		const float A = T.Alter / T.Leben, G = FMath::Lerp(T.Von, T.Bis, FMath::Sqrt(A)) / 50; const FVector K = (Kamera - T.P).GetSafeNormal();
		if (T.Art == 1) { const FVector X = T.V.GetSafeNormal(); Lagen[i] = FTransform(FRotationMatrix::MakeFromXZ(X, K).ToQuat(), T.P, FVector(G * (1 + T.V.Size() * T.Lang * .02f), G, 1)); }
		else Lagen[i] = FTransform(FQuat(K, FMath::DegreesToRadians(T.Dreh + T.Alter * 20)) * FRotationMatrix::MakeFromZX(K, FVector::UpVector).ToQuat(), T.P, FVector(G, G, 1));
		const float E = FMath::Min(1.f, T.Alter / (T.Leben * (T.Art == 1 ? .02f : .15f))) * (T.Art == 1 ? 1 - A * A : 1 - A);
		W[0] = T.F.R; W[1] = T.F.G; W[2] = T.F.B; W[3] = E * T.F.A; W[4] = T.Dichte; W[5] = T.Art;
	}
	Karten->SetCustomData(0, Vorrat - 1, Werte, false); Karten->BatchUpdateInstancesTransforms(0, Lagen, true, true, true);
	for (int32 i = 0; i < Lichter.Num(); ++i) { FVector4f& S = LichtStand[i]; if (S.X <= 0) continue; S.X -= D; const float A = FMath::Clamp(S.X / S.Y, 0.f, 1.f); Lichter[i]->SetIntensity(S.Z * A * A); if (S.X <= 0) Lichter[i]->SetVisibility(false); }
}

void AWREffekte::Leere()
{
	for (FTeil& T : Liste) T.Leben = -1;
	for (UDecalComponent* D : Flecken) D->SetVisibility(false);
	for (int32 i = 0; i < Zonen.Num(); ++i) ZoneAus(i);
	for (UStaticMeshComponent* W : Wellen) W->SetVisibility(false);
	for (int32 i = 0; i < Lichter.Num(); ++i) { LichtStand[i] = FVector4f(0, 0, 0, 0); Lichter[i]->SetVisibility(false); }
}

void AWREffekte::Funken(const FVector& O, const FVector& R, int32 N, bool bGold, float K)
{
	for (int32 i = 0; i < N; ++i) { const FVector V = (R.GetSafeNormal() + FMath::VRand() * .85).GetSafeNormal() * Z(180, 950) * K; Neu({ O + FMath::VRand() * 3, V, bGold ? FLinearColor(26, 13, 2.6f) : FLinearColor(20, 9, 3), 0, Z(.18f, .7f), Z(.7f, 1.6f), .3f, 980, 1.6f, 0, 0, 1, 1, true }); }
	Blitz(O + R.GetSafeNormal() * 20, bGold ? FLinearColor(1, .68f, .25f) : FLinearColor(1, .6f, .3f), K < 1 ? 55 : bGold ? 260 : 90, bGold ? .28f : .12f);
}
void AWREffekte::Blut(const FVector& O, const FVector& R, int32 N, float Boden, float K)
{
	for (int32 i = 0; i < N; ++i) { const FVector V = (R.GetSafeNormal() + FMath::VRand() * .6 + FVector(0, 0, .35)).GetSafeNormal() * Z(90, 420) * K; Neu({ O, V, FLinearColor(.045f, .002f, .002f), 0, Z(.3f, .8f), Z(1, 2.6f), 1, 980, .8f, .95f, Z(0, 360), .5f, uint8(i % 3 ? 1 : 2), true }); }
	Neu({ O, R.GetSafeNormal() * 60 * K, FLinearColor(.05f, .003f, .003f, .6f), 0, .35f, 7 * K, 26 * K, 60, 3, .8f, Z(0, 360), 1, 0, false });
	Fleck(FVector(O.X + R.X * Z(20, 70), O.Y + R.Y * Z(20, 70), Boden), Z(20, 44), false);
}
void AWREffekte::Staub(const FVector& O, int32 N, float W, float G) { for (int32 i = 0; i < N; ++i) { const float a = Z(0, 2 * PI); const FVector R(FMath::Cos(a), FMath::Sin(a), 0); Neu({ O + R * Z(0, W * .5f), R * Z(.4f, 1.6f) * W + FVector(0, 0, Z(10, 70)), FLinearColor(.055f, .052f, .050f, .7f), 0, Z(.7f, 1.8f), G * .5f, G * Z(1.4f, 2.4f), -8, 2.4f, .9f, Z(0, 360), 1, 0, false }); } }
void AWREffekte::Dampf(const FVector& O, float W, int32 N) { for (int32 i = 0; i < N; ++i) Neu({ O + FVector(Z(-W, W), Z(-W, W), Z(0, 12)), FVector(Z(-14, 14), Z(-14, 14), Z(60, 170)), FLinearColor(.13f, .13f, .135f, .42f), 0, Z(.7f, 1.7f), Z(5, 9), Z(26, 44), -30, 1.4f, .9f, Z(0, 360), 1, 0, false }); }
void AWREffekte::Glut(const FVector& O, float W, int32 N, float Auf) { for (int32 i = 0; i < N; ++i) Neu({ O + FMath::VRand() * W, FMath::VRand() * 50 + FVector(0, 0, Z(.3f, 1.3f) * Auf), FLinearColor(13, 3.2f, .3f), 0, Z(.5f, 1.7f), Z(.8f, 2), .3f, -40, .8f, 0, Z(0, 360), 1, 2, false }); }
void AWREffekte::Asche(const FVector& O, float W, int32 N) { for (int32 i = 0; i < N; ++i) Neu({ O + FMath::VRand() * W, FMath::VRand() * 45 + FVector(0, 0, Z(10, 90)), FLinearColor(.09f, .085f, .085f), 0, Z(1.2f, 3.4f), Z(1.5f, 4), 1.5f, -14, .7f, .9f, Z(0, 360), 1, 2, false }); }
void AWREffekte::Rauch(const FVector& O, float W, int32 N) { for (int32 i = 0; i < N; ++i) { const float a = Z(0, 2 * PI), r = W * FMath::Sqrt(Z(.02f, 1)), g = Z(0, 1); Neu({ O + FVector(FMath::Cos(a) * r, FMath::Sin(a) * r, Z(0, 30)), FVector(-FMath::Sin(a), FMath::Cos(a), 0) * Z(10, 60) + FVector(0, 0, Z(25, 95)), FMath::Lerp(FLinearColor(.20f, .215f, .17f, .75f), FLinearColor(.29f, .31f, .13f, .75f), g), 0, Z(2.2f, 4.2f), Z(30, 60), Z(120, 210), -12, .5f, .8f, Z(0, 360), 1, 0, false }); } }
void AWREffekte::Schatten(const FVector& O, float W, int32 N) { for (int32 i = 0; i < N; ++i) { const float a = Z(0, 2 * PI), r = W * FMath::Sqrt(Z(.02f, 1)); Neu({ O + FVector(FMath::Cos(a) * r * .5f, FMath::Sin(a) * r * .5f, Z(-60, 90)), FVector(FMath::Cos(a), FMath::Sin(a), 0) * Z(20, 130) + FVector(0, 0, Z(10, 80)), FMath::Lerp(FLinearColor(.010f, .013f, .018f, .85f), FLinearColor(.030f, .042f, .055f, .7f), Z(0, 1)), 0, Z(.5f, 1.3f), Z(16, 34), Z(70, 120), -20, 1.6f, .7f, Z(0, 360), 1, 0, false }); } }
void AWREffekte::Flamme(const FVector& O, const FVector& V, float G)
{
	Neu({ O, V * .35f + FVector(Z(-20, 20), Z(-20, 20), Z(40, 110)), FLinearColor(1.5f, .30f, .035f, .45f), 0, Z(.16f, .38f), G * .8f, G * .15f, -220, 1.5f, .25f, Z(0, 360), 1, 0, false });
	if (Z(0, 1) < .3f) Neu({ O, V * .3f + FVector(0, 0, Z(50, 120)), FLinearColor(.012f, .010f, .010f, .6f), 0, Z(.5f, 1.f), G * .8f, G * 1.9f, -60, 1.2f, .9f, Z(0, 360), 1, 0, false });
}
void AWREffekte::Blitz(const FVector& O, const FLinearColor& F, float S, float T)
{
	UPointLightComponent* L = Lichter[LichtNr]; L->SetWorldLocation(O); L->SetLightColor(F); S *= .16f; L->SetIntensity(S); L->SetVisibility(true); LichtStand[LichtNr] = FVector4f(T, T, S, 0); LichtNr = (LichtNr + 1) % Lichter.Num(); }
void AWREffekte::Fleck(const FVector& O, float G, bool bBrand)
{
	UDecalComponent* D = Flecken[FleckNr]; FleckNr = (FleckNr + 1) % Flecken.Num(); UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(Mat(bBrand ? TEXT("M_Brand") : TEXT("M_Blut")), this); M->SetScalarParameterValue(TEXT("Zufall"), Z(0, 9));
	D->SetDecalMaterial(M); D->DecalSize = FVector(24, G, G); D->SetWorldLocationAndRotation(O, FRotator(-90, Z(0, 360), 0)); D->SetVisibility(true); D->MarkRenderStateDirty();
}
void AWREffekte::Zone(int32 Nr, const FVector& O, float R, float F, float Da, float B)
{
	Zonen[Nr]->SetVisibility(Da > .001f || B > .001f); Zonen[Nr]->SetWorldTransform(FTransform(FQuat::Identity, FVector(O.X, O.Y, 5 + Nr * .4), FVector(R / 50, R / 50, 1)));
	ZonenMat[Nr]->SetScalarParameterValue(TEXT("Fuell"), F); ZonenMat[Nr]->SetScalarParameterValue(TEXT("Da"), Da); ZonenMat[Nr]->SetScalarParameterValue(TEXT("Blitz"), B);
}
void AWREffekte::ZoneAus(int32 Nr) { Zonen[Nr]->SetVisibility(false); }
void AWREffekte::Welle(int32 Nr, const FVector& O, float Gier, const FVector& G, float Da)
{
	Wellen[Nr]->SetVisibility(Da > .001f); WellenMat[Nr]->SetScalarParameterValue(TEXT("Da"), Da); WellenMat[Nr]->SetScalarParameterValue(TEXT("Hell"), Nr ? 1.1f : 1.6f); if (Da <= .001f) return;
	if (Nr == 0) Wellen[0]->SetWorldTransform(FTransform((FRotator(0, Gier + 90, 0).Quaternion() * FRotator(0, 0, 90).Quaternion()), O + FVector(0, 0, G.Z * .5), FVector(G.Y / 100, G.Z / 100, 1)));
	else Wellen[1]->SetWorldTransform(FTransform(FQuat::Identity, O + FVector(0, 0, G.Z * .5), FVector(G.X / 50, G.X / 50, G.Z / 100)));
}
