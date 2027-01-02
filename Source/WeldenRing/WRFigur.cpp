#include "WRFigur.h"
#include "Animation/AnimSequence.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "ProceduralMeshComponent.h"

static constexpr int32 NX = 11, NY = 16; // Punkte des Umhangs quer und laengs
static TArray<FWRClip> GClips;
static TArray<TStrongObjectPtr<UAnimSequence>> GHalten;

void AWRFigur::LadeClips()
{
	if (GClips.Num()) return;
	GClips.SetNum(int32(EAkt::Zahl));
	auto Neu = [](EAkt A, const TCHAR* Name, float Dauer, float Schritt, std::initializer_list<FVector2f> F)
	{
		FWRClip& C = GClips[int32(A)]; C.Name = Name; C.Dauer = Dauer; C.Schritt = Schritt; C.Fenster = F;
		UAnimSequence* S = LoadObject<UAnimSequence>(nullptr, *FString::Printf(TEXT("/Game/WR/Welt/Anim/A_%s.A_%s"), Name, Name));
		if (!S) { UE_LOG(LogTemp, Error, TEXT("WR Bewegung fehlt: %s"), Name); return; }
		GHalten.Emplace(S); C.Folge = S; C.Laenge = S->GetPlayLength();
		const FReferenceSkeleton& R = S->GetSkeleton()->GetReferenceSkeleton(); const FSkeletonPoseBoneIndex W(0), G(R.FindBoneIndex(TEXT("interaction")));
		const int32 N = FMath::CeilToInt(Dauer * 60) + 1; C.Weg.SetNum(N); C.Waffe.SetNum(N);
		for (int32 i = 0; i < N; ++i)
		{
			const FAnimExtractContext E(FMath::Min(C.FolgeZeit(i / 60.f), double(C.Laenge)), false); FTransform T;
			S->GetBoneTransform(T, W, E, false); C.Weg[i] = FVector(T.GetTranslation().Y, -T.GetTranslation().X, T.GetTranslation().Z);
			S->GetBoneTransform(T, G, E, false); T.SetScale3D(FVector::OneVector); C.Waffe[i] = T;
		}
	};
#define WR_AKTION(N, D, S, ...) Neu(EAkt::N, TEXT(#N), D, S, __VA_ARGS__);
#include "WRAktionenR.inc"
#include "WRAktionenL.inc"
#include "WRAktionenK.inc"
#include "WRAktionenM.inc"
#include "WRAktionenG.inc"
#include "WRAktionenO.inc"
#undef WR_AKTION
}
const FWRClip& AWRFigur::Clip(EAkt A) { return GClips[int32(A)]; }
FVector FWRClip::WegBei(float T) const
{
	if (!Weg.Num()) return FVector::ZeroVector;
	const float X = FMath::Clamp(T * 60, 0.f, Weg.Num() - 1.f); const int32 i = FMath::Min(int32(X), Weg.Num() - 1); return FMath::Lerp(Weg[i], Weg[FMath::Min(i + 1, Weg.Num() - 1)], X - i);
}
FTransform FWRClip::WaffeBei(float T) const
{
	if (!Waffe.Num()) return FTransform::Identity;
	const float X = FMath::Clamp(T * 60, 0.f, Waffe.Num() - 1.f); const int32 i = FMath::Min(int32(X), Waffe.Num() - 1); FTransform E; E.Blend(Waffe[i], Waffe[FMath::Min(i + 1, Waffe.Num() - 1)], X - i); return E;
}

AWRFigur::AWRFigur()
{
	PrimaryActorTick.bCanEverTick = false;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Wurzel"));
	Koerper = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Koerper")); Koerper->SetupAttachment(RootComponent); Koerper->SetRelativeRotation(FRotator(0, -90, 0));
	Koerper->SetCollisionEnabled(ECollisionEnabled::NoCollision); Koerper->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones; Koerper->bEnableUpdateRateOptimizations = false; Koerper->SetForcedLOD(1);
	Koerper->SetBoundsScale(2);
	Umhang = CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("Umhang")); Umhang->SetUsingAbsoluteLocation(true); Umhang->SetUsingAbsoluteRotation(true); Umhang->SetUsingAbsoluteScale(true); Umhang->SetupAttachment(RootComponent); Umhang->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Spur = CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("Spur")); Spur->SetUsingAbsoluteLocation(true); Spur->SetUsingAbsoluteRotation(true); Spur->SetUsingAbsoluteScale(true); Spur->SetupAttachment(RootComponent); Spur->SetCollisionEnabled(ECollisionEnabled::NoCollision); Spur->SetCastShadow(false);
}

FWRHaltung& AWRFigur::Haltung() { return CastChecked<UWRAnim>(Koerper->GetAnimInstance())->Haltung; }

