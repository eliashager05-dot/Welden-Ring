#include "WRAnim.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimationPoseData.h"

void FWRAnimProxy::PreUpdate(UAnimInstance* I, float D)
{
	FAnimInstanceProxy::PreUpdate(I, D);
	H = CastChecked<UWRAnim>(I)->Haltung;
	Rest = FMath::Max(0.f, Rest - H.Zeitschritt);
}

static void Hole(const FWRProbe& P, FPoseContext& Aus)
{
	Aus.ResetToRefPose();
	FAnimationPoseData Daten(Aus);
	const double L = P.Folge->GetPlayLength(), T = P.bRing ? FMath::Fmod(FMath::Fmod(P.Zeit, L) + L, L) : FMath::Clamp(P.Zeit, 0., L);
	P.Folge->GetAnimationPose(Daten, FAnimExtractContext(T, false, {}, P.bRing));
}

static FTransform HoleGriff(const FWRProbe& P)
{
	const double L = P.Folge->GetPlayLength(), T = P.bRing ? FMath::Fmod(FMath::Fmod(P.Zeit, L) + L, L) : FMath::Clamp(P.Zeit, 0., L);
	const int32 i = P.Folge->GetSkeleton()->GetReferenceSkeleton().FindBoneIndex(TEXT("weapon_r")); FTransform G = FTransform::Identity;
	if (i >= 0) P.Folge->GetBoneTransform(G, FSkeletonPoseBoneIndex(i), FAnimExtractContext(T, false, {}, P.bRing), false);
	return G;
}
static void MischGriff(FTransform& Z, const FTransform& Q, float G) { Z.SetTranslation(FMath::Lerp(Z.GetTranslation(), Q.GetTranslation(), G)); Z.SetRotation(FQuat::Slerp(Z.GetRotation(), Q.GetRotation(), G).GetNormalized()); }

bool FWRAnimProxy::Evaluate(FPoseContext& Aus)
{
	const FBoneContainer& B = Aus.Pose.GetBoneContainer(); const int32 N = Aus.Pose.GetNumBones();
	if (Maske.Num() != N)
	{
		Maske.SetNumZeroed(N); Alt.Reset(); Zuletzt.Reset(); Kopf = HandL = -1; for (int32& K : Kette) K = -1;
		for (const FCompactPoseBoneIndex I : Aus.Pose.ForEachBoneIndex())
		{
			const FName Name = B.GetReferenceSkeleton().GetBoneName(B.MakeMeshPoseIndex(I).GetInt()); const FCompactPoseBoneIndex E = B.GetParentBoneIndex(I);
			const float Erbe = E.IsValid() ? Maske[E.GetInt()] : 0;
			Maske[I.GetInt()] = Name == TEXT("spine_02") ? .35f : Name == TEXT("spine_03") ? .7f : Name == TEXT("spine_04") ? 1.f : Erbe;
			if (Name == TEXT("head")) Kopf = I.GetInt(); if (Name == TEXT("hand_l")) HandL = I.GetInt();
			static const TCHAR* Glieder[5] = { TEXT("spine_02"), TEXT("spine_03"), TEXT("spine_04"), TEXT("neck_01"), TEXT("head") }; for (int32 k = 0; k < 5; ++k) if (Name == Glieder[k]) Kette[k] = I.GetInt();
		}
	}
	Aus.ResetToRefPose();
	float Summe = 0; FPoseContext Teil(Aus);
	auto Misch = [&](float W, bool bMaske)
	{
		for (const FCompactPoseBoneIndex I : Aus.Pose.ForEachBoneIndex())
		{
			const float G = bMaske ? W * Maske[I.GetInt()] : W; if (G <= 0) continue;
			FTransform& Z = Aus.Pose[I]; const FTransform& Q = Teil.Pose[I];
			Z.SetTranslation(FMath::Lerp(Z.GetTranslation(), Q.GetTranslation(), G)); Z.SetRotation(FQuat::FastLerp(Z.GetRotation(), Q.GetRotation(), G).GetNormalized());
		}
	};
	for (const FWRProbe& P : H.Unten)
	{
		if (!P.Folge || P.Gewicht <= .001f) continue;
		Hole(P, Teil); Summe += P.Gewicht; Misch(P.Gewicht / Summe, false); MischGriff(Griff, HoleGriff(P), P.Gewicht / Summe);
	}
	if (H.Oben.Folge && H.ObenGewicht > .001f) { Hole(H.Oben, Teil); Misch(H.ObenGewicht, true); MischGriff(Griff, HoleGriff(H.Oben), H.ObenGewicht); }

	// Nach einem Wechsel aus der letzten gezeigten Haltung herausblenden
	if (H.Schnitt != AltSchnitt) { if (AltSchnitt >= 0 && Zuletzt.Num() == N) { Alt = Zuletzt; GriffAlt = GriffZuletzt; Rest = H.Uebergang; } AltSchnitt = H.Schnitt; }
	if (Rest > 0 && Alt.Num() == N && H.Uebergang > 0)
	{
		const float A = FMath::SmoothStep(0.f, 1.f, Rest / H.Uebergang); MischGriff(Griff, GriffAlt, A);
		for (const FCompactPoseBoneIndex I : Aus.Pose.ForEachBoneIndex())
		{
			FTransform& Z = Aus.Pose[I]; const FTransform& Q = Alt[I.GetInt()];
			Z.SetTranslation(FMath::Lerp(Z.GetTranslation(), Q.GetTranslation(), A)); Z.SetRotation(FQuat::Slerp(Z.GetRotation(), Q.GetRotation(), A));
		}
	}
	// Der Wurzelweg bewegt die Figur in der Welt, nicht das Netz
	const FCompactPoseBoneIndex W(0); Aus.Pose[W] = FTransform(Aus.Pose[W].GetRotation(), FVector::ZeroVector);
	GriffZuletzt = Griff; Zuletzt.SetNumUninitialized(N); for (const FCompactPoseBoneIndex I : Aus.Pose.ForEachBoneIndex()) Zuletzt[I.GetInt()] = Aus.Pose[I];

	// Ein Stoss biegt die Wirbelsaeule Glied fuer Glied; der Hals bleibt durch die Traegheit des Kopfes zurueck
	if (!H.Stoss.IsNearlyZero(.05)) for (int32 k = 0; k < 5; ++k)
	{
		static constexpr float Anteil[5] = { .25f, .35f, .40f, -.30f, -.25f }; if (Kette[k] < 0) continue;
		const FCompactPoseBoneIndex I(Kette[k]); FQuat E = FQuat::Identity;
		for (FCompactPoseBoneIndex P = B.GetParentBoneIndex(I); P.IsValid(); P = B.GetParentBoneIndex(P)) E = Aus.Pose[P].GetRotation() * E;
		const FQuat S(H.Stoss.GetSafeNormal(), FMath::DegreesToRadians(H.Stoss.Size() * Anteil[k]));
		Aus.Pose[I].SetRotation((E.Inverse() * S * E * Aus.Pose[I].GetRotation()).GetNormalized());
	}
	if (Kopf >= 0) Aus.Pose[FCompactPoseBoneIndex(Kopf)].SetScale3D(FVector(H.KopfGroesse));
	if (HandL >= 0 && H.bHandAb) Aus.Pose[FCompactPoseBoneIndex(HandL)].SetScale3D(FVector(.01));
	return true;
}
