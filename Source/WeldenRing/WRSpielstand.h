#pragma once
#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "WRSpielstand.generated.h"

/** Ein gespeichertes Spiel. Neue Felder (Ort, Werte, Ausruestung) kommen hier dazu. */
UCLASS()
class UWRSpielstand : public USaveGame
{
	GENERATED_BODY()
public:
	UPROPERTY() FString Name;
	UPROPERTY() FDateTime Erstellt;
	UPROPERTY() FDateTime Zuletzt;

	/** Legt einen neuen Spielstand an und gibt seinen Slot zurueck, leer bei einem Schreibfehler. */
	static FString Neu(const FString& Name);
	/** Laedt einen Spielstand und merkt sich, wann er zuletzt gespielt wurde. */
	static UWRSpielstand* Lade(const FString& Slot);
	struct FZeile { FString Slot, Name; FDateTime Zuletzt; };
	/** Alle Spielstaende, der juengste zuerst. */
	static TArray<FZeile> Liste();
	static void Loesche(const FString& Slot);
	/** Testlaeufe benutzen eigene Slots und fassen echte Spielstaende nicht an. */
	static bool bTest;
};

/** Einstellungen, die Unreal nicht selbst speichert. */
UCLASS()
class UWREinstellungen : public USaveGame
{
	GENERATED_BODY()
public:
	UPROPERTY() float Musik = .8f;
	static UWREinstellungen* Lade();
	void Speichere();
};