void AWRFigur::Baue(bool bIstKoenig)
{
	LadeClips(); bKoenig = bIstKoenig; Mass = bKoenig ? 1.87f : 1.02f;
	const TCHAR* K = bKoenig ? TEXT("K") : TEXT("R");
	auto Mat = [](const FString& N) { return LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/WR/Welt/Mat/%s.%s"), *N, *N)); };
	auto Mesh = [](const FString& N) { return LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/WR/Welt/Netze/SM_%s.SM_%s"), *N, *N)); };
	USkeletalMesh* Netzkoerper = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/WR/Welt/SKM_Koerper.SKM_Koerper"));
	Koerper->SetSkeletalMesh(Netzkoerper);
	Koerper->SetRelativeScale3D(FVector(Mass)); Koerper->SetAnimInstanceClass(UWRAnim::StaticClass()); Koerper->InitAnim(true);
	for (int32 i = 0; i < Koerper->GetNumMaterials(); ++i) Koerper->SetMaterial(i, Mat(FString::Printf(TEXT("MI_%s_Koerper"), K)));

	auto Teil = [&](const FString& N, FName Knochen) -> UStaticMeshComponent*
	{
		UStaticMesh* M = Mesh(N); if (!M) { UE_LOG(LogTemp, Error, TEXT("WR Netz fehlt: %s"), *N); return nullptr; }
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this); C->SetStaticMesh(M); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetupAttachment(Koerper, Knochen); C->RegisterComponent(); Teile.Add(C);
		for (int32 i = 0; i < M->GetStaticMaterials().Num(); ++i) if (M->GetStaticMaterials()[i].MaterialSlotName.ToString().StartsWith(TEXT("Glut"))) { UMaterialInstanceDynamic* D = C->CreateDynamicMaterialInstance(i); if (bKoenig) GlutMat.Add(D); else D->SetScalarParameterValue(TEXT("Glut"), .35f); }
		return C;
	};
	for (const auto& [N, B] : { TPair<const TCHAR*, const TCHAR*>(TEXT("Helm"), TEXT("head")), { TEXT("Brust"), TEXT("spine_05") }, { TEXT("Schoss"), TEXT("pelvis") } }) Teil(FString(K) + TEXT("_") + N, B);
	for (const TCHAR* S : { TEXT("l"), TEXT("r") })
	{
		for (const auto& [N, B] : { TPair<const TCHAR*, const TCHAR*>(TEXT("Oberarm"), TEXT("upperarm")), { TEXT("Unterarm"), TEXT("lowerarm") }, { TEXT("Handplatte"), TEXT("hand") }, { TEXT("Handgelenk"), TEXT("lowerarm") }, { TEXT("Oberschenkel"), TEXT("thigh") }, { TEXT("Unterschenkel"), TEXT("calf") }, { TEXT("Schuh"), TEXT("foot") }, { TEXT("Schuhspitze"), TEXT("ball") } })
			Teil(FString::Printf(TEXT("%s_%s_%s"), K, N, S), *FString::Printf(TEXT("%s_%s"), B, S));
		(S[0] == 'l' ? SchulterL : SchulterR) = Teil(FString::Printf(TEXT("%s_Schulter_%s"), K, S), *FString::Printf(TEXT("clavicle_%s"), S));
	}
	Schwert = Teil(bKoenig ? TEXT("Grossschwert_frei") : TEXT("Schwert_frei"), TEXT("hand_r")); // die genaue Lage in der Faust setzt NachPose
	if (!bKoenig)
	{
		for (UStaticMeshComponent* T : Teile) if (T && T->GetStaticMesh() && (T->GetStaticMesh()->GetName().EndsWith(TEXT("Handplatte_l")) || T->GetStaticMesh()->GetName().EndsWith(TEXT("Handgelenk_l")))) HandTeile.Add(T);
		Schild = Teil(TEXT("R_Schild"), TEXT("hand_l")); HandTeile.Add(Schild);
		// Der Verband sitzt am Ende des Unterarms, seine x-Achse laeuft vom Ellbogen weg
		const FReferenceSkeleton& Kn = Koerper->GetSkeletalMeshAsset()->GetRefSkeleton(); const FVector H = Kn.GetRefBonePose()[Kn.FindBoneIndex(TEXT("hand_l"))].GetTranslation();
		if (UStaticMesh* M = Mesh(TEXT("Stumpf"))) { Stumpf = NewObject<UStaticMeshComponent>(this); Stumpf->SetStaticMesh(M); Stumpf->SetCollisionEnabled(ECollisionEnabled::NoCollision); Stumpf->SetupAttachment(Koerper, TEXT("lowerarm_l")); Stumpf->SetRelativeLocationAndRotation(H, FRotationMatrix::MakeFromX(H).ToQuat()); Stumpf->RegisterComponent(); Stumpf->SetVisibility(false); }
		for (const TCHAR* N : { TEXT("Hand"), TEXT("Arm") }) if (UStaticMesh* M = Mesh(FString(TEXT("Prothese_")) + N)) { UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this); C->SetStaticMesh(M); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetupAttachment(Koerper, N[0] == 'H' ? TEXT("hand_l") : TEXT("lowerarm_l")); C->SetUsingAbsoluteScale(true); C->SetRelativeScale3D(FVector(Mass)); C->RegisterComponent(); C->SetVisibility(false); ProthesenTeile.Add(C); }
		// Eigenes Gesicht, eigener Koerper und das Stundengewand
		for (const TCHAR* N : { TEXT("SKM_Koerper"), TEXT("SKM_Nackt"), TEXT("SKM_Jaeger") }) Leiber.Add(LoadObject<USkeletalMesh>(nullptr, *FString::Printf(TEXT("/Game/WR/Welt/%s.%s"), N, N))); Haut = UMaterialInstanceDynamic::Create(Mat(TEXT("M_Haut")), this);
		Gesicht = Teil(TEXT("J_Kopf"), TEXT("head")); UStaticMeshComponent* Haube = Teil(TEXT("J_Helm"), TEXT("head")); for (UStaticMeshComponent* C : { Gesicht.Get(), Haube }) if (C) { C->SetUsingAbsoluteScale(true); C->SetRelativeScale3D(FVector(Mass)); } Teil(TEXT("J_Brust"), TEXT("spine_05")); Teil(TEXT("J_Schoss"), TEXT("pelvis"));
		for (const TCHAR* Se : { TEXT("l"), TEXT("r") }) for (const auto& [N, B] : { TPair<const TCHAR*, const TCHAR*>(TEXT("Flanke"), TEXT("thigh")), { TEXT("Oberarm"), TEXT("upperarm") }, { TEXT("Unterarm"), TEXT("lowerarm") }, { TEXT("Oberschenkel"), TEXT("thigh") }, { TEXT("Unterschenkel"), TEXT("calf") }, { TEXT("Schuh"), TEXT("foot") }, { TEXT("Schuhspitze"), TEXT("ball") } }) Teil(FString::Printf(TEXT("J_%s_%s"), N, Se), *FString::Printf(TEXT("%s_%s"), B, Se));
		Flasche = Teil(TEXT("Flasche"), TEXT("hand_r")); if (Flasche) { Flasche->SetVisibility(false); }
	}
	const UStaticMesh* Frei = Mesh(bKoenig ? TEXT("Grossschwert_frei") : TEXT("Schwert_frei"));
	if (Frei) KlingeBis = Frei->GetBoundingBox().Max.X; KlingeVon = KlingeBis * .16f;

	// Ruhelage der Schulterplatten: Drehung des Oberarms gegen das Schluesselbein
	const FReferenceSkeleton& R = Koerper->GetSkeletalMeshAsset()->GetRefSkeleton();
	for (int32 i = 0; i < 2; ++i) SchulterRuhe[i] = R.GetRefBonePose()[R.FindBoneIndex(i ? TEXT("upperarm_r") : TEXT("upperarm_l"))].GetRotation();

	// Umhang an den Schultern
	FTransform B5 = FTransform::Identity; for (int32 i = R.FindBoneIndex(TEXT("spine_05")); i >= 0; i = R.GetParentIndex(i)) B5 = B5 * R.GetRefBonePose()[i];
	Halt.SetNum(NX); for (int32 i = 0; i < NX; ++i) { const float X = i / (NX - 1.f) * 2 - 1; Halt[i] = B5.InverseTransformPosition(FVector(-X * (bKoenig ? 25 : 21), -15.5f + 6.5f * X * X, 151 - 5 * X * X)); }
	P.SetNumZeroed(NX * NY); V.SetNumZeroed(NX * NY); Netz.SetNumZeroed(NX * NY); Normalen.Init(FVector::UpVector, NX * NY); UV.SetNum(NX * NY); Farben.Init(FColor(255, 0, 128, 255), NX * NY); Tangenten.SetNum(NX * NY);
	for (int32 y = 0; y < NY; ++y) for (int32 x = 0; x < NX; ++x) { UV[y * NX + x] = FVector2D(x / (NX - 1.), y / (NY - 1.)); if (x < NX - 1 && y < NY - 1) { const int32 a = y * NX + x; Drei.Append({ a, a + NX, a + 1, a + 1, a + NX, a + NX + 1 }); } }
	Umhang->CreateMeshSection(0, Netz, Drei, Normalen, UV, Farben, Tangenten, false); Umhang->SetMaterial(0, Mat(FString::Printf(TEXT("MI_Umhang_%s"), K))); bUmhang = bKoenig; Umhang->SetVisibility(bKoenig); // der Ritter traegt keinen mehr
	Spur->SetMaterial(0, UMaterialInstanceDynamic::Create(Mat(TEXT("M_Spur")), this));
	Koerper->RegisterOnBoneTransformsFinalizedDelegate(FOnBoneTransformsFinalizedMultiCast::FDelegate::CreateUObject(this, &AWRFigur::NachPose));
	if (bKoenig) { Licht = NewObject<UPointLightComponent>(this); Licht->SetupAttachment(Schwert); Licht->SetIntensityUnits(ELightUnits::Candelas); Licht->SetIntensity(0); Licht->SetLightColor(FLinearColor(1, .20f, .04f)); Licht->SetAttenuationRadius(900); Licht->SetCastShadows(false); Licht->RegisterComponent(); }
	SetzeGlut(bKoenig ? 5.f : 0.f);
}

