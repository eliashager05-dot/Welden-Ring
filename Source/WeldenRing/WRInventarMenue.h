#pragma once
#include "CoreMinimal.h"
#include "Styling/SlateBrush.h"
#include "UObject/StrongObjectPtr.h"
#include "Widgets/SLeafWidget.h"
#include "WRInventar.h"

struct FCompositeFont;

/** Was das Inventar vom Spiel wissen muss, in jedem Bild frisch */
struct FWRLage
{
	FString Name; float Leben = 0, Ausdauer = 0, Mana = 0; int32 Seelen = 0;
	bool bLinksFrei = true;  // die linke Hand kann etwas halten
	bool bHandAb = false, bController = false;
};
/** Die einzige Verbindung zum Spiel. Das Inventar aendert FWRInventar und ruft sonst nur diese Funktionen auf. */
struct FWRWirt
{
	TFunction<FWRInventar*()> Inv; TFunction<FWRLage()> Lage;
	TFunction<void()> Geaendert;                 // Ausruestung oder Besitz hat sich geaendert
	TFunction<bool(FName)> Benutze;              // true, wenn der Gegenstand jetzt benutzt wird
	TFunction<void(const TCHAR*, float)> Klang;
};
/** Eingaben eines Bildes, egal ob Tastatur, Maus oder Controller */
struct FWRInventarEingabe
{
	bool bHoch = false, bRunter = false, bLinks = false, bRechts = false, bOk = false, bZurueck = false, bZu = false;
	bool bAblegen = false, bBetrachten = false, bSortieren = false, bFiltern = false, bWegwerfen = false;
	int32 Seite = 0, Reiter = 0; float Rollen = 0; bool bMausBewegt = false, bKlick = false;
};

/** Ausruestung, Inventar und Werte. Eine Flaeche, die alles selbst zeichnet; alle Masse beziehen sich auf 1080 Zeilen. */
class SWRInventar : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SWRInventar) {} SLATE_ARGUMENT(FWRWirt, Wirt) SLATE_END_ARGS()
	void Construct(const FArguments& A);
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(1920, 1080); }
	virtual int32 OnPaint(const FPaintArgs& A, const FGeometry& G, const FSlateRect& C, FSlateWindowElementList& L, int32 Ebene, const FWidgetStyle& W, bool bAn) const override;

	enum class ESeite : uint8 { Ausruestung, Inventar, Werte, Zahl };
	void Oeffne(); void Schliesse(); bool Offen() const { return bOffen; }
	/** Einmal je Bild, auch geschlossen: dann blendet es nur aus */
	void Schritt(float D, const FWRInventarEingabe& E);
	float Sichtbar() const { return Blende; }
	/** Fuer den Selbsttest */
	FString Zustand() const; void ZeigeSeite(ESeite S); void ZeigePlatz(EWRPlatz P) { Platz = P; } void ZeigeReiter(int32 N) { Reiter = N; Wahl = 0; }

private:
	enum class ETat : uint8 { Nichts, Seite, Reiter, Platz, Zeile, Wert, Ok, Zurueck, Ablegen, Betrachten, Sortieren, Filtern, Wegwerfen };
	struct FFlaeche { FBox2D B; ETat Tat; int32 Nr; };
	struct FMaler;
	// Bedienung
	TArray<FName> Liste() const;
	FName Gewaehlt() const;
	bool Gesperrt(EWRPlatz P, FString* Warum = nullptr) const;
	void Setze(int32& Ziel, int32 Neu); void Ok(); void Ablegen(); void Tue(ETat T);
	void Blitze(int32 Nr) { BlitzNr = Nr; BlitzUhr = 0; } void Sage(const FString& T) { Meldung = T; MeldungUhr = 0; }
	EWRPlatz Nachbar(EWRPlatz Von, int32 X, int32 Y) const;
	const FFlaeche* UnterMaus() const;
	// Zeichnen
	void MaleRahmen(FMaler& M) const; void MaleAusruestung(FMaler& M) const; void MaleListe(FMaler& M, float X, float Y, float B, float H, const TArray<FName>& L) const; void MaleInventar(FMaler& M) const; void MaleWerte(FMaler& M) const;
	void MaleDetail(FMaler& M, FName Id, EWRPlatz Vergleich, const FString& Leer) const; void MaleBetrachten(FMaler& M, FName Id) const; void MaleFuss(FMaler& M) const; void MaleTasten(FMaler& M) const;
	const FSlateBrush* Bild(const FString& N) const;

	FWRWirt Wirt; FWRLage Lage;
	TSharedPtr<const FCompositeFont> Schrift, Kursiv;
	struct FBild { FSlateBrush B; TStrongObjectPtr<UObject> O; }; mutable TMap<FString, TSharedPtr<FBild>> Bilder;
	mutable TArray<FFlaeche> Flaechen; mutable FGeometry Geo; mutable float Mass = 1;
	bool bOffen = false, bAuswahl = false, bGross = false; float Blende = 0;
	ESeite Seite = ESeite::Ausruestung; EWRPlatz Platz = EWRPlatz::Rechts1; int32 Reiter = 0, Wahl = 0, WertWahl = 0, Sortiert = 0, Gefiltert = 0;
	float BlattUhr = 9, DetailUhr = 9, BlitzUhr = 9, MeldungUhr = 9, WegUhr = 0, Rollweg = 0, RollSoll = 0; int32 BlitzNr = -1; FString Meldung; FName LetztesDetail;
	mutable TMap<int32, float> Leuchten; float Zeitschritt = 0;
};
