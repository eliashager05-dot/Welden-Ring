#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "WRAusruestung.h"
#include "WRFigur.h"
#include "WRInventarMenue.h"
#include "WRWelt.h"
#include "WRKampfmodus.generated.h"

class AWRDrache; class AWREffekte; class AWRTon; class ACameraActor; class UWRSpielstand; class UWREinstellungen; class SWRAnzeige; class SWRInventar;

/** Was der Spieler in diesem Bild will, egal ob von Tastatur, Controller oder Testlauf. */
struct FWREingabe
{
	FVector2D Lauf = FVector2D::ZeroVector; // x rechts, y vorn
	FVector2D Blick = FVector2D::ZeroVector;
	bool bBlock = false, bAngriffHalten = false, bSprint = false;
	bool bLeicht = false, bSchwer = false, bAusweich = false, bParade = false, bTrank = false, bHandeln = false, bZiel = false, bPause = false, bTasche = false, bWaffe = false, bSchnell = false;
	bool bHoch = false, bRunter = false, bLinks = false, bRechts = false, bOk = false, bWeg = false, bKlick = false;
};

enum class ESp : uint8 { Frei, Leicht, Schwer, Kritisch, Rolle, Schritt, Parade, Trank, Treffer, Taumel, Block, Tod, Rast, Auf, Nebel, Film };
enum class EKo : uint8 { Schlaf, Erwacht, Frei, Anlauf, Angriff, Zurueck, Bruch, Kritisch, Phase, Tod, Fort };
enum class EAblauf : uint8 { Einblenden, Gruft, Nebel, Auftritt, Kampf, Verloren, Sieg, Schlag, Hof, Flug, Hub };
enum class EWunsch : uint8 { Nichts, Leicht, Schwer, Ausweich, Parade, Trank };

/** Gemeinsame Koerperwerte von Spieler und Koenig. */
struct FKoerper
{
	FVector P = FVector::ZeroVector, Vorher = FVector::ZeroVector, V = FVector::ZeroVector;
	float Grund = 0 /* Boden unter den Fuessen */, Gier = 0, GierVorher = 0, Leben = 1, LebenMax = 1, Haltung = 1, HaltungMax = 1, HaltungRuhe = 0;
	EAkt Akt = EAkt::Keine; float T = 0, Rate = 1, WegMal = 1; double Gang = 0; int32 Schnitt = 0; float Uebergang = .12f;
	int32 Getroffen = 0; // Bits der schon getroffenen Fenster
	FVector KlingeG = FVector::ZeroVector, KlingeS = FVector::ZeroVector; bool bKlinge = false; FVector Stoss = FVector::ZeroVector;
};

UCLASS()
class AWRKampfmodus : public AGameModeBase
{
	GENERATED_BODY()
public:
	AWRKampfmodus();
	virtual void InitGame(const FString& Karte, const FString& Optionen, FString& Fehler) override;
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Grund) override;
	virtual void Tick(float D) override;

	// ---- von der Anzeige gelesen ----
	FKoerper S, K; ESp SZ = ESp::Auf; EKo KZ = EKo::Schlaf; EAblauf Ablauf = EAblauf::Einblenden;
	float Mana = 100, ManaMax = 100; // fuer Zauber und Spezialangriffe, noch verbraucht sie nichts
	float AusdauerMax = 120; FWRWerte Wert; // aus Attributen und Ausruestung, siehe AusruestungAnwenden
	float Ausdauer = 120, SpurLeben = 1000, SpurKoenig = 4500, KoenigBalken = 0, Schwarz = 1, AblaufUhr = 0, AusdauerFehlt = 0, TrefferRot = 0;
	int32 Flaschen = 3, Phase = 1, Versuche = 0; bool bZiel = false, bPause = false;
	FString Hinweis, Ortsname; float OrtUhr = 99; FVector ZielPunkt = FVector::ZeroVector;
	FString Meldung; float MeldungUhr = 99;
	/** Was der Koenig sagt: alle 10 Sekunden eine Zeile, erst alle der Reihe nach, danach zufaellig */
	void Rede(float D);
	FString Satz; float SatzUhr = 0, SatzDauer = 0, RedeIn = 3; int32 SatzNr = 0;
	UPROPERTY() TObjectPtr<UWREinstellungen> Einst;
	UPROPERTY() TObjectPtr<UWRSpielstand> Stand;
	int32 PausenSeite = 0, PausenWahl = 0; struct FPunkt { FString Text, Wert; TFunction<void(int32)> Tu; bool bSchieb = false; }; TArray<FPunkt> Punkte; TArray<FBox2D> PunktFlaechen;
	bool Kritbar() const;
	bool OhneHand() const;
	bool SchildDa() const;
	bool InventarOffen() const;
	float InventarSicht() const; // 0 zu, 1 ganz da
	FWRAusruestung Ausruestung() const;
	bool bController = false; float Weissblende_ = 0; bool bGeladen = false; int32 TestNur = -1; float LadeUhr = 0, LadeRuhe = 0; double LadeAb = 0;
	void LadeSchritt(float D); void HubBeginn(); float TestMal = 1; bool bTestZweihand = false; // nur im Selbsttest anders als 1