void AWRFigur::BaueGegner(int32 Art)
{
	LadeClips(); bKoenig = false; bGegner = true; bUmhang = false; if (Art == 6) { BaueGwen(); return; } if (Art == 7) { BaueOsric(); return; } Mass = Art == 4 ? 1.42f : Art == 5 ? 1.5f : FMath::FRandRange(.98f, 1.05f);
	auto Mat = [](const FString& N) { return LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/WR/Welt/Mat/%s.%s"), *N, *N)); };
	Koerper->SetSkeletalMesh(LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/WR/Welt/SKM_Koerper.SKM_Koerper"))); Koerper->SetRelativeScale3D(FVector(Mass)); Koerper->SetAnimInstanceClass(UWRAnim::StaticClass()); Koerper->InitAnim(true); Koerper->SetForcedLOD(Art >= 4 ? 2 : 3); for (int32 i = 0; i < Koerper->GetNumMaterials(); ++i) Koerper->SetMaterial(i, Mat(Art >= 4 ? TEXT("MI_K_Koerper") : TEXT("MI_G_Koerper")));
	auto Teil = [&](const FString& N, const FString& Knochen) -> UStaticMeshComponent*
	{
		UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/WR/Welt/Netze/SM_%s.SM_%s"), *N, *N)); if (!M) { UE_LOG(LogTemp, Error, TEXT("WR Netz fehlt: %s"), *N); return nullptr; }
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this); C->SetStaticMesh(M); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetupAttachment(Koerper, *Knochen); C->RegisterComponent(); Teile.Add(C); const bool bRost = N.StartsWith(TEXT("R_")) || N == TEXT("Schwert_frei") || N == TEXT("Grossschwert_frei"); // Ritterteile tragen hier verrostetes Eisen
		for (int32 i = 0; i < M->GetStaticMaterials().Num(); ++i) { const FString O = M->GetStaticMaterials()[i].MaterialSlotName.ToString(); if (O.StartsWith(TEXT("Glut"))) C->CreateDynamicMaterialInstance(i)->SetScalarParameterValue(TEXT("Glut"), .25f); else if (bRost) C->SetMaterial(i, Mat(O.StartsWith(TEXT("Metall")) && N.EndsWith(TEXT("_frei")) ? FString(TEXT("MI_G_Klinge")) : TEXT("MI_G_") + O.Left(O.Find(TEXT(".")) < 0 ? O.Len() : O.Find(TEXT("."))))); }
		return C;
	};
	Teil(Art == 3 || Art == 5 ? TEXT("G_Kapuze") : Art == 4 ? TEXT("G_Fluegelhelm") : TEXT("G_Eisenhut"), TEXT("head")); Teil(Art >= 4 ? TEXT("K_Brust") : Art < 2 ? TEXT("R_Brust") : TEXT("G_Wams"), TEXT("spine_05")); Teil(Art >= 4 ? TEXT("G_Rock_Gross") : TEXT("G_Rock"), TEXT("pelvis")); if (Art >= 4) Teil(TEXT("K_Schoss"), TEXT("pelvis"));
	for (const TCHAR* Se : { TEXT("l"), TEXT("r") })
	{
		auto Paar = [&](const TCHAR* N, const TCHAR* B) { return Teil(FString::Printf(TEXT("%s_%s_%s"), Art >= 4 ? TEXT("K") : TEXT("R"), N, Se), FString::Printf(TEXT("%s_%s"), B, Se)); };
		if (Art >= 4) { for (const auto& [N, B] : { TPair<const TCHAR*, const TCHAR*>(TEXT("Oberarm"), TEXT("upperarm")), { TEXT("Handplatte"), TEXT("hand") }, { TEXT("Handgelenk"), TEXT("lowerarm") }, { TEXT("Oberschenkel"), TEXT("thigh") }, { TEXT("Schuhspitze"), TEXT("ball") } }) Paar(N, B); (Se[0] == 'l' ? SchulterL : SchulterR) = Paar(TEXT("Schulter"), TEXT("clavicle")); }
		if (Art != 3) Paar(TEXT("Unterarm"), TEXT("lowerarm")); if (Art < 2 || Art >= 4) { Paar(TEXT("Unterschenkel"), TEXT("calf")); Paar(TEXT("Schuh"), TEXT("foot")); }
	}
	if (Art == 1) Schild = Teil(TEXT("G_Rundschild"), TEXT("hand_l"));
	if (Art == 3)
	{
		Teil(TEXT("G_Bogen"), TEXT("hand_l")); Teil(TEXT("G_Koecher"), TEXT("spine_05")); UStaticMesh* Rohr = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
		for (int32 i = 0; i < 2; ++i) { UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this); C->SetStaticMesh(Rohr); C->SetMaterial(0, Mat(TEXT("MI_G_Leder"))); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetCastShadow(false); C->SetUsingAbsoluteLocation(true); C->SetUsingAbsoluteRotation(true); C->SetUsingAbsoluteScale(true); C->SetupAttachment(RootComponent); C->RegisterComponent(); Teile.Add(C); Sehne.Add(C); }
		Pfeil = NewObject<UStaticMeshComponent>(this); Pfeil->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Game/WR/Welt/Netze/SM_Pfeil_frei.SM_Pfeil_frei"))); Pfeil->SetCollisionEnabled(ECollisionEnabled::NoCollision); Pfeil->SetUsingAbsoluteLocation(true); Pfeil->SetUsingAbsoluteRotation(true); Pfeil->SetUsingAbsoluteScale(true); Pfeil->SetupAttachment(RootComponent); Pfeil->RegisterComponent(); Pfeil->SetVisibility(false);
	}
	else
	{
		Schwert = Teil(Art < 2 ? TEXT("Schwert_frei") : Art == 2 ? TEXT("Speer_frei") : Art == 4 ? TEXT("Hellebarde_frei") : TEXT("Grossschwert_frei"), TEXT("hand_r")); if (Schwert && Schwert->GetStaticMesh()) KlingeBis = Schwert->GetStaticMesh()->GetBoundingBox().Max.X; KlingeVon = Art == 2 ? 60 : Art == 4 ? 55 : KlingeBis * .16f;
	}
	const FReferenceSkeleton& R = Koerper->GetSkeletalMeshAsset()->GetRefSkeleton(); for (int32 i = 0; i < 2; ++i) SchulterRuhe[i] = R.GetRefBonePose()[R.FindBoneIndex(i ? TEXT("upperarm_r") : TEXT("upperarm_l"))].GetRotation();
	Spur->SetMaterial(0, UMaterialInstanceDynamic::Create(Mat(TEXT("M_Spur")), this)); Koerper->RegisterOnBoneTransformsFinalizedDelegate(FOnBoneTransformsFinalizedMultiCast::FDelegate::CreateUObject(this, &AWRFigur::NachPose)); SetzeGlut(0);
}

