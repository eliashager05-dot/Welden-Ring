#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "ProceduralMeshComponent.h"
#include "WRAnim.h"
#include "WRAkt.h"
#include "WRFigur.generated.h"

class USkeletalMeshComponent; class UStaticMeshComponent; class UMaterialInstanceDynamic; class UPointLightComponent;

/** Alle Bewegungen. Die Liste schreibt Werkzeuge/bau/anim.py. */

/** Eine Bewegung samt vorab gelesenem Wurzelweg und Waffenlage (60 Werte je Sekunde). */
struct FWRClip
{
	const UAnimSequence* Folge = nullptr;
	FName Name;
	float Dauer = 1, Laenge = 1, Schritt = 0;
	TArray<FVector2f> Fenster;    // Trefferfenster in Sekunden
	TArray<FVector> Weg;          // (vorn, rechts, oben) seit Beginn
	TArray<FTransform> Waffe;     // Griffrahmen im Figurenraum, X laengs der Klinge
	FVector WegBei(float T) const;
	FTransform WaffeBei(float T) const;
	double FolgeZeit(float T) const { return T / Dauer * Laenge; }
};

/** Koerper, Ruestung, Umhang und Klingenspur einer Figur. Entscheidet nichts, zeigt nur. */
UCLASS()
class AWRFigur : public AActor
{
	GENERATED_BODY()
public:
	AWRFigur();
	void Baue(bool bIstKoenig);
	/** Gegner der Hohen Mauer: 0 Schwert, 1 Schwert und Schild, 2 Speer, 3 Bogen, 4 Mauerwaechter mit Hellebarde, 5 Hallenwaechter mit Grossschwert, 6 Lady Gwen, 7 Osric */
	void BaueGegner(int32 Art);
	void Zeige(const FVector& Ort, float Gier, float Zeitschritt);
	/** Lady Gwen: ihre zwei Klingen als eine Waffe auf dem Schoss oder getrennt in beiden Haenden */
	void ZeigeZwilling(bool bVerbunden); bool bZwilling = false;
	/** Osric: das Schwert steckt in der Faust (0), auf dem Ruecken (1) oder fliegt und liegt frei in der Welt (2) */
	int32 SchwertLage = 0; FTransform SchwertFrei; void Kiefer(float Grad); void Mondlicht(float Klinge, float Ader, float Auge); static FVector KnochenIm(EAkt A, float T, FName Knochen);
	FTransform Hand(bool bLinks) const;
	/** Lage der Klinge in der Welt: Griff und Spitze */
	void Klinge(const FVector& Ort, float Gier, const FTransform& Waffe, FVector& Griff, FVector& Spitze) const;
	void SpurPunkt(const FVector& Griff, const FVector& Spitze, float Kraft);
	void SetzeGlut(float Wert);
	void SetzeUmhang(bool bAn);
	/** Loest die Figur zu Asche auf: 0 ganz da, 1 fort */
	void Zerfall(float Wert);
	void Zuruecksetzen();
	/** Nimmt oder gibt die linke Hand samt Schild; den Stumpf deckt ein Verband */
	void SetzeHandAb(bool b);
	bool bHandAb = false;
	/** Schlichte eiserne Prothese am linken Arm, Platzhalter bis zur Szene im Ringhort */
	void SetzeProthese(bool b);
	bool bProthese = false, bSchwertGurt = false; // Schwert steckt am Guertel, wenn beide Haende gebraucht werden
	bool bGespannt = false, bPfeilDa = false;     // Schuetze: Sehne in der rechten Hand, Pfeil liegt auf
	bool bGegner = false;
	/** Was der Ritter traegt: Waffennetz ohne SM_ (nullptr fuer die leere Hand), Schild, und welche Ruestungsteile fehlen (Bits: Kopf, Brust, Haende, Beine) */
	void Trage(const TCHAR* Waffe, bool bMitSchild, uint8 OhneTeile, uint8 StundenTeile = 0);
	/** Schwert zeigen, sofern er eines traegt */
	void ZeigeSchwert(bool b);
	bool bWaffe = true, bSchild = true, bSchildWeg = false; uint8 Ohne = 0, Stunde = 0; /* Bits wie Ohne: dort traegt er das Stundengewand statt Eisen */
	FRotator Neigung = FRotator::ZeroRotator; // zusaetzliche Lage in Flug und Sturz
	FVector Knochen(FName Name) const;
	/** Groesster bisheriger Abstand vom Griff zur Hand in cm, fuer den Selbsttest */
	float GriffWeit = 0; int32 Posen = 0; void PruefeGriff();
	FVector KlingenPunkt(float Anteil) const;

	static const FWRClip& Clip(EAkt A);
	static void LadeClips();

	UPROPERTY() TObjectPtr<USkeletalMeshComponent> Koerper;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Teile;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Schwert;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Schild;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Flasche;
	UPROPERTY() TObjectPtr<UPointLightComponent> Licht;
	FWRHaltung& Haltung();
	bool bKoenig = false;
	float Mass = 1, KlingeVon = 12, KlingeBis = 100;
	FVector Wind = FVector::ZeroVector;
	float Boden = 0;

private:
	void BaueOsric(); FTransform SchwertRuecken, KopfBind; UPROPERTY() TObjectPtr<UStaticMeshComponent> Unterkiefer; UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> AderMat; UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> AugenMat; UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> MondMat; UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> GravurMat;
	void BaueGwen(); UPROPERTY() TObjectPtr<UStaticMeshComponent> Dolch; UPROPERTY() TObjectPtr<UStaticMeshComponent> Saebel; UPROPERTY() TObjectPtr<UStaticMeshComponent> Zwilling;
	void NachPose();
	void Kleide(); UPROPERTY() TObjectPtr<UStaticMeshComponent> Gesicht; UPROPERTY() TArray<TObjectPtr<class USkeletalMesh>> Leiber; UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Haut; int32 Leib = 0; // 0 unter der Ruestung, 1 bloss, 2 unter dem Gewand
	void Umhangschritt(float D);
	void Spurbau();
	UPROPERTY() TObjectPtr<UProceduralMeshComponent> Umhang;
	UPROPERTY() TObjectPtr<UProceduralMeshComponent> Spur;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> GlutMat;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Stumpf;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> ProthesenTeile; UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Sehne; UPROPERTY() TObjectPtr<UStaticMeshComponent> Pfeil;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> HandTeile;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> SchulterL;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> SchulterR;
	TArray<FVector> P, V;       // Umhangpunkte jetzt und davor
	TArray<FVector> Halt;       // Aufhaengung im Raum von spine_05
	TArray<FVector> Netz, Normalen; TArray<FVector2D> UV; TArray<int32> Drei; TArray<FColor> Farben; TArray<struct FProcMeshTangent> Tangenten;
	struct FSpur { FVector A, B; float Kraft, Alter; }; TArray<FSpur> SpurListe;
	FQuat SchulterRuhe[2];
	float UmhangRest = 0, LetzterSchritt = 0; bool bUmhangNeu = true, bUmhang = true;
	int32 Zerfallen = -1;
};