private:
	// Inventar und Ausruestung, siehe WRKampfinventar.cpp
	void InventarBaue();
	void InventarSchritt(float D);
	bool InventarErlaubt() const;
	/** Uebertraegt Ausruestung und Werte auf den Ritter. Nach jeder Aenderung an Stand->Inv aufrufen. */
	void AusruestungAnwenden(bool bVoll = false);
	bool Benutze(FName Id);
	void Wirke(FName Id);
	FWRInventarEingabe LiesInventar(float D);
	FWRInventarEingabe BotInventar(float D);
	void Wechsle(bool bWaffe);
	TSharedPtr<SWRInventar> Inventar; FName Nimmt; float KrautUhr = 0, InvHalten = 0; int32 InvRichtung = 0; bool bInvZeiger = false, bInvGeaendert = false, bSchildWeg = false;
	// Ablauf
	void NeuerVersuch(bool bVorTor);
	void Gehe(EAblauf A);
	void AblaufSchritt(float D);
	// Zwischenszene nach dem Kampf, egal wie er ausging: Hieb, Wurf in den Vorderhof, Drache, Flug
	void RegieBeginn(bool bVerloren);
	void RegieSchritt(float D);
	void Rasten(const FVector& Altar);
	bool bRegie = false, bLiegend = false; float RegieUhr = 0; FVector RegieP = FVector::ZeroVector; FVector WurfP[2], WurfV[2]; FRotator WurfR[2]; bool bWurf = false; FVector Haengt = FVector::ZeroVector;
	UPROPERTY() TObjectPtr<AWRDrache> Drache;
	void PauseBaue(int32 Seite, int32 Wahl = 0);
	void PauseSchritt(const FWREingabe& E);
	void Speichere();
	void Anwenden();
	FWREingabe Lies(float D);
	// Simulation, feste Schritte
	void Sim(float H);
	void SpielerSchritt(float H);
	void KoenigSchritt(float H);
	void KoenigDenkt(float H);
	void Klingen(float H);
	void Gefahren(float H);
	void Spiele(FKoerper& X, EAkt A, float Rate = 1, float Uebergang = .12f, float T = 0);
	void Vor(FKoerper& X, float H, float Mass);
	void Drehe(FKoerper& X, float Ziel, float Grad);
	bool Nimm(float Kosten);
	float KoenigRate(float T) const;
	void Greife(int32 Nr); // Angriff des Koenigs beginnen
	enum class EErgebnis : uint8 { Verfehlt, Block, Parade, Treffer };
	EErgebnis TriffSpieler(float Schaden, float Feuer, float Kraft, bool bParierbar, const FVector& Von, const FVector& Punkt, bool bKurz = false);
	void TriffKoenig(float Schaden, float Haltung, const FVector& Punkt, bool bKrit);
	void Halt(float Sekunden) { Stopp = FMath::Max(Stopp, Sekunden); }
	void Wackel(float W) { Beben = FMath::Min(1.f, Beben + W); }
	bool Unverwundbar() const;
	// Bild
	void Zeichne(float D, float A);
	void Kamera(float D, float A, const FWREingabe& E);
	void HaltungSetzen(AWRFigur& F, FKoerper& X, bool bKoenig, float Zeitschritt);
	// Test
	FWREingabe Bot(float D);
	void TestSchritt(float D);

	UPROPERTY() TObjectPtr<AWRWelt> Welt; UPROPERTY() TObjectPtr<AWRFigur> Ritter; UPROPERTY() TObjectPtr<AWRFigur> Koenig; UPROPERTY() TObjectPtr<AWREffekte> Fx; UPROPERTY() TObjectPtr<AWRTon> Ton; UPROPERTY() TObjectPtr<ACameraActor> Kam;
	TSharedPtr<SWRAnzeige> Anzeige;
	WR::EOrt Ort = WR::EOrt::Gruft;
	FString Slot; float Rest = 0, Stopp = 0, Zeitlupe = 1, Beben = 0;
	// Spieler
	FWREingabe E; EWunsch Wunsch = EWunsch::Nichts; float WunschAlter = 9, AusPause = 0, Laden = 0, LeerDruck = 0, BlockZeit = 0, BlockGewicht = 0, SchrittWeg = 0, HeilRest = 0, LaufTempo = 0; bool bBlock = false, bLeerGehalten = false, bGeheilt = false, bRennt = false, bAngriffFrei = true, bAufgeladen = false; FVector2D LaufWelt = FVector2D::ZeroVector; float LaufWinkel = 0;
	float SeitRolle = 9, SatzRest = 0, NachAb = 0; bool bNachRolle = false; // Nachsetzen nach dem Ausweichen
	// Koenig
	int32 Angriff = -1, Letzter = -1, Vorletzter = -1; float Geduld = 1, Seite = 1, SeiteUhr = 0, Anlauf = 0, KoenigTempo = 0, Glut = 5, KSchritt = 0, WenigNah = 0; TArray<float> Abkling; FVector SprungZiel = FVector::ZeroVector; bool bWellen = false, bLandung = false; FVector2D KLauf = FVector2D::ZeroVector;
	struct FWelle { bool bAn = false, bGetroffen = false; FVector P, R; float Weg = 0; } Welle;
	struct FRing { bool bAn = false, bGetroffen = false; FVector P; float R = 0, Bis = 0, Tempo = 0, Schaden = 0; } Ring;
	// Kamera
	float KGier = 0, KNick = -8, KWeite = 420, KWeiteSoll = 420, KFov = 72; FVector KFokus = FVector::ZeroVector, KOrt = FVector::ZeroVector; FRotator KDreh = FRotator::ZeroRotator; float Film = 0; FVector FilmOrt = FVector::ZeroVector, FilmBlick = FVector::ZeroVector;
	bool bVersuchGesehen = false, bUebersprungen = false, bSiegLohn = false; float LebtAscheUhr = 0;
	// Test
	FString TestOrdner, BotArt; float TestUhr = 0, FotoUhr = 0; int32 FotoNr = 0, TestTreffer = 0, TestSchlag = 0, TestParade = 0, TestRolle = 0, TestTode = 0, TestNach = 0, TestNachTreffer = 0, BotLauf = 0; double TestBild = 0; TArray<float> BildZeiten; EAblauf TestAlt = EAblauf::Einblenden; EKo TestKo = EKo::Schlaf; TMap<int32, FIntPoint> TestAngriffe;
	FWREingabe RollBot(float D);
	void Reichweiten();
	void Protokoll(const FString& T); void Foto(const FString& N);
};
