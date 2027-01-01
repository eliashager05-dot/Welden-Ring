#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "WRVolk.generated.h"

class AWRTon; class AWREffekte; class UStaticMeshComponent; class UPointLightComponent;

/** Wo der Rabe gerade ist. Steht als Zahl im Spielstand. */
enum class ERabe : uint8 { Wild, Schulter, Stange };

/** Die Leute im Ringhort und der Rabe. Alles wird aus einzelnen Netzen bewegt, entscheidet nichts, zeigt und klingt nur. */
UCLASS()
class AWRVolk : public AActor
{
	GENERATED_BODY()
public:
	AWRVolk();
	void Baue();
	/** Blick: Kopfhoehe des Ritters, Schulter: Sitzplatz des Raben auf dem Ritter */
	void Schritt(float D, bool bHub, bool bMauer, const FVector& Blick, const FVector& Schulter, float Gier, bool bUnruhig, AWRTon& Ton, AWREffekte& Fx);
	/** Ohne Flug, zum Beispiel beim Laden */
	void SetzeRabe(ERabe Wo);
	/** Der Rabe fliegt hinueber */
	void RabeFliegt(ERabe Wohin);
	bool RabeUnterwegs() const { return Flug >= 0; }
	void Ruf(AWRTon& Ton);
	/** Der Schmied schlaegt sofort los, zum Beispiel beim Aufwerten */
	void Haemmere() { SchlagUhr = 0; SchlagNr = 0; Pause = 0; }
	bool bTraum = false; // er steht im Garten der stehenden Stunde
	bool bSchmiedHoertZu = false, bKoederDa = false; FVector BlickZiel = FVector::ZeroVector;
	FVector RabeOrt = FVector::ZeroVector;

private:
	USceneComponent* Gruppe(const FVector& Ort, float Gier, USceneComponent* An = nullptr);
	UStaticMeshComponent* Teil(const TCHAR* Netz, USceneComponent* An, const FVector& Ort = FVector::ZeroVector, float Gier = 0);
	void Sieh(USceneComponent* Kopf, USceneComponent* Koerper, const FVector& Ziel, float Weite, float Hoechst, FVector2D& Ist, float D, float Ruhe);
	void Schmiede(float D, bool bNah, AWRTon& Ton, AWREffekte& Fx);
	void Rabe(float D, bool bHub, bool bMauer, const FVector& Blick, const FVector& Schulter, float Gier, bool bUnruhig, AWRTon& Ton);
	UPROPERTY() TObjectPtr<USceneComponent> Hub_; UPROPERTY() TObjectPtr<USceneComponent> Maid; UPROPERTY() TObjectPtr<USceneComponent> MaidKopf; UPROPERTY() TObjectPtr<USceneComponent> Haendler; UPROPERTY() TObjectPtr<USceneComponent> HaendlerLeib; UPROPERTY() TObjectPtr<USceneComponent> HaendlerKopf;
	UPROPERTY() TObjectPtr<USceneComponent> Schmied; UPROPERTY() TObjectPtr<USceneComponent> SchmiedKopf; UPROPERTY() TObjectPtr<USceneComponent> Oberarm; UPROPERTY() TObjectPtr<USceneComponent> Unterarm;
	UPROPERTY() TObjectPtr<USceneComponent> Vogel; UPROPERTY() TObjectPtr<USceneComponent> Sitz; UPROPERTY() TObjectPtr<USceneComponent> SitzKopf; UPROPERTY() TObjectPtr<USceneComponent> Flieger; UPROPERTY() TObjectPtr<USceneComponent> SchwingeL; UPROPERTY() TObjectPtr<USceneComponent> SchwingeR;
	UPROPERTY() TObjectPtr<USceneComponent> Koeder; UPROPERTY() TObjectPtr<UPointLightComponent> KoederLicht;
	UPROPERTY() TObjectPtr<USceneComponent> Traum_; UPROPERTY() TObjectPtr<USceneComponent> PuppeLeib; UPROPERTY() TObjectPtr<USceneComponent> PuppeKopf; UPROPERTY() TObjectPtr<USceneComponent> AlterLeib; UPROPERTY() TObjectPtr<USceneComponent> AlterKopf; FVector2D BlickPuppe = FVector2D::ZeroVector, BlickAlter = FVector2D::ZeroVector;
	FVector2D BlickMaid = FVector2D::ZeroVector, BlickHaendler = FVector2D::ZeroVector, BlickSchmied = FVector2D::ZeroVector, BlickRabe = FVector2D::ZeroVector;
	float Uhr = 0, SchlagUhr = 0, Pause = 0, BalgUhr = 5, DampfUhr = 0, RufUhr = 3, Flug = -1, FlugDauer = 2, VogelGier = 0, Schlag_ = 0; int32 SchlagNr = 0, Runde = 0; bool bGeschlagen = false, bFliegtBild = false;
	ERabe Wo = ERabe::Wild; FVector Ab = FVector::ZeroVector;
};
