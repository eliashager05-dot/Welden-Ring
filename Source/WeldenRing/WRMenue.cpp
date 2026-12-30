#include "WRMenue.h"
#include "WRSpielmodus.h"
#include "WRSpielstand.h"
#include "Engine/Texture2D.h"
#include "Fonts/CompositeFont.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/GameUserSettings.h"
#include "HAL/PlatformMisc.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/Paths.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SEditableText.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

// Farben (linear) aus dem Schriftzug: kalter Stahl, gluehende Naht, altes Gold
static const FLinearColor Stahl(.40f, .45f, .52f), Glut(1.f, .50f, .20f), Gold(.62f, .43f, .17f), Matt(.22f, .25f, .29f);
static constexpr float LogoPause = .5f, LogoAuf = .9f, LogoSteht = 1.9f, LogoAb = .8f, LogoDauer = LogoPause + LogoAuf + LogoSteht + LogoAb;
static constexpr int32 Sichtbar = 7; // so viele Spielstaende stehen gleichzeitig in der Liste
static const FSlateBrush* Weiss() { return FCoreStyle::Get().GetBrush("GenericWhiteBox"); }
static float Weich(float A, float B, float X) { return FMath::SmoothStep(A, B, X); }

FSlateFontInfo SWRMenue::Schrift(float Groesse, int32 Sperrung) const
{
	FSlateFontInfo F = Titelschrift ? FSlateFontInfo(Titelschrift, Groesse) : FCoreStyle::GetDefaultFontStyle("Light", Groesse);
	F.LetterSpacing = Sperrung;
	return F;
}

FString SWRMenue::Seitenname() const
{
	static const TCHAR* N[] = { TEXT("Vorspann"), TEXT("Haupt"), TEXT("Neu"), TEXT("Laden"), TEXT("Loeschen"), TEXT("Einstellungen"), TEXT("Beenden"), TEXT("Spiel") };
	return N[int32(Seite)];
}

void SWRMenue::Construct(const FArguments& A)
{
	Modus = A._Modus; AWRSpielmodus* M = Modus.Get(); check(M);
	SetCanTick(true);

	// Dieselbe Schrift wie im Schriftzug (Felix Titling). Sie wird vom PC geladen und nicht mitgeliefert; fehlt sie, springt Roboto ein.
	const FString Datei = FPlatformMisc::GetEnvironmentVariable(TEXT("WINDIR")) / TEXT("Fonts/FELIXTI.TTF");
	if (FPaths::FileExists(Datei)) Titelschrift = MakeShared<FStandaloneCompositeFont>(NAME_None, Datei, EFontHinting::Default, EFontLoadingPolicy::LazyLoad);

	auto Brush = [](FSlateBrush& B, UObject* O) { B.SetResourceObject(O); B.ImageSize = FVector2D(1920, 1080); B.DrawAs = ESlateBrushDrawType::Image; };
	Brush(BildBrush, M->Bild); Brush(BronBrush, M->Bron); Brush(TitanBrush, M->Titan);

	auto LogoBild = [this](const FSlateBrush* B, int32 Nr)
	{
		return SNew(SScaleBox).Stretch(EStretch::ScaleToFit)
			.Visibility_Lambda([this, Nr] { return Seite == ESeite::Vorspann && Logo == Nr ? EVisibility::HitTestInvisible : EVisibility::Collapsed; })
			[SNew(SImage).Image(B).ColorAndOpacity_Lambda([this]
			{
				const float D = Weich(LogoPause, LogoPause + LogoAuf, Uhr) * (1 - Weich(LogoDauer - LogoAb, LogoDauer, Uhr));
				return FSlateColor(FLinearColor(1, 1, 1, D));
			})];
	};

	ChildSlot
	[
		SNew(SOverlay)
		+ SOverlay::Slot()[SNew(SImage).Image(Weiss()).ColorAndOpacity(FLinearColor::Black)]
		+ SOverlay::Slot()[SNew(SImage).Image(&BildBrush).Visibility_Lambda([this] { return Seite == ESeite::Vorspann || Seite == ESeite::Spiel ? EVisibility::Collapsed : EVisibility::HitTestInvisible; })]
		+ SOverlay::Slot()[LogoBild(&BronBrush, 0)]
		+ SOverlay::Slot()[LogoBild(&TitanBrush, 1)]
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Bottom).Padding(0, 0, 96, 44)
		[
			SAssignNew(Liste, SVerticalBox)
		]
	];
}

