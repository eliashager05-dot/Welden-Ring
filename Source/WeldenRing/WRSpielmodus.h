#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "WRSpielmodus.generated.h"

class UAudioComponent;
class USoundWave;
class UTexture2D;
class UMaterialInterface;
class UMaterialInstanceDynamic;
class UWREinstellungen;

/** Startsequenz und Hauptmenue: haelt Bilder, Musik und Einstellungen, zeigt das Menue an. */
UCLASS()
class AWRSpielmodus : public AGameModeBase
{
	GENERATED_BODY()
public:
	AWRSpielmodus();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Grund) override;
	virtual void Tick(float D) override;

	void MusikAn();
	void MusikAus(float Sekunden);
	void SetzeMusik(float Wert);
	/** Wechselt nach kurzer Blende in die Spielwelt. */
	void Starte(const FString& Slot);
	bool bOhneVorspann = false;

	UPROPERTY() TObjectPtr<UTexture2D> Bron;
	UPROPERTY() TObjectPtr<UTexture2D> Titan;
	UPROPERTY() TObjectPtr<UMaterialInterface> MenueMaterial;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Bild;
	UPROPERTY() TObjectPtr<USoundWave> Musik;
	UPROPERTY() TObjectPtr<UWREinstellungen> Einstellungen;

private:
	void Stueck(float Einblenden);
	void Testschritt();
	UPROPERTY() TObjectPtr<UAudioComponent> Ton;
	UPROPERTY() TObjectPtr<UAudioComponent> TonAlt;
	TSharedPtr<class SWRMenue> Menue;
	FString StartSlot;
	float StartUhr = -1;
	bool bMusik = false;
	double TonStart = 0;
	FString TestOrdner;
	int32 TestNr = 0;
	float Huellkurve = 0, TestUhr = 0;
};
