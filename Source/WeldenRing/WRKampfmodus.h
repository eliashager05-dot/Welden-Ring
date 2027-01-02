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
	bool bLeicht = false, bSchwer = false, bAusweich = false, bParade = false, bTrank = false, bHandeln = false, bZiel = false, bPause = false, bTasche = false, bWaffe = false, bSchnell = false, bHaken = false;
	bool bHoch = false, bRunter = false, bLinks = false, bRechts = false, bOk = false, bWeg = false, bKlick = false, bFest = false, bMaus = false; // bFest: Enter oder X bestaetigt den Aufstieg, bMaus: der Zeiger wurde bewegt
	int32 Rad = 0; // Mausrad
};

enum class ESp : uint8 { Frei, Leicht, Schwer, Kritisch, Rolle, Parade, Trank, Treffer, Taumel, Block, Tod, Rast, Auf, Nebel, Film, Haken, Sprung }; // Rolle: der Dash; Haken: am Seil der Prothese; Sprung: Angriff von oben
enum class EKo : uint8 { Schlaf, Erwacht, Frei, Anlauf, Angriff, Zurueck, Bruch, Kritisch, Phase, Tod, Fort };
enum class EAblauf : uint8 { Einblenden, Gruft, Nebel, Auftritt, Kampf, Verloren, Sieg, Schlag, Hof, Flug, Hub, Beten, Reise, Erwachen, Mauer, Medaillon, Blendung, Traumwach, Traum };
enum class EGe : uint8 { Ruhe, Hin, Heim, Angriff, Treffer, Block, Bruch, Kritisch, Tod, Fort, Schatten }; // Zustand eines Gegners auf der Hohen Mauer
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

struct FGegner
{
	FKoerper K; int32 Art = 0, Waechter = -1, Nr = -1, Letzter = -1; EGe Z = EGe::Ruhe; FVector Heim = FVector::ZeroVector; float HeimGier = 0, Geduld = 0, Tempo = 0, Uhr = 0, Blind = 0, Spur = 0, Balken = 9; bool bWach = false;
	bool Lebt() const { return Z != EGe::Tod && Z != EGe::Fort; }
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
	bool OhneHand() const; // Stumpf ohne Prothese. Mit dem Eisen greift die Linke wieder wie frueher
	/** Wie er das Schwert traegt: 0 mit Schild, 1 einhaendig ohne Schild, 2 Grossschwert auf der Schulter */
	struct FTrage { EAkt Ruhe, Geh, Lauf, Renn; };
	const FTrage& Trage() const;
	int32 Tragart = 0;
	bool SchildDa() const;
	bool InventarOffen() const;
	float InventarSicht() const; // 0 zu, 1 ganz da
	FWRAusruestung Ausruestung() const;
	// Gespraeche und Menues im Ringhort, an Leuchtfeuern und am Medaillon (WRRinghort.cpp)
	enum class EMenue : uint8 { Zu, Rede, Frage, Laden, Schmiede, Feuer, Stufen, Medaillon };
	struct FZeile { FString Text, Wert, Info; FName Bild; bool bGeht = true; TFunction<void(int32)> Tu; };
	struct FRede { FString Text; TFunction<void()> Tu; };
	struct FMenue { EMenue Art = EMenue::Zu; FString Titel, Text; TArray<FZeile> Zeilen; int32 Wahl = 0; float Uhr = 0; } Menue;
	/** Der letzte Treffer des Ritters fuer Bild und Kamera; Uhr laeuft in echter Zeit, auch waehrend der Kampf stillsteht */
	struct FEinschlag { float Uhr = 9, Dauer = 0, Kraft = 0; FVector P = FVector::ZeroVector, R = FVector::ZeroVector; int32 Wen = -1; bool bKrit = false; } Einschlag; FVector HiebR = FVector::ZeroVector; FVector2D Ruck = FVector2D::ZeroVector; float Zoom = 0;
	float EinschlagBild() const { return Einschlag.Uhr < Einschlag.Dauer ? 1.f : FMath::Max(0.f, 1 - (Einschlag.Uhr - Einschlag.Dauer) / .07f); }
	FVector Zittern(int32 Wen) const { return Stopp > 0 && Einschlag.Wen == Wen ? Einschlag.R * (GFrameCounter & 1 ? 1. : -1.) * (1.2 + 3.2 * Einschlag.Kraft) : FVector::ZeroVector; }
	/** Der geplante Aufstieg am Leuchtfeuer: jetzt und danach */
	struct FAufstieg { FWRWerte Jetzt, Dann; int32 Neu = 0, Preis = 0, Naechst = 0; bool bReicht = false; } Aufstieg;
	bool MenueOffen() const { return Menue.Art != EMenue::Zu; }
	FString FundName, FundTyp; FName FundBild;
	bool bController = false; float Weissblende_ = 0; bool bGeladen = false; int32 TestNur = -1; float LadeUhr = 0, LadeRuhe = 0; double LadeAb = 0;
	void LadeSchritt(float D); void HubBeginn(bool bAmFeuer = false); float TestMal = 1; bool bTestZweihand = false; // nur im Selbsttest anders als 1

