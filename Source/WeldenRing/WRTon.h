#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "WRTon.generated.h"

class UAudioComponent; class USoundWave;

/** Klaenge und Musik. Einzelklaenge werden mit der Entfernung zur Kamera leiser. */
UCLASS()
class AWRTon : public AActor
{
	GENERATED_BODY()
public:
	AWRTon();
	void Baue();
	void Schritt(float D, const FVector& Ohr, const FVector& Rechts, const TArray<FVector>& Feuer);
	void Klang(const TCHAR* Name, float Laut = 1, float Hoehe = 1, const FVector* Ort = nullptr);
	/** Waehlt einen von mehreren gleichartigen Klaengen, z. B. Treffer1 bis Treffer3 */
	void Eins(const TCHAR* Name, int32 Zahl, float Laut = 1, const FVector* Ort = nullptr);
	/** 0 Gruft, 1 erste Phase, 2 zweite Phase, 3 Stille, 4 Sieg, 5 Lady Gwen. bWeiter: ihr Stueck spielt dort weiter, wo es zuletzt verstummt ist */
	void Musik(int32 Stueck, float Dauer = 2, bool bWeiter = false);
	FString MusikStand() const; // fuer den Selbsttest
	float MusikLaut = .8f, KlangLaut = .8f;
	float Dunkelfeuer = 0, Wind = 1;
	void Stopp(float Dauer);
	/** Gesprochene Zeile, ueberall gleich laut; die Musik tritt so lange zurueck. Gibt die Dauer zurueck */
	float Stimme(const TCHAR* Name, float Laut = 1);
	void StimmeAus(float Dauer = .25f);
	void StimmePause(bool bAn);
private:
	USoundWave* Hole(const TCHAR* Name);
	UPROPERTY() TMap<FName, TObjectPtr<USoundWave>> Alle;
	struct FSchleife { UAudioComponent* C; float Ist, Soll, Tempo; bool bMusik; }; TMap<FName, FSchleife> Schleifen;
	FSchleife& Schleife(const TCHAR* Name, bool bMusik);
	UPROPERTY() TObjectPtr<UAudioComponent> Sprecher; float SprechRest = 0, Zurueck = 1;
	FVector Kamera = FVector::ZeroVector; float Uhr = 0, Tropfen = 3, Donner = 9, Kette = 6; int32 Jetzt = -1; float GwenLief = 0;
};
