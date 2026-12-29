#pragma once
#include "CoreMinimal.h"
#include "Styling/SlateBrush.h"
#include "Widgets/SCompoundWidget.h"

class AWRSpielmodus;
class SEditableText;
class SVerticalBox;

/** Vorspann mit den Studio-Logos, danach das Hauptmenue. Bedienbar mit Tastatur, Maus und Controller. */
class SWRMenue : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SWRMenue) {}
		SLATE_ARGUMENT(TWeakObjectPtr<AWRSpielmodus>, Modus)
	SLATE_END_ARGS()
	void Construct(const FArguments& A);

	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnPreviewKeyDown(const FGeometry& G, const FKeyEvent& E) override;
	virtual FReply OnMouseButtonDown(const FGeometry& G, const FPointerEvent& E) override;
	virtual FCursorReply OnCursorQuery(const FGeometry& G, const FPointerEvent& E) const override;
	virtual void Tick(const FGeometry& G, const double Zeit, const float D) override;
	FString Seitenname() const;

private:
	enum class ESeite : uint8 { Vorspann, Haupt, Neu, Laden, Loeschen, Einstellungen, Beenden, Spiel };
	struct FEintrag
	{
		TFunction<FString()> Text;
		TFunction<void()> Ok;
		TFunction<void(int32)> Schieb; // nur bei Einstellungen: Wert nach links oder rechts
		TFunction<FString()> Wert;
	};
	void Zeige(ESeite Neu, int32 Start = 0);
	void Baue();
	void Waehle(int32 Schritt);
	void Zurueck();
	void Beginne(const FString& Slot);
	void Weiter();
	TSharedRef<SWidget> Zeile(int32 Nr);
	FSlateFontInfo Schrift(float Groesse, int32 Sperrung = 0) const;

	TWeakObjectPtr<AWRSpielmodus> Modus;
	TSharedPtr<const FCompositeFont> Titelschrift;
	FSlateBrush BildBrush, BronBrush, TitanBrush;
	TSharedPtr<SVerticalBox> Liste;
	TSharedPtr<SEditableText> NamenFeld;
	TArray<FEintrag> Eintraege;
	ESeite Seite = ESeite::Vorspann;
	int32 Wahl = 0, HauptWahl = 0, Oben = 0;
	int32 Logo = 0;         // 0 Bron Studios, 1 Titan Games
	float Uhr = 0;          // Zeit im aktuellen Logo oder seit Erscheinen des Menues
	float Dunkel = 0;       // 1 = Schriftzug tritt hinter einer Unterseite zurueck
	float SeitenUhr = 0;
	FString LoeschSlot, LoeschName, SpielName, Meldung;
};
