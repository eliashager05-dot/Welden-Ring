#include "WRVolk.h"
#include "WREffekte.h"
#include "WRTon.h"
#include "WRWelt.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"

// Netze aus Werkzeuge/bau/ringvolk.py. Dort zeigt vorn nach -y, hier nach +Y; Orte in cm.
static float Zf(float A, float B) { return FMath::FRandRange(A, B); }
static const FVector SchulterOrt(-26.2f, 3.5f, 147.5f), StangeOrt(75, -10, 129); static constexpr float PuppeGier = 142;

AWRVolk::AWRVolk() { PrimaryActorTick.bCanEverTick = false; RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Wurzel")); }

USceneComponent* AWRVolk::Gruppe(const FVector& O, float G, USceneComponent* An) { USceneComponent* C = NewObject<USceneComponent>(this); C->SetMobility(EComponentMobility::Movable); C->SetupAttachment(An ? An : RootComponent.Get()); C->SetRelativeLocationAndRotation(O, FRotator(0, G, 0)); C->RegisterComponent(); return C; }
UStaticMeshComponent* AWRVolk::Teil(const TCHAR* N, USceneComponent* An, const FVector& O, float G)
{
	UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/WR/Welt/Netze/SM_%s.SM_%s"), N, N)); if (!M) UE_LOG(LogTemp, Error, TEXT("WR Netz fehlt: %s"), N);
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this); C->SetStaticMesh(M); C->SetMobility(EComponentMobility::Movable); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetupAttachment(An); C->SetRelativeLocationAndRotation(O, FRotator(0, G, 0)); C->RegisterComponent(); return C;
}

void AWRVolk::Baue()
{
	Hub_ = Gruppe(FVector::ZeroVector, 0);
	Maid = Gruppe(WR::Maiden, WR::MaidenGier - 90, Hub_); Teil(TEXT("Maid_Koerper"), Maid); Teil(TEXT("Maid_Stab"), Maid, FVector(-28.3f, 26.8f, 0)); MaidKopf = Teil(TEXT("Maid_Kopf"), Maid, FVector(0, -.8f, 140));
	Haendler = Gruppe(WR::Haendler, WR::HaendlerGier - 90, Hub_); Teil(TEXT("Haendler_Kram"), Haendler); Teil(TEXT("Haendler_Stange"), Haendler, FVector(StangeOrt.X, StangeOrt.Y, 0)); HaendlerLeib = Teil(TEXT("Haendler_Koerper"), Haendler, FVector(0, 0, 1)); HaendlerKopf = Teil(TEXT("Haendler_Kopf"), HaendlerLeib, FVector(0, -4.5f, 86));
	Schmied = Gruppe(WR::Schmiede(440, 0), WR::SchmiedeW + 180 - 90, Hub_); Teil(TEXT("Schmied_Koerper"), Schmied); SchmiedKopf = Teil(TEXT("Schmied_Kopf"), Schmied, FVector(0, 3, 158.5f)); Oberarm = Teil(TEXT("Schmied_Oberarm"), Schmied, SchulterOrt); Unterarm = Teil(TEXT("Schmied_Unterarm"), Oberarm, FVector(0, 0, -31.5f));
	Traum_ = Gruppe(FVector::ZeroVector, 0); PuppeLeib = Gruppe(WR::Puppe, PuppeGier - 90, Traum_); Teil(TEXT("Traum_Puppe_Koerper"), PuppeLeib); PuppeKopf = Teil(TEXT("Traum_Puppe_Kopf"), PuppeLeib, FVector(0, -.4f, 151.8f)); Teil(TEXT("Traum_Laterne"), Traum_, WR::Traum + FVector(640, -620, 0), 50); Teil(TEXT("Traum_Sitzstein"), Traum_, WR::Traum + FVector(800, -640, 0), 25);
	AlterLeib = Gruppe(WR::Uhrmacher, 90, Traum_); Teil(TEXT("Traum_Rollstuhl"), AlterLeib); Teil(TEXT("Traum_Alter_Koerper"), AlterLeib); AlterKopf = Teil(TEXT("Traum_Alter_Kopf"), AlterLeib, FVector(0, -3, 116.5f)); Traum_->SetVisibility(false, true);
	Vogel = Gruppe(FVector::ZeroVector, 0); Sitz = Teil(TEXT("Rabe_Sitz"), Vogel); SitzKopf = Teil(TEXT("Rabe_Kopf"), Sitz, FVector(0, 10, 7.8f)); Flieger = Teil(TEXT("Rabe_Flug"), Vogel); Teil(TEXT("Rabe_Kopf"), Flieger, FVector(0, 11.8f, 4.2f)); SchwingeL = Teil(TEXT("Rabe_Schwinge_l"), Flieger, FVector(4.5f, 4, 3.5f)); SchwingeR = Teil(TEXT("Rabe_Schwinge_r"), Flieger, FVector(-4.5f, 4, 3.5f)); Flieger->SetVisibility(false, true);
	Koeder = Teil(TEXT("Koeder"), RootComponent, WR::KoederOrt, 200); KoederLicht = NewObject<UPointLightComponent>(this); KoederLicht->SetupAttachment(Koeder); KoederLicht->SetRelativeLocation(FVector(0, 0, 60)); KoederLicht->SetIntensityUnits(ELightUnits::Candelas); KoederLicht->SetLightColor(FLinearColor(1, .62f, .26f)); KoederLicht->SetAttenuationRadius(260); KoederLicht->SetCastShadows(false); KoederLicht->RegisterComponent();
	SetzeRabe(ERabe::Wild);
}

