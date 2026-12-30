#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "WRDrache.generated.h"

class UPoseableMeshComponent;

/** Der Drache. Netz und Knochen kommen aus Werkzeuge/bau/drache.py, alle Bewegungen rechnet dieses Programm. */
UCLASS()
class AWRDrache : public AActor
{
	GENERATED_BODY()
public:
	AWRDrache();
	void Baue();
	/** Stellt ihn an einen Ort (Mitte des Beckens) und rechnet Fluegel, Hals, Schwanz und Krallen weiter. */
	void Zeige(const FVector& Ort, const FRotator& Dreh, float D);
	/** Mitte zwischen den geschlossenen Krallen, dort haengt die Beute */
	FVector Griff() const;
	FVector Kopf() const;
	float Kraft = 1;      // Ausschlag der Fluegel, 0 gleitet
	float Tempo = 1;      // Schlaege je Sekunde
	float Krallen = 0;    // 0 gestreckt und offen, 1 geschlossen
	float Beine = 0;      // 0 angelegt, 1 nach unten gestreckt
	float Maul = 0;       // 0 zu, 1 weit offen
	float Biegung = 0;    // Kurve in Grad, Hals und Schwanz folgen
	bool bSchlag = false; // in diesem Bild begann ein Abschlag
	float Blick = 0;      // Kopf nach unten in Grad
private:
	UPROPERTY() TObjectPtr<UPoseableMeshComponent> Netz;
	UPROPERTY() TObjectPtr<class UPointLightComponent> Licht; // hellt Bauch und Beute auf, sonst bleibt beides gegen den Himmel schwarz
	TArray<FTransform> Ruhe; TArray<int32> Eltern; TArray<FName> Namen;
	float Uhr = 0;
};
