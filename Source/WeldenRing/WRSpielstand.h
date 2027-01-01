#pragma once
#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "WRInventar.h"
#include "WRSpielstand.generated.h"

/** Ein gespeichertes Spiel. Neue Felder kommen hier dazu. */
UCLASS()
class UWRSpielstand : public USaveGame
{
	GENERATED_BODY()
public:
	UPROPERTY() FString Name;
	UPROPERTY() FDateTime Erstellt;
	UPROPERTY() FDateTime Zuletzt;
	UPROPERTY() bool bKoenigBesiegt = false;
	UPROPERTY() bool bSchildZurueck = false; // mit der Prothese kam der Schild einmal von selbst zurueck
	UPROPERTY() bool bHandVerloren = false; // der erste Kampf ist vorbei, das Spiel geht im Ringhort weiter
	UPROPERTY() bool bKrone = false;
	UPROPERTY() bool bGrossschwert = false;
	UPROPERTY() int32 Aschenseelen = 0;
	UPROPERTY() int32 Versuche = 0;
	UPROPERTY() int32 Tode = 0;
	UPROPERTY() int32 Siege = 0;
	UPROPERTY() int32 Rasten = 0;
	UPROPERTY() int32 MauerStand = 0; // Hohe Mauer: 1 und 2 Waechter besiegt, 4 Fallgitter offen, 8 Fund am toten Ende, 16 und 32 Scherben der Waechter aufgehoben, 64 war schon dort, 128 Vogelkoeder genommen
	UPROPERTY() bool bMaiden = false;     // Prothese und Medaillon erhalten
	UPROPERTY() bool bSchmied = false;    // schon mit ihm gesprochen
	UPROPERTY() int32 Haendler = 0;       // 0 fremd, 1 sucht seinen Raben, 2 Laden offen, 3 Bitte abgelehnt
	UPROPERTY() int32 Rabe = 0;           // 0 auf der Hohen Mauer, 1 auf der Schulter, 2 beim Haendler
	UPROPERTY() int32 LetztesFeuer = 0;   // letzte Rast: 0 keine, 1 Ringhort, 2 und 3 Hohe Mauer
	UPROPERTY() int32 Feuer = 0;          // entzuendete Leuchtfeuer als Bits: 1 Ringhort, 2 bis 4 Hohe Mauer, 5 Gruft
	UPROPERTY() TArray<FName> AlteRuestung; // was die Uhr ihm beim ersten Durchgang genommen hat, damit es spaeter zurueckkehren kann
	UPROPERTY() FWRInventar Inv; // Besitz und Ausruestung, siehe WRInventar.h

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
	UPROPERTY() float Klang = .8f;
	UPROPERTY() float Maus = 1;
	UPROPERTY() float Sichtfeld = 72;
	UPROPERTY() float Wackeln = 1;
	UPROPERTY() float Einschlag = 1; // Staerke des hellen Bildes bei Treffern
	UPROPERTY() int32 Grafik = 2; // 0 niedrig bis 3 ultra
	static UWREinstellungen* Lade();
	void Speichere();
};