/** Dreht den Kopf zum Ritter, solange er vor der Figur steht; sonst wandert der Blick langsam. */
void AWRVolk::Sieh(USceneComponent* Kopf, USceneComponent* Koerper, const FVector& Ziel, float Weite, float Hoechst, FVector2D& Ist, float D, float Ruhe)
{
	const FVector V = Koerper->GetComponentTransform().InverseTransformPosition(Ziel) - Kopf->GetRelativeLocation() - FVector(0, 0, 12); const float G = -FMath::RadiansToDegrees(FMath::Atan2(V.X, V.Y)), N = FMath::RadiansToDegrees(FMath::Atan2(V.Z, V.Size2D())); FVector2D Soll(8 * FMath::Sin(Uhr * .23f + Ruhe), Ruhe < 0 ? 0 : -4 + 3 * FMath::Sin(Uhr * .31f + Ruhe * 2));
	if (V.Size() < Weite && FMath::Abs(G) < Hoechst + 25) Soll = FVector2D(FMath::Clamp(G, -Hoechst, Hoechst), FMath::Clamp(N, -24.f, 20.f)); Ist += (Soll - Ist) * (1 - FMath::Exp(-3.2f * D));
	Kopf->SetRelativeRotation(FQuat(FVector::ZAxisVector, FMath::DegreesToRadians(Ist.X)) * FQuat(FVector::XAxisVector, FMath::DegreesToRadians(Ist.Y)));
}

