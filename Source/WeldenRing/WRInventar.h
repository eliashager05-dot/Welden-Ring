#pragma once
#include "CoreMinimal.h"
#include "WRInventar.generated.h"

/** Wohin ein Gegenstand im Inventar einsortiert wird. Die Reihenfolge ist die der Reiter. */
enum class EWRArt : uint8 { Waffe, Ruestung, Schild, Talisman, Verbrauch, Werkstoff, Schluessel, Zauber, Modul, Zahl };

/** Alles, woran der Ritter etwas tragen kann. Wird als Nummer gespeichert: neue Plaetze nur ans Ende setzen. */
enum class EWRPlatz : uint8 { Rechts1, Rechts2, Links1, Links2, Modul1, Modul2, Modul3, Kopf, Brust, Haende, Beine, Talisman1, Talisman2, Talisman3, Talisman4, Schnell1, Schnell2, Schnell3, Schnell4, Schnell5, Zauber1, Zauber2, Zahl };

enum class EWRAttribut : uint8 { Lebenskraft, Ausdauer, Staerke, Geschick, Intelligenz, Glaube, Arkan, Zahl };
/** Vier Schadensarten in fester Reihenfolge: physisch, Magie, Feuer, Blitz */
struct FWRVier { float W[4] = { 0, 0, 0, 0 }; };

/** Ein Eintrag im Katalog. Beschreibt, was ein Gegenstand ist, nicht wem er gehoert. */
struct FWRDing
{
	FName Id; const TCHAR* Name = TEXT(""); const TCHAR* Typ = TEXT(""); EWRArt Art = EWRArt::Verbrauch;
	const TCHAR* Text = TEXT("");      // Beschreibung aus der Welt
	const TCHAR* Wirkung = TEXT("");   // was er tut, nuechtern
	const TCHAR* Dauer = TEXT("");
	float Gewicht = 0;
	FWRVier Angriff; float Kritisch = 0;
	FWRVier Schutz; float Standkraft = 0;             // Waffe und Schild: beim Blocken. Ruestung: Abwehr in Prozent
	int32 Bedarf[5] = { 0, 0, 0, 0, 0 };              // Staerke, Geschick, Intelligenz, Glaube, Arkan
	TCHAR Skala[5] = { 0, 0, 0, 0, 0 };               // Buchstaben S bis E, 0 heisst keine
	bool bZweihand = false; EWRPlatz Koerper = EWRPlatz::Zahl; // Koerper: nur bei Ruestung
	const TCHAR* Netz = nullptr;                       // Waffennetz ohne SM_, sonst bleibt das Schwert in der Hand
	float Aufwand = 1;                                 // Ausdauer je Hieb gegenueber dem Ritterschwert
	float LebenMal = 1, AusdauerPlus = 0, ManaPlus = 0, LastPlus = 0, SchadenMal = 1; // Talismane
	int32 ManaKosten = 0; int32 Hoechstens = 1; bool bWichtig = false; // wichtig: gehoert zu einer Aufgabe, laesst sich nicht wegwerfen
	bool IstWaffe() const { return Art == EWRArt::Waffe || Art == EWRArt::Schild; }
	/** Der Ritter kann ihn auf einem Platz tragen */
	bool Tragbar() const { return Art != EWRArt::Werkstoff && Art != EWRArt::Schluessel; }
};

namespace WRKatalog
{
	const TArray<FWRDing>& Alle();
	/** nullptr, wenn es den Gegenstand nicht gibt */
	const FWRDing* Finde(FName Id);
	bool Passt(EWRPlatz Platz, const FWRDing& D);
	const TCHAR* PlatzName(EWRPlatz P);
	const TCHAR* ArtName(EWRArt A);
	const TCHAR* AttributName(EWRAttribut A);
}

USTRUCT()
struct FWRPosten
{
	GENERATED_BODY()
	UPROPERTY() FName Id;
	UPROPERTY() int32 Zahl = 1;
	UPROPERTY() int32 Stufe = 0; // Aufwertung, +1 und so weiter
	UPROPERTY() int32 Nr = 0;    // je groesser, desto spaeter gefunden
};

