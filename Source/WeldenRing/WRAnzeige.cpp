#include "WRAnzeige.h"
#include "WRKampfmodus.h"
#include "WRSpielstand.h"
#include "Engine/Texture2D.h"
#include "Fonts/CompositeFont.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "HAL/PlatformMisc.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/Paths.h"
#include "Rendering/DrawElements.h"
#include "Styling/CoreStyle.h"

static const FLinearColor Stahl(.40f, .45f, .52f), Glut(1.f, .50f, .20f), Gold(.62f, .43f, .17f), Hell(.78f, .74f, .66f);

static FString Tausend(int32 N) { FString T = FString::FromInt(N); for (int32 i = T.Len() - 3; i > 0; i -= 3) T.InsertAt(i, TEXT(".")); return T; }

void SWRAnzeige::Construct(const FArguments& A)
{
	Modus = A._Modus; SetCanTick(false); SetVisibility(EVisibility::HitTestInvisible);
	const FString F = FPlatformMisc::GetEnvironmentVariable(TEXT("WINDIR")) / TEXT("Fonts/"); auto Lade = [&F](const TCHAR* N) -> TSharedPtr<const FCompositeFont> { return FPaths::FileExists(F + N) ? MakeShared<FStandaloneCompositeFont>(NAME_None, F + N, EFontHinting::Default, EFontLoadingPolicy::LazyLoad) : TSharedPtr<FStandaloneCompositeFont>(); };
	Text = Lade(TEXT("georgia.ttf")); Titel = Lade(TEXT("FELIXTI.TTF")); if (!Titel) Titel = Text; // Felix Titling hat nicht jeder PC
	static const TCHAR* N[BildZahl] = { TEXT("Schwert"), TEXT("Schild"), TEXT("Flasche"), TEXT("Krone"), TEXT("Grossschwert"), TEXT("Aschenkraut"), TEXT("BlasseTraene"), TEXT("Seelensplitter"), TEXT("HomewardMedaillon"), TEXT("Vogelkoeder") };
	for (int32 i = 0; i < BildZahl; ++i) { UTexture2D* T = LoadObject<UTexture2D>(nullptr, *(i < int32(EWRBild::Kraut) ? FString::Printf(TEXT("/Game/WR/Welt/Bilder/T_Sym_%s.T_Sym_%s"), N[i], N[i]) : FString::Printf(TEXT("/Game/WR/Welt/Inventar/T_Inv_%s.T_Inv_%s"), N[i], N[i]))); Halter[i].Reset(T); Bilder[i].SetResourceObject(T); Bilder[i].ImageSize = FVector2D(256, 256); Bilder[i].DrawAs = ESlateBrushDrawType::Image; }
	for (const FWRDing& D : WRKatalog::Alle()) if (UTexture2D* T = LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("/Game/WR/Welt/Inventar/T_Inv_%s.T_Inv_%s"), *D.Id.ToString(), *D.Id.ToString()))) { DingHalter.Emplace(T); TUniquePtr<FSlateBrush> Q = MakeUnique<FSlateBrush>(); Q->SetResourceObject(T); Q->ImageSize = FVector2D(256, 256); Q->DrawAs = ESlateBrushDrawType::Image; Dinge.Add(D.Id, MoveTemp(Q)); }
}

const FSlateBrush* SWRAnzeige::DingBild(FName Id) const { const TUniquePtr<FSlateBrush>* P = Dinge.Find(Id); return P ? P->Get() : nullptr; }