TSharedRef<SWidget> SWRMenue::Zeile(int32 Nr)
{
	const FEintrag& E = Eintraege[Nr];
	auto Farbe = [this, Nr] { return FSlateColor(Wahl == Nr ? Glut : Stahl); };
	auto Text = [&](TFunction<FString()> T)
	{
		return SNew(STextBlock).Font(Schrift(25, 90)).ColorAndOpacity_Lambda(Farbe).ShadowOffset(FVector2D(0, 2)).ShadowColorAndOpacity(FLinearColor(0, 0, 0, .85f)).Text_Lambda([T] { return FText::FromString(T()); });
	};
	TSharedRef<SHorizontalBox> H = SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 22, 0)
		[SNew(SBox).WidthOverride(9).HeightOverride(9)[SNew(SImage).Image(Weiss()).ColorAndOpacity(Gold).RenderTransformPivot(FVector2D(.5f, .5f)).RenderTransform(FSlateRenderTransform(FQuat2D(PI / 4)))
			.Visibility_Lambda([this, Nr] { return Wahl == Nr ? EVisibility::HitTestInvisible : EVisibility::Hidden; })]]
		+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Text(E.Text)];
	if (E.Schieb)
	{
		auto Pfeil = [&](const TCHAR* Z, int32 Richtung)
		{
			return SNew(SBorder).BorderImage(FCoreStyle::Get().GetBrush("NoBorder")).Padding(FMargin(14, 0))
				.OnMouseButtonDown_Lambda([this, Nr, Richtung](const FGeometry&, const FPointerEvent&) { Wahl = Nr; Eintraege[Nr].Schieb(Richtung); return FReply::Handled(); })
				[SNew(STextBlock).Font(FCoreStyle::GetDefaultFontStyle("Light", 26)).ColorAndOpacity_Lambda(Farbe).Text(FText::FromString(Z))];
		};
		H->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(30, 0, 0, 0)[Pfeil(TEXT("\u2039"), -1)];
		H->AddSlot().AutoWidth().VAlign(VAlign_Center)[SNew(SBox).WidthOverride(190).HAlign(HAlign_Center)[Text(E.Wert)]];
		H->AddSlot().AutoWidth().VAlign(VAlign_Center)[Pfeil(TEXT("\u203A"), 1)];
	}
	return SNew(SBorder).BorderImage(FCoreStyle::Get().GetBrush("NoBorder")).Padding(FMargin(0, 8))
		.OnMouseMove_Lambda([this, Nr](const FGeometry&, const FPointerEvent& P) { if (!P.GetCursorDelta().IsNearlyZero()) Wahl = Nr; return FReply::Unhandled(); })
		.OnMouseButtonDown_Lambda([this, Nr](const FGeometry&, const FPointerEvent& P)
		{
			if (P.GetEffectingButton() != EKeys::LeftMouseButton || !Eintraege.IsValidIndex(Nr)) return FReply::Unhandled();
			Wahl = Nr; const TFunction<void()> F = Eintraege[Nr].Ok; if (F) F(); return FReply::Handled();
		})[H];
}

