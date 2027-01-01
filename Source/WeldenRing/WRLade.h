#pragma once
#include "CoreMinimal.h"
#include "Styling/SlateBrush.h"
#include "Widgets/SLeafWidget.h"

/** Ladezeichen unten rechts: die Schlange aus dem Logo jagt im Kreis ihren eigenen Schwanz, das Schwert steht still. Masse beziehen sich auf 1080 Zeilen. */
struct FWRLadezeichen
{
	void Lade();
	/** S: Bildpunkte je Zeile, B: Bildbreite in Zeilen, A: Deckkraft. Gibt die oberste benutzte Ebene zurueck */
	int32 Male(FSlateWindowElementList& L, int32 Ebene, const FGeometry& G, float S, float B, float A) const;
	/** Laeuft waehrend des naechsten Kartenwechsels in einem eigenen Faden weiter, auch wenn das Spiel gerade steht */
	static void Kartenwechsel(); static int32 Gemalt; // so oft hat der Kartenwechsel sein Bild gezeichnet, fuer den Selbsttest
private:
	mutable FSlateBrush Schlange; FSlateBrush Schwert; TStrongObjectPtr<UObject> Halter[2];
};

/** Schwarzes Bild mit Ladezeichen fuer den Kartenwechsel */
class SWRLadebild : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SWRLadebild) {} SLATE_END_ARGS()
	void Construct(const FArguments&) { SetCanTick(false); Zeichen.Lade(); }
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(1920, 1080); }
	virtual int32 OnPaint(const FPaintArgs& A, const FGeometry& G, const FSlateRect& C, FSlateWindowElementList& L, int32 Ebene, const FWidgetStyle& W, bool bAn) const override;
private:
	FWRLadezeichen Zeichen;
};