/** Gespraech unten in der Mitte, Menue links: Zeilen mit Bild, Preis und einer Erklaerung zur gewaehlten Zeile */
void SWRAnzeige::MaleMenue(const AWRKampfmodus& M, float B, TFunctionRef<void(float, float, float, float, FLinearColor, const FSlateBrush*)> Kasten, TFunctionRef<float(const FString&, float, float, bool, float, FLinearColor, float)> Schreib, TFunctionRef<float(const FString&, float)> Breit, int32& E) const
{
	using EM = AWRKampfmodus::EMenue; const AWRKampfmodus::FMenue& Q = M.Menue; const float a = FMath::SmoothStep(0.f, .22f, Q.Uhr); auto Mit = [a](FLinearColor F, float x = 1) { F.A *= a * x; return F; };
	auto Absatz = [&](const FString& T, float X, float Y, float w, float Gr, FLinearColor F, float Zeile) { FString Z; TArray<FString> W; T.ParseIntoArray(W, TEXT(" ")); for (const FString& s : W) { const FString N = Z.IsEmpty() ? s : Z + TEXT(" ") + s; if (Breit(N, Gr) > w && !Z.IsEmpty()) { Schreib(Z, X, Y, false, Gr, F, 0); Y += Zeile; Z = s; } else Z = N; } if (!Z.IsEmpty()) { Schreib(Z, X, Y, false, Gr, F, 0); Y += Zeile; } return Y; };
	if (Q.Art == EM::Rede || Q.Art == EM::Frage)
	{
		const float w = 1080, h = Q.Art == EM::Frage ? 236 : 176, x = B / 2 - w / 2, y = 1080 - h - 70; Kasten(x, y, w, h, FLinearColor(.006f, .005f, .005f, .82f * a), nullptr); Kasten(x, y, w, 1.5f, Mit(Gold), nullptr); Kasten(x, y + h - 1.5f, w, 1.5f, Mit(Gold), nullptr); ++E;
		Schreib(Q.Titel, x + 40, y + 20, true, 17, Mit(Gold * 1.5f), 0); Absatz(Q.Text, x + 40, y + 56, w - 80, 22, Mit(Hell), 36);
		if (Q.Art == EM::Rede) { Schreib(M.bController ? TEXT("[A] Weiter") : TEXT("[E] Weiter"), x + w - 40, y + h - 36, false, 15, Mit(FLinearColor(.62f, .55f, .42f)), 1); return; }
		for (int32 i = 0; i < Q.Zeilen.Num(); ++i) { const float X = x + 40 + i * 500, Y = y + h - 72; const bool bW = i == Q.Wahl; Flaechen.Add(FBox2D(FVector2D(X, Y), FVector2D(X + 480, Y + 52))); Kasten(X, Y, 480, 52, bW ? Mit(FLinearColor(.36f, .15f, .04f, .55f)) : Mit(FLinearColor(.05f, .045f, .04f, .6f)), nullptr); if (bW) Kasten(X, Y, 3, 52, Mit(Glut), nullptr); ++E; Schreib(Q.Zeilen[i].Text, X + 240, Y + 11, false, 20, Mit(bW ? FLinearColor(1, .80f, .50f) : FLinearColor(.56f, .54f, .50f)), .5f); }
		return;
	}
	const float w = 760, x = 96, Zh = 66; const int32 N = Q.Zeilen.Num(); const float h = 190 + N * Zh + 150, y = FMath::Max(40.f, 520 - h / 2); Kasten(0, 0, B, 1080, FLinearColor(0, 0, 0, .28f * a), nullptr); Kasten(x, y, w, h, FLinearColor(.006f, .005f, .005f, .86f * a), nullptr); Kasten(x, y, w, 1.5f, Mit(Gold), nullptr); Kasten(x, y + h - 1.5f, w, 1.5f, Mit(Gold), nullptr); ++E;
	Schreib(Q.Titel, x + 40, y + 26, true, 27, Mit(Hell), 0); Schreib(Tausend(M.Stand->Aschenseelen), x + w - 40, y + 24, false, 22, Mit(FLinearColor(.95f, .84f, .62f)), 1); Schreib(TEXT("ASCHENSEELEN"), x + w - 40, y + 56, true, 9, Mit(Gold), 1); Absatz(Q.Text, x + 40, y + 88, w - 80, 17, Mit(FLinearColor(.62f, .58f, .50f)), 28); Kasten(x + 40, y + 154, w - 80, 1.5f, Mit(Gold, .5f), nullptr);
	for (int32 i = 0; i < N; ++i)
	{
		const AWRKampfmodus::FZeile& Z = Q.Zeilen[i]; const float Y = y + 170 + i * Zh; const bool bW = i == Q.Wahl; Flaechen.Add(FBox2D(FVector2D(x + 24, Y), FVector2D(x + w - 24, Y + Zh - 6))); Kasten(x + 24, Y, w - 48, Zh - 6, bW ? Mit(FLinearColor(.36f, .15f, .04f, .50f)) : Mit(FLinearColor(.04f, .036f, .032f, .5f)), nullptr); if (bW) Kasten(x + 24, Y, 3, Zh - 6, Mit(Glut), nullptr); ++E;
		const FSlateBrush* Br = DingBild(Z.Bild); if (Br) Kasten(x + 36, Y + 3, 54, 54, Mit(FLinearColor::White, Z.bGeht ? 1 : .8f), Br); const FLinearColor F = !Z.bGeht ? FLinearColor(.36f, .34f, .32f) : bW ? FLinearColor(1, .82f, .54f) : FLinearColor(.72f, .68f, .60f);
		Schreib(Z.Text, x + (Br ? 106 : 46), Y + 15, false, 20, Mit(F), 0); Schreib(Z.Wert, x + w - 42, Y + 17, false, 17, Mit(Z.bGeht ? F : FLinearColor(.55f, .20f, .13f)), 1);
	}
	if (Q.Zeilen.IsValidIndex(Q.Wahl)) Absatz(Q.Zeilen[Q.Wahl].Info, x + 40, y + 184 + N * Zh, w - 80, 16.5f, Mit(FLinearColor(.74f, .69f, .58f)), 28);
	Schreib(M.bController ? TEXT("[A] Wählen    [B] Zurück") : TEXT("[Enter] Wählen    [Esc] Zurück"), x + w - 40, y + h - 36, false, 14, Mit(FLinearColor(.50f, .45f, .36f)), 1);
}