/** Baut die Zeilen der aktuellen Seite: Ueberschrift, Eintraege, Fusszeile. */
void SWRMenue::Baue()
{
	Liste->ClearChildren(); NamenFeld.Reset();
	auto Kopf = [this](const FString& T, float Unten = 26) { Liste->AddSlot().AutoHeight().HAlign(HAlign_Right).Padding(0, 0, 0, Unten)[SNew(STextBlock).Font(Schrift(34, 120)).ColorAndOpacity(FLinearColor(.72f, .77f, .84f)).Text(FText::FromString(T))]; };
	auto Klein = [this](const FString& T, float O, float U) { Liste->AddSlot().AutoHeight().HAlign(HAlign_Right).Padding(0, O, 0, U)[SNew(STextBlock).Font(FCoreStyle::GetDefaultFontStyle("Regular", 14)).ColorAndOpacity(FLinearColor(.36f, .40f, .46f)).ShadowOffset(FVector2D(0, 1)).ShadowColorAndOpacity(FLinearColor(0, 0, 0, .9f)).Text(FText::FromString(T))]; };

	switch (Seite)
	{
	case ESeite::Neu:
		Kopf(TEXT("NEUES SPIEL"));
		Klein(TEXT("Wie heißt deine Figur?"), 0, 10);
		Liste->AddSlot().AutoHeight().HAlign(HAlign_Right)[SNew(SBox).WidthOverride(560)
			[SAssignNew(NamenFeld, SEditableText).Font(Schrift(28, 60)).Justification(ETextJustify::Right).HintText(INVTEXT("Namenloser")).ColorAndOpacity(FLinearColor(.80f, .84f, .90f))
				.OnTextChanged_Lambda([this](const FText& T) { if (T.ToString().Len() > 20) NamenFeld->SetText(FText::FromString(T.ToString().Left(20))); })]];
		Liste->AddSlot().AutoHeight().HAlign(HAlign_Right).Padding(0, 6, 0, 26)[SNew(SBox).WidthOverride(560).HeightOverride(1)[SNew(SImage).Image(Weiss()).ColorAndOpacity(Gold)]];
		break;
	case ESeite::Laden: Kopf(TEXT("SPIEL LADEN")); if (Eintraege.Num() == 1) Klein(TEXT("Es gibt noch keinen Spielstand."), 0, 18); break;
	case ESeite::Loeschen: Kopf(TEXT("SPIELSTAND LÖSCHEN?"), 12); Klein(LoeschName + TEXT(" wird endgültig gelöscht."), 0, 22); break;
	case ESeite::Einstellungen: Kopf(TEXT("EINSTELLUNGEN")); break;
	case ESeite::Beenden: Kopf(TEXT("SPIEL BEENDEN?")); break;
	case ESeite::Spiel: Kopf(SpielName, 12); Klein(TEXT("Die Gruft öffnet sich …"), 0, 22); break;
	default: break;
	}
	if (!Meldung.IsEmpty()) Klein(Meldung, 0, 14);

	int32 Von = 0, Bis = Eintraege.Num();
	if (Seite == ESeite::Laden && Eintraege.Num() - 1 > Sichtbar)
	{
		const int32 Staende = Eintraege.Num() - 1;
		if (Wahl < Staende) { Oben = FMath::Clamp(Oben, Wahl - Sichtbar + 1, Wahl); }
		Oben = FMath::Clamp(Oben, 0, Staende - Sichtbar); Von = Oben; Bis = Oben + Sichtbar;
		Klein(FString::Printf(TEXT("%d bis %d von %d"), Von + 1, Bis, Staende), 0, 6);
	}
	for (int32 i = Von; i < Bis; ++i) Liste->AddSlot().AutoHeight().HAlign(HAlign_Right)[Zeile(i)];
	if (Bis < Eintraege.Num()) Liste->AddSlot().AutoHeight().HAlign(HAlign_Right)[Zeile(Eintraege.Num() - 1)];
	if (Seite == ESeite::Laden && Eintraege.Num() > 1) Klein(TEXT("Enter lädt, Entf löscht, Esc geht zurück"), 14, 0);
}