void AWRVolk::Schritt(float D, bool bHub, bool bMauer, const FVector& Blick, const FVector& Schulter, float Gier, bool bUnruhig, AWRTon& Ton, AWREffekte& Fx)
{
	Uhr += D; BlickZiel = Blick; if (Hub_->IsVisible() != bHub) Hub_->SetVisibility(bHub, true); const bool bK = bMauer && bKoederDa; if (Koeder->IsVisible() != bK) Koeder->SetVisibility(bK, true); if (bK) KoederLicht->SetIntensity(2.6f + .8f * FMath::Sin(Uhr * 2.1f));
	if (bHub)
	{
		// Atmen: der Leib hebt sich kaum merklich, der Stand schwankt ein wenig
		Maid->SetRelativeScale3D(FVector(1, 1 + .006f * FMath::Sin(Uhr * 1.35f), 1 + .0022f * FMath::Sin(Uhr * 1.35f))); Maid->SetRelativeRotation(FRotator(0, WR::MaidenGier - 90, 0).Quaternion() * FQuat(FVector::YAxisVector, .0045f * FMath::Sin(Uhr * .52f)) * FQuat(FVector::XAxisVector, .004f * FMath::Sin(Uhr * .37f + 1)));
		HaendlerLeib->SetRelativeScale3D(FVector(1 + .004f * FMath::Sin(Uhr * 1.1f), 1 + .008f * FMath::Sin(Uhr * 1.1f), 1 + .004f * FMath::Sin(Uhr * 1.1f)));
		Sieh(MaidKopf, Maid, Blick, 700, 62, BlickMaid, D, 1); Sieh(HaendlerKopf, HaendlerLeib, Blick, 800, 58, BlickHaendler, D, 3); Schmiede(D, FVector::Dist2D(Blick, WR::Schmiede(440, 0)) < 3200, Ton, Fx);
	}
	if (Traum_->IsVisible() != bTraum) Traum_->SetVisibility(bTraum, true);
	if (bTraum)
	{
		// Die Puppe atmet nicht, sie tickt: ihr Kopf folgt in kleinen Rucken. Der Alte nickt langsam.
		PuppeLeib->SetRelativeRotation(FRotator(0, PuppeGier - 90, 0).Quaternion() * FQuat(FVector::YAxisVector, .004f * FMath::Sin(Uhr * .45f))); static float Tick = 0; if ((Tick += D) > .125f) { Sieh(PuppeKopf, PuppeLeib, Blick, 800, 64, BlickPuppe, Tick, 2); Tick = 0; }
		AlterLeib->SetRelativeScale3D(FVector(1, 1, 1 + .003f * FMath::Sin(Uhr * 1.0f))); Sieh(AlterKopf, AlterLeib, Blick, 900, 46, BlickAlter, D, 4);
	}
	Rabe(D, bHub, bMauer, Blick, Schulter, Gier, bUnruhig, Ton);
}

/** Sieben Schlaege, dann Glut schueren, loeschen, und von vorn. Winkel so gewaehlt, dass der Hammer auf das Werkstueck trifft. */
void AWRVolk::Schmiede(float D, bool bNah, AWRTon& Ton, AWREffekte& Fx)
{
	const FVector Stueck = Schmied->GetComponentTransform().TransformPosition(FVector(3, 74, 95)); float Heb = 0; // 1 ausgeholt, 0 auf dem Eisen
	if (bSchmiedHoertZu) { Pause = FMath::Max(Pause, .4f); SchlagUhr = 0; bGeschlagen = false; }
	if (Pause > 0) { Pause -= D; Heb = .30f; }
	else
	{
		constexpr float Takt = 1.05f, Hieb = .80f; SchlagUhr += D; const float t = SchlagUhr / Takt; Heb = t < .62f ? FMath::SmoothStep(.10f, .62f, t) : t < Hieb ? 1 - FMath::Square((t - .62f) / (Hieb - .62f)) : .10f * FMath::Sin(FMath::Min(1.f, (t - Hieb) / .2f) * PI);
		if (t >= Hieb && !bGeschlagen) { bGeschlagen = true; const bool bLeicht = SchlagNr % 4 == 3; if (bNah) { if (bLeicht) Ton.Eins(TEXT("AmbossLeicht"), 2, .55f, &Stueck); else Ton.Eins(TEXT("Amboss"), 4, .85f, &Stueck); Fx.Funken(Stueck, FVector(0, 0, 1), bLeicht ? 5 : 14, true, .8f); if (!bLeicht) Fx.Blitz(Stueck + FVector(0, 0, 18), FLinearColor(1, .45f, .12f), 3, .10f); } }
		if (t >= 1) { SchlagUhr = 0; bGeschlagen = false; if (++SchlagNr >= 7) { SchlagNr = 0; Pause = Zf(3.8f, 6.5f); const FVector W = WR::Schmiede(400, 190, 60); if (bNah && Runde++ % 2 == 0) { Ton.Eins(TEXT("Zischen"), 2, .75f, &W); DampfUhr = 1.5f; } else if (bNah) BalgUhr = 0; } }
	}
	if (DampfUhr > 0) { DampfUhr -= D; if (FMath::FRand() < D * 26) Fx.Dampf(WR::Schmiede(400, 190, 56), 16, 1); }
	if ((BalgUhr -= D) < 0) { BalgUhr = Zf(5.5f, 9); const FVector W = WR::Schmiede(615, 100, 90); if (bNah) { Ton.Klang(TEXT("Balg"), .6f, Zf(.92f, 1.06f), &W); Fx.Glut(WR::Schmiede(630, -60, 105), 26, 10, 170); } }
	if (bNah && FMath::FRand() < D * 2.2f) Fx.Glut(WR::Schmiede(630, -60, 105), 22, 1, 150);
	Schlag_ = FMath::FInterpTo(Schlag_, Heb, D, Pause > 0 ? 6 : 60); const float Ph = FMath::DegreesToRadians(FMath::Lerp(53.f, 74.f, Schlag_)), Th = FMath::DegreesToRadians(FMath::Lerp(10.f, 138.f, Schlag_));
	Oberarm->SetRelativeRotation(FQuat(FVector::ZAxisVector, FMath::DegreesToRadians(FMath::Lerp(-21.f, -10.f, Schlag_))) * FQuat(FVector::XAxisVector, Ph)); Unterarm->SetRelativeRotation(FQuat(FVector::XAxisVector, Th - HALF_PI - Ph)); Schmied->SetRelativeScale3D(FVector(1, 1 + .005f * FMath::Sin(Uhr * 1.6f), 1));
	Sieh(SchmiedKopf, Schmied, bSchmiedHoertZu ? BlickZiel : Stueck, 900, 50, BlickSchmied, D, -1);
}