void AWRFigur::Zeige(const FVector& Ort, float Gier, float Zeitschritt)
{
	SetActorLocationAndRotation(Ort, FRotator(0, Gier, 0).Quaternion() * Neigung.Quaternion()); LetzterSchritt = Zeitschritt; Haltung().Zeitschritt = Zeitschritt;
	for (FSpur& S : SpurListe) S.Alter += Zeitschritt;
	SpurListe.RemoveAll([](const FSpur& S) { return S.Alter > .16f; });
	Spurbau();
}

void AWRFigur::Klinge(const FVector& Ort, float Gier, const FTransform& W, FVector& Griff, FVector& Spitze) const
{
	const FTransform F(FRotator(0, Gier - 90, 0), Ort, FVector(Mass)); Griff = F.TransformPosition(W.TransformPosition(FVector(KlingeVon, 0, 0))); Spitze = F.TransformPosition(W.TransformPosition(FVector(KlingeBis, 0, 0)));
}
void AWRFigur::SpurPunkt(const FVector& G, const FVector& S, float K) { SpurListe.Add({ G, S, K, 0 }); if (SpurListe.Num() > 40) SpurListe.RemoveAt(0); }

void AWRFigur::Spurbau()
{
	const int32 N = SpurListe.Num();
	if (N < 2) { if (Spur->GetNumSections()) Spur->ClearMeshSection(0); return; }
	TArray<FVector> E, No; TArray<FVector2D> U; TArray<int32> D; TArray<FColor> F; TArray<FProcMeshTangent> T;
	for (int32 i = 0; i < N; ++i)
	{
		const FSpur& S = SpurListe[i]; const uint8 A = uint8(255 * FMath::Clamp(S.Kraft * (1 - S.Alter / .16f), 0.f, 1.f));
		E.Append({ S.A, S.B }); No.Append({ FVector::UpVector, FVector::UpVector }); U.Append({ FVector2D(i / (N - 1.), .15), FVector2D(i / (N - 1.), 1) }); F.Append({ FColor(255, 255, 255, A), FColor(255, 255, 255, A) });
		if (i) { const int32 a = i * 2 - 2; D.Append({ a, a + 1, a + 2, a + 2, a + 1, a + 3 }); }
	}
	UMaterialInterface* M = Spur->GetMaterial(0); Spur->CreateMeshSection(0, E, D, No, U, F, T, false); Spur->SetMaterial(0, M);
}