void SWRMenue::Zeige(ESeite Neu, int32 Start)
{
	if (Seite == ESeite::Haupt) HauptWahl = Wahl;
	Seite = Neu; Wahl = Start; SeitenUhr = 0; Oben = 0; Eintraege.Reset();
	AWRSpielmodus* M = Modus.Get(); if (!M) return;
	auto Fest = [](const TCHAR* T) { return [S = FString(T)] { return S; }; };
	auto Seitenwechsel = [this](ESeite S, int32 W = 0) { return [this, S, W] { Zeige(S, W); }; };
	auto Heim = [this] { Zurueck(); };
	switch (Seite)
	{
	case ESeite::Haupt:
		Wahl = HauptWahl;
		Eintraege.Add({ Fest(TEXT("NEUES SPIEL ERSTELLEN")), Seitenwechsel(ESeite::Neu) });
		Eintraege.Add({ Fest(TEXT("SPIEL LADEN")), Seitenwechsel(ESeite::Laden) });
		Eintraege.Add({ Fest(TEXT("EINSTELLUNGEN")), Seitenwechsel(ESeite::Einstellungen) });
		Eintraege.Add({ Fest(TEXT("SPIEL BEENDEN")), Seitenwechsel(ESeite::Beenden, 1) });
		break;
	case ESeite::Neu:
		Eintraege.Add({ Fest(TEXT("BEGINNEN")), [this]
		{
			FString N = NamenFeld ? NamenFeld->GetText().ToString().TrimStartAndEnd() : FString(); if (N.IsEmpty()) N = TEXT("Namenloser");
			const FString Slot = UWRSpielstand::Neu(N);
			if (Slot.IsEmpty()) { Meldung = TEXT("Der Spielstand konnte nicht gespeichert werden."); Baue(); } else Beginne(Slot);
		} });
		Eintraege.Add({ Fest(TEXT("ZURÜCK")), Heim });
		break;
	case ESeite::Laden:
		for (const UWRSpielstand::FZeile& Z : UWRSpielstand::Liste())
			Eintraege.Add({ [T = Z.Name + TEXT("   ") + Z.Zuletzt.ToString(TEXT("%d.%m.%Y  %H:%M"))] { return T; }, [this, S = Z.Slot] { Beginne(S); } });
		Eintraege.Add({ Fest(TEXT("ZURÜCK")), Heim });
		Wahl = FMath::Clamp(Wahl, 0, Eintraege.Num() - 1);
		break;
	case ESeite::Loeschen:
		Eintraege.Add({ Fest(TEXT("JA, LÖSCHEN")), [this] { UWRSpielstand::Loesche(LoeschSlot); Zeige(ESeite::Laden); } });
		Eintraege.Add({ Fest(TEXT("NEIN")), Heim });
		break;
	case ESeite::Einstellungen:
	{
		auto Musik = [M](int32 R) { M->SetzeMusik(FMath::Clamp(FMath::RoundToInt(M->Einstellungen->Musik * 10 + R) / 10.f, 0.f, 1.f)); };
		Eintraege.Add({ Fest(TEXT("MUSIK")), nullptr, Musik, [M] { return FString::Printf(TEXT("%d %%"), FMath::RoundToInt(M->Einstellungen->Musik * 100)); } });
		auto Vollbild = [](int32)
		{
			UGameUserSettings* U = UGameUserSettings::GetGameUserSettings(); const bool bFenster = U->GetFullscreenMode() == EWindowMode::Windowed;
			U->SetFullscreenMode(bFenster ? EWindowMode::WindowedFullscreen : EWindowMode::Windowed);
			const FIntPoint Tisch = U->GetDesktopResolution(); U->SetScreenResolution(bFenster ? Tisch : Tisch * 3 / 4); U->ApplySettings(false);
		};
		Eintraege.Add({ Fest(TEXT("ANZEIGE")), [Vollbild] { Vollbild(1); }, Vollbild, [] { return FString(UGameUserSettings::GetGameUserSettings()->GetFullscreenMode() == EWindowMode::Windowed ? TEXT("FENSTER") : TEXT("VOLLBILD")); } });
		auto VSync = [](int32) { UGameUserSettings* U = UGameUserSettings::GetGameUserSettings(); U->SetVSyncEnabled(!U->IsVSyncEnabled()); U->ApplySettings(false); };
		Eintraege.Add({ Fest(TEXT("VSYNC")), [VSync] { VSync(1); }, VSync, [] { return FString(UGameUserSettings::GetGameUserSettings()->IsVSyncEnabled() ? TEXT("AN") : TEXT("AUS")); } });
		Eintraege.Add({ Fest(TEXT("ZURÜCK")), Heim });
		break;
	}
	case ESeite::Beenden:
		Eintraege.Add({ Fest(TEXT("JA, BEENDEN")), [] { FPlatformMisc::RequestExit(false); } });
		Eintraege.Add({ Fest(TEXT("NEIN")), Heim });
		break;
	case ESeite::Spiel: Eintraege.Add({ Fest(TEXT("ZURÜCK ZUM HAUPTMENÜ")), Heim }); break;
	default: break;
	}
	Meldung.Reset();
	Baue();
}

