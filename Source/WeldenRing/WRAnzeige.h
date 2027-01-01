#pragma once
#include "CoreMinimal.h"
#include "Styling/SlateBrush.h"
#include "Widgets/SLeafWidget.h"
#include "WRAusruestung.h"
#include "WRLade.h"
#include "WRZierrat.h"

class AWRKampfmodus;

/** Zeichnet alles, was ueber dem Spiel liegt: Balken, Hinweise, Pause, Tod und Sieg. Alle Masse beziehen sich auf 1080 Zeilen. */
class SWRAnzeige : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SWRAnzeige) {} SLATE_ARGUMENT(TWeakObjectPtr<AWRKampfmodus>, Modus) SLATE_END_ARGS()
	void Construct(const FArguments& A);
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(1920, 1080); }
	virtual int32 OnPaint(const FPaintArgs& A, const FGeometry& G, const FSlateRect& C, FSlateWindowElementList& L, int32 Ebene, const FWidgetStyle& W, bool bAn) const override;
	int32 PunktUnterMaus() const;
private:
	const FSlateBrush* DingBild(FName Id) const; TMap<FName, TUniquePtr<FSlateBrush>> Dinge; TArray<TStrongObjectPtr<UObject>> DingHalter;
	void MaleMenue(const AWRKampfmodus& M, float B, TFunctionRef<void(float, float, float, float, FLinearColor, const FSlateBrush*)> Kasten, TFunctionRef<float(const FString&, float, float, bool, float, FLinearColor, float)> Schreib, TFunctionRef<float(const FString&, float)> Breit, int32& E) const;
	TWeakObjectPtr<AWRKampfmodus> Modus;
	TSharedPtr<const FCompositeFont> Titel, Text;
	static constexpr int32 BildZahl = int32(EWRBild::Zahl);
	FSlateBrush Bilder[BildZahl]; TStrongObjectPtr<UObject> Halter[BildZahl]; mutable FWRZierrat Zierrat; FWRLadezeichen Laden;
	mutable TArray<FBox2D> Flaechen; mutable FGeometry Lage; mutable float Mass = 1;
};