	// Hohe Mauer, fuer die Anzeige
	struct FBalken { FVector P; float L, Spur, A; }; TArray<FBalken> Balkenliste; FString BossName; float BossBalken = 0, BossLeben = 0, BossSpur = 0, BossHaltung = 1, RauchDecke = 0, FundUhr = 99; int32 Fund = 0; bool bHeimreise = false;
	bool ZumTraum() const { return ReiseZiel == TraumZiel; }
	FString LehreTitel, LehreText; float LehreUhr = 99; // Einblendung, die eine neue Mechanik erklaert
	bool ZielDa() const; int32 KritGegner() const; WR::EOrt WoIst() const { return Ort; }

private:
	// Hohe Mauer (WRGegner.cpp)
	TArray<FGegner> Gegner; UPROPERTY() TArray<TObjectPtr<AWRFigur>> Truppe; struct FPfeil { FVector P = FVector::ZeroVector, V = FVector(1, 0, 0); float Alter = 99; bool bSteckt = false; }; TArray<FPfeil> Pfeile; int32 PfeilNr = 0; UPROPERTY() TArray<TObjectPtr<class UStaticMeshComponent>> PfeilNetz;
	struct FFund { FVector P = FVector::ZeroVector; bool bDa = false; }; TArray<FFund> Funde; UPROPERTY() TArray<TObjectPtr<class UStaticMeshComponent>> FundNetz; UPROPERTY() TArray<TObjectPtr<class UPointLightComponent>> FundLicht;
	int32 ZielNr = -1, BossNr = -1, KritNr = -1, MauerRast = -1, ReiseSchritt = 0, HiebSchnitt = -1, TestGefallen = 0; uint32 HiebMaske = 0; float ReiseUhr = 0, RauchRest = 0;
	const FKoerper& ZielK() const; void BetenBeginn(bool bZurueck); void BaueTruppe(); void GegnerNeu(); void MauerOrt(const FVector& P, float Gier, bool bTuerOffen); void MauerWieder(); void GibScherben(int32 Zahl); void MauerAblauf(float D); void SucheZiel(bool bWechsel); void GegnerFrei(FGegner& G, float Geduld); void GegnerSchritt(float H); void TriffGegner(int32 i, float Schaden, float Haltung, const FVector& Punkt, bool bKrit); void KritBeginn(int32 i); void KlingenMauer(float H); void ZeichneMauer(float D, float A); void MauerBilder(); FWREingabe MauerBot(float D);
	// Glockenturm (WRGwen.cpp). Stufe: 0 sitzt, 1 steht auf, 2 erste Haelfte, 3 verbirgt sich (Zwischenbild), 4 verborgen, 5 zweite Haelfte, 6 Ende und Uhr, 7 vorbei
	static constexpr int32 GwenNr = 17; struct FGwen { int32 Stufe = 0, Danach = -1, Treffer = 0, Kette = 0; float Uhr = 0, Bild = 0, Abkling = 6, Taumel = 0, KreisUhr = 0, Kreis = 1, Naechst = 0, Mahnung = 0, Schein = 0, Schaden = 0, LaufWinkel = 0; FVector2D V = FVector2D::ZeroVector; FVector Ziel = FVector::ZeroVector, Buehne = FVector::ZeroVector; bool bWeg = false, bZweites = false; } Gwen;
	struct FSeil { bool bAn = false, bHinab = false, bTraf = false; float Uhr = 0, Dauer = 1, Lang = 0; FVector Ort = FVector::ZeroVector, Von = FVector::ZeroVector, Bis = FVector::ZeroVector; } Seil; UPROPERTY() TArray<TObjectPtr<class UStaticMeshComponent>> SeilNetz;
	int32 ParierNr = -1, TuerNr = 0; FVector TuerOrt = FVector::ZeroVector; // TuerNr: 0 Startraum, 1 Burgtor, 2 Glockenturm
	bool AufEmpore() const; bool Sichtbar(const FGegner& G) const; void GwenNeu(FGegner& G); void GwenSchritt(int32 i, float H); void GwenGeht(FGegner& G, const FVector2D& Soll, float H, float Laut = .22f); void GwenGreift(FGegner& G, int32 Nr); void GwenRauch(const FVector& P, bool bDa); FVector GwenPlatz(FVector P) const; void GwenSchatten(FGegner& G, const FVector& Hin, int32 Danach); void GwenVerbirgt(FGegner& G); void GwenBruch(FGegner& G, const FVector& R); void GegnerPariert(int32 i, const FVector& R); bool bPariert = false; int32 TestParadeArt[9] = {}; void GwenKlingen(float H); void TriffGwen(int32 i, float Schaden, float Haltung, const FVector& Punkt, bool bKrit); bool GwenFilm(float D); void GibHaken(); bool TurmRegeln();
	void HakenBeginn(int32 i, bool bHinab); void HakenSchritt(float H); void SprungBeginn(); void SprungSchritt(float H); void ZeichneSeil(); FWREingabe GwenBot(float D);
	// Osric (WROsric.cpp). Stufe: 0 frisst, 1 erwacht, 2 Bestie, 3 stuerzt und erkennt das Schwert, 4 steht auf, 5 kaempft mit dem Schwert, 6 stirbt, 7 vorbei
	static constexpr int32 OsricNr = 18, ArenaZiel = 6; struct FOsric { int32 Stufe = 0, Kette = 0, Zeile = 3, Mal = 0; float Uhr = 0, Bild = 0, Taumel = 0, KreisUhr = 0, Kreis = 1, LaufWinkel = 0, RedeIn = 9, Maul = 0, Auge = 0, Klinge = .35f; FVector2D V = FVector2D::ZeroVector; FTransform Ab, Bis; bool bBruellt = false; } Osric;
	struct FMondwelle { FVector P = FVector::ZeroVector, V = FVector(1, 0, 0); float Alter = 99; bool bHoch = false, bTraf = false; }; TArray<FMondwelle> Mondwellen; UPROPERTY() TArray<TObjectPtr<class UStaticMeshComponent>> MondNetz; UPROPERTY() TArray<TObjectPtr<class UPointLightComponent>> MondNetzLicht; bool bArena = false;
	const TCHAR* OsricHeisst() const; void OsricSagt(int32 N); void OsricNeu(FGegner& G); void OsricOrt(); void OsricGreift(FGegner& G, int32 N); void OsricGeht(FGegner& G, const FVector2D& Soll, float H); void OsricSteigt(FGegner& G); void OsricSchritt(int32 i, float H); void OsricWelle(const FKoerper& X, float Gier, bool bHoch); void TriffOsric(int32 i, float Schaden, float Haltung, const FVector& Punkt, bool bKrit); void OsricBruch(FGegner& G, const FVector& R); void OsricKlingen(float H); void OsricBild(float D); bool OsricFilm(float D); void ArenaRegeln(); FWREingabe OsricBot(float D);
	// Garten der stehenden Stunde (WRTraum.cpp)
	static constexpr int32 TraumZiel = 10; void BlendungBeginn(); void TraumOrt(); void TraumAblauf(float D); void RedePuppe(); void RedeUhrmacher(); FWREingabe TraumBot(float D);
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
	TSharedPtr<SWRInventar> Inventar; FName Nimmt; float KrautUhr = 0, InvHalten = 0; int32 InvRichtung = 0; bool bInvZeiger = false, bInvGeaendert = false;
	UPROPERTY() TObjectPtr<class AWRVolk> Volk;
	TArray<FRede> Reden; TFunction<void()> RedeEnde; FVector RedeOrt = FVector::ZeroVector; bool bRedeFilm = false, bMenueZeiger = false, bRabeGesehen = false; float RedeFilm = 0, SchmiedUhr = 0; int32 ReiseZiel = 0, MedZiel = 0, StufenPlan[7] = {}; int32 RuheReden = 0, MenRichtung = 0; float MenHalten = 0, FeuerFilm = 0; FVector FeuerOrt = FVector::ZeroVector; // Kamera neben Ritter und Feuer
	/** Prueft, wer im Ringhort in der Naehe steht. true, wenn ein Hinweis dafuer da ist */
	bool Ringhort(); void VolkSchritt(float D); void FeuerBild(float D); void MenueSchritt(float D, const FWREingabe& X); void MenueZu(); void MenueAuf(EMenue A, const FString& Titel, const FString& Text, int32 Wahl = 0); void MenueZeiger(bool bAn);
	void Rede(const TCHAR* Wer, const FVector& Ort, TArray<FRede> Zeilen, TFunction<void()> Ende = nullptr); void FundZeigen(FName Id, int32 Zahl);
	void RedeMaiden(); void RedeHaendler(); void RedeSchmied(); void LadenAuf(int32 Wahl = 0); void Schmiede(int32 Wahl = 0); void FeuerMenue(int32 Wahl = 0); void Stufen(int32 Wahl = 0); void StufenSchritt(const FWREingabe& X, int32 Maus); void StufenFest(); void Plane(int32 Attribut, int32 Richtung); void Medaillon(); void MedaillonSchritt(float D); int32 RingsteinNah() const; void RingsteinMenue(int32 Nr); void Erinnerung(); void Aufstehen(); bool Bezahle(int32 Seelen);
	bool Ruhig() const; bool KoederWirkt(); FWREingabe RingBot(float D); FWREingabe SteinBot(float D);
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
	/** Alles, was einen Treffer des Ritters spuerbar macht: Stillstand, helles Bild, Ruck der Kamera, Klang, Blut. Wen: -2 Koenig, sonst Nummer des Gegners */
	void Wucht(int32 Wen, float Schaden, const FVector& Punkt, const FVector& Zurueck, bool bKrit, bool bTot, float Boden);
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
	FWREingabe E; EWunsch Wunsch = EWunsch::Nichts; float WunschAlter = 9, AusPause = 0, Laden = 0, LeerDruck = 0, BlockZeit = 0, BlockGewicht = 0, SchrittWeg = 0, HeilRest = 0, LaufTempo = 0; bool bBlock = false, bGeheilt = false, bRennt = false, bAngriffFrei = true, bAufgeladen = false; FVector2D LaufWelt = FVector2D::ZeroVector; float LaufWinkel = 0;
	float SeitRolle = 9, SatzRest = 0, NachAb = 0; bool bNachRolle = false; // Nachsetzen nach dem Ausweichen
	float DashGier = 0, HaltungDash = 0; bool bDashZurueck = false, DashNah = false; // Richtung in der Welt und gegen den Blick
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