void AWRFigur::SetzeGlut(float W)
{
	for (UMaterialInstanceDynamic* M : GlutMat) if (M) M->SetScalarParameterValue(TEXT("Glut"), W);
	if (Licht) Licht->SetIntensity(FMath::Max(0.f, W - 8) * 3.2f);
	if (UMaterialInstanceDynamic* M = Cast<UMaterialInstanceDynamic>(Spur->GetMaterial(0))) { const bool bF = bKoenig && W > 10; M->SetVectorParameterValue(TEXT("Farbe"), bF ? FLinearColor(3.2f, .55f, .06f) : bKoenig ? FLinearColor(.40f, .38f, .38f) : FLinearColor(.50f, .56f, .68f)); M->SetScalarParameterValue(TEXT("Dichte"), bF ? .35f : .08f); }
}
void AWRFigur::SetzeUmhang(bool b) { bUmhang = b; Umhang->SetVisibility(b); bUmhangNeu = true; }

void AWRFigur::Zerfall(float W)
{
	const int32 N = FMath::Clamp(FMath::FloorToInt(W / .62f * (Teile.Num() + 1)), 0, Teile.Num() * 2); if (N == Zerfallen) return; Zerfallen = N; // Helm und Brust gehen zuletzt
	for (int32 i = 0; i < Teile.Num(); ++i) if (Teile[i] && Teile[i] != Schwert && Teile[i] != Flasche) Teile[i]->SetVisibility(i < 3 ? W < .62f : (i * 7) % FMath::Max(1, Teile.Num()) >= N);
	Koerper->SetVisibility(W < .62f); if (W > .25f) Umhang->SetVisibility(false);
	if (Schwert) Schwert->SetVisibility(W < .97f);
}
void AWRFigur::Zuruecksetzen() { Zerfallen = -1; for (UStaticMeshComponent* T : Teile) if (T && T != Flasche) T->SetVisibility(true); if (Zwilling) ZeigeZwilling(bZwilling); Kleide(); Koerper->SetVisibility(true); Umhang->SetVisibility(bUmhang); bUmhangNeu = true; SpurListe.Reset(); if (Flasche) Flasche->SetVisibility(false); }

