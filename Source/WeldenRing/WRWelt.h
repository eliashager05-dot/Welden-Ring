#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "WRWelt.generated.h"

class UInstancedStaticMeshComponent; class UPointLightComponent; class UStaticMeshComponent; class UMaterialInstanceDynamic; class UDirectionalLightComponent; class USkyLightComponent; class UExponentialHeightFogComponent; class UPostProcessComponent;

/** Masse der Welt in cm. Der Weg laeuft entlang +X: Gruft, Nebeltor, Kathedrale, Ausgang in den Vorderhof. Der Ringhort liegt abseits. */
namespace WR
{
	constexpr float GruftX = 4500, SaalX = 4555, SaalEnde = 8555, SaalY = 1600, GruftY = 350, MitteX = 6555;
	const FVector Altar(560, -190, 0), Start(430, 40, 0), VorTor(4250, 0, 0), KoenigStart(7560, 0, 0);
	const FVector Hof(9750, 0, 0);        // hier schlaegt der Ritter im Vorderhof auf
		const FVector Hub(6000, -200000, 0);  // Mitte der Halle, ausserhalb der Himmelskugel, damit man sie von draussen nie sieht
		const FVector HubStart = Hub + FVector(-1420, 0, 0), HubAltar = Hub + FVector(-1500, 560, 0), HubTor = Hub + FVector(-986, -1577, 0); // Rastpunkt und Schrein der Erinnerung
		enum class EOrt : uint8 { Gruft, Saal, Hof, Hub };
}

/** Baut Gruft und Kathedrale aus den fertigen Netzen und kennt alle Hindernisse. */
UCLASS()
class AWRWelt : public AActor
{
	GENERATED_BODY()
public:
	AWRWelt();
	void Baue();
	void Schritt(float D, const FVector& Kamera);

	/** Schiebt einen Kreis aus Waenden und Hindernissen. bGetroffen meldet Beruehrung. */
	FVector Raus(FVector P, float R, WR::EOrt Ort, bool* bGetroffen = nullptr) const;
	/** Wie weit die Kamera von A in Richtung B gehen darf (0 bis 1). */
	float Sicht(const FVector& A, const FVector& B, WR::EOrt Ort) const;
	float Bodenhoehe(const FVector& P, WR::EOrt Ort) const;

	void Nebel(float Stoss, float Auf, float Da, float HandY = 0, float HandZ = 140);
	float TorZu = 0;        // 1 = Fluegel hinter dem Spieler geschlossen
	float AusgangAuf = 0;   // 1 = Tor hinter dem Thron offen
	float Wut = 0;          // zweite Phase: Fackeln flackern rot, Glut in der Luft
	float Tag = 0;          // nach dem Sieg: Morgenlicht
	float Beben = 0;
	bool bHub = false;      // Licht und Luft des Ringhorts
	/** Lose Teile der Zwischenszene: 0 Hand, 1 Schild */
	void Wurfteil(int32 Nr, const FTransform& T, bool bDa);
	void AltarAn(bool b) { bAltar = b; }
	void SetzeGuete(int32 Stufe);

	UPROPERTY() TObjectPtr<UPostProcessComponent> Nach;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> ThronSchwert;
	TArray<FVector> Feuer; // Orte fuer Feuergeraeusche
private:
	struct FKreis { FVector2D M; float R, H; };
	struct FKasten { FVector2D Von, Bis; float H; };
	void S(const TCHAR* Netz, const FVector& O, float Gier = 0, const FVector& G = FVector::OneVector);
	void Kerzen(const FVector& O, float Gier, bool bA, float G = 1);
	void Flamme(const FVector& O, float Hoch, bool bKerze);
	UPointLightComponent* Licht(const FVector& O, const FLinearColor& F, float Candela, float R, bool bSchatten, float Quelle = 8);
	UStaticMeshComponent* Einzeln(const TCHAR* Netz, const FVector& O, float Gier, const FVector& G = FVector::OneVector);
	void Hindernis(const FVector& O, float R, float H = 1000) { Kreise.Add({ FVector2D(O), R, H }); }
	TMap<FName, TObjectPtr<UInstancedStaticMeshComponent>> Haufen;
	UPROPERTY() TArray<TObjectPtr<UInstancedStaticMeshComponent>> Halten;
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Flammen;
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> KerzenFlammen;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Fluegel;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Wand;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Himmel;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> NebelMat;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> HimmelMat;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> FlammenMat;
	UPROPERTY() TObjectPtr<UDirectionalLightComponent> Mond;
	UPROPERTY() TObjectPtr<USkyLightComponent> Himmelslicht;
	UPROPERTY() TObjectPtr<UExponentialHeightFogComponent> Dunst;
	UPROPERTY() TObjectPtr<class UStaticMesh> Platte;
	UPROPERTY() TObjectPtr<class UStaticMesh> Kugel;
	struct FFackel { UPointLightComponent* L; float Staerke, Phase; bool bSaal; FVector O; }; TArray<FFackel> Fackeln;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> ThronStueck;
	int32 ThronKasten = 0;
	void BaueHof(); void BaueHub(); FVector RausHub(FVector P, float R, bool* bT) const;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Wuerfe;
	UPROPERTY() TArray<TObjectPtr<class USpotLightComponent>> Strahlen; // Lichtschaechte im Ringhort
	TArray<FKreis> Kreise; TArray<FKasten> Kaesten;
	UPROPERTY() TObjectPtr<UPointLightComponent> AltarLicht; bool bAltar = true; float AltarGlut = 1;
};
