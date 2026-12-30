#pragma once
#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "WRAnim.generated.h"

class UAnimSequence;

/** Eine Bewegung zu einem Zeitpunkt mit Gewicht. */
struct FWRProbe { const UAnimSequence* Folge = nullptr; double Zeit = 0; float Gewicht = 1; bool bRing = false; };

/** Was eine Figur in diesem Bild zeigen soll. Wird vom Kampf gesetzt und im Bewegungs-Thread gelesen. */
struct FWRHaltung
{
	TArray<FWRProbe, TInlineAllocator<6>> Unten; // ganzer Koerper, Gewichte werden normiert
	FWRProbe Oben;               // ueberdeckt ab der Brust
	float ObenGewicht = 0;
	int32 Schnitt = 0;           // steigt bei jedem Wechsel der Bewegung
	float Uebergang = .12f;      // Dauer der Ueberblendung nach einem Schnitt
	FVector Stoss = FVector::ZeroVector; // Drehvektor (Grad, Figurenraum) auf die Brust, aus Treffern
	float KopfGroesse = 1;
	bool bHandAb = false;        // linke Hand fehlt
	float Zeitschritt = 0;       // vergangene Spielzeit, 0 im Trefferhalt
};

struct FWRAnimProxy : public FAnimInstanceProxy
{
	FWRAnimProxy() = default;
	explicit FWRAnimProxy(UAnimInstance* I) : FAnimInstanceProxy(I) {}
	virtual void PreUpdate(UAnimInstance* I, float D) override;
	virtual bool Evaluate(FPoseContext& Aus) override;
	/** Lage des Schwertgriffs in der rechten Hand. Der Knochen weapon_r steht im Skelett und in den Bewegungen, aber nicht im Koerpernetz; darum von Hand mitgeblendet */
	FTransform Griff = FTransform::Identity;
private:
	FTransform GriffAlt = FTransform::Identity, GriffZuletzt = FTransform::Identity;
	FWRHaltung H;
	TArray<FTransform> Alt, Zuletzt;
	TArray<float> Maske;
	int32 AltSchnitt = -1, Kopf = -1, HandL = -1, Kette[5] = { -1, -1, -1, -1, -1 };
	float Rest = 0;
};

UCLASS(Transient)
class UWRAnim : public UAnimInstance
{
	GENERATED_BODY()
public:
	FWRHaltung Haltung;
	FTransform Griff() { return GetProxyOnGameThread<FWRAnimProxy>().Griff; }
protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FWRAnimProxy(this); }
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* P) override { delete P; }
};
