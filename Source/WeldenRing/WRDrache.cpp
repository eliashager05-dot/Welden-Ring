#include "WRDrache.h"
#include "Components/PointLightComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Engine/SkeletalMesh.h"

AWRDrache::AWRDrache()
{
	PrimaryActorTick.bCanEverTick = false; RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Wurzel"));
	Netz = CreateDefaultSubobject<UPoseableMeshComponent>(TEXT("Netz")); Netz->SetupAttachment(RootComponent); Netz->SetCollisionEnabled(ECollisionEnabled::NoCollision); Netz->SetBoundsScale(2);
	Licht = CreateDefaultSubobject<UPointLightComponent>(TEXT("Licht")); Licht->SetupAttachment(RootComponent); Licht->SetRelativeLocation(FVector(420, 260, -430)); Licht->SetIntensityUnits(ELightUnits::Candelas); Licht->SetIntensity(46); Licht->SetLightColor(FLinearColor(1, .74f, .52f)); Licht->SetAttenuationRadius(1500); Licht->SetSourceRadius(80); Licht->SetCastShadows(false); Licht->SetVolumetricScatteringIntensity(0);
}
void AWRDrache::Baue()
{
	USkeletalMesh* M = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/WR/Welt/Drache/SKM_Drache.SKM_Drache")); if (!M) { UE_LOG(LogTemp, Error, TEXT("WR Drache fehlt")); return; }
	Netz->SetSkinnedAssetAndUpdate(M); const FReferenceSkeleton& R = M->GetRefSkeleton(); const int32 N = R.GetNum(); Ruhe.SetNum(N); Eltern.SetNum(N); Namen.SetNum(N);
	for (int32 i = 0; i < N; ++i) { Eltern[i] = R.GetParentIndex(i); Namen[i] = R.GetBoneName(i); Ruhe[i] = R.GetRefBonePose()[i]; if (Eltern[i] >= 0) Ruhe[i] = Ruhe[i] * Ruhe[Eltern[i]]; }
	SetActorHiddenInGame(true);
}
void AWRDrache::Zeige(const FVector& Ort, const FRotator& Dreh, float D)
{
	SetActorLocationAndRotation(Ort, Dreh); const float Alt = Uhr; Uhr += D * Tempo; bSchlag = FMath::FloorToInt(Alt) != FMath::FloorToInt(Uhr);
	if (!Ruhe.Num()) return;
	// Abschlag schnell und mit gestreckter Schwinge, Aufschlag langsam und angewinkelt
	const float p = FMath::Frac(Uhr), Ab = .42f; const float Hub = p < Ab ? FMath::Cos(PI * p / Ab) : -FMath::Cos(PI * (p - Ab) / (1 - Ab)); const float Falt = p < Ab ? 0 : FMath::Sin(PI * (p - Ab) / (1 - Ab)); const float Nach = FMath::Sin(2 * PI * (p - .18f)); const float t = GetWorld()->GetTimeSeconds();
	// Drehungen in Grad im Raum des Drachen: X vorn, Y rechts, Z oben;
	auto Q = [](float Roll, float Nick, float Gier) { return FQuat(FVector::ForwardVector, FMath::DegreesToRadians(Roll)) * FQuat(FVector::RightVector, FMath::DegreesToRadians(Nick)) * FQuat(FVector::UpVector, FMath::DegreesToRadians(Gier)); };
	TArray<FQuat> G; G.SetNum(Ruhe.Num()); TArray<FVector> O; O.SetNum(Ruhe.Num());
	for (int32 i = 0; i < Ruhe.Num(); ++i)
	{
		const FString N = Namen[i].ToString(); FQuat E = FQuat::Identity; const bool bL = N.EndsWith(TEXT("_l")); const float s = bL ? -1.f : 1.f; // links liegt bei -Y, positiv hebt rechts
		if (N == TEXT("brust")) E = Q(0, Hub * 3 * Kraft, Biegung * .08f);
		else if (N.StartsWith(TEXT("hals"))) { const int32 k = N[4] - '1'; E = Q(0, -Hub * 2.5f * Kraft + (k == 0 ? -6.f : 2.f) + Blick * .22f + 1.5f * FMath::Sin(t * 1.3f - k), Biegung * .22f + 2 * FMath::Sin(t * .9f - k * .7f)); }
		else if (N == TEXT("kopf")) E = Q(0, 6 + Blick * .34f + Hub * 2 * Kraft, Biegung * .15f);
		else if (N == TEXT("kiefer")) E = Q(0, 4 + Maul * 32, 0);
		else if (N.StartsWith(TEXT("schwanz"))) { const int32 k = N[7] - '1'; E = Q(0, 2.5f * FMath::Sin(2 * PI * (Uhr - .12f * k)) * Kraft + 2, -Biegung * .20f + (3 + k) * FMath::Sin(t * 1.6f - k * .8f)); }
		else if (N.StartsWith(TEXT("arm_"))) E = Q(s * (Hub * 34 * Kraft + 8), 0, s * Falt * 10 * Kraft);
		else if (N.StartsWith(TEXT("unterarm_"))) E = Q(s * (Hub * 13 * Kraft - Falt * 26 * Kraft), 0, -s * Falt * 16 * Kraft);
		else if (N.StartsWith(TEXT("finger"))) { const int32 k = N[6] - '1'; E = Q(s * (-Nach * (13 - k * 3) * Kraft), 0, s * Falt * (16 - k * 6) * Kraft); }
		else if (N.StartsWith(TEXT("schenkel_"))) E = Q(0, FMath::Lerp(62.f, -8.f, Beine), 0);
		else if (N.StartsWith(TEXT("wade_"))) E = Q(0, FMath::Lerp(-22.f, -6.f, Beine), 0);
		else if (N.StartsWith(TEXT("fuss_"))) E = Q(0, FMath::Lerp(48.f, 8.f, Beine), 0);
		else if (N.StartsWith(TEXT("zehen_"))) E = Q(0, FMath::Lerp(-34.f, 42.f, Krallen), 0);
		else if (N.StartsWith(TEXT("daumen_"))) E = Q(0, FMath::Lerp(26.f, -38.f, Krallen), 0);
		const int32 e = Eltern[i]; G[i] = e >= 0 ? G[e] * E : E; O[i] = e >= 0 ? O[e] + G[e].RotateVector(Ruhe[i].GetTranslation() - Ruhe[e].GetTranslation()) : Ruhe[i].GetTranslation();
		const FTransform Raum(G[i] * Ruhe[i].GetRotation(), O[i], Ruhe[i].GetScale3D());
		if (Netz->BoneSpaceTransforms.IsValidIndex(i)) { if (e >= 0) { const FTransform Er(G[e] * Ruhe[e].GetRotation(), O[e], Ruhe[e].GetScale3D()); Netz->BoneSpaceTransforms[i] = Raum.GetRelativeTransform(Er); } else Netz->BoneSpaceTransforms[i] = Raum; }
	}
	Netz->MarkRefreshTransformDirty(); Netz->RefreshBoneTransforms();
}
FVector AWRDrache::Griff() const { auto K = [this](const TCHAR* N) { return Netz->GetBoneLocationByName(N, EBoneSpaces::WorldSpace); }; return (K(TEXT("zehen_l")) + K(TEXT("zehen_r"))) * .5 - GetActorUpVector() * 28; }
FVector AWRDrache::Kopf() const { return Netz->GetBoneLocationByName(TEXT("kopf"), EBoneSpaces::WorldSpace); }