void AWRFigur::SetzeHandAb(bool b) { bHandAb = b; Haltung().bHandAb = b; Kleide(); if (Stumpf) Stumpf->SetVisibility(b && !bProthese); for (UStaticMeshComponent* T : ProthesenTeile) T->SetVisibility(b && bProthese); }
void AWRFigur::SetzeProthese(bool b) { bProthese = b; SetzeHandAb(bHandAb); }
void AWRFigur::ZeigeSchwert(bool b) { if (Schwert) Schwert->SetVisibility(b && bWaffe); }
void AWRFigur::Kleide()
{
	if (bKoenig || bGegner) return; ZeigeSchwert(true); // Gegner der Mauer tragen immer alles
	for (UStaticMeshComponent* T : Teile) if (T && T != Schwert && T != Flasche && T != Schild && T != Gesicht && T->GetStaticMesh())
	{
		const FString N = T->GetStaticMesh()->GetName(); auto Hat = [&N](const TCHAR* W) { return N.Contains(W); };
		const int32 Bit = Hat(TEXT("Helm")) ? 0 : Hat(TEXT("Unterarm")) || Hat(TEXT("Hand")) ? 2 : Hat(TEXT("schenkel")) || Hat(TEXT("Schuh")) ? 3 : 1; T->SetVisibility(!(Ohne >> Bit & 1) && (Stunde >> Bit & 1) == (N.StartsWith(TEXT("SM_J_")) ? 1 : 0) && !(bHandAb && HandTeile.Contains(T)));
	}
	if (Gesicht && Leiber.Num() == 3) // unter voller Ruestung bleibt der alte Koerper, sonst sein eigener
	{
		const int32 Neu = Stunde & 2 ? 2 : Ohne & 3 || Stunde & 1 ? 1 : 0; Gesicht->SetVisibility(Ohne & 1 || Stunde & 1);
		if (Neu != Leib && Leiber[Neu]) { Leib = Neu; Koerper->SetSkinnedAssetAndUpdate(Leiber[Neu], false); for (int32 i = 0; i < Koerper->GetNumMaterials(); ++i) Koerper->SetMaterial(i, Neu ? static_cast<UMaterialInterface*>(Haut) : LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/WR/Welt/Mat/MI_R_Koerper.MI_R_Koerper"))); }
		Haut->SetScalarParameterValue(TEXT("Hemd"), Ohne & 2 ? 0 : 1); Haut->SetScalarParameterValue(TEXT("Handschuhe"), Ohne & 4 ? 0 : 1); Haut->SetScalarParameterValue(TEXT("Hose"), Ohne & 8 ? 0 : 1);
	}
	if (Schild) { const bool b = bSchild && !bSchildWeg && (!bHandAb || bProthese); Schild->SetVisibility(b); Schild->SetUsingAbsoluteScale(bHandAb); Schild->SetRelativeScale3D(FVector(bHandAb ? Mass : 1.f)); } // die Handwurzel ist ohne Hand auf nichts geschrumpft, der Schild am Eisen nicht
}
void AWRFigur::Trage(const TCHAR* Netzname, bool bMitSchild, uint8 OhneTeile, uint8 StundenTeile)
{
	bWaffe = Netzname != nullptr; bSchild = bMitSchild; Ohne = OhneTeile; Stunde = StundenTeile;
	if (UStaticMesh* M = Netzname ? LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/WR/Welt/Netze/SM_%s.SM_%s"), Netzname, Netzname)) : nullptr; M && Schwert && Schwert->GetStaticMesh() != M)
	{
		Schwert->EmptyOverrideMaterials(); Schwert->SetStaticMesh(M); KlingeBis = M->GetBoundingBox().Max.X; KlingeVon = KlingeBis * .16f; SpurListe.Reset();
		for (int32 i = 0; i < M->GetStaticMaterials().Num(); ++i) if (M->GetStaticMaterials()[i].MaterialSlotName.ToString().StartsWith(TEXT("Glut"))) if (UMaterialInstanceDynamic* D = Schwert->CreateDynamicMaterialInstance(i)) D->SetScalarParameterValue(TEXT("Glut"), .35f);
	}
	Kleide();
}

void AWRFigur::PruefeGriff() { if (bSchwertGurt) Posen = 0; else if (Schwert && ++Posen > 5) GriffWeit = FMath::Max(GriffWeit, float(FVector::Dist(Schwert->GetComponentLocation(), Koerper->GetBoneLocation(TEXT("hand_r")))) / Mass); }
FVector AWRFigur::Knochen(FName N) const { return Koerper->GetBoneLocation(N); }
FVector AWRFigur::KlingenPunkt(float A) const
{
	const FTransform W = CastChecked<UWRAnim>(Koerper->GetAnimInstance())->Griff() * Koerper->GetSocketTransform(TEXT("hand_r")); return W.TransformPosition(FVector(FMath::Lerp(KlingeVon, KlingeBis, A), 0, 0));
}

void AWRFigur::NachPose()
{
	if (Schwert)
	{
		if (SchwertLage == 1) Schwert->SetWorldTransform(SchwertRuecken * Koerper->GetSocketTransform(TEXT("spine_05"))); else if (SchwertLage == 2) Schwert->SetWorldTransform(SchwertFrei);
		else if (bSchwertGurt) Schwert->SetWorldLocationAndRotation(Koerper->GetBoneLocation(TEXT("pelvis")) + GetActorRotation().RotateVector(FVector(9, -21, 5)) * Mass, FRotationMatrix::MakeFromXZ(GetActorRotation().RotateVector(FVector(-.52, -.10, -.85)), GetActorRotation().RotateVector(FVector(0, -1, 0))).ToQuat());
		else Schwert->SetRelativeTransform(CastChecked<UWRAnim>(Koerper->GetAnimInstance())->Griff());
	}
	// Schulterplatten folgen dem Oberarm nur zum Teil, sonst schneiden sie in den Helm
	for (int32 i = 0; i < 2; ++i) if (UStaticMeshComponent* S = i ? SchulterR : SchulterL)
	{
		const FTransform C = Koerper->GetSocketTransform(i ? TEXT("clavicle_r") : TEXT("clavicle_l")), A = Koerper->GetSocketTransform(i ? TEXT("upperarm_r") : TEXT("upperarm_l"));
		S->SetWorldLocationAndRotation(A.GetLocation(), FQuat::Slerp(C.GetRotation() * SchulterRuhe[i], A.GetRotation(), .5f));
	}
	if (Sehne.Num() == 2) // Bogensehne von Spitze zu Spitze, gespannt ueber die Finger der rechten Hand
	{
		const FTransform L = Koerper->GetSocketTransform(TEXT("hand_l")); const FVector A = L.TransformPosition(FVector(1.25, 4.55, -78.2)), B = L.TransformPosition(FVector(-27.7, -14.2, 69.8)), Griff = L.TransformPosition(FVector(8.35, -3.05, .2)), F = Koerper->GetBoneLocation(TEXT("index_02_r")), M = bGespannt ? F : (A + B) * .5;
		for (int32 i = 0; i < 2; ++i) { const FVector E = i ? B : A; Sehne[i]->SetWorldTransform(FTransform(FRotationMatrix::MakeFromZ(M - E).ToQuat(), (E + M) * .5, FVector(.007, .007, FVector::Dist(E, M) / 100))); }
		if (Pfeil) { Pfeil->SetVisibility(bPfeilDa); const FVector R = (Griff - F).GetSafeNormal(); if (bPfeilDa) Pfeil->SetWorldLocationAndRotation(F + R * 42, R.Rotation()); }
	}
	if (bUmhang) Umhangschritt(LetzterSchritt);
}

/** Lady Gwen: der Koerper der Puppe steckt ganz unter ihrer Kleidung, Kopf und Haare sind ein eigenes Netz. Rechts der Saebel, links der Dolch, im Sessel beide zu einer Klinge verbunden. */
void AWRFigur::BaueGwen()
{
	Mass = .97f; auto Mat = [](const FString& N) { return LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/WR/Welt/Mat/%s.%s"), *N, *N)); };
	Koerper->SetSkeletalMesh(LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/WR/Welt/SKM_Koerper.SKM_Koerper"))); Koerper->SetRelativeScale3D(FVector(Mass)); Koerper->SetAnimInstanceClass(UWRAnim::StaticClass()); Koerper->InitAnim(true); Koerper->SetForcedLOD(1); for (int32 i = 0; i < Koerper->GetNumMaterials(); ++i) Koerper->SetMaterial(i, Mat(TEXT("MI_W_Koerper")));
	auto Teil = [&](const FString& N, const TCHAR* Knochen) -> UStaticMeshComponent*
	{
		UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/WR/Welt/Netze/SM_%s.SM_%s"), *N, *N)); if (!M) { UE_LOG(LogTemp, Error, TEXT("WR Netz fehlt: %s"), *N); return nullptr; }
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this); C->SetStaticMesh(M); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetupAttachment(Koerper, Knochen); C->RegisterComponent(); Teile.Add(C); return C;
	};
	if (UStaticMeshComponent* K = Teil(TEXT("Gwen_Kopf"), TEXT("head"))) { K->SetUsingAbsoluteScale(true); K->SetRelativeScale3D(FVector(Mass)); } /* der Kopf der Puppe wird klein gerechnet, ihrer nicht */ Teil(TEXT("Gwen_Brust"), TEXT("spine_05")); Teil(TEXT("Gwen_Schoss"), TEXT("pelvis"));
	for (const TCHAR* Se : { TEXT("l"), TEXT("r") }) for (const auto& [N, B] : { TPair<const TCHAR*, const TCHAR*>(TEXT("Oberarm"), TEXT("upperarm")), { TEXT("Stulpe"), TEXT("lowerarm") }, { TEXT("Flanke"), TEXT("thigh") }, { TEXT("Stiefel"), TEXT("calf") } }) Teil(FString::Printf(TEXT("Gwen_%s_%s"), N, Se), *FString::Printf(TEXT("%s_%s"), B, Se));
	Dolch = Teil(TEXT("Gwen_Dolch"), TEXT("hand_l")); Saebel = Teil(TEXT("Gwen_Saebel"), TEXT("hand_r")); Zwilling = Teil(TEXT("Gwen_Zwilling"), TEXT("hand_r")); Schwert = Saebel; if (Saebel && Saebel->GetStaticMesh()) KlingeBis = Saebel->GetStaticMesh()->GetBoundingBox().Max.X; KlingeVon = 16;
	const FReferenceSkeleton& R = Koerper->GetSkeletalMeshAsset()->GetRefSkeleton(); for (int32 i = 0; i < 2; ++i) SchulterRuhe[i] = R.GetRefBonePose()[R.FindBoneIndex(i ? TEXT("upperarm_r") : TEXT("upperarm_l"))].GetRotation();
	Spur->SetMaterial(0, UMaterialInstanceDynamic::Create(Mat(TEXT("M_Spur")), this)); Koerper->RegisterOnBoneTransformsFinalizedDelegate(FOnBoneTransformsFinalizedMultiCast::FDelegate::CreateUObject(this, &AWRFigur::NachPose)); SetzeGlut(0); ZeigeZwilling(true);
}
void AWRFigur::ZeigeZwilling(bool b) { bZwilling = b; if (Zwilling) Zwilling->SetVisibility(b); if (Saebel) Saebel->SetVisibility(!b); if (Dolch) Dolch->SetVisibility(!b); Schwert = b ? Zwilling : Saebel; }
FTransform AWRFigur::Hand(bool bLinks) const { return Koerper->GetSocketTransform(bLinks ? TEXT("hand_l") : TEXT("hand_r")); }

void AWRFigur::Umhangschritt(float D)
{
	const FTransform B = Koerper->GetSocketTransform(TEXT("spine_05")); const FVector Hinten = -GetActorForwardVector(), Rechts = GetActorRightVector();
	const float Lang = (bKoenig ? 112 : 104) * Mass, DY = Lang / (NY - 1), Oben = (bKoenig ? 25 : 21) * Mass * 2, Unten = (bKoenig ? 98 : 84) * Mass;
	TArray<FVector, TInlineAllocator<NX>> A; for (const FVector& H : Halt) A.Add(B.TransformPosition(H));
	if (bUmhangNeu || FVector::DistSquared(P[NX / 2], A[NX / 2]) > FMath::Square(250.)) { bUmhangNeu = false; for (int32 y = 0; y < NY; ++y) for (int32 x = 0; x < NX; ++x) P[y * NX + x] = V[y * NX + x] = A[x] + Hinten * y * 1.5f + Rechts * (x / (NX - 1.f) - .5f) * (y / (NY - 1.f)) * (Unten - Oben) - FVector(0, 0, y * DY); }
	struct FKapsel { FVector A, B; float R; }; TArray<FKapsel, TInlineAllocator<8>> K; auto O = [this](const TCHAR* N) { return Koerper->GetBoneLocation(N); };
	const FVector Be = O(TEXT("pelvis")); K.Add({ Be, B.GetLocation() + Hinten * -2, 17.5f * Mass }); K.Add({ Be + Rechts * 7 * Mass, Be - Rechts * 7 * Mass, 17.5f * Mass });
	for (const TCHAR* S : { TEXT("_l"), TEXT("_r") }) { const FString F(S); const FVector H = O(*(TEXT("thigh") + F)), C = O(*(TEXT("calf") + F)), E = O(*(TEXT("foot") + F)); K.Add({ H, C, 12.5f * Mass }); K.Add({ C, E, 9.5f * Mass }); }
	UmhangRest = FMath::Min(UmhangRest + D, .05f); constexpr float H = 1 / 120.f;
	for (; UmhangRest >= H; UmhangRest -= H)
	{
		const double Z = GetWorld()->GetTimeSeconds();
		for (int32 y = 1; y < NY; ++y) for (int32 x = 0; x < NX; ++x)
		{
			const int32 i = y * NX + x; FVector G = (P[i] - V[i]) * .982; const double M = 22 * H; if (G.SizeSquared() > M * M * 1e4) G = G.GetSafeNormal() * M * 100;
			const FVector W = Wind * (1 + .7 * FMath::Sin(Z * 2.1 + x * .5 + y * .3) + .4 * FMath::Sin(Z * 5.3 + x * 1.1)) + Rechts * 60 * FMath::Sin(Z * 1.7 + y * .5); V[i] = P[i]; P[i] += G + (FVector(0, 0, -900) + W) * H * H;
		}
		for (int32 k = 0; k < 5; ++k)
		{
			for (int32 x = 0; x < NX; ++x) P[x] = A[x];
			auto Zieh = [this](int32 a, int32 b, double L, double Steif) { FVector d = P[b] - P[a]; const double l = d.Size(); if (l < 1e-3) return; d *= (l - L) / l * Steif; const bool f = a < NX; if (!f) P[a] += d * .5; if (b >= NX) P[b] -= d * (f ? 1. : .5); };
			for (int32 y = 0; y < NY; ++y)
			{
				const double DX = FMath::Lerp(Oben, Unten, y / (NY - 1.)) / (NX - 1);
				for (int32 x = 0; x < NX; ++x) { const int32 i = y * NX + x; if (y < NY - 1) Zieh(i, i + NX, DY, 1); if (x < NX - 1 && y) Zieh(i, i + 1, DX, .8); if (y < NY - 2) Zieh(i, i + 2 * NX, DY * 2, .12); if (x < NX - 2 && y) Zieh(i, i + 2, DX * 2, .15); }
			}
			if (k & 1) for (int32 i = NX; i < NX * NY; ++i)
			{
				for (const FKapsel& C : K) { const FVector Q = FMath::ClosestPointOnSegment(P[i], C.A, C.B); FVector d = P[i] - Q; const double l = d.Size(); if (l < C.R) { d = l > .1 ? d / l : Hinten; if ((d | Hinten) < -.2) d = (d + Hinten * 1.4).GetSafeNormal(); P[i] = Q + d * C.R; } }
				if (P[i].Z < Boden + 1.5) { P[i].Z = Boden + 1.5; V[i] = FMath::Lerp(V[i], P[i], .3); }
			}
		}
	}
	for (int32 i = 0; i < NX * NY; ++i) Netz[i] = P[i];
	for (int32 y = 0; y < NY; ++y) for (int32 x = 0; x < NX; ++x)
	{
		const FVector a = P[y * NX + FMath::Min(x + 1, NX - 1)] - P[y * NX + FMath::Max(x - 1, 0)], b = P[FMath::Min(y + 1, NY - 1) * NX + x] - P[FMath::Max(y - 1, 0) * NX + x];
		Normalen[y * NX + x] = (a ^ b).GetSafeNormal(); Tangenten[y * NX + x] = FProcMeshTangent(a.GetSafeNormal(), false);
	}
	Umhang->UpdateMeshSection(0, Netz, Normalen, UV, Farben, Tangenten);
}