int32 SWRAnzeige::PunktUnterMaus() const
{
	const FVector2D M = FVector2D(Lage.AbsoluteToLocal(FSlateApplication::Get().GetCursorPos())) / FMath::Max(Mass, .01f);
	for (int32 i = 0; i < Flaechen.Num(); ++i) if (Flaechen[i].IsInside(M)) return i; return -1;
}

int32 SWRAnzeige::OnPaint(const FPaintArgs&, const FGeometry& G, const FSlateRect&, FSlateWindowElementList& L, int32 E, const FWidgetStyle&, bool) const
{
	const AWRKampfmodus* M = Modus.Get(); if (!M) return E;
	const float S = G.GetLocalSize().Y / 1080; const float B = G.GetLocalSize().X / S; Lage = G; Mass = S; Flaechen.Reset(); Zierrat.Fuer(S * G.GetAccumulatedLayoutTransform().GetScale());
	const FSlateBrush* W = FCoreStyle::Get().GetBrush("GenericWhiteBox");
	auto Kasten = [&](float X, float Y, float w, float h, FLinearColor F, const FSlateBrush* Br = nullptr) { if (F.A > .002f && w > 0) FSlateDrawElement::MakeBox(L, E, G.ToPaintGeometry(FVector2f(w * S, h * S), FSlateLayoutTransform(FVector2f(X * S, Y * S))), Br ? Br : W, ESlateDrawEffect::None, F); };
	auto Raute = [&](float X, float Y, float r, FLinearColor F) { FSlateDrawElement::MakeRotatedBox(L, E, G.ToPaintGeometry(FVector2f(r * S, r * S), FSlateLayoutTransform(FVector2f((X - r / 2) * S, (Y - r / 2) * S))), W, ESlateDrawEffect::None, PI / 4, TOptional<FVector2f>(), FSlateDrawElement::RelativeToElement, F); };
	const TSharedRef<FSlateFontMeasure> Mess = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
	auto Schrift = [&](bool bTitel, float Gr, int32 Sp = 0) { const auto& C = bTitel ? Titel : Text; FSlateFontInfo F = C ? FSlateFontInfo(C, Gr * S) : FCoreStyle::GetDefaultFontStyle("Regular", Gr * S); F.LetterSpacing = Sp; return F; };
	auto Schreib = [&](const FString& T, float X, float Y, const FSlateFontInfo& F, FLinearColor Fa, float Aus = 0, float Schatten = .8f) -> float
	{
		const FVector2f m = FVector2f(Mess->Measure(T, F)); const float w = m.X / S; X -= w * Aus; if (Fa.A < .003f) return w;
		for (const float o : { 2.f }) FSlateDrawElement::MakeText(L, E, G.ToPaintGeometry(m, FSlateLayoutTransform(FVector2f((X + o) * S, (Y + o) * S))), T, F, ESlateDrawEffect::None, FLinearColor(0, 0, 0, Fa.A * Schatten));
		FSlateDrawElement::MakeText(L, E, G.ToPaintGeometry(m, FSlateLayoutTransform(FVector2f(X * S, Y * S))), T, F, ESlateDrawEffect::None, Fa); return w;
	};
	/** Fuellung eines Balkens in seiner Rinne: erst die nachlaufende Spur, dann der Wert mit heller Vorderkante */
	auto Fuelle = [&](float X, float Y, float w, float h, float Ist, float Spur, FLinearColor F, float A)
	{
		const float b = w * FMath::Clamp(Ist, 0.f, 1.f), s = w * FMath::Clamp(Spur, 0.f, 1.f); if (s > b) Kasten(X + b, Y, s - b, h, FLinearColor(1.20f, .60f, .16f, .85f * A), &Zierrat.Fuellung);
		F.A = A; Kasten(X, Y, b, h, F, &Zierrat.Fuellung); if (b > 3 && b < w - 1) { ++E; Kasten(X + b - 2, Y, 2, h, FLinearColor(F.R * 1.6f + .10f, F.G * 1.6f + .10f, F.B * 1.6f + .10f, .85f * A)); --E; }
	};

	const EAblauf Ab = M->Ablauf; const bool bSpiel = Ab == EAblauf::Gruft || Ab == EAblauf::Kampf || ((Ab == EAblauf::Hub || Ab == EAblauf::Mauer) && M->SZ != ESp::Auf && M->SZ != ESp::Film) || (Ab == EAblauf::Auftritt && M->SZ != ESp::Film); static float An = 0; An = FMath::FInterpTo(An, bSpiel && !M->MenueOffen() ? 1.f : 0.f, FMath::Min(float(FSlateApplication::Get().GetDeltaTime()), .1f), 5); const float A = An * (1 - M->InventarSicht()); ++E;
	if (M->TrefferRot > 0) for (int32 i = 0; i < 14; ++i) // weicher roter Rand
	{
		const float d = 12, r = M->TrefferRot * .30f * FMath::Square(1 - i / 14.f), o = i * d; const FLinearColor F(.35f, 0, 0, r); Kasten(o, o, B - 2 * o, d, F); Kasten(o, 1080 - o - d, B - 2 * o, d, F); Kasten(o, o + d, d, 1080 - 2 * (o + d), F); Kasten(B - o - d, o + d, d, 1080 - 2 * (o + d), F);
	}
	if (M->InventarSicht() > .98f) return E; // das Inventar deckt alles Weitere ab
	if (A > .01f)
	{
		using namespace WRMass;
		Kasten(WerteX, WerteY, WerteB, WerteH, FLinearColor(1, 1, 1, A), &Zierrat.Werte); ++E; // eigene Ebene: innerhalb einer Ebene ordnet Slate nach Bild, nicht nach Reihenfolge
		const float Lp = M->S.Leben / M->S.LebenMax, Not = Lp > 0 && Lp < .25f ? 1 + .35f * FMath::Sin(FPlatformTime::Seconds() * 6) : 1; // wenig Leben: der Balken pocht
		Fuelle(WerteX + Leben.X, WerteY + Leben.Y, LebenB, Leben.H, Lp, M->SpurLeben / M->S.LebenMax, FLinearColor(.62f * Not, .030f, .024f), A);
		Fuelle(WerteX + Mana.X, WerteY + Mana.Y, ManaB, Mana.H, M->Mana / M->ManaMax, 0, FLinearColor(.060f, .19f, .78f), A);
		Fuelle(WerteX + Ausdauer.X, WerteY + Ausdauer.Y, AusdauerB, Ausdauer.H, M->Ausdauer / M->AusdauerMax, 0, FLinearColor(.115f, .42f, .105f), A);
		if (M->AusdauerFehlt > 0) { ++E; Kasten(WerteX + Ausdauer.X, WerteY + Ausdauer.Y, AusdauerB, Ausdauer.H, FLinearColor(.9f, .10f, .04f, M->AusdauerFehlt * .5f * A)); } // zu wenig Ausdauer fuer die Aktion
		// Ausruestungskreuz unten links: rechts Hauptwaffe, links Nebenwaffe, unten Verbrauch, oben Zauber
		const FWRAusruestung Au = M->Ausruestung(); constexpr float Fm = KreuzR / 2;
		Kasten(KreuzX - KreuzBild / 2, KreuzY - KreuzBild / 2, KreuzBild, KreuzBild, FLinearColor(1, 1, 1, A), &Zierrat.Kreuz); ++E;
		auto Ding = [&](const FWRGegenstand& D, float X, float Y, float g, FLinearColor F, bool bSchatten = true) { const FSlateBrush* Br = &Bilder[int32(D.Bild)]; if (bSchatten) Kasten(KreuzX + X - g / 2 + 2, KreuzY + Y - g / 2 + 3, g, g, FLinearColor(0, 0, 0, .7f * F.A), Br); ++E; Kasten(KreuzX + X - g / 2, KreuzY + Y - g / 2, g, g, F, Br); };
		auto Frei = [&](float X, float Y) { Kasten(KreuzX + X - 30, KreuzY + Y - 30, 60, 60, FLinearColor(.40f, .33f, .22f, .30f * A), &Zierrat.Leer); };
		if (Au.Haupt) Ding(*Au.Haupt, Fm, 0, 88, FLinearColor(1.25f, 1.25f, 1.25f, A)); else Frei(Fm, 0);
		if (Au.Neben) Ding(*Au.Neben, -Fm, 0, 76, FLinearColor(1.15f, 1.15f, 1.15f, A)); else if (Au.Haupt && Au.Haupt->bZweihand) Ding(*Au.Haupt, -Fm, 0, 88, FLinearColor(.95f, 1.f, 1.10f, .62f * A), false); else Frei(-Fm, 0);
		if (Au.Zauber) Ding(*Au.Zauber, 0, -Fm, 76, FLinearColor(1, 1, 1, A)); else Frei(0, -Fm);
		if (Au.Verbrauch)
		{
			const bool bDa = Au.VerbrauchZahl > 0; Ding(*Au.Verbrauch, 0, Fm - 9, 74, bDa ? FLinearColor(1, 1, 1, A) : FLinearColor(.20f, .20f, .22f, .75f * A));
			++E; Schreib(FString::FromInt(Au.VerbrauchZahl), KreuzX, KreuzY + Fm + 19, Schrift(false, 18), bDa ? FLinearColor(.95f, .88f, .72f, A) : FLinearColor(.62f, .16f, .10f, A), .5f, 1);
			Schreib(M->bController ? TEXT("X") : TEXT("R"), KreuzX + TasteX, KreuzY + TasteY - 13, Schrift(false, 15), FLinearColor(.70f, .64f, .52f, A), .5f);
		}
		else Frei(0, Fm);
		if (M->Stand && M->Stand->Aschenseelen > 0) { Schreib(Tausend(M->Stand->Aschenseelen), B - 70, 985, Schrift(false, 21), FLinearColor(.86f, .80f, .66f, A), 1); Schreib(TEXT("ASCHENSEELEN"), B - 70, 962, Schrift(true, 10, 120), FLinearColor(Gold.R, Gold.G, Gold.B, A), 1); }
	}
	if (M->KoenigBalken > 0 && (Ab == EAblauf::Kampf || Ab == EAblauf::Auftritt || Ab == EAblauf::Verloren))
	{
		const float a = M->KoenigBalken, w = WRMass::KoenigB, X = (B - w) / 2; Schreib(TEXT("Vladek, der Eidlose König"), X, 888, Schrift(false, 21), FLinearColor(Hell.R, Hell.G, Hell.B, a)); const float Auf = FMath::Min(1.f, a * 1.2f), wb = (w + 2 * WRMass::KoenigRand) * Auf; Kasten(B / 2 - wb / 2, 926 - WRMass::KoenigRand, wb, WRMass::KoenigH + 2 * WRMass::KoenigRand, FLinearColor(1, 1, 1, a), &Zierrat.Koenig); ++E;
		Fuelle(B / 2 - w * Auf / 2, 926, w * Auf, WRMass::KoenigH, M->K.Leben / M->K.LebenMax, M->SpurKoenig / M->K.LebenMax, FLinearColor(.56f, .026f, .020f), a); ++E;
		if (M->KZ != EKo::Bruch) Kasten(X, 946, w * FMath::Clamp(1 - M->K.Haltung / M->K.HaltungMax, 0.f, 1.f), 3, FLinearColor(.75f, .52f, .16f, a * .9f));
	}
	if (Ab == EAblauf::Mauer || (Ab == EAblauf::Verloren && M->BossBalken > 0)) // Hohe Mauer: kleine Balken ueber Gegnern, grosser fuer Waechter
	{
		if (APlayerController* Pc = M->GetWorld()->GetFirstPlayerController(); Pc && bSpiel) { int32 vx, vy; Pc->GetViewportSize(vx, vy); for (const AWRKampfmodus::FBalken& b : M->Balkenliste) { FVector2D Q; if (!Pc->ProjectWorldLocationToScreen(b.P, Q, false)) continue; const float x = Q.X / vy * 1080 - 45, y = Q.Y / vy * 1080, a = FMath::Clamp(b.A, 0.f, 1.f); Kasten(x - 2, y - 2, 94, 10, FLinearColor(.02f, .018f, .016f, .85f * a)); ++E; Fuelle(x, y, 90, 6, b.L, b.Spur, FLinearColor(.56f, .026f, .020f), a); --E; } }
		if (M->BossBalken > 0)
		{
			const float a = M->BossBalken, w = WRMass::KoenigB, X = (B - w) / 2, Auf = FMath::Min(1.f, a * 1.2f), wb = (w + 2 * WRMass::KoenigRand) * Auf; Schreib(M->BossName, X, 888, Schrift(false, 21), FLinearColor(Hell.R, Hell.G, Hell.B, a)); Kasten(B / 2 - wb / 2, 926 - WRMass::KoenigRand, wb, WRMass::KoenigH + 2 * WRMass::KoenigRand, FLinearColor(1, 1, 1, a), &Zierrat.Koenig); ++E;
			Fuelle(B / 2 - w * Auf / 2, 926, w * Auf, WRMass::KoenigH, M->BossLeben, M->BossSpur, FLinearColor(.56f, .026f, .020f), a); ++E; Kasten(X, 946, w * FMath::Clamp(1 - M->BossHaltung, 0.f, 1.f), 3, FLinearColor(.75f, .52f, .16f, a * .9f));
		}
	}
	APlayerController* P = M->GetWorld()->GetFirstPlayerController();
	if (P && (M->bZiel || M->KZ == EKo::Bruch || (Ab == EAblauf::Mauer && M->Kritbar())) && bSpiel && M->ZielDa()) { FVector2D Q; if (P->ProjectWorldLocationToScreen(M->ZielPunkt, Q, false)) { int32 vx, vy; P->GetViewportSize(vx, vy); const float x = Q.X / vy * 1080, y = Q.Y / vy * 1080; if (M->Kritbar()) { const float p = 24 + 5 * FMath::Sin(FPlatformTime::Seconds() * 9); Raute(x, y, p + 6, FLinearColor(0, 0, 0, .6f)); Raute(x, y, p, FLinearColor(1, .50f, .10f)); Raute(x, y, p * .45f, FLinearColor(1, .9f, .6f)); } else { Raute(x, y, 13, FLinearColor(0, 0, 0, .7f)); Raute(x, y, 9, FLinearColor(.95f, .90f, .80f, .95f)); } } }
	++E;
	auto Weich = [](float a, float b, float x) { return FMath::SmoothStep(a, b, x); };
	if (!M->Ortsname.IsEmpty() && M->OrtUhr > 0 && M->OrtUhr < 6) { const float a = Weich(0, 1.2f, M->OrtUhr) * (1 - Weich(4.4f, 6, M->OrtUhr)); const FSlateFontInfo F = Schrift(true, 40, 180); const float w = Mess->Measure(M->Ortsname, F).X / S; Schreib(M->Ortsname, B / 2, 300, F, FLinearColor(.80f, .76f, .68f, a), .5f); Kasten(B / 2 - w / 2 * a, 368, w * a, 1.5f, FLinearColor(Gold.R, Gold.G, Gold.B, a)); Raute(B / 2, 369, 9, FLinearColor(Gold.R, Gold.G, Gold.B, a)); }
	if (!M->Hinweis.IsEmpty() && !M->bPause && !M->MenueOffen()) { const FSlateFontInfo F = Schrift(false, 21); const float w = Mess->Measure(M->Hinweis, F).X / S; Kasten(B / 2 - w / 2 - 34, 786, w + 68, 50, FLinearColor(0, 0, 0, .62f)); Kasten(B / 2 - w / 2 - 34, 786, w + 68, 1.5f, Gold * .8f); Kasten(B / 2 - w / 2 - 34, 834.5f, w + 68, 1.5f, Gold * .8f); Schreib(M->Hinweis, B / 2, 795, F, Hell, .5f); }
	if (!M->Satz.IsEmpty() && !M->bPause) Schreib(FString::Printf(TEXT("„%s“"), *M->Satz), B / 2, 838, Schrift(false, 24), FLinearColor(1, .80f, .52f, Weich(0, .25f, M->SatzUhr) * (1 - Weich(M->SatzDauer - .5f, M->SatzDauer, M->SatzUhr))), .5f);
	if (!M->Meldung.IsEmpty() && M->MeldungUhr < 5 && !M->bPause && !M->MenueOffen()) Schreib(M->Meldung, B / 2, 730, Schrift(false, 19), FLinearColor(.80f, .72f, .56f, Weich(0, .4f, M->MeldungUhr) * (1 - Weich(4, 5, M->MeldungUhr))), .5f);

	if (Ab == EAblauf::Nebel && M->Weissblende_ > 0) Kasten(0, 0, B, 1080, FLinearColor(.27f, .27f, .28f, M->Weissblende_ * .8f));
	if (M->RauchDecke > 0) Kasten(0, 0, B, 1080, FLinearColor(.17f, .185f, .115f, M->RauchDecke * .92f));
	if (M->FundUhr < 5.5f && M->Fund > 0) // was er gerade bekommen hat; wichtige Dinge leuchten golden
	{
		const FWRDing* D = WRKatalog::Finde(M->FundBild); const bool bW = D && D->bWichtig; const float a = Weich(0, .5f, M->FundUhr) * (1 - Weich(4.6f, 5.5f, M->FundUhr)), w = 580, x = B / 2 - w / 2, y = 580; const FLinearColor R = bW ? FLinearColor(1, .60f, .20f, a) : FLinearColor(Gold.R, Gold.G, Gold.B, a);
		Kasten(x, y, w, 104, FLinearColor(0, 0, 0, .72f * a)); Kasten(x, y, w, bW ? 2.5f : 1.5f, R); Kasten(x, y + 104 - (bW ? 2.5f : 1.5f), w, bW ? 2.5f : 1.5f, R); ++E; if (const FSlateBrush* Br = DingBild(M->FundBild)) Kasten(x + 14, y + 8, 88, 88, FLinearColor(1, 1, 1, a), Br);
		Schreib(M->FundName, x + 122, y + 18, Schrift(false, 24), FLinearColor(.90f, .84f, .70f, a)); Schreib(M->FundTyp, x + 122, y + 60, Schrift(false, 15), bW ? FLinearColor(1, .62f, .24f, a) : FLinearColor(.60f, .56f, .48f, a)); if (M->Fund > 1) Schreib(FString::Printf(TEXT("× %d"), M->Fund), x + w - 26, y + 30, Schrift(false, 26), FLinearColor(.95f, .88f, .72f, a), 1);
	}
	if (M->MenueOffen() && !M->bPause) { ++E; MaleMenue(*M, B, [&](float X, float Y, float w, float h, FLinearColor F, const FSlateBrush* Br) { Kasten(X, Y, w, h, F, Br); }, [&](const FString& T, float X, float Y, bool bT, float Gr, FLinearColor F, float Aus) { return Schreib(T, X, Y, Schrift(bT, Gr, bT ? 90 : 0), F, Aus); }, [&](const FString& T, float Gr) { return float(Mess->Measure(T, Schrift(false, Gr)).X / S); }, E); }
	++E; if (M->Schwarz > 0) Kasten(0, 0, B, 1080, FLinearColor(0, 0, 0, M->Schwarz));
	if (!M->bGeladen) { ++E; const float p = .55f + .25f * FMath::Sin(FPlatformTime::Seconds() * 2.2); Schreib(TEXT("Die Gruft öffnet sich …"), B / 2, 512, Schrift(false, 24), FLinearColor(.62f, .56f, .46f, p), .5f); return E; }
	++E;
	if (Ab == EAblauf::Reise) // Ladebild
	{
		const float T = M->AblaufUhr, a = Weich(0, .5f, T), z = FPlatformTime::Seconds(); Schreib(M->bHeimreise ? TEXT("DER RINGHORT") : TEXT("DIE HOHE MAUER"), B / 2, 470, Schrift(true, 46, 200), FLinearColor(.80f, .76f, .66f, a), .5f); Kasten(B / 2 - 260 * a, 552, 520 * a, 1.5f, FLinearColor(Gold.R, Gold.G, Gold.B, a)); Raute(B / 2, 553, 10, FLinearColor(.62f, .74f, .34f, a * (.6f + .4f * FMath::Sin(z * 3))));
		Schreib(M->bHeimreise ? TEXT("Der Rauch trägt dich heim.") : TEXT("Wer im Rauch betet, erwacht in fremder Asche."), B / 2, 580, Schrift(false, 20), FLinearColor(.55f, .52f, .44f, a), .5f); for (int32 i = 0; i < 5; ++i) Raute(B - 170 + i * 24, 1000, 9, FLinearColor(.62f, .74f, .34f, a * (.15f + .75f * FMath::Max(0.f, FMath::Sin(z * 4 - i * .7f)))));
	}
	if (Ab == EAblauf::Verloren)
	{
		const float T = M->AblaufUhr, a = Weich(.7f, 1.7f, T) * (1 - Weich(3.4f, 4.f, T)); Kasten(0, 440, B, 190, FLinearColor(0, 0, 0, .55f * a)); Schreib(TEXT("DEIN LICHT ERLISCHT"), B / 2, 482, Schrift(true, 66 + T * 1.2f, 150), FLinearColor(.42f, .012f, .010f, a), .5f);
	}
	if (Ab == EAblauf::Sieg)
	{
		const float T = M->AblaufUhr; if (T > 5.2f)
		{
			const float a = Weich(5.2f, 6.4f, T) * (1 - Weich(11.2f, 12, T)); Kasten(0, 300, B, 170, FLinearColor(0, 0, 0, .50f * a)); Schreib(TEXT("DER EID IST GEBROCHEN"), B / 2, 334, Schrift(true, 64, 150), FLinearColor(1.0f, .68f, .24f, a), .5f); Kasten(B / 2 - 420 * a, 452, 840 * a, 1.5f, FLinearColor(Gold.R, Gold.G, Gold.B, a));
			const float b = Weich(7.4f, 8.4f, T) * (1 - Weich(11.2f, 12, T)); if (b > 0) { static const TCHAR* N[] = { TEXT("5.000 Aschenseelen"), TEXT("Vladeks zerbrochene Krone"), TEXT("Das Großschwert des Eidlosen") }; for (int32 i = 0; i < 3; ++i) { const float y = 560 + i * 82, x = B / 2 - 210; Kasten(x - 20, y, 460, 70, FLinearColor(0, 0, 0, .6f * b)); Kasten(x - 20, y, 3, 70, FLinearColor(Gold.R, Gold.G, Gold.B, b)); if (i) Kasten(x, y + 5, 60, 60, FLinearColor(1, 1, 1, b), &Bilder[i + 2]); else { Raute(x + 30, y + 35, 24, FLinearColor(.9f, .45f, .12f, b)); Raute(x + 30, y + 35, 12, FLinearColor(1, .85f, .55f, b)); } Schreib(N[i], x + 84, y + 18, Schrift(false, 21), FLinearColor(.90f, .84f, .70f, b)); } }
		}
	}
	++E;
	if (M->bPause)
	{
		Kasten(0, 0, B, 1080, FLinearColor(0, 0, 0, .72f)); static const TCHAR* K[] = { TEXT("PAUSE"), TEXT("EINSTELLUNGEN"), TEXT("STEUERUNG") }; Schreib(K[M->PausenSeite], B / 2, 150, Schrift(true, 46, 160), Hell, .5f); Kasten(B / 2 - 240, 226, 480, 1.5f, Gold); Raute(B / 2, 227, 9, Gold);
		float y0 = 330; const bool bWerte = M->PausenSeite == 1;
		if (M->PausenSeite == 2)
		{
			static const TCHAR* Z[][3] = { { TEXT("Laufen"), TEXT("W A S D"), TEXT("Linker Stick") }, { TEXT("Umsehen"), TEXT("Maus"), TEXT("Rechter Stick") }, { TEXT("Leichter Angriff"), TEXT("Linke Maustaste"), TEXT("RB") }, { TEXT("Schwerer Angriff, halten lädt auf"), TEXT("Umschalt + linke Maustaste"), TEXT("RT") }, { TEXT("Blocken"), TEXT("Rechte Maustaste halten"), TEXT("LB") }, { TEXT("Parieren"), TEXT("F"), TEXT("LT") }, { TEXT("Rolle, im Stand Schritt zurück"), TEXT("Leertaste tippen"), TEXT("B tippen") }, { TEXT("Rennen"), TEXT("Leertaste halten"), TEXT("B halten") }, { TEXT("Schnellgegenstand benutzen"), TEXT("R"), TEXT("X") }, { TEXT("Waffe, Schnellgegenstand wechseln"), TEXT("Pfeil rechts, Pfeil runter"), TEXT("Steuerkreuz rechts, runter") }, { TEXT("Inventar"), TEXT("Tab oder I"), TEXT("Ansicht") }, { TEXT("Handeln"), TEXT("E"), TEXT("Y") }, { TEXT("Ziel erfassen"), TEXT("Q oder mittlere Maustaste"), TEXT("Rechter Stick drücken") } };
			y0 = 260; for (const auto& z : Z) { Schreib(z[0], B / 2 - 560, y0, Schrift(false, 20), Hell); Schreib(z[1], B / 2 + 20, y0, Schrift(false, 20), FLinearColor(.80f, .58f, .30f)); Schreib(z[2], B / 2 + 360, y0, Schrift(false, 20), FLinearColor(.50f, .53f, .58f)); y0 += 42; } y0 += 30;
		}
		for (int32 i = 0; i < M->Punkte.Num(); ++i)
		{
			const bool bW = i == M->PausenWahl; const float y = y0 + i * 62; const FLinearColor F = bW ? FLinearColor(1, .76f, .44f) : FLinearColor(.44f, .46f, .50f); Flaechen.Add(FBox2D(FVector2D(B / 2 - 380, y - 6), FVector2D(B / 2 + 380, y + 50))); if (bW) { Kasten(B / 2 - 380, y - 6, 760, 54, FLinearColor(.25f, .10f, .03f, .28f)); Raute(B / 2 - 400, y + 21, 9, Glut); Raute(B / 2 + 400, y + 21, 9, Glut); }
			if (bWerte && !M->Punkte[i].Wert.IsEmpty()) { Schreib(M->Punkte[i].Text, B / 2 - 340, y, Schrift(true, 26, 90), F); Schreib(bW ? TEXT("‹  ") + M->Punkte[i].Wert + TEXT("  ›") : M->Punkte[i].Wert, B / 2 + 340, y, Schrift(true, 26, 60), F, 1); } else Schreib(M->Punkte[i].Text, B / 2, y, Schrift(true, 28, 110), F, .5f);
		}
	}
	return E;
}