/** Aus Attributen und Ausruestung berechnet. Kampf und Anzeige lesen beide nur das hier. */
struct FWRWerte
{
	int32 Stufe = 1; int32 Attribute[7] = {};
	float Leben = 0, Ausdauer = 0, Mana = 0, Last = 0, LastMax = 0;
	FWRVier Abwehr;                     // Prozent
	float Angriff[2] = { 0, 0 };        // rechte Waffen 1 und 2
	float SchadenMal = 1, KostenMal = 1; // gegenueber dem Ritterschwert
	FWRVier Erlitten;                   // so viel des Schadens kommt an, 1 in der vollen Ritterruestung
	float Erholung() const { const float A = Last / FMath::Max(LastMax, 1.f); return A <= .3f ? 1.1f : A <= .7f ? 1.f : A <= 1 ? .85f : .55f; }
	bool Ueberladen() const { return Last > LastMax; }
	const TCHAR* LastName() const { const float A = Last / FMath::Max(LastMax, 1.f); return A <= .3f ? TEXT("Leicht") : A <= .7f ? TEXT("Mittel") : A <= 1 ? TEXT("Schwer") : TEXT("Überladen"); }
};

/** Besitz und Ausruestung des Ritters, liegt als Stand->Inv im Spielstand. Kennt weder Anzeige noch Kampf. */
USTRUCT()
struct FWRInventar
{
	GENERATED_BODY()
	UPROPERTY() TArray<FWRPosten> Posten;
	UPROPERTY() TArray<FName> Plaetze;
	UPROPERTY() TArray<int32> Attribute;
	UPROPERTY() bool bProthese = false; // die Maiden hat dem Ritter die Armprothese gegeben
	UPROPERTY() int32 Naechste = 1;
	UPROPERTY() int32 Rechts = 0;       // welche der beiden rechten Waffen er fuehrt
	UPROPERTY() int32 Schnell = 0;      // welcher Schnellgegenstand bereitliegt

	/** Legt bei neuen und alten Spielstaenden an, was fehlt. Darf beliebig oft laufen. */
	void Bereite(bool bKrone, bool bGrossschwert);
	void Gib(FName Id, int32 Zahl = 1);
	/** Gewoehnliche Waffen, Stufe um Stufe */
	void Verbessere(FName Id) { for (FWRPosten& P : Posten) if (P.Id == Id) ++P.Stufe; }
	bool Nimm(FName Id, int32 Zahl = 1);
	int32 Zahl(FName Id) const;
	/** Nur fuer Dinge, deren Zahl woanders gefuehrt wird, zum Beispiel die Flaschen */
	void Setze(FName Id, int32 Zahl);
	const FWRPosten* Finde(FName Id) const;

	FName Auf(EWRPlatz P) const { return Plaetze.IsValidIndex(int32(P)) ? Plaetze[int32(P)] : NAME_None; }
	const FWRDing* Ding(EWRPlatz P) const { return WRKatalog::Finde(Auf(P)); }
	/** Auf welchem Platz er liegt, Zahl wenn auf keinem */
	EWRPlatz Wo(FName Id) const;
	bool LegeAn(EWRPlatz P, FName Id);
	void LegeAb(EWRPlatz P);
	/** Erster freier passender Platz, sonst der erste passende */
	EWRPlatz PlatzFuer(const FWRDing& D, bool bLinksFrei) const;
	bool ModuleOffen() const { return bProthese; }

	EWRPlatz RechterPlatz() const { return Rechts ? EWRPlatz::Rechts2 : EWRPlatz::Rechts1; }
	EWRPlatz SchnellPlatz() const { return EWRPlatz(int32(EWRPlatz::Schnell1) + FMath::Clamp(Schnell, 0, 4)); }
	/** Schaltet zur naechsten belegten Waffe oder zum naechsten Schnellgegenstand, false wenn es nur einen gibt */
	bool WechsleWaffe(); bool WechsleSchnell();

	int32 Attribut(EWRAttribut A) const { return Attribute.IsValidIndex(int32(A)) ? Attribute[int32(A)] : 0; }
	bool Erfuellt(const FWRDing& D) const;
	/** Zuschlag aus den Attributen je Schadensart */
	FWRVier Zuschlag(const FWRDing& D, int32 Stufe) const;
	FWRVier Grund(const FWRDing& D, int32 Stufe) const;
	float Angriff(const FWRDing& D, int32 Stufe) const;
	FWRWerte Werte() const;
	/** Wie Werte, aber als laege Id schon auf P. Aendert nichts. */
	FWRWerte WerteMit(EWRPlatz P, FName Id) const;
	int32 StufeVon(FName Id) const { const FWRPosten* P = Finde(Id); return P ? P->Stufe : 0; }
};
