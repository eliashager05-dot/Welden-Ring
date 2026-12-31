#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "WREffekte.generated.h"

class UInstancedStaticMeshComponent; class UPointLightComponent; class UDecalComponent; class UMaterialInstanceDynamic; class UStaticMeshComponent; class UStaticMesh; class UMaterialInterface;

/** Funken, Asche, Staub, Blut, Lichtblitze, Gefahrenzonen und Wellen. Alles aus festen Vorraeten, damit nichts nachwaechst. */
UCLASS()
class AWREffekte : public AActor
{
	GENERATED_BODY()
public:
	AWREffekte();
	void Baue();
	void Schritt(float D, const FVector& Kamera, const FVector& Mitte);
	void Leere();

	void Funken(const FVector& Ort, const FVector& Richtung, int32 Zahl, bool bGold = false, float Kraft = 1);
	void Blut(const FVector& Ort, const FVector& Richtung, int32 Zahl, float Boden, float Kraft = 1);
	void Staub(const FVector& Ort, int32 Zahl, float Weite, float Groesse);
	void Glut(const FVector& Ort, float Weite, int32 Zahl, float Auf = 120);
	void Asche(const FVector& Ort, float Weite, int32 Zahl);
	/** Dichter, graugruener bis gelblicher Rauch, der vom Boden aufsteigt */
	void Rauch(const FVector& Ort, float Weite, int32 Zahl);
	/** Dunkler, schnell verwehender Rauch des Schattenschritts */
	void Schatten(const FVector& Ort, float Weite, int32 Zahl);
	/** Kurzer heller Dampfstoss, zum Beispiel wenn heisses Eisen ins Wasser taucht */
	void Dampf(const FVector& Ort, float Weite, int32 Zahl);
	void Flamme(const FVector& Ort, const FVector& Fahrt, float Groesse);
	void Blitz(const FVector& Ort, const FLinearColor& Farbe, float Staerke, float Dauer);
	void Fleck(const FVector& Ort, float Groesse, bool bBrand);

	/** Kreis am Boden als Vorwarnung. Fuell laeuft von 0 bis 1. */
	void Zone(int32 Nr, const FVector& Ort, float Radius, float Fuell, float Da, float Blitz);
	void ZoneAus(int32 Nr);
	/** Flammenwand (Nr 0) oder Ring (Nr 1) */
	void Welle(int32 Nr, const FVector& Ort, float Gier, const FVector& Groesse, float Da);
	float AscheDichte = 1;   // schwebende Asche in der Luft
	float GlutDichte = 0;
	float Grund = 0;         // Hoehe, auf der Funken und Blut aufschlagen
private:
	struct FTeil { FVector P, V; FLinearColor F; float Alter, Leben, Von, Bis, Schwere, Bremse, Dichte, Dreh, Lang; uint8 Art; bool bBoden; };
	void Neu(const FTeil& T);
	TArray<FTeil> Liste; TArray<FTransform> Lagen; TArray<float> Werte; int32 Naechster = 0;
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Karten;
	UPROPERTY() TArray<TObjectPtr<UPointLightComponent>> Lichter; TArray<FVector4f> LichtStand; int32 LichtNr = 0;
	UPROPERTY() TArray<TObjectPtr<UDecalComponent>> Flecken; int32 FleckNr = 0;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Zonen;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Wellen;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> ZonenMat;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> WellenMat;
	UPROPERTY() TObjectPtr<UStaticMesh> Platte;
	UPROPERTY() TObjectPtr<UStaticMesh> Rohr;
	float AscheRest = 0;
};