void SWRMenue::Beginne(const FString& Slot)
{
	const UWRSpielstand* S = UWRSpielstand::Lade(Slot);
	if (!S) { Meldung = TEXT("Dieser Spielstand lässt sich nicht laden."); Baue(); return; }
	SpielName = S->Name;
	if (AWRSpielmodus* M = Modus.Get()) M->MusikAus(2);
	Zeige(ESeite::Spiel);
	if (AWRSpielmodus* M = Modus.Get()) M->Starte(Slot);
}

void SWRMenue::Zurueck()
{
	AWRSpielmodus* M = Modus.Get();
	switch (Seite)
	{
	case ESeite::Haupt: Zeige(ESeite::Beenden, 1); break;
	case ESeite::Loeschen: Zeige(ESeite::Laden); break;
	case ESeite::Einstellungen: if (M) M->Einstellungen->Speichere(); Zeige(ESeite::Haupt); break;
	case ESeite::Spiel: Uhr = 0; if (M) { M->Starte(FString()); M->MusikAn(); } Zeige(ESeite::Haupt); break;
	default: Zeige(ESeite::Haupt); break;
	}
}

void SWRMenue::Waehle(int32 Schritt)
{
	const int32 N = Eintraege.Num(); if (N < 1) return;
	Wahl = (Wahl + Schritt + N) % N;
	if (Seite == ESeite::Laden && N - 1 > Sichtbar) Baue();
}

/** Vorspann: naechstes Logo, nach dem letzten das Menue. */
void SWRMenue::Weiter()
{
	Uhr = 0;
	if (++Logo < 2) return;
	if (AWRSpielmodus* M = Modus.Get()) M->MusikAn();
	Zeige(ESeite::Haupt);
}