void AWRVolk::SetzeRabe(ERabe W) { Wo = W; Flug = -1; RabeOrt = W == ERabe::Wild ? WR::RabeWild : W == ERabe::Stange ? Haendler->GetComponentTransform().TransformPosition(StangeOrt) : FVector::ZeroVector; }
void AWRVolk::RabeFliegt(ERabe W) { Ab = RabeOrt; Wo = W; Flug = 0; }
void AWRVolk::Ruf(AWRTon& Ton) { Ton.Klang(*FString::Printf(TEXT("Kraehen%d"), FMath::RandRange(1, 3)), 1, Zf(.95f, 1.06f), &RabeOrt); }

void AWRVolk::Rabe(float D, bool bHub, bool bMauer, const FVector& Blick, const FVector& Schulter, float Gier, bool bUnruhig, AWRTon& Ton)
{
	const bool bDa = Wo == ERabe::Schulter ? bHub || bMauer : Wo == ERabe::Wild ? bMauer : bHub; if (Vogel->IsVisible() != bDa) { Vogel->SetVisibility(bDa, true); bFliegtBild = !bFliegtBild; } if (!bDa) { RabeOrt = Wo == ERabe::Schulter ? FVector::ZeroVector : RabeOrt; return; }
	const FVector Alt = RabeOrt; bool bFliegt = false; float Neig = 0; const FVector Ziel = Wo == ERabe::Wild ? WR::RabeWild : Wo == ERabe::Stange ? Haendler->GetComponentTransform().TransformPosition(StangeOrt) : Schulter;
	if (Flug >= 0)
	{
		if (Flug == 0) { FlugDauer = FMath::Clamp(FVector::Dist(Ab, Ziel) / 330, 1.3f, 3.2f); Ton.Klang(TEXT("Fluegel"), .9f, 1, &RabeOrt); } Flug += D / FlugDauer; const float t = FMath::SmoothStep(0.f, 1.f, Flug); RabeOrt = FMath::Lerp(Ab, Ziel, t) + FVector(0, 0, 95 * FMath::Sin(t * PI)) + FRotator(0, Gier, 0).RotateVector(FVector(0, 120, 0)) * FMath::Sin(t * PI); bFliegt = true; if (Flug >= 1) { Flug = -1; Ton.Klang(TEXT("Fluegel"), .5f, 1.15f, &RabeOrt); }
	}
	else if (Wo == ERabe::Schulter)
	{
		// Bei Rollen und Treffern hebt er ab und kreist, danach setzt er sich wieder
		const FVector Hoch = Schulter + FVector(FMath::Cos(Uhr * 2.4f) * 70, FMath::Sin(Uhr * 2.4f) * 70, 95 + 14 * FMath::Sin(Uhr * 3)); if (RabeOrt.IsZero() || FVector::DistSquared(RabeOrt, Schulter) > FMath::Square(900.)) RabeOrt = Schulter; const float Ent = FVector::Dist(RabeOrt, Schulter);
		if (bUnruhig) { if (!bFliegtBild) Ton.Klang(TEXT("Fluegel"), .6f, 1.1f, &RabeOrt); RabeOrt = FMath::VInterpTo(RabeOrt, Hoch, D, 5); bFliegt = true; } else if (bFliegtBild && Ent > 9) { RabeOrt = FMath::VInterpTo(RabeOrt, Schulter, D, 7) + (Schulter - RabeOrt).GetSafeNormal() * FMath::Min(Ent, 60 * D); bFliegt = true; } else RabeOrt = Schulter;
	}
	else RabeOrt = Ziel;
	const FVector Fahrt = (RabeOrt - Alt) / FMath::Max(D, .001f); const float d = FVector::Dist(Blick, RabeOrt);
	if (bFliegt) { if (Fahrt.Size2D() > 40) VogelGier += FMath::FindDeltaAngleDegrees(VogelGier, Fahrt.Rotation().Yaw) * (1 - FMath::Exp(-8 * D)); Neig = FMath::Clamp(Fahrt.Z * .05f, -25.f, 25.f); }
	else if (Wo == ERabe::Schulter) VogelGier = Gier; else { const float Zum = (Blick - RabeOrt).Rotation().Yaw, Soll = Wo == ERabe::Stange ? WR::HaendlerGier + 20 : d < 700 ? Zum : 20; if (FMath::Abs(FMath::FindDeltaAngleDegrees(VogelGier, Soll)) > 55) VogelGier = Soll; }
	Vogel->SetWorldLocationAndRotation(RabeOrt + (bFliegt || Wo == ERabe::Schulter ? FVector::ZeroVector : FVector(0, 0, .35f * FMath::Sin(Uhr * 2.4f))), FRotator(0, VogelGier - 90, 0).Quaternion() * FQuat(FVector::XAxisVector, FMath::DegreesToRadians(Neig)));
	if (bFliegt != bFliegtBild) bFliegtBild = bFliegt; if (Sitz->IsVisible() == bFliegt || Flieger->IsVisible() != bFliegt) { Sitz->SetVisibility(!bFliegt, true); Flieger->SetVisibility(bFliegt, true); }
	if (bFliegt) { const float w = FMath::DegreesToRadians(12 + 42 * FMath::Sin(Uhr * 21)); SchwingeL->SetRelativeRotation(FQuat(FVector::YAxisVector, -w)); SchwingeR->SetRelativeRotation(FQuat(FVector::YAxisVector, w)); }
	else
	{
		// Ruckartige Kopfbewegungen: ein neues Ziel in kurzen Abstaenden, dorthin schnellt der Kopf
		static float Neu = 0; static FVector2D Soll; if ((Neu -= D) < 0) { Neu = Zf(.35f, 1.9f); const FVector V = Vogel->GetComponentTransform().InverseTransformPosition(Blick); Soll = Wo != ERabe::Schulter && d < 900 && FMath::FRand() < .6f ? FVector2D(FMath::Clamp(-FMath::RadiansToDegrees(FMath::Atan2(V.X, V.Y)), -80.f, 80.f), FMath::Clamp(FMath::RadiansToDegrees(FMath::Atan2(V.Z, V.Size2D())), -40.f, 25.f)) : FVector2D(Zf(-65, 65), Zf(-14, 16)); }
		BlickRabe += (Soll - BlickRabe) * (1 - FMath::Exp(-22 * D)); SitzKopf->SetRelativeRotation(FQuat(FVector::ZAxisVector, FMath::DegreesToRadians(BlickRabe.X)) * FQuat(FVector::XAxisVector, FMath::DegreesToRadians(BlickRabe.Y)));
	}
	// Sein Ruf ist der einzige Hinweis darauf, wo er sitzt
	if ((RufUhr -= D) < 0) { const bool bWild = Wo == ERabe::Wild; RufUhr = bWild ? Zf(7, 13) : Zf(35, 70); if (d < 4500) Ruf(Ton); }
}
