#include "WRDrache.h"
#include "Components/PointLightComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Math/RotationMatrix.h"
#include "ReferenceSkeleton.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
	// Aus drache_haltung.py: Mitte des gepackten Arms (Halbmesser 7 cm) vom Knoechel aus und die Beugung, bei der jedes Glied am Arm anliegt
	const FVector Greifmitte(16.5, 0, -29.5);
	constexpr float BeugeZehe[3][3] = { { 89, 8, 49 }, { 89, 26, 55 }, { 89, 8, 49 } }, BeugeDaumen[2] = { -88, 7 };
	FQuat Dreh3(float Roll, float Nick, float Gier) { return FQuat(FVector::ForwardVector, FMath::DegreesToRadians(Roll)) * FQuat(FVector::RightVector, FMath::DegreesToRadians(Nick)) * FQuat(FVector::UpVector, FMath::DegreesToRadians(Gier)); }
}
AWRDrache::AWRDrache()
{
	PrimaryActorTick.bCanEverTick = false; RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Wurzel"));
	Netz = CreateDefaultSubobject<UPoseableMeshComponent>(TEXT("Netz")); Netz->SetupAttachment(RootComponent); Netz->SetCollisionEnabled(ECollisionEnabled::NoCollision); Netz->SetBoundsScale(2);
	Licht = CreateDefaultSubobject<UPointLightComponent>(TEXT("Licht")); Licht->SetupAttachment(RootComponent); Licht->SetRelativeLocation(FVector(420, 260, -430)); Licht->SetIntensityUnits(ELightUnits::Candelas); Licht->SetIntensity(46); Licht->SetLightColor(FLinearColor(1, .74f, .52f)); Licht->SetAttenuationRadius(1500); Licht->SetSourceRadius(80); Licht->SetCastShadows(false); Licht->SetVolumetricScatteringIntensity(0);
}
void AWRDrache::Baue()
{
	USkeletalMesh* M = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/WR/Welt/Drache/SKM_Drache.SKM_Drache")); if (!M) { UE_LOG(LogTemp, Error, TEXT("WR Drache fehlt")); return; }
	Netz->SetSkinnedAssetAndUpdate(M);
	for (int32 i = 0; i < Netz->GetNumMaterials(); ++i) if (UMaterialInstanceDynamic* I = Netz->CreateDynamicMaterialInstance(i)) // satteres Gold: der graue Himmel im Hof spiegelt sich sonst zu Silber
	{
		const FString Na = Netz->GetMaterialSlotNames().IsValidIndex(i) ? Netz->GetMaterialSlotNames()[i].ToString() : FString(); if (Na.Contains(TEXT("Auge"))) continue;
		if (Na.Contains(TEXT("Flughaut"))) I->SetScalarParameterValue(TEXT("Durchlass"), 1.0f); else { I->SetVectorParameterValue(TEXT("Ton"), FLinearColor(1.f, .74f, .36f)); I->SetScalarParameterValue(TEXT("Eigenlicht"), .06f); }
	}
	const FReferenceSkeleton& R = M->GetRefSkeleton(); const int32 N = R.GetNum(); Kn.SetNum(N);
	static const TPair<const TCHAR*, EArt> Tafel[] = { { TEXT("becken"), EArt::Becken }, { TEXT("lende"), EArt::Lende }, { TEXT("brust"), EArt::Brust }, { TEXT("hals"), EArt::Hals }, { TEXT("kopf"), EArt::Kopf }, { TEXT("kiefer"), EArt::Kiefer }, { TEXT("zunge"), EArt::Zunge }, { TEXT("kamm"), EArt::Kamm }, { TEXT("schwanz"), EArt::Schwanz }, { TEXT("arm_"), EArt::Arm }, { TEXT("unterarm_"), EArt::Unterarm }, { TEXT("hand_"), EArt::Hand }, { TEXT("finger"), EArt::Finger }, { TEXT("schenkel_"), EArt::Schenkel }, { TEXT("wade_"), EArt::Wade }, { TEXT("fuss_"), EArt::Fuss }, { TEXT("zehe"), EArt::Zehe }, { TEXT("daumen"), EArt::Daumen } };
	for (int32 i = 0; i < N; ++i)
	{
		FKnochen& K = Kn[i]; K.Name = R.GetBoneName(i); K.Eltern = R.GetParentIndex(i); K.Ruhe = R.GetRefBonePose()[i]; if (K.Eltern >= 0) K.Ruhe = K.Ruhe * Kn[K.Eltern].Ruhe;
		const FString S = K.Name.ToString().ToLower(); K.Seite = S.EndsWith(TEXT("_l")) ? -1.f : 1.f; // links liegt bei -Y, positiv hebt rechts
		for (const auto& T : Tafel) if (S.StartsWith(T.Key)) { K.Art = T.Value; const int32 L = FCString::Strlen(T.Key); if (S.Len() > L && FChar::IsDigit(S[L])) K.Nr = S[L] - '1'; if (K.Art == EArt::Finger || K.Art == EArt::Zehe) K.Glied = S[L + 1] - 'a'; else if (K.Art == EArt::Daumen) K.Glied = S[L] - 'a'; break; }
	}
	SetActorHiddenInGame(true);
}
/** Zwei Knochen vom Schenkel bis zum Knoechel und der Fuss selbst: die Greifmitte kommt auf das Ziel, die Querachse des Fusses auf den Arm */
void AWRDrache::Fuehre(int32 iFuss, TArray<FQuat>& G, TArray<FVector>& O) const
{
	const FKnochen& K = Kn[iFuss]; const float s = K.Seite; const int32 z = s < 0 ? 0 : 1, w = K.Eltern, h = Kn[w].Eltern; const FTransform T = GetActorTransform();
	const FVector Ziel = T.InverseTransformPosition(GreifZiel[z]), Al = T.InverseTransformVectorNoScale(GreifAchse[z]).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector);
	FVector Auf(-.35, .60 * s, 1); Auf = (Auf - Al * (Auf | Al)).GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector); FVector X = FVector::CrossProduct(Al, Auf); if ((X | FVector(1, .25 * s, 0)) < 0) X = -X;
	const FQuat Fuss = FRotationMatrix::MakeFromXZ(X, Auf).ToQuat(); const FVector Knoechel = FMath::Lerp(O[iFuss], Ziel - Fuss.RotateVector(Greifmitte), Greifen);
	const FVector a1 = Kn[w].Ruhe.GetTranslation() - Kn[h].Ruhe.GetTranslation(), a2 = K.Ruhe.GetTranslation() - Kn[w].Ruhe.GetTranslation(); const double l1 = a1.Size(), l2 = a2.Size();
	FVector d = Knoechel - O[h]; const double L = FMath::Clamp(d.Size(), FMath::Abs(l1 - l2) + 5, l1 + l2 - .5); d = d.GetSafeNormal(UE_SMALL_NUMBER, -FVector::UpVector);
	FVector Pol(1, .30 * s, .15); Pol = (Pol - d * (Pol | d)).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector); const double c = (l1 * l1 + L * L - l2 * l2) / (2 * L); const FVector Knie = O[h] + d * c + Pol * FMath::Sqrt(FMath::Max(0., l1 * l1 - c * c)), Ende = O[h] + d * L;
	const FVector n0 = FVector::CrossProduct(a1, a2), n1 = FVector::CrossProduct(Knie - O[h], Ende - Knie); auto Raum = [](const FVector& V, const FVector& N) { return FRotationMatrix::MakeFromXZ(V, N).ToQuat(); };
	G[h] = Raum(Knie - O[h], n1) * Raum(a1, n0).Inverse(); G[w] = Raum(Ende - Knie, n1) * Raum(a2, n0).Inverse(); O[w] = Knie; O[iFuss] = Ende; G[iFuss] = FQuat::Slerp(G[iFuss], Fuss, Greifen);
}
void AWRDrache::Zeige(const FVector& Ort, const FRotator& Dreh, float D)
{
	SetActorLocationAndRotation(Ort, Dreh); const float Alt = Uhr; Uhr += D * Tempo; bSchlag = FMath::FloorToInt(Alt) != FMath::FloorToInt(Uhr);
	if (!Kn.Num()) return;
	// Abschlag schnell und mit gestreckter Schwinge, Aufschlag langsam und angewinkelt; die Finger biegen sich gegen die Luft und haengen nach
	const float p = FMath::Frac(Uhr), Ab = .42f; const bool bAb = p < Ab; const float Hub = bAb ? FMath::Cos(PI * p / Ab) : -FMath::Cos(PI * (p - Ab) / (1 - Ab)), Falt = bAb ? 0 : FMath::Sin(PI * (p - Ab) / (1 - Ab)), Zug = bAb ? FMath::Sin(PI * p / Ab) : 0;
	const float Kr = Kraft * (1 - Falten), t = GetWorld()->GetTimeSeconds(); auto Sin = [](float x) { return FMath::Sin(x); }; auto Li = [](float a, float b, float x) { return a + (b - a) * x; };
	// Drehungen in Grad im Raum des Drachen: X vorn, Y rechts, Z oben. G dreht aus der Ruhe, O ist der Ort des Gelenks
	const int32 N = Kn.Num(); TArray<FQuat> G; G.SetNum(N); TArray<FVector> O; O.SetNum(N);
	for (int32 i = 0; i < N; ++i)
	{
		const FKnochen& K = Kn[i]; const float s = K.Seite; const int32 k = K.Nr, g = K.Glied, e = K.Eltern; FQuat E = FQuat::Identity;
		static constexpr float HalsNick[] = { -5, -2, 0, 1.5f, 2.5f, 3 }, Welle[] = { 7, 9, 11 }, FaltGlied[] = { 0, 4, 3 };
		switch (K.Art)
		{
		case EArt::Becken: E = Dreh3(0, -Hub * 1.5f * Kr, 0); break;
		case EArt::Lende: E = Dreh3(0, Hub * 1.5f * Kr, Biegung * .06f); break;
		case EArt::Brust: E = Dreh3(0, Hub * 2.5f * Kr, Biegung * .08f); break;
		case EArt::Hals: E = Dreh3(0, -Hub * 1.3f * Kr + HalsNick[FMath::Clamp(k, 0, 5)] + Blick * .12f + Sin(t * 1.3f - k * .6f), Biegung * .13f + 1.3f * Sin(t * .9f - k * .5f)); break;
		case EArt::Kopf: E = Dreh3(0, 4 + Blick * .30f + Hub * 2 * Kr, Biegung * .12f); break;
		case EArt::Kiefer: E = Dreh3(0, Maul * 33, 0); break;
		case EArt::Zunge: E = Dreh3(0, Maul * -9, 0); break;
		case EArt::Kamm: E = Dreh3(0, 10 - 10 * Maul + 3 * Sin(t * 2.1f), 0); break;
		case EArt::Schwanz: E = Dreh3(0, 2 * Sin(2 * PI * (Uhr - .10f * k)) * Kr + 1.2f, -Biegung * .14f + (1.5f + .5f * k) * Sin(t * 1.6f - k * .6f)); break;
		case EArt::Arm: E = Dreh3(s * Li(Hub * 33 * Kr + 7, -28, Falten), Li(-Zug * 7 * Kr, 0, Falten), s * Li(Falt * 9 * Kr, 40, Falten)); break;
		case EArt::Unterarm: E = Dreh3(s * Li(Hub * 11 * Kr - Falt * 24 * Kr, -6, Falten), 0, -s * Li(Falt * 15 * Kr, 92, Falten)); break;
		case EArt::Hand: E = Dreh3(s * -Falt * 10 * Kr, 0, s * Li(Falt * 12 * Kr, 62, Falten)); break;
		case EArt::Finger: E = Dreh3(-s * Sin(2 * PI * (p - .16f - .07f * g)) * Welle[g] * Kr * (1 - .06f * k), 0, s * (g == 0 ? Li(Falt * (11 - 3.5f * k) * Kr, 72 - 18.5f * k, Falten) : Li(Falt * 3 * Kr, FaltGlied[g], Falten))); break;
		case EArt::Schenkel: E = Dreh3(0, Li(58, -8, Beine), 0); break;
		case EArt::Wade: E = Dreh3(0, Li(-14, -4, Beine), 0); break;
		case EArt::Fuss: E = Dreh3(0, Li(38, 8, Beine), 0); break;
		case EArt::Zehe: E = Dreh3(0, Li(g == 0 ? -10 : 12, BeugeZehe[FMath::Clamp(k, 0, 2)][g], Krallen + (1 - Krallen) * Greifen), 0); break;
		case EArt::Daumen: E = Dreh3(0, Li(g == 0 ? 6 : -10, BeugeDaumen[g], Krallen + (1 - Krallen) * Greifen), 0); break;
		default: break;
		}
		G[i] = e >= 0 ? G[e] * E : E; O[i] = e >= 0 ? O[e] + G[e].RotateVector(K.Ruhe.GetTranslation() - Kn[e].Ruhe.GetTranslation()) : K.Ruhe.GetTranslation();
		if (K.Art == EArt::Fuss) { const int32 z = s < 0 ? 0 : 1; Frei[z] = O[i] + G[i].RotateVector(Greifmitte); if (Greifen > 0) Fuehre(i, G, O); Ist[z] = O[i] + G[i].RotateVector(Greifmitte); }
	}
	auto Raum = [&](int32 i) { return FTransform(G[i] * Kn[i].Ruhe.GetRotation(), O[i], Kn[i].Ruhe.GetScale3D()); };
	for (int32 i = 0; i < N; ++i) if (Netz->BoneSpaceTransforms.IsValidIndex(i)) Netz->BoneSpaceTransforms[i] = Kn[i].Eltern >= 0 ? Raum(i).GetRelativeTransform(Raum(Kn[i].Eltern)) : Raum(i);
	Netz->MarkRefreshTransformDirty(); Netz->RefreshBoneTransforms();
}
FVector AWRDrache::Griff() const { return GetActorTransform().TransformPosition((Frei[0] + Frei[1]) * .5); }
FVector AWRDrache::Fussmitte(int32 i) const { return GetActorTransform().TransformPosition(Ist[i == 0 ? 0 : 1]); }
FVector AWRDrache::Kopf() const { return Netz->GetBoneLocationByName(TEXT("kopf"), EBoneSpaces::WorldSpace); }