FReply SWRMenue::OnPreviewKeyDown(const FGeometry&, const FKeyEvent& E)
{
	const FKey K = E.GetKey();
	if (E.IsAltDown() || E.IsControlDown()) return FReply::Unhandled();
	if (Seite == ESeite::Vorspann) { if (!E.IsRepeat()) Weiter(); return FReply::Handled(); }
	const bool bTippt = Seite == ESeite::Neu; // dort gehoeren Buchstaben, Leertaste und Pfeile links/rechts dem Namensfeld
	if (K == EKeys::Up || K == EKeys::Gamepad_DPad_Up || K == EKeys::Gamepad_LeftStick_Up || (!bTippt && K == EKeys::W)) { Waehle(-1); return FReply::Handled(); }
	if (K == EKeys::Down || K == EKeys::Gamepad_DPad_Down || K == EKeys::Gamepad_LeftStick_Down || (!bTippt && K == EKeys::S)) { Waehle(1); return FReply::Handled(); }
	if (!E.IsRepeat() && (K == EKeys::Escape || K == EKeys::Gamepad_FaceButton_Right)) { Zurueck(); return FReply::Handled(); }
	if (!Eintraege.IsValidIndex(Wahl)) return FReply::Unhandled();
	if (K == EKeys::Enter || K == EKeys::Gamepad_FaceButton_Bottom || (!bTippt && K == EKeys::SpaceBar))
	{
		const TFunction<void()> F = Eintraege[Wahl].Ok; if (F && !E.IsRepeat()) F(); return FReply::Handled();
	}
	const int32 R = K == EKeys::Left || K == EKeys::Gamepad_DPad_Left || K == EKeys::Gamepad_LeftStick_Left || K == EKeys::A ? -1 : K == EKeys::Right || K == EKeys::Gamepad_DPad_Right || K == EKeys::Gamepad_LeftStick_Right || K == EKeys::D ? 1 : 0;
	if (R && !bTippt) { if (Eintraege[Wahl].Schieb) Eintraege[Wahl].Schieb(R); return FReply::Handled(); }
	if (Seite == ESeite::Laden && Wahl < Eintraege.Num() - 1 && (K == EKeys::Delete || K == EKeys::Gamepad_FaceButton_Left))
	{
		const TArray<UWRSpielstand::FZeile> L = UWRSpielstand::Liste();
		if (L.IsValidIndex(Wahl)) { LoeschSlot = L[Wahl].Slot; LoeschName = L[Wahl].Name; Zeige(ESeite::Loeschen, 1); }
		return FReply::Handled();
	}
	return FReply::Unhandled();
}

FReply SWRMenue::OnMouseButtonDown(const FGeometry&, const FPointerEvent&)
{
	if (Seite == ESeite::Vorspann) Weiter();
	return FReply::Handled();
}

FCursorReply SWRMenue::OnCursorQuery(const FGeometry&, const FPointerEvent&) const { return FCursorReply::Cursor(Seite == ESeite::Vorspann ? EMouseCursor::None : EMouseCursor::Default); }

void SWRMenue::Tick(const FGeometry& G, const double Zeit, const float D)
{
	const float d = FMath::Min(D, .1f); // ein Ladehaenger ueberspringt kein Logo
	Uhr += d; SeitenUhr += d;
	if (AWRSpielmodus* M = Modus.Get(); M && M->bOhneVorspann && Seite == ESeite::Vorspann) { Logo = 1; Weiter(); } // Rueckkehr aus dem Spiel
	if (Seite == ESeite::Vorspann && Uhr > LogoDauer) Weiter();
	Liste->SetRenderOpacity(Seite == ESeite::Haupt ? Weich(1.8f, 3.4f, Uhr) * Weich(0, .3f, SeitenUhr) : Seite == ESeite::Spiel ? Weich(1.2f, 2.4f, SeitenUhr) : Weich(0, .3f, SeitenUhr));
	Dunkel = FMath::FInterpTo(Dunkel, Seite == ESeite::Haupt || Seite == ESeite::Vorspann ? 0.f : 1.f, d, 5);
	if (AWRSpielmodus* M = Modus.Get(); M && M->Bild)
	{
		const FVector2D S = G.GetLocalSize();
		M->Bild->SetScalarParameterValue(TEXT("Seitenverhaeltnis"), S.Y > 1 ? S.X / S.Y : 16.f / 9);
		M->Bild->SetScalarParameterValue(TEXT("Hell"), Weich(.2f, 2.8f, Uhr));
		M->Bild->SetScalarParameterValue(TEXT("Rein"), FMath::Clamp((Uhr - .8f) / 8, 0.f, 1.f));
		M->Bild->SetScalarParameterValue(TEXT("Dunkel"), Dunkel);
	}
	// Fokus zurueckholen, etwa nach Alt+Tab
	FSlateApplication& A = FSlateApplication::Get(); const TSharedPtr<SWidget> Ziel = NamenFeld ? StaticCastSharedPtr<SWidget>(NamenFeld) : TSharedPtr<SWidget>(AsShared());
	if (A.GetKeyboardFocusedWidget() != Ziel) A.SetAllUserFocus(Ziel, EFocusCause::SetDirectly);
}
