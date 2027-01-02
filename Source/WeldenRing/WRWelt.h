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
		const FVector HubStein = Hub + FVector(-1790, -335, 0); // Teleportstein zur Hohen Mauer
		/** Grosse Ringsteine der Halle: Winkel, Abstand, Hoehe, Groesse. Nr. 2 steht bei HubTor und bewahrt die Erinnerung an Vladek, Nr. 4 auf der Empore */
		struct FRingstein { float W, r, z, G; FVector Ort(float Davor = 0) const { return Hub + FRotator(0, W, 0).RotateVector(FVector(r - Davor * G, 0, z)); } float Radius() const { return 235 * G; } };
		const FRingstein Ringsteine[5] = { { 122, 1860, 0, 1 }, { 153, 1860, 0, 1 }, { -122, 1860, 0, 1 }, { -153, 1860, 0, 1 }, { 0, 2235, 600, .68f } }; constexpr int32 SteinVladek = 2;
		const FVector Mauer(6000, 500000, 0);  // Hohe Mauer, erste Karte: Mitte des Aschebeckens
		// Leute im Ringhort. Schmiede(x, y, z): x cm hinter der Tuerschwelle, y nach rechts
		const FVector Maiden = Hub + FVector(-1250, 180, 0); constexpr float MaidenGier = -133, HaendlerGier = 37.5f, SchmiedeW = 142.5f;
		const FVector Haendler = Hub + FRotator(0, HaendlerGier + 180, 0).RotateVector(FVector(2060, 0, 0));
		inline FVector Schmiede(float X, float Y, float Z = 0) { return Hub + FRotator(0, SchmiedeW, 0).RotateVector(FVector(2424 + X, Y, Z)); }
		inline FVector SchmiedeInnen(const FVector& P) { return FRotator(0, SchmiedeW, 0).UnrotateVector(P - Hub) - FVector(2424, 0, 0); }
		const FVector KoederOrt = Mauer + FVector(160, -160, 31), RabeWild = Mauer + FVector(-1018, -7178, -96); // neben der Asche; auf dem Ast eines Leichenbaums
		const FVector MauerAltar[3] = { Mauer + FVector(1120, 480, 0), Mauer + FVector(8080, -7440, -400), Mauer + FVector(12040, 7650, 2000) }; // Rastpunkte: Plattform, Eckturm, vor dem Glockenturm
		const FVector OsricOrt = Mauer + FVector(-38500, 6000, 0); // Mitte der Testarena, hinter den letzten Haeusern der Stadt
		const FVector GwenSitz = Mauer + FVector(11800, 12560, 2000); // hier sitzt Lady Gwen, Blick zum Portal (-y)
		const FVector Traum(6000, 900000, 0), Puppe = Traum + FVector(700, -540, 0), Uhrmacher = Traum + FVector(2630, -150, 275); // Garten der stehenden Stunde: hier erwacht er, Blick +x zum Haus
		enum class EOrt : uint8 { Gruft, Saal, Hof, Hub, Mauer, Traum };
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
	// Hohe Mauer (WRMauer.cpp)
	bool bMauer = false; void SetzeMauer(bool b); UPROPERTY() TObjectPtr<UStaticMeshComponent> Nebelmeer; // deckt den Grund der Stadt zu
	bool bArena = false; void SetzeArena(bool b); // Testarena fuer Osric (WROsric.cpp): Mondnacht
	float MauerTuer = 0, MauerGitter = 0, AscheGlimmen = 0; // 0 zu bis 1 offen; Leuchten im Aschebecken beim Erwachen
	bool bTraum = false; void SetzeTraum(bool b); // Garten der stehenden Stunde (WRTraum.cpp)
	// Glockenturm (WRTurm.cpp): 0 zu bis 1 offen; UhrAuf ist der Ablauf der Uhr nach dem Sieg
	float TorBurg = 0, TorTurm = 0, UhrAuf = 0; TArray<FVector> Anker; // Haken fuer das Seil der Prothese
	static bool ImTurm(const FVector& P) { const FVector L = (P - WR::Mauer) / 100; return L.X > 105 && L.X < 131 && L.Y > 90.2 && L.Y < 141 && L.Z > 17 && L.Z < 48; }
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
	/** Rastpunkt: Lagerfeuer mit einem Schwert darin. Gibt sein Licht zurueck, das Hindernis setzt der Aufrufer. */
	UPointLightComponent* Leuchtfeuer(const FVector& O, float Gier, float Candela, float R); void BaueSchmiede();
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
	// Hohe Mauer: begehbare Flaechen (Art 0 eben, 1 Rampe entlang y, 2 Kreis mit Bis.X als Radius), Hindernisse und dichte Koerper fuer die Kamera, alles in cm ab WR::Mauer
	void BaueMauer(); void MauerLuft(); float BodenMauer(const FVector& P) const; FVector RausMauer(FVector P, float R, bool* bT) const; float SichtMauer(const FVector& A, const FVector& B) const;
	struct FBoden { FVector2D Von, Bis; float Z0, Z1; uint8 Art; }; TArray<FBoden> MBoden; struct FSaeule { FVector2D M; float R, Z0, Z1; }; TArray<FSaeule> MRund; TArray<FBox> MDicht; TArray<FKreis> MKreise; TArray<FKasten> MKasten; int32 MTuerKasten = 0, MGitterKasten = 0;
	UPROPERTY() TObjectPtr<UDirectionalLightComponent> Fuell[2]; float FuellMass = 1; // Himmelslicht der Mauer ohne Schatten, damit die Schattenseiten lesbar bleiben
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> MTuer; UPROPERTY() TObjectPtr<UStaticMeshComponent> MGitter; UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> HimmelMauer; UPROPERTY() TObjectPtr<UPointLightComponent> RaumLicht;
	void BaueTraum(); void TraumLuft(); float BodenTraum(const FVector& P) const; FVector RausTraum(FVector P, float R, bool* bT) const; float SichtTraum(const FVector& A, const FVector& B) const; TArray<FKreis> TKreise; TArray<FKasten> TKasten; UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> HimmelTraum;
	void BaueArena(); void ArenaLuft();
	void BaueTurm(); void TurmSchritt(float D); int32 KBurg = 0, DBurg = 0, KTurm = 0, DTurm = 0, KUhr = 0, DUhr = 0; float UhrZeit = 0;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> BurgTuer; UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> TurmTuer; UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> UhrBlatt; UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> UhrZeiger; UPROPERTY() TObjectPtr<UStaticMeshComponent> UhrRing; UPROPERTY() TObjectPtr<UStaticMeshComponent> Sternentor; UPROPERTY() TObjectPtr<UPointLightComponent> UhrLicht;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Wuerfe;
	UPROPERTY() TArray<TObjectPtr<class USpotLightComponent>> Strahlen; // Lichtschaechte im Ringhort
	TArray<FKreis> Kreise; TArray<FKasten> Kaesten;
	UPROPERTY() TObjectPtr<UPointLightComponent> AltarLicht; bool bAltar = true; float AltarGlut = 1;
};
