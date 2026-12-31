#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "WRDrache.generated.h"

class UPoseableMeshComponent;

/** Sunfyre der Goldene. Netz und Knochen kommen aus Werkzeuge/bau/drache.py, alle Bewegungen rechnet dieses Programm (Zwilling zum Pruefen: drache_haltung.py). */
UCLASS()
class AWRDrache : public AActor
{
	GENERATED_BODY()
public:
	AWRDrache();
	void Baue();
	/** Stellt ihn an einen Ort (Mitte des Beckens) und rechnet Fluegel, Hals, Schwanz und Krallen weiter. */
	void Zeige(const FVector& Ort, const FRotator& Dreh, float D);
	/** Mitte zwischen den geschlossenen Krallen in der freien Haltung, unabhaengig von GreifZiel und Greifen */
	FVector Griff() const;
	/** Mitte des geschlossenen Fusses (dort liegt die Achse des gepackten Arms), wie er gerade wirklich steht. 0 links, 1 rechts */
	FVector Fussmitte(int32 i) const;
	FVector Kopf() const;
	float Kraft = 1;      // Ausschlag der Fluegel, 0 gleitet
	float Tempo = 1;      // Schlaege je Sekunde
	float Krallen = 0;    // 0 gestreckt und offen, 1 geschlossen
	float Beine = 0;      // 0 angelegt, 1 nach unten gestreckt
	float Maul = 0;       // 0 zu, 1 weit offen
	float Biegung = 0;    // Kurve in Grad, Hals und Schwanz folgen
	bool bSchlag = false; // in diesem Bild begann ein Abschlag
	float Blick = 0;      // Kopf nach unten in Grad
	float Falten = 0;     // 0 Fluegel im Flug, 1 angelegt
	// Tragen: vor Zeige setzen
	FVector GreifZiel[2] = { FVector::ZeroVector, FVector::ZeroVector };   // Welt, Mitte des gepackten Arms. 0 linker Drachenfuss, 1 rechter
	FVector GreifAchse[2] = { FVector::RightVector, FVector::RightVector }; // Welt, Richtung des gepackten Arms
	float Greifen = 0;    // 0 freie Haltung, 1 Fuesse liegen auf den Zielen und sind geschlossen
private:
	enum class EArt : uint8 { Fest, Becken, Lende, Brust, Hals, Kopf, Kiefer, Zunge, Kamm, Schwanz, Arm, Unterarm, Hand, Finger, Schenkel, Wade, Fuss, Zehe, Daumen };
	struct FKnochen { FName Name; FTransform Ruhe; int32 Eltern = -1; EArt Art = EArt::Fest; int32 Nr = 0, Glied = 0; float Seite = 1; };
	void Fuehre(int32 iFuss, TArray<FQuat>& G, TArray<FVector>& O) const;
	UPROPERTY() TObjectPtr<UPoseableMeshComponent> Netz;
	UPROPERTY() TObjectPtr<class UPointLightComponent> Licht; // hellt Bauch und Beute auf, sonst bleibt beides gegen den Himmel schwarz
	TArray<FKnochen> Kn;
	FVector Frei[2] = { FVector::ZeroVector, FVector::ZeroVector }, Ist[2] = { FVector::ZeroVector, FVector::ZeroVector }; // Fussmitten im Raum des Drachen
	float Uhr = 0;
};
