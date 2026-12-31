#include "WRInventarMenue.h"
#include "Engine/Texture2D.h"
#include "Fonts/CompositeFont.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "HAL/PlatformMisc.h"
#include "Misc/Paths.h"
#include "Rendering/DrawElements.h"
#include "Styling/CoreStyle.h"

// Farben (linear). Gold nur fuer Auswahl und Ueberschriften, Gruen und Rot nur fuer besser und schlechter
static const FLinearColor Hell(.80f, .77f, .69f), Matt(.40f, .385f, .345f), Leise(.20f, .19f, .17f), Gold(.60f, .46f, .24f), GoldHell(1.f, .83f, .52f), Glut(.30f, .075f, .018f), Besser(.20f, .60f, .20f), Schlechter(.80f, .13f, .08f);
static constexpr float RechtsX = 1190, RechtsB = 622, Oben = 168, Unten = 876; // Tafel mit den Einzelheiten
static constexpr float ZeileH = 88, PlatzG = 100, PlatzT = 118;
static const TCHAR* const SortName[] = { TEXT("Grundordnung"), TEXT("Name"), TEXT("Art"), TEXT("Gewicht"), TEXT("Angriffskraft"), TEXT("Zuletzt gefunden") };
static const TCHAR* const FilterName[] = { TEXT("Alle"), TEXT("Angelegt"), TEXT("Nicht angelegt") };
static const TCHAR* const VierName[] = { TEXT("Physisch"), TEXT("Magie"), TEXT("Feuer"), TEXT("Blitz") };
static const TCHAR* const Reiterbild[] = { TEXT("Z_Waffen"), TEXT("Z_Ruestung"), TEXT("Z_Schilde"), TEXT("Z_Talismane"), TEXT("Z_Verbrauch"), TEXT("Z_Werkstoffe"), TEXT("Z_Schluessel"), TEXT("Z_Zauber"), TEXT("Z_Module") };
static float Weich(float A, float B, float X) { return FMath::SmoothStep(A, B, X); }
static FString Punkt(int32 N) { FString T = FString::FromInt(N); for (int32 i = T.Len() - 3; i > 0; i -= 3) T.InsertAt(i, TEXT(".")); return T; }
static FString Komma(float W) { return FString::Printf(TEXT("%.1f"), W).Replace(TEXT("."), TEXT(",")); }
static bool Zwischen(EWRPlatz P, EWRPlatz A, EWRPlatz B) { return P >= A && P <= B; }

/** Lage jedes Platzes auf der Ausruestungsseite (linke obere Ecke) */
static FVector2f Ort(EWRPlatz P)
{
	const int32 i = int32(P); auto In = [i](EWRPlatz A) { return float(i - int32(A)); };
	if (P <= EWRPlatz::Rechts2) return { 112 + In(EWRPlatz::Rechts1) * PlatzT, 202 }; if (P <= EWRPlatz::Links2) return { 468 + In(EWRPlatz::Links1) * PlatzT, 202 };
	if (P <= EWRPlatz::Modul3) return { 112 + In(EWRPlatz::Modul1) * 132, 384 }; if (P <= EWRPlatz::Beine) return { 112 + In(EWRPlatz::Kopf) * PlatzT, 564 };
	if (P <= EWRPlatz::Talisman4) return { 640 + In(EWRPlatz::Talisman1) * PlatzT, 564 }; if (P <= EWRPlatz::Schnell5) return { 112 + In(EWRPlatz::Schnell1) * PlatzT, 750 };
	return { 824 + In(EWRPlatz::Zauber1) * PlatzT, 202 };
}
static const TCHAR* Schemen(EWRPlatz P) // verblasstes Zeichen im leeren Platz
{
	if (P <= EWRPlatz::Rechts2) return TEXT("Z_Waffen"); if (P <= EWRPlatz::Links2) return TEXT("Z_Schilde"); if (P <= EWRPlatz::Modul3) return TEXT("Z_Module"); if (P == EWRPlatz::Kopf) return TEXT("Z_Ruestung"); if (P == EWRPlatz::Brust) return TEXT("Z_Brust"); if (P == EWRPlatz::Haende) return TEXT("Z_Haende"); if (P == EWRPlatz::Beine) return TEXT("Z_Beine");
	if (P <= EWRPlatz::Talisman4) return TEXT("Z_Talismane"); if (P <= EWRPlatz::Schnell5) return TEXT("Z_Verbrauch"); return TEXT("Z_Zauber");
}

/** Zeichenhilfe fuer ein Bild. Jeder Strich bekommt seine eigene Ebene, sonst ordnet Slate nach Textur statt nach Reihenfolge. Koordinaten in 1080er Zeilen, X = 0 ist der linke Rand eines 16:9-Bildes in der Mitte. */
struct SWRInventar::FMaler
{
	const SWRInventar& I; const FGeometry& G; FSlateWindowElementList& L; int32 E; float S, Links, Breite, A = 1; float SX = 0; TSharedRef<FSlateFontMeasure> Mess;
	FMaler(const SWRInventar& I_, const FGeometry& G_, FSlateWindowElementList& L_, int32 E_) : I(I_), G(G_), L(L_), E(E_), S(G_.GetLocalSize().Y / 1080), Mess(FSlateApplication::Get().GetRenderer()->GetFontMeasureService()) { Breite = G.GetLocalSize().X / S; Links = (Breite - 1920) / 2; }
	FVector2f O(float X, float Y) const { return FVector2f((X + Links + SX) * S, Y * S); }
	void Bild(const FSlateBrush* B, float X, float Y, float b, float h, FLinearColor F = FLinearColor::White) { F.A *= A; if (!B || F.A < .003f || b <= 0) return; FSlateDrawElement::MakeBox(L, ++E, G.ToPaintGeometry(FVector2f(b * S, h * S), FSlateLayoutTransform(O(X, Y))), B, ESlateDrawEffect::None, F); }
	void Bild(const TCHAR* N, float X, float Y, float b, float h, FLinearColor F = FLinearColor::White) { Bild(I.Bild(N), X, Y, b, h, F); }
	void Kasten(float X, float Y, float b, float h, FLinearColor F) { Bild(FCoreStyle::Get().GetBrush("GenericWhiteBox"), X, Y, b, h, F); }
	/** Neunteiliges Bild; K ist die Groesse der Ecken gegenueber der Vorlage */
	void Rand(const TCHAR* N, float X, float Y, float b, float h, float K, FLinearColor F = FLinearColor::White) { F.A *= A; if (F.A < .003f) return; FSlateDrawElement::MakeBox(L, ++E, G.ToPaintGeometry(FVector2f(b / K, h / K), FSlateLayoutTransform(K * S, O(X, Y))), I.Bild(N), ESlateDrawEffect::None, F); }
	FSlateFontInfo Schrift(float Gr, bool bKursiv = false, int32 Sperr = 0) const { const auto& C = bKursiv && I.Kursiv ? I.Kursiv : I.Schrift; FSlateFontInfo F = C ? FSlateFontInfo(C, Gr * S) : FCoreStyle::GetDefaultFontStyle("Regular", Gr * S * .85f); F.LetterSpacing = Sperr; return F; }
	float Weite(const FString& T, const FSlateFontInfo& F) const { return Mess->Measure(T, F).X / S; }
	/** Aus: 0 linksbuendig, .5 mittig, 1 rechtsbuendig. Gibt die Breite zurueck */
	float Text(const FString& T, float X, float Y, const FSlateFontInfo& F, FLinearColor Fa, float Aus = 0)
	{
		Fa.A *= A; const FVector2f m = FVector2f(Mess->Measure(T, F)); const float b = m.X / S; if (Fa.A < .003f) return b; X -= b * Aus;
		FSlateDrawElement::MakeText(L, ++E, G.ToPaintGeometry(m, FSlateLayoutTransform(O(X + 1.5f, Y + 1.5f))), T, F, ESlateDrawEffect::None, FLinearColor(0, 0, 0, Fa.A * .85f)); FSlateDrawElement::MakeText(L, ++E, G.ToPaintGeometry(m, FSlateLayoutTransform(O(X, Y))), T, F, ESlateDrawEffect::None, Fa); return b;
	}
	/** Bricht um und gibt die Hoehe unter dem Text zurueck. Leerzeile im Text wird ein halber Absatz */
	float Absatz(const FString& T, float X, float Y, float b, const FSlateFontInfo& F, FLinearColor Fa, float Zeile, float Aus = 0)
	{
		TArray<FString> Teile; T.ParseIntoArray(Teile, TEXT("\n"), false);
		for (const FString& P : Teile)
		{
			if (P.IsEmpty()) { Y += Zeile * .55f; continue; } TArray<FString> W; P.ParseIntoArray(W, TEXT(" ")); FString Z;
			for (const FString& w : W) { const FString N = Z.IsEmpty() ? w : Z + TEXT(" ") + w; if (!Z.IsEmpty() && Weite(N, F) > b) { Text(Z, X, Y, F, Fa, Aus); Y += Zeile; Z = w; } else Z = N; } Text(Z, X, Y, F, Fa, Aus); Y += Zeile;
		}
		return Y;
	}
	FString Kuerze(FString T, float b, const FSlateFontInfo& F) const { if (Weite(T, F) <= b) return T; while (T.Len() > 2 && Weite(T + TEXT("…"), F) > b) T.LeftChopInline(1); return T.TrimEnd() + TEXT("…"); }
	void Kopf(const TCHAR* T, float X, float Y, float b) { Text(T, X, Y, Schrift(16.5f), FLinearColor(Gold.R * 1.25f, Gold.G * 1.25f, Gold.B * 1.25f)); Bild(TEXT("R_LinieLinks"), X, Y + 20, b, 12, FLinearColor(Gold.R, Gold.G, Gold.B, .8f)); }
	/** Beschriftung links, Wert rechts, darunter eine kaum sichtbare Linie */
	void Wert(const TCHAR* N, const FString& W, float X, float Y, float b, FLinearColor F = Hell, float Gr = 15.5f) { Text(N, X, Y, Schrift(Gr), FLinearColor(.56f, .54f, .485f)); Text(W, X + b, Y, Schrift(Gr), F, 1); Kasten(X, Y + 25, b, 1, FLinearColor(1, .9f, .7f, .045f)); }
	void Feld(float X, float Y, float b, float h, ETat T, int32 Nr = 0) { if (I.bOffen) I.Flaechen.Add({ FBox2D(FVector2D(X + Links, Y), FVector2D(X + Links + b, Y + h)), T, Nr }); }
	float Leuchte(int32 Nr, bool bAn) { float& W = I.Leuchten.FindOrAdd(Nr); W = FMath::FInterpTo(W, bAn ? 1.f : 0.f, I.Zeitschritt, bAn ? 22 : 11); return W; }
};

// ---------------------------------------------------------------- Aufbau
void SWRInventar::Construct(const FArguments& A)
{
	Wirt = A._Wirt; SetCanTick(false); SetVisibility(EVisibility::Collapsed);
	const FString F = FPlatformMisc::GetEnvironmentVariable(TEXT("WINDIR")) / TEXT("Fonts/"); auto Lade = [&F](std::initializer_list<const TCHAR*> N) -> TSharedPtr<const FCompositeFont> { for (const TCHAR* n : N) if (FPaths::FileExists(F + n)) return MakeShared<FStandaloneCompositeFont>(NAME_None, F + n, EFontHinting::Default, EFontLoadingPolicy::LazyLoad); return nullptr; };
	Schrift = Lade({ TEXT("GARA.TTF"), TEXT("pala.ttf"), TEXT("georgia.ttf") }); Kursiv = Lade({ TEXT("GARAIT.TTF"), TEXT("palai.ttf"), TEXT("georgiai.ttf") }); // Garamond hat nicht jeder PC, Palatino schon
	for (const FWRDing& D : WRKatalog::Alle()) Bild(D.Id.ToString()); // alle Bilder schon beim Laden holen, damit das Oeffnen nicht hakt
	for (const TCHAR* N : { TEXT("Prothese"), TEXT("Fassung"), TEXT("Schloss"), TEXT("Z_Brust"), TEXT("Z_Haende"), TEXT("Z_Beine"), TEXT("R_Tafel"), TEXT("R_Rahmen"), TEXT("R_Platz"), TEXT("R_Wahl"), TEXT("R_Strich"), TEXT("R_Linie"), TEXT("R_LinieLinks"), TEXT("R_Zeile"), TEXT("R_Grund"), TEXT("R_Taste"), TEXT("R_Knopf"), TEXT("R_Schein") }) Bild(N);
	for (const TCHAR* N : Reiterbild) Bild(N);
}
const FSlateBrush* SWRInventar::Bild(const FString& N) const
{
	if (const TSharedPtr<FBild>* B = Bilder.Find(N)) return (*B)->O.IsValid() ? &(*B)->B : nullptr;
	TSharedPtr<FBild> B = MakeShared<FBild>(); UTexture2D* T = LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("/Game/WR/Welt/Inventar/T_Inv_%s.T_Inv_%s"), *N, *N)); if (!T) UE_LOG(LogTemp, Error, TEXT("WR Inventarbild fehlt: %s"), *N);
	B->O.Reset(T); B->B.SetResourceObject(T); B->B.DrawAs = ESlateBrushDrawType::Image; if (T) B->B.ImageSize = FVector2D(T->GetSizeX(), T->GetSizeY());
	const float R = N == TEXT("R_Rahmen") ? 90 / 512.f : N == TEXT("R_Tafel") ? 64 / 1024.f : N == TEXT("R_Taste") ? 30 / 96.f : N == TEXT("R_Wahl") ? 60 / 256.f : 0; if (R > 0) { B->B.DrawAs = ESlateBrushDrawType::Box; B->B.Margin = FMargin(R); }
	Bilder.Add(N, B); return T ? &B->B : nullptr;
}

// ---------------------------------------------------------------- Bedienung
void SWRInventar::Oeffne() { bOffen = true; bAuswahl = bGross = false; BlattUhr = DetailUhr = 0; BlitzUhr = MeldungUhr = 9; Lage = Wirt.Lage(); SetVisibility(EVisibility::HitTestInvisible); Wirt.Klang(TEXT("Ok"), .5f); }
void SWRInventar::Schliesse() { if (!bOffen) return; bOffen = false; Wirt.Klang(TEXT("Ok"), .35f); }
void SWRInventar::ZeigeSeite(ESeite S) { if (S == Seite) return; Seite = S; bAuswahl = bGross = false; Wahl = 0; Rollweg = RollSoll = 0; BlattUhr = DetailUhr = 0; Wirt.Klang(TEXT("Ok"), .4f); }
FString SWRInventar::Zustand() const { return FString::Printf(TEXT("offen %d Seite %d Platz %s Auswahl %d Reiter %d Wahl %d Gegenstand %s Sortierung %d Filter %d Betrachten %d"), bOffen, int32(Seite), WRKatalog::PlatzName(Platz), bAuswahl, Reiter, Wahl, *Gewaehlt().ToString(), Sortiert, Gefiltert, bGross); }

bool SWRInventar::Gesperrt(EWRPlatz P, FString* W) const
{
	const FWRInventar& Inv = *Wirt.Inv();
	if (Zwischen(P, EWRPlatz::Modul1, EWRPlatz::Modul3) && !Inv.ModuleOffen()) { if (W) *W = TEXT("Am Unterarm ist nichts, das ein Modul halten könnte.\n\nDie Maiden im Ringhort sammelt Eisen. Sie sagt nicht, wofür."); return true; }
	if (Zwischen(P, EWRPlatz::Links1, EWRPlatz::Links2) && !Lage.bLinksFrei) { if (W) *W = TEXT("Die linke Hand blieb in der Kathedrale.\n\nWas sie trug, wartet im Gepäck."); return true; } return false;
}
TArray<FName> SWRInventar::Liste() const
{
	const FWRInventar& Inv = *Wirt.Inv(); TArray<FName> L; const bool bPlatz = Seite == ESeite::Ausruestung;
	for (const FWRDing& D : WRKatalog::Alle()) if (Inv.Finde(D.Id) && (bPlatz ? WRKatalog::Passt(Platz, D) : D.Art == EWRArt(Reiter))) { const bool bAn = Inv.Wo(D.Id) != EWRPlatz::Zahl; if (bPlatz || Gefiltert == 0 || (Gefiltert == 1) == bAn) L.Add(D.Id); }
	auto Nach = [&L](auto Mehr) { L.StableSort([&Mehr](const FName& A, const FName& B) { return Mehr(*WRKatalog::Finde(A), *WRKatalog::Finde(B)); }); };
	switch (Sortiert)
	{
	case 1: Nach([](const FWRDing& A, const FWRDing& B) { return FCString::Stricmp(A.Name, B.Name) < 0; }); break; case 2: Nach([](const FWRDing& A, const FWRDing& B) { return FCString::Stricmp(A.Typ, B.Typ) < 0; }); break; case 3: Nach([](const FWRDing& A, const FWRDing& B) { return A.Gewicht > B.Gewicht; }); break;
	case 4: Nach([&Inv](const FWRDing& A, const FWRDing& B) { return Inv.Angriff(A, Inv.StufeVon(A.Id)) > Inv.Angriff(B, Inv.StufeVon(B.Id)); }); break; case 5: Nach([&Inv](const FWRDing& A, const FWRDing& B) { return Inv.Finde(A.Id)->Nr > Inv.Finde(B.Id)->Nr; }); break; default: break;
	}
	return L;
}
FName SWRInventar::Gewaehlt() const
{
	if (Seite == ESeite::Werte) return NAME_None; if (Seite == ESeite::Ausruestung && !bAuswahl) return Gesperrt(Platz) ? NAME_None : Wirt.Inv()->Auf(Platz); const TArray<FName> L = Liste(); return L.IsValidIndex(Wahl) ? L[Wahl] : NAME_None;
}
void SWRInventar::Setze(int32& Z, int32 N) { if (Z == N) return; Z = N; Wirt.Klang(TEXT("Wahl"), .45f); }
EWRPlatz SWRInventar::Nachbar(EWRPlatz Von, int32 X, int32 Y) const
{
	const FVector2f V = Ort(Von); float Best = 1e9; EWRPlatz E = Von;
	for (int32 i = 0; i < int32(EWRPlatz::Zahl); ++i) { const FVector2f d = Ort(EWRPlatz(i)) - V; const float Vor = d.X * X + d.Y * Y, Quer = FMath::Abs(X ? d.Y : d.X); if (Vor < 20 || (X && Quer > 50)) continue; const float W = Vor + Quer * (Y ? .45f : 3); if (W < Best) { Best = W; E = EWRPlatz(i); } } return E;
}
const SWRInventar::FFlaeche* SWRInventar::UnterMaus() const
{
	const FVector2D M = FVector2D(Geo.AbsoluteToLocal(FSlateApplication::Get().GetCursorPos())) / FMath::Max(Mass, .01f); for (int32 i = Flaechen.Num() - 1; i >= 0; --i) if (Flaechen[i].B.IsInside(M)) return &Flaechen[i]; return nullptr;
}
void SWRInventar::Ok()
{
	FWRInventar& Inv = *Wirt.Inv();
	if (Seite == ESeite::Werte || bGross) return;
	if (Seite == ESeite::Ausruestung && !bAuswahl)
	{
		if (Gesperrt(Platz)) { Wirt.Klang(TEXT("Block1"), .25f); return; } const TArray<FName> L = Liste(); if (!L.Num()) { Sage(TEXT("Nichts im Gepäck passt hierher.")); return; }
		bAuswahl = true; Wahl = FMath::Max(0, L.IndexOfByKey(Inv.Auf(Platz))); Rollweg = RollSoll = 0; BlattUhr = DetailUhr = 0; Wirt.Klang(TEXT("Ok"), .5f); return;
	}
	const FName Id = Gewaehlt(); const FWRDing* D = WRKatalog::Finde(Id); if (!D) return;
	if (Seite == ESeite::Ausruestung) { if (Inv.Auf(Platz) == Id) Inv.LegeAb(Platz); else Inv.LegeAn(Platz, Id); bAuswahl = false; BlattUhr = DetailUhr = 0; Blitze(int32(Platz)); Wirt.Klang(TEXT("Block2"), .4f); Wirt.Geaendert(); return; }
	if (D->Art == EWRArt::Verbrauch) { if (Wirt.Benutze(Id)) Schliesse(); else Sage(TEXT("Das geht jetzt nicht.")); return; }
	if (!D->Tragbar()) { bGross = true; BlattUhr = 0; Wirt.Klang(TEXT("Ok"), .5f); return; }
	const EWRPlatz Wo = Inv.Wo(Id); if (Wo != EWRPlatz::Zahl) { Ablegen(); return; }
	const EWRPlatz P = Inv.PlatzFuer(*D, Lage.bLinksFrei); if (P == EWRPlatz::Zahl) { Sage(D->Art == EWRArt::Modul ? TEXT("Dafür fehlt dir die Armprothese.") : TEXT("Dafür fehlt dir die linke Hand.")); Wirt.Klang(TEXT("Block1"), .25f); return; }
	Inv.LegeAn(P, Id); Blitze(100 + Wahl); Sage(FString::Printf(TEXT("%s: %s"), WRKatalog::PlatzName(P), D->Name)); Wirt.Klang(TEXT("Block2"), .4f); Wirt.Geaendert();
}
void SWRInventar::Ablegen()
{
	FWRInventar& Inv = *Wirt.Inv(); if (Seite == ESeite::Werte || bGross) return; const FName Id = Gewaehlt(); if (Id.IsNone()) return; const FWRDing* D = WRKatalog::Finde(Id); EWRPlatz P = Inv.Wo(Id);
	if (P == EWRPlatz::Zahl) { if (D->Art != EWRArt::Verbrauch) return; P = Inv.PlatzFuer(*D, true); Inv.LegeAn(P, Id); Sage(FString::Printf(TEXT("%s: %s"), WRKatalog::PlatzName(P), D->Name)); } else { Inv.LegeAb(P); Sage(FString::Printf(TEXT("%s abgelegt"), D->Name)); }
	Blitze(Seite == ESeite::Ausruestung ? int32(Platz) : 100 + Wahl); Wirt.Klang(TEXT("Schwung1"), .3f); Wirt.Geaendert();
}
void SWRInventar::Tue(ETat T)
{
	switch (T)
	{
	case ETat::Ok: Ok(); break; case ETat::Ablegen: Ablegen(); break;
	case ETat::Zurueck: if (bGross) { bGross = false; BlattUhr = 0; Wirt.Klang(TEXT("Ok"), .35f); } else if (bAuswahl) { bAuswahl = false; BlattUhr = DetailUhr = 0; Wirt.Klang(TEXT("Ok"), .35f); } else Schliesse(); break;
	case ETat::Betrachten: if (bGross || !Gewaehlt().IsNone()) { bGross = !bGross; BlattUhr = 0; Wirt.Klang(TEXT("Ok"), .45f); } break;
	case ETat::Sortieren: if (!bGross && (Seite == ESeite::Inventar || bAuswahl)) { const FName Id = Gewaehlt(); Sortiert = (Sortiert + 1) % UE_ARRAY_COUNT(SortName); Wahl = FMath::Max(0, Liste().IndexOfByKey(Id)); BlattUhr = .1f; Wirt.Klang(TEXT("Wahl"), .5f); } break;
	case ETat::Filtern: if (!bGross && Seite == ESeite::Inventar) { Gefiltert = (Gefiltert + 1) % UE_ARRAY_COUNT(FilterName); Wahl = 0; BlattUhr = .1f; Wirt.Klang(TEXT("Wahl"), .5f); } break;
	case ETat::Wegwerfen:
	{
		if (!bGross) break; const FName Id = Gewaehlt(); const FWRDing* D = WRKatalog::Finde(Id); if (!D || Id == TEXT("Flasche") || D->bWichtig || (D->Art != EWRArt::Verbrauch && D->Art != EWRArt::Werkstoff)) break;
		if (WegUhr <= 0) { WegUhr = 3; Wirt.Klang(TEXT("Wahl"), .6f); break; } // beim zweiten Druck innerhalb von drei Sekunden
		WegUhr = 0; Wirt.Inv()->Nimm(Id); Sage(FString::Printf(TEXT("%s weggeworfen"), D->Name)); Wirt.Klang(TEXT("Schwung2"), .4f); Wirt.Geaendert(); if (!Wirt.Inv()->Zahl(Id)) { bGross = false; BlattUhr = 0; Wahl = FMath::Clamp(Wahl, 0, FMath::Max(0, Liste().Num() - 1)); } break;
	}
	default: break;
	}
}
void SWRInventar::Schritt(float D, const FWRInventarEingabe& E)
{
	Zeitschritt = D; Blende = FMath::FInterpConstantTo(Blende, bOffen ? 1.f : 0.f, D, bOffen ? 6.f : 8.f); if (!bOffen) { if (Blende <= 0) SetVisibility(EVisibility::Collapsed); return; }
	BlattUhr += D; DetailUhr += D; BlitzUhr += D; MeldungUhr += D; WegUhr = FMath::Max(0.f, WegUhr - D); Lage = Wirt.Lage(); if (Gesperrt(Platz)) bAuswahl = false; if (E.bZu) { Schliesse(); return; }
	if (E.Seite) ZeigeSeite(ESeite((int32(Seite) + E.Seite + int32(ESeite::Zahl)) % int32(ESeite::Zahl)));
	const bool bListe = Seite == ESeite::Inventar || bAuswahl; const int32 Runter = (E.bRunter ? 1 : 0) - (E.bHoch ? 1 : 0), Seitwaerts = (E.bRechts ? 1 : 0) - (E.bLinks ? 1 : 0); const int32 AltWahl = Wahl;
	auto Rolle = [&] { const int32 N = Liste().Num(); const float Fenster = Unten - 236, Max = FMath::Max(0.f, N * ZeileH - Fenster); if (Wahl != AltWahl) RollSoll = FMath::Clamp(RollSoll, (Wahl + 1) * ZeileH - Fenster + 20, Wahl * ZeileH - 20); RollSoll = FMath::Clamp(RollSoll - E.Rollen * ZeileH, 0.f, Max); };
	if (!bGross)
	{
		if (Seite == ESeite::Inventar) if (const int32 R = E.Reiter ? E.Reiter : Seitwaerts) { Setze(Reiter, (Reiter + R + int32(EWRArt::Zahl)) % int32(EWRArt::Zahl)); Wahl = 0; Rollweg = RollSoll = 0; BlattUhr = .08f; DetailUhr = 0; }
		if (bListe && Runter) { const int32 N = Liste().Num(); if (N) Setze(Wahl, (Wahl + Runter + N) % N); }
		if (Seite == ESeite::Ausruestung && !bAuswahl && (Runter || Seitwaerts)) { int32 P = int32(Platz); Setze(P, int32(Nachbar(Platz, Seitwaerts, Seitwaerts ? 0 : Runter))); Platz = EWRPlatz(P); }
		if (Seite == ESeite::Werte && Runter) Setze(WertWahl, (WertWahl + Runter + 7) % 7);
	}
	if (E.bMausBewegt || E.bKlick) if (const FFlaeche* F = UnterMaus())
	{
		const FFlaeche f = *F; bool bDa = false; // Zeigen waehlt aus, Klicken bestaetigt
		if (!bGross) { if (f.Tat == ETat::Platz) { int32 P = int32(Platz); Setze(P, f.Nr); Platz = EWRPlatz(P); bDa = true; } else if (f.Tat == ETat::Zeile) { Setze(Wahl, f.Nr); bDa = true; } else if (f.Tat == ETat::Wert) Setze(WertWahl, f.Nr); }
		if (E.bKlick) { if (bDa) Ok(); else if (f.Tat == ETat::Seite) ZeigeSeite(ESeite(f.Nr)); else if (f.Tat == ETat::Reiter && !bGross) { Setze(Reiter, f.Nr); Wahl = 0; Rollweg = RollSoll = 0; BlattUhr = .08f; DetailUhr = 0; } else Tue(f.Tat); if (!bOffen) return; }
	}
	if (E.bOk) Tue(ETat::Ok); else if (E.bAblegen) Tue(bGross ? ETat::Wegwerfen : ETat::Ablegen); else if (E.bWegwerfen) Tue(ETat::Wegwerfen); else if (E.bBetrachten) Tue(ETat::Betrachten); else if (E.bSortieren) Tue(ETat::Sortieren); else if (E.bFiltern) Tue(ETat::Filtern); else if (E.bZurueck) Tue(ETat::Zurueck);
	if (Seite == ESeite::Inventar || bAuswahl) { Wahl = FMath::Clamp(Wahl, 0, FMath::Max(0, Liste().Num() - 1)); Rolle(); } Rollweg = FMath::FInterpTo(Rollweg, RollSoll, D, 16);
	const FName Jetzt = Gewaehlt(); if (Jetzt != LetztesDetail) { LetztesDetail = Jetzt; DetailUhr = 0; WegUhr = 0; }
}

// ---------------------------------------------------------------- Zeichnen
int32 SWRInventar::OnPaint(const FPaintArgs&, const FGeometry& G, const FSlateRect&, FSlateWindowElementList& L, int32 E, const FWidgetStyle&, bool) const
{
	Flaechen.Reset(); if (Blende <= 0 || !Wirt.Inv()) return E; const float A = Weich(0, 1, Blende); FMaler M(*this, G, L, E); Geo = G; Mass = M.S;
	// Die Welt bleibt erkennbar, nur weicher und dunkler
	const FVector2f Gr(G.GetLocalSize()); const float Px = G.GetAccumulatedLayoutTransform().GetScale() * M.S; FSlateDrawElement::MakePostProcessBlur(L, E, G.ToPaintGeometry(), FVector4f(23, 5.5f * A * Px, Gr.X, Gr.Y), 2);
	M.A = A; M.Bild(TEXT("R_Grund"), -M.Links, 0, M.Breite, 1080);
	MaleRahmen(M); const float Blatt = Weich(0, .20f, BlattUhr); M.A = A * Blatt; M.SX = (1 - Blatt) * 10;
	if (bGross) MaleBetrachten(M, Gewaehlt()); else if (Seite == ESeite::Ausruestung) MaleAusruestung(M); else if (Seite == ESeite::Inventar) MaleInventar(M); else MaleWerte(M);
	M.A = A; M.SX = 0; MaleFuss(M); MaleTasten(M); return M.E + 1;
}

void SWRInventar::MaleRahmen(FMaler& M) const
{
	M.Rand(TEXT("R_Tafel"), 44, 30, 1832, 1020, .9f, FLinearColor(1.5f, 1.45f, 1.35f, .60f)); M.Rand(TEXT("R_Rahmen"), 50, 36, 1820, 1008, .82f);
	static const TCHAR* const N[] = { TEXT("Ausrüstung"), TEXT("Inventar"), TEXT("Werte") };
	for (int32 i = 0; i < 3; ++i)
	{
		const float X = 176 + i * 316, g = M.Leuchte(300 + i, i == int32(Seite)); M.Bild(TEXT("R_Strich"), X, 66, 300, 66, FLinearColor(.035f, .031f, .027f, .85f)); M.Bild(TEXT("R_Strich"), X - 6 * g, 64 - 2 * g, 312, 72, FLinearColor(Glut.R, Glut.G, Glut.B, .92f * g));
		M.Text(N[i], X + 142, 80, M.Schrift(23), FMath::Lerp(Matt * 1.25f, FLinearColor(1, .91f, .72f), g), .5f); M.Feld(X, 62, 300, 74, ETat::Seite, i);
	}
	auto Taste = [&](const TCHAR* T, float X) { M.Rand(TEXT("R_Taste"), X, 84, 44, 30, .34f); M.Text(T, X + 22, 88, M.Schrift(12.5f), Hell, .5f); }; if (Lage.bController) { Taste(TEXT("LT"), 122); Taste(TEXT("RT"), 1126); } else Taste(TEXT("Tab"), 122);
	M.Text(Punkt(Lage.Seelen), 1806, 78, M.Schrift(24), FLinearColor(.95f, .87f, .68f), 1); M.Text(TEXT("Aschenseelen"), 1640, 84, M.Schrift(16), Gold * 1.2f, 1); M.Bild(TEXT("R_Linie"), 100, 140, 1720, 14, FLinearColor(Gold.R, Gold.G, Gold.B, .75f));
}

void SWRInventar::MaleAusruestung(FMaler& M) const
{
	const FWRInventar& Inv = *Wirt.Inv();
	if (bAuswahl)
	{
		M.Kopf(WRKatalog::PlatzName(Platz), 112, 166, 600); M.Text(FString(TEXT("Ordnung: ")) + SortName[Sortiert], 1134, 168, M.Schrift(14), Matt, 1); MaleListe(M, 104, 206, 1040, Unten - 210, Liste()); MaleDetail(M, Gewaehlt(), Platz, TEXT("")); return;
	}
	M.Kopf(TEXT("Rechte Hand"), 112, 164, 240); M.Kopf(TEXT("Linke Hand"), 468, 164, 240); M.Kopf(TEXT("Zauber"), 824, 164, 240); M.Kopf(TEXT("Armprothese"), 112, 346, 420); M.Kopf(TEXT("Rüstung"), 112, 526, 440); M.Kopf(TEXT("Talismane"), 640, 526, 440); M.Kopf(TEXT("Schnellgegenstände"), 112, 712, 560);
	// Die Prothese selbst, daneben ihre Module. Eine feine Linie fuehrt vom gewaehlten Platz zu seiner Fassung.
	const bool bOffenP = Inv.ModuleOffen(); constexpr float AX = 552, AY = 344, AB = 580, AH = 232; M.Bild(TEXT("R_Schein"), AX - 40, AY - 40, AB + 80, AH + 60, FLinearColor(.0f, .0f, .0f, .55f));
	M.Bild(TEXT("Prothese"), AX, AY, AB, AH, bOffenP ? FLinearColor(.86f, .84f, .80f) : FLinearColor(.028f, .026f, .025f, .85f));
	if (!bOffenP) { M.Bild(TEXT("Schloss"), AX + AB / 2 - 30, AY + AH / 2 - 36, 60, 60, FLinearColor(.75f, .72f, .66f)); M.Text(TEXT("Noch fehlt der Arm, der sie trägt"), AX + AB / 2, AY + AH - 66, M.Schrift(15, true), Matt, .5f); }
	else for (int32 i = 0; i < 3; ++i) if (int32(Platz) == int32(EWRPlatz::Modul1) + i || !Inv.Auf(EWRPlatz(int32(EWRPlatz::Modul1) + i)).IsNone())
	{
		static const float FX[3] = { .329f, .491f, .597f }, FY[3] = { .553f, .541f, .531f }; const bool bW = int32(Platz) == int32(EWRPlatz::Modul1) + i; const float r = bW ? 56 + 4 * FMath::Sin(FPlatformTime::Seconds() * 3) : 40; M.Bild(TEXT("R_Schein"), AX + AB * FX[i] - r, AY + AH * FY[i] - r, 2 * r, 2 * r, FLinearColor(1, .42f, .08f, bW ? .75f : .35f));
	}
	for (int32 i = 0; i < int32(EWRPlatz::Zahl); ++i)
	{
		const EWRPlatz P = EWRPlatz(i); const FVector2f O = Ort(P); const bool bModul = Zwischen(P, EWRPlatz::Modul1, EWRPlatz::Modul3), bZu = Gesperrt(P); const float g = M.Leuchte(i, P == Platz), X = O.X, Y = O.Y, m = PlatzG / 2; const FWRDing* D = Inv.Ding(P);
		if (bModul)
		{
			M.Bild(TEXT("R_Schein"), X - 14, Y - 14, PlatzG + 28, PlatzG + 28, FLinearColor(0, 0, 0, .9f)); if (g > 0) M.Bild(TEXT("R_Schein"), X - 26, Y - 26, PlatzG + 52, PlatzG + 52, FLinearColor(1, .45f, .12f, .55f * g)); M.Bild(TEXT("Fassung"), X - 12, Y - 12, PlatzG + 24, PlatzG + 24, FMath::Lerp(FLinearColor(.62f, .60f, .56f), FLinearColor(1.5f, 1.3f, 1.0f), g) * (bZu ? .45f : 1.f) + FLinearColor(0, 0, 0, bZu ? .5f : 0));
		}
		else { M.Kasten(X + 3, Y + 3, PlatzG - 6, PlatzG - 6, FLinearColor(.010f, .009f, .008f, .55f)); M.Kasten(X + 3, Y + 3, PlatzG - 6, PlatzG - 6, FLinearColor(.16f, .13f, .09f, bZu ? .10f : .16f)); M.Bild(TEXT("R_Platz"), X, Y, PlatzG, PlatzG, FLinearColor(2.6f, 2.3f, 1.8f, bZu ? .55f : 1)); M.Rand(TEXT("R_Wahl"), X - 5, Y - 5, PlatzG + 10, PlatzG + 10, .5f, FLinearColor(1, 1, 1, g)); }
		const float r = m - (bModul ? 14 : 8) + 3 * g;
		if (bZu) M.Bild(TEXT("Schloss"), X + m - 19, Y + m - 21, 38, 38, FLinearColor(.50f, .48f, .44f, .9f));
		else if (D) { M.Bild(*D->Id.ToString(), X + m - r + 3, Y + m - r + 4, 2 * r, 2 * r, FLinearColor(0, 0, 0, .6f)); M.Bild(*D->Id.ToString(), X + m - r, Y + m - r, 2 * r, 2 * r); if (D->Hoechstens > 1) { M.Text(FString::FromInt(Inv.Zahl(D->Id)), X + PlatzG - 9, Y + PlatzG - 29, M.Schrift(15), Hell, 1); } }
		else M.Bild(Schemen(P), X + m - 28, Y + m - 28, 56, 56, FLinearColor(.34f, .32f, .28f, .20f));
		if (P == Inv.RechterPlatz() || (P == Inv.SchnellPlatz() && D)) { M.Bild(TEXT("R_Schein"), X + 5, Y + 5, 20, 20, FLinearColor(1, .60f, .20f)); } // dieses Stueck fuehrt er gerade
		if (BlitzNr == i && BlitzUhr < .5f) { const float t = BlitzUhr / .5f, q = PlatzG * (.9f + .8f * t); M.Bild(TEXT("R_Schein"), X + m - q, Y + m - q, 2 * q, 2 * q, FLinearColor(1, .62f, .22f, .75f * FMath::Square(1 - t))); }
		const FSlateFontInfo F = M.Schrift(12); const FString T = bZu ? FString(TEXT("Versiegelt")) : D ? FString(D->Name) : FString(TEXT("Leer")); M.Absatz(M.Weite(T, F) > 225 ? M.Kuerze(T, 220, F) : T, X + m, Y + PlatzG + (bModul ? 13 : 5), bModul ? 126 : 108, F, D && !bZu ? FMath::Lerp(FLinearColor(.50f, .48f, .43f), Hell, g) : Leise * 1.3f, 16, .5f); M.Feld(X - 6, Y - 6, PlatzG + 12, PlatzG + 12, ETat::Platz, i);
	}
	// Traglast neben den Schnellgegenstaenden
	const FWRWerte W = Inv.Werte(); constexpr float LX = 760, LY = 712, LB = 372; M.Kopf(TEXT("Traglast"), LX, LY, LB); const float a = W.Last / FMath::Max(1.f, W.LastMax); M.Kasten(LX, LY + 62, LB, 10, FLinearColor(0, 0, 0, .7f)); M.Kasten(LX, LY + 62, LB * FMath::Min(a, 1.f), 10, a <= .3f ? FLinearColor(.10f, .15f, .07f) : a <= .7f ? FLinearColor(.24f, .175f, .085f) : FLinearColor(.28f, .05f, .02f));
	for (const float t : { .3f, .7f }) M.Kasten(LX + LB * t, LY + 58, 1.5f, 18, FLinearColor(.8f, .7f, .5f, .55f)); M.Text(Komma(W.Last) + TEXT(" / ") + Komma(W.LastMax), LX, LY + 82, M.Schrift(16), Hell); M.Text(W.LastName(), LX + LB, LY + 82, M.Schrift(16), W.Ueberladen() ? Schlechter : Hell, 1);
	M.Text(a <= .3f ? TEXT("Ausdauer erholt sich schneller.") : a <= .7f ? TEXT("Ausdauer erholt sich wie gewohnt.") : a <= 1 ? TEXT("Ausdauer erholt sich langsamer.") : TEXT("Zu schwer: kaum Erholung, kein Rennen."), LX, LY + 112, M.Schrift(14.5f, true), Matt);
	FString Warum; const bool bZu = Gesperrt(Platz, &Warum); MaleDetail(M, bZu ? NAME_None : Inv.Auf(Platz), EWRPlatz::Zahl, bZu ? Warum : FString(TEXT("Dieser Platz ist leer.")));
}

void SWRInventar::MaleListe(FMaler& M, float X, float Y, float B, float H, const TArray<FName>& L) const
{
	const FWRInventar& Inv = *Wirt.Inv();
	if (!L.Num()) { const bool bZ = Reiter == int32(EWRArt::Zauber); M.Absatz(Gefiltert && Seite == ESeite::Inventar ? TEXT("Mit diesem Filter ist nichts zu sehen.") : bZ ? TEXT("Noch spricht keine Flamme zu dir.") : TEXT("Hier liegt nichts als Asche."), X + B / 2, Y + 210, B - 80, M.Schrift(19, true), Matt, 28, .5f); return; }
	const FVector2f a = M.O(X - 8, Y), b = M.O(X + B + 8, Y + H); M.L.PushClip(FSlateClippingZone(M.G.ToPaintGeometry(b - a, FSlateLayoutTransform(a))));
	for (int32 i = 0; i < L.Num(); ++i)
	{
		const float y = Y + i * ZeileH - Rollweg; if (y < Y - ZeileH || y > Y + H) continue; const FWRDing& D = *WRKatalog::Finde(L[i]); const float g = M.Leuchte(100 + i, i == Wahl); const EWRPlatz Wo = Inv.Wo(D.Id);
		M.Kasten(X, y + 2, B, ZeileH - 6, FLinearColor(.012f, .011f, .010f, .55f)); M.Bild(TEXT("R_Zeile"), X, y + 2, B, ZeileH - 6, FLinearColor(.50f, .27f, .09f, .62f * g)); M.Kasten(X, y + 2, 3, ZeileH - 6, FLinearColor(GoldHell.R, GoldHell.G, GoldHell.B, g)); M.Bild(TEXT("R_LinieLinks"), X, y + ZeileH - 11, B, 12, FLinearColor(Gold.R, Gold.G, Gold.B, .22f + .5f * g));
		M.Bild(TEXT("R_Platz"), X + 12, y + 5, 74, 74, FLinearColor(1.1f, 1.05f, 1)); M.Bild(*D.Id.ToString(), X + 16, y + 9, 66, 66); if (BlitzNr == 100 + i && BlitzUhr < .5f) { const float t = BlitzUhr / .5f; M.Bild(TEXT("R_Schein"), X - 20 - 40 * t, y - 30 - 40 * t, 140 + 80 * t, 140 + 80 * t, FLinearColor(1, .62f, .22f, .8f * FMath::Square(1 - t))); }
		const int32 St = Inv.StufeVon(D.Id); const float w = M.Text(FString(D.Name) + (St ? FString::Printf(TEXT(" +%d"), St) : TEXT("")), X + 104, y + 13, M.Schrift(19.5f), FMath::Lerp(FLinearColor(.58f, .555f, .49f), FLinearColor(1, .94f, .80f), g)); if (D.bWichtig) { M.Kasten(X + B - 5, y + 2, 5, ZeileH - 6, FLinearColor(1, .62f, .20f, .95f)); M.Bild(TEXT("R_Schein"), X + 98, y + 46, 20, 20, FLinearColor(1, .62f, .20f)); } M.Text(D.Typ, X + (D.bWichtig ? 122 : 104), y + 46, M.Schrift(14.5f), D.bWichtig ? FLinearColor(1, .66f, .28f) : Matt);
		if (Wo != EWRPlatz::Zahl) { M.Bild(TEXT("R_Schein"), X + 112 + w, y + 17, 20, 20, FLinearColor(1, .60f, .20f)); M.Text(WRKatalog::PlatzName(Wo), X + 136 + w, y + 18, M.Schrift(13.5f, true), Gold * 1.2f); }
		const float R = X + B - 24; if (D.Hoechstens > 1) M.Text(FString::FromInt(Inv.Zahl(D.Id)), R, y + 24, M.Schrift(22), Hell, 1); else if (D.IstWaffe()) { M.Text(FString::Printf(TEXT("Angriff %.0f"), Inv.Angriff(D, St)), R, y + 15, M.Schrift(16.5f), Hell, 1); M.Text(FString(TEXT("Gewicht ")) + Komma(D.Gewicht), R, y + 46, M.Schrift(14.5f), Matt, 1); } else if (D.Gewicht > 0) M.Text(FString(TEXT("Gewicht ")) + Komma(D.Gewicht), R, y + 28, M.Schrift(15), Matt, 1);
		const float o = FMath::Max(y, Y), u = FMath::Min(y + ZeileH, Y + H); if (u > o) M.Feld(X, o, B, u - o - 2, ETat::Zeile, i);
	}
	M.L.PopClip(); const float Ganz = L.Num() * ZeileH; if (Ganz > H) { M.Kasten(X + B + 6, Y, 3, H, FLinearColor(1, .9f, .7f, .06f)); M.Kasten(X + B + 5.5f, Y + H * Rollweg / Ganz, 4, H * H / Ganz, FLinearColor(Gold.R, Gold.G, Gold.B, .9f)); }
}

void SWRInventar::MaleInventar(FMaler& M) const
{
	for (int32 i = 0; i < int32(EWRArt::Zahl); ++i)
	{
		const float y = Oben + i * 78.f, g = M.Leuchte(200 + i, i == Reiter); M.Bild(TEXT("R_Zeile"), 96, y, 262, 70, FLinearColor(.50f, .27f, .09f, .60f * g)); M.Kasten(96, y, 3, 70, FLinearColor(GoldHell.R, GoldHell.G, GoldHell.B, g)); M.Bild(TEXT("R_LinieLinks"), 96, y + 66, 262, 12, FLinearColor(Gold.R, Gold.G, Gold.B, .30f));
		M.Bild(Reiterbild[i], 108, y + 8, 54, 54, FMath::Lerp(FLinearColor(.24f, .22f, .185f), FLinearColor(.95f, .80f, .54f), g)); M.Absatz(i == int32(EWRArt::Schluessel) ? TEXT("Schlüssel- gegenstände") : i == int32(EWRArt::Modul) ? TEXT("Prothesen- module") : WRKatalog::ArtName(EWRArt(i)), 178, y + (i == int32(EWRArt::Schluessel) || i == int32(EWRArt::Modul) ? 11 : 21), i == int32(EWRArt::Schluessel) || i == int32(EWRArt::Modul) ? 130 : 190, M.Schrift(17), FMath::Lerp(Matt * 1.15f, FLinearColor(1, .92f, .75f), g), 23); M.Feld(96, y, 262, 74, ETat::Reiter, i);
	}
	M.Kopf(WRKatalog::ArtName(EWRArt(Reiter)), 392, 166, 420); M.Text(FString(TEXT("Ordnung: ")) + SortName[Sortiert] + TEXT("     Zeige: ") + FilterName[Gefiltert], 1140, 168, M.Schrift(14), Matt, 1);
	MaleListe(M, 386, 206, 756, Unten - 210, Liste()); const FName Id = Gewaehlt(); const FWRDing* D = WRKatalog::Finde(Id); EWRPlatz V = EWRPlatz::Zahl; if (D && D->Tragbar() && D->Art != EWRArt::Verbrauch && Wirt.Inv()->Wo(Id) == EWRPlatz::Zahl) V = D->Art == EWRArt::Waffe ? Wirt.Inv()->RechterPlatz() : Wirt.Inv()->PlatzFuer(*D, Lage.bLinksFrei); if (Id.IsNone()) M.Rand(TEXT("R_Tafel"), RechtsX - 12, Oben - 10, RechtsB + 24, Unten - Oben + 20, .6f, FLinearColor(1, 1, 1, .8f)); else MaleDetail(M, Id, V, TEXT(""));
}

/** Rechte Tafel. Vergleich: der Platz, gegen dessen Inhalt verglichen wird, Zahl fuer keinen */
void SWRInventar::MaleDetail(FMaler& M, FName Id, EWRPlatz Vgl, const FString& Leer) const
{
	const FWRInventar& Inv = *Wirt.Inv(); const float X = RechtsX + 24, B = RechtsB - 48; float Y = Oben + 12; M.Rand(TEXT("R_Tafel"), RechtsX - 12, Oben - 10, RechtsB + 24, Unten - Oben + 20, .6f, FLinearColor(1.1f, 1.05f, 1, .86f)); const float Alt = M.A; M.A *= .25f + .75f * Weich(0, .16f, DetailUhr); const FWRDing* D = WRKatalog::Finde(Id);
	M.Bild(TEXT("R_Strich"), RechtsX, Y - 8, RechtsB, 60, FLinearColor(.0f, .0f, .0f, .75f));
	if (!D) { M.Text(WRKatalog::PlatzName(Platz), X, Y + 2, M.Schrift(24), Matt * 1.3f); M.Bild(Schemen(Platz), X + B / 2 - 90, Y + 130, 180, 180, FLinearColor(.34f, .32f, .28f, .16f)); M.Absatz(Leer, X + B / 2, Y + 350, B - 90, M.Schrift(18.5f, true), FLinearColor(.50f, .48f, .42f), 27, .5f); M.A = Alt; return; }
	const int32 St = Inv.StufeVon(Id); const FWRDing* V = Vgl == EWRPlatz::Zahl ? nullptr : Inv.Ding(Vgl); const bool bV = Vgl != EWRPlatz::Zahl && V != D; const int32 VSt = V ? Inv.StufeVon(V->Id) : 0;
	const FString Titel = FString(D->Name) + (St ? FString::Printf(TEXT(" +%d"), St) : TEXT("")); M.Text(M.Kuerze(Titel, B, M.Schrift(25)), X, Y, M.Schrift(25), FLinearColor(1, .93f, .78f)); Y += 60;
	constexpr float Bg = 176; const float BX = X + B - Bg; M.Bild(TEXT("R_Schein"), BX - 20, Y - 20, Bg + 40, Bg + 40, FLinearColor(.20f, .15f, .10f, .55f)); M.Bild(TEXT("R_Platz"), BX, Y, Bg, Bg, FLinearColor(.9f, .88f, .85f)); M.Rand(TEXT("R_Rahmen"), BX - 8, Y - 8, Bg + 16, Bg + 16, .40f, FLinearColor(1.2f, 1.2f, 1.2f)); const float r = Bg / 2 - 12 - 4 * (1 - Weich(0, .25f, DetailUhr)); M.Bild(*D->Id.ToString(), BX + Bg / 2 - r, Y + Bg / 2 - r, 2 * r, 2 * r);
	const float LB = B - Bg - 34; float y = Y; M.Text(D->Typ, X, y, M.Schrift(17), D->bWichtig ? FLinearColor(1, .66f, .28f) : Hell); y += 34; auto Farbe = [](float N, float A) { return N > A + .01f ? Besser * 1.2f : N < A - .01f ? Schlechter : Hell; };
	auto Zeile = [&](const TCHAR* N, const FString& W, FLinearColor F = Hell) { M.Wert(N, W, X, y, LB, F); y += 29; };
	if (D->Hoechstens > 1) Zeile(TEXT("Im Besitz"), FString::FromInt(Inv.Zahl(Id))); if (D->IstWaffe()) Zeile(TEXT("Verstärkung"), FString::Printf(TEXT("+%d"), St)); if (D->Gewicht > 0) Zeile(TEXT("Gewicht"), Komma(D->Gewicht), bV && V ? Farbe(V->Gewicht, D->Gewicht) : Hell); if (D->ManaKosten) Zeile(TEXT("Manakosten"), FString::FromInt(D->ManaKosten), FLinearColor(.28f, .48f, .95f));
	if (D->IstWaffe()) { Zeile(TEXT("Ausdauer je Hieb"), FString::Printf(TEXT("%.0f"), 18 * D->Aufwand), FLinearColor(.36f, .62f, .30f)); } if (D->Dauer[0]) Zeile(TEXT("Dauer"), D->Dauer); const EWRPlatz Wo = Inv.Wo(Id); if (Wo != EWRPlatz::Zahl) M.Text(FString(TEXT("Angelegt: ")) + WRKatalog::PlatzName(Wo), X, y + 4, M.Schrift(14.5f, true), Gold * 1.3f); else if (bV) M.Text(V ? FString(TEXT("Verglichen mit: ")) + V->Name : FString(TEXT("Verglichen mit leerem Platz")), X, y + 4, M.Schrift(14.5f, true), Matt);
	Y += Bg + 26; const float Sp = (B - 40) / 2, X2 = X + Sp + 40;
	if (D->IstWaffe())
	{
		M.Kopf(TEXT("Angriffskraft"), X, Y, Sp); M.Kopf(TEXT("Schutz beim Blocken"), X2, Y, Sp); y = Y + 36; const FWRVier G = Inv.Grund(*D, St), Z = Inv.Zuschlag(*D, St); const bool bArt = V && V->IstWaffe(); FWRVier VG, VZ; if (bArt) { VG = Inv.Grund(*V, VSt); VZ = Inv.Zuschlag(*V, VSt); }
		for (int32 i = 0; i < 4; ++i)
		{
			const float N = FMath::RoundToFloat(G.W[i]) + FMath::RoundToFloat(Z.W[i]), A = FMath::RoundToFloat(VG.W[i]) + FMath::RoundToFloat(VZ.W[i]); const FString Zu = FMath::RoundToInt(Z.W[i]) ? FString::Printf(TEXT("%.0f %s %.0f"), G.W[i], Z.W[i] < 0 ? TEXT("−") : TEXT("+"), FMath::Abs(Z.W[i])) : FString::Printf(TEXT("%.0f"), G.W[i]);
			M.Wert(VierName[i], Zu, X, y, Sp - (bV ? 48 : 0), bV ? Farbe(N, A) : Z.W[i] < 0 ? Schlechter : Hell); if (bV && FMath::Abs(N - A) > .5f) M.Text(FString::Printf(TEXT("%+.0f"), N - A), X + Sp, y, M.Schrift(14.5f), Farbe(N, A), 1);
			const float SA = bArt ? V->Schutz.W[i] : 0; M.Wert(VierName[i], Komma(D->Schutz.W[i]), X2, y, Sp, bV && bArt ? Farbe(D->Schutz.W[i], SA) : Hell); y += 28;
		}
		M.Wert(TEXT("Kritisch"), FString::Printf(TEXT("%.0f"), D->Kritisch), X, y, Sp - (bV ? 48 : 0)); M.Wert(TEXT("Standkraft"), FString::Printf(TEXT("%.0f"), D->Standkraft), X2, y, Sp, bV && bArt ? Farbe(D->Standkraft, V->Standkraft) : Hell); Y = y + 42;
		static const TCHAR* const Kz[] = { TEXT("Stä"), TEXT("Ges"), TEXT("Int"), TEXT("Gla"), TEXT("Ark") }; M.Kopf(TEXT("Skalierung"), X, Y, Sp); M.Kopf(TEXT("Voraussetzung"), X2, Y, Sp);
		for (int32 i = 0; i < 5; ++i) { const float x = X + i * Sp / 5, x2 = X2 + i * Sp / 5; const bool bK = Inv.Attribut(EWRAttribut(i + 2)) < D->Bedarf[i]; M.Text(Kz[i], x, Y + 34, M.Schrift(13), Matt); M.Text(D->Skala[i] ? FString::Chr(D->Skala[i]) : FString(TEXT("–")), x, Y + 52, M.Schrift(17), D->Skala[i] ? Hell : Leise); M.Text(Kz[i], x2, Y + 34, M.Schrift(13), Matt); M.Text(D->Bedarf[i] ? FString::FromInt(D->Bedarf[i]) : FString(TEXT("–")), x2, Y + 52, M.Schrift(17), !D->Bedarf[i] ? Leise : bK ? Schlechter : Hell); } Y += 92;
	}
	else if (D->Art == EWRArt::Ruestung)
	{
		const FWRWerte Ist = Inv.Werte(), Neu = bV ? Inv.WerteMit(Vgl, Id) : Ist; M.Kopf(TEXT("Schadensabwehr"), X, Y, Sp); M.Kopf(bV ? TEXT("Gesamt nach dem Anlegen") : TEXT("Gesamte Rüstung"), X2, Y, Sp); y = Y + 36; for (int32 i = 0; i < 4; ++i) { M.Wert(VierName[i], Komma(D->Schutz.W[i]) + TEXT(" %"), X, y, Sp, bV ? Farbe(D->Schutz.W[i], V ? V->Schutz.W[i] : 0) : Hell); M.Wert(VierName[i], Komma(Neu.Abwehr.W[i]) + TEXT(" %"), X2, y, Sp, Farbe(Neu.Abwehr.W[i], Ist.Abwehr.W[i])); y += 28; } Y = y + 20;
	}
	if (D->Wirkung[0]) { M.Kopf(D->Art == EWRArt::Werkstoff ? TEXT("Verwendung") : TEXT("Wirkung"), X, Y, B * .7f); Y = M.Absatz(D->Wirkung, X, Y + 38, B, M.Schrift(17), Hell, 25) + 16; }
	M.Bild(TEXT("R_Linie"), X, Y, B, 14, FLinearColor(Gold.R, Gold.G, Gold.B, .55f)); const bool bEng = Y > 640; M.Absatz(D->Text, X, Y + 20, B, M.Schrift(bEng ? 15.5f : 18, true), FLinearColor(.64f, .60f, .51f), bEng ? 22 : 27); M.A = Alt;
}

void SWRInventar::MaleBetrachten(FMaler& M, FName Id) const
{
	const FWRDing* D = WRKatalog::Finde(Id); if (!D) return; M.Kasten(76, 156, 1768, 734, FLinearColor(.004f, .0035f, .003f, .62f)); M.Bild(TEXT("R_Schein"), 160, 150, 820, 740, FLinearColor(.30f, .17f, .08f, .50f)); const float g = 560, X = 290, Y = 218 + 5 * FMath::Sin(FPlatformTime::Seconds() * 1.1); M.Bild(TEXT("R_Schein"), X + 60, 720, g - 120, 90, FLinearColor(0, 0, 0, .8f)); M.Bild(*D->Id.ToString(), X, Y, g, g);
	const float x = 1040, b = 720; float y = 230; M.Text(D->Name, x, y, M.Schrift(36), FLinearColor(1, .93f, .78f)); M.Text(D->Typ, x, y + 58, M.Schrift(18), Gold * 1.3f); M.Bild(TEXT("R_LinieLinks"), x, y + 92, b, 14, FLinearColor(Gold.R, Gold.G, Gold.B, .9f)); y = M.Absatz(D->Text, x, y + 130, b, M.Schrift(23, true), FLinearColor(.72f, .68f, .58f), 35); if (D->Wirkung[0]) { M.Kopf(TEXT("Wirkung"), x, y + 40, b * .6f); M.Absatz(D->Wirkung, x, y + 80, b, M.Schrift(19), Hell, 28); }
	if (WegUhr > 0) M.Text(TEXT("Noch einmal drücken, um es für immer wegzuwerfen"), x, 820, M.Schrift(18), Schlechter);
}

void SWRInventar::MaleWerte(FMaler& M) const
{
	const FWRInventar& Inv = *Wirt.Inv(); const FWRWerte W = Inv.Werte(); auto Tafel = [&](float X, float B) { M.Rand(TEXT("R_Tafel"), X - 12, Oben - 10, B + 24, Unten - Oben + 20, .6f, FLinearColor(1.1f, 1.05f, 1, .80f)); }; Tafel(104, 500); Tafel(640, 516); Tafel(RechtsX, RechtsB);
	M.Text(Lage.Name.IsEmpty() ? TEXT("Namenloser") : Lage.Name, 128, 180, M.Schrift(27), FLinearColor(1, .93f, .78f)); M.Text(FString::Printf(TEXT("Stufe %d"), W.Stufe), 580, 188, M.Schrift(20), Hell, 1); M.Kopf(TEXT("Attribute"), 128, 246, 400);
	for (int32 i = 0; i < 7; ++i) { const float y = 290 + i * 60.f, g = M.Leuchte(400 + i, i == WertWahl); M.Bild(TEXT("R_Zeile"), 116, y, 476, 52, FLinearColor(.50f, .27f, .09f, .60f * g)); M.Kasten(116, y, 3, 52, FLinearColor(GoldHell.R, GoldHell.G, GoldHell.B, g)); M.Text(WRKatalog::AttributName(EWRAttribut(i)), 136, y + 11, M.Schrift(20), FMath::Lerp(FLinearColor(.56f, .54f, .48f), FLinearColor(1, .94f, .8f), g)); M.Text(FString::FromInt(W.Attribute[i]), 576, y + 10, M.Schrift(21), Hell, 1); M.Bild(TEXT("R_LinieLinks"), 116, y + 47, 476, 12, FLinearColor(Gold.R, Gold.G, Gold.B, .28f)); M.Feld(116, y, 476, 58, ETat::Wert, i); }
	const float X = 664, B = 468; float y = 180; M.Kopf(TEXT("Körper"), X, y, B); y += 40; auto Zeile = [&](const TCHAR* N, const FString& T, FLinearColor F = Hell) { M.Wert(N, T, X, y, B, F, 17); y += 33; };
	Zeile(TEXT("Leben"), FString::Printf(TEXT("%s / %s"), *Punkt(FMath::RoundToInt(Lage.Leben)), *Punkt(FMath::RoundToInt(W.Leben))), FLinearColor(.85f, .22f, .16f)); Zeile(TEXT("Mana"), FString::Printf(TEXT("%.0f / %.0f"), Lage.Mana, W.Mana), FLinearColor(.30f, .50f, .98f)); Zeile(TEXT("Ausdauer"), FString::Printf(TEXT("%.0f"), W.Ausdauer), FLinearColor(.36f, .66f, .30f)); Zeile(TEXT("Traglast"), Komma(W.Last) + TEXT(" / ") + Komma(W.LastMax)); Zeile(TEXT("Beladung"), W.LastName(), W.Ueberladen() ? Schlechter : Hell); y += 18;
	M.Kopf(TEXT("Angriffskraft"), X, y, B); y += 40; Zeile(TEXT("Rechte Hand 1"), Inv.Ding(EWRPlatz::Rechts1) ? FString::Printf(TEXT("%.0f"), W.Angriff[0]) : TEXT("–")); Zeile(TEXT("Rechte Hand 2"), Inv.Ding(EWRPlatz::Rechts2) ? FString::Printf(TEXT("%.0f"), W.Angriff[1]) : TEXT("–")); y += 18;
	M.Kopf(TEXT("Schadensabwehr"), X, y, B); y += 40; for (int32 i = 0; i < 4; ++i) Zeile(VierName[i], Komma(W.Abwehr.W[i]) + TEXT(" %"));
	static const TCHAR* const T[] = { TEXT("Wie viel ein Körper erträgt, bevor er aufgibt.\n\nJeder Punkt erhöht das maximale Leben um 40."), TEXT("Der lange Atem der Wache, die nie abgelöst wurde.\n\nJeder Punkt erhöht die Ausdauer um 3 und die Traglast um 1,5."), TEXT("Rohe Kraft in Schulter und Griff.\n\nNötig für schwere Waffen. Erhöht den Schaden von allem, was mit Stärke skaliert."), TEXT("Die ruhige Hand, auch wenn nur eine geblieben ist.\n\nErhöht den Schaden schneller und leichter Klingen."), TEXT("Wissen, das andere lieber vergessen hätten.\n\nJeder Punkt erhöht das Mana um 6."), TEXT("Worte an jemanden, der nicht antwortet.\n\nStärkt Waffen und Wunder, die dem Glauben gehorchen."), TEXT("Das Gespür für Dinge, die keinen Namen haben.\n\nStärkt Waffen, die aus alten Schwüren geschmiedet sind.") };
	M.Text(WRKatalog::AttributName(EWRAttribut(WertWahl)), RechtsX + 24, 180, M.Schrift(27), FLinearColor(1, .93f, .78f)); M.Bild(TEXT("R_LinieLinks"), RechtsX + 24, 222, RechtsB - 48, 14, FLinearColor(Gold.R, Gold.G, Gold.B, .9f)); M.Absatz(T[WertWahl], RechtsX + 24, 256, RechtsB - 60, M.Schrift(21, true), FLinearColor(.70f, .66f, .56f), 32); M.Bild(TEXT("Z_Brust"), RechtsX + 151, 500, 320, 320, FLinearColor(.34f, .30f, .24f, .22f));
}

/** Streifen unten: der Zustand des Ritters. Beim Vergleichen zeigt er in Gruen und Rot, was sich aendern wuerde. */
void SWRInventar::MaleFuss(FMaler& M) const
{
	const FWRInventar& Inv = *Wirt.Inv(); const FWRWerte W = Inv.Werte(); FWRWerte N = W; bool bV = false; const FName Id = Gewaehlt(); const FWRDing* D = WRKatalog::Finde(Id);
	if (D && !bGross) { if (bAuswahl) { N = Inv.WerteMit(Platz, Inv.Auf(Platz) == Id ? NAME_None : Id); bV = true; } else if (Seite == ESeite::Inventar && D->Tragbar() && D->Art != EWRArt::Verbrauch && Inv.Wo(Id) == EWRPlatz::Zahl) { const EWRPlatz P = D->Art == EWRArt::Waffe ? Inv.RechterPlatz() : Inv.PlatzFuer(*D, Lage.bLinksFrei); if (P != EWRPlatz::Zahl) { N = Inv.WerteMit(P, Id); bV = true; } } }
	const float Y = 896, H = 84; auto Feld = [&](float X, float B) { M.Rand(TEXT("R_Tafel"), X, Y, B, H, .32f, FLinearColor(.8f, .78f, .74f, .9f)); }; Feld(96, 470); Feld(576, 380); Feld(966, 420); Feld(1396, 428);
	auto Balken = [&](float y, float Ist, float Max, float Neu, float B, FLinearColor F) { M.Kasten(116, y, B, 9, FLinearColor(0, 0, 0, .8f)); M.Kasten(116, y, B * FMath::Clamp(Ist / Max, 0.f, 1.f), 9, F); M.Kasten(116, y, B * FMath::Clamp(Ist / Max, 0.f, 1.f), 2, FLinearColor(F.R * 1.8f, F.G * 1.8f, F.B * 1.8f, .8f)); M.Text(FString::Printf(TEXT("%.0f / %.0f"), FMath::Min(Ist, Neu), Neu), 546, y - 7, M.Schrift(13.5f), Neu > Max + .5f ? Besser * 1.3f : Neu < Max - .5f ? Schlechter : Hell, 1); };
	Balken(Y + 17, Lage.Leben, W.Leben, N.Leben, 320, FLinearColor(.24f, .014f, .011f)); Balken(Y + 38, Lage.Mana, W.Mana, N.Mana, 250, FLinearColor(.022f, .062f, .25f)); Balken(Y + 59, FMath::Min(Lage.Ausdauer, W.Ausdauer), W.Ausdauer, N.Ausdauer, 280, FLinearColor(.036f, .13f, .034f));
	auto Wert = [&](const TCHAR* T, float X, float B, float y, const FString& Alt, const FString& Neu, int32 Besser_) { M.Text(T, X, y, M.Schrift(15.5f), Matt * 1.25f); if (bV && Besser_) { const FLinearColor F = Besser_ > 0 ? Besser * 1.3f : Schlechter; const float w = M.Text(Neu, X + B, y, M.Schrift(16), F, 1); M.Text(Alt + TEXT("  ›  "), X + B - w, y, M.Schrift(15), Matt, 1); } else M.Text(Alt, X + B, y, M.Schrift(16), Hell, 1); };
	auto Vgl = [](float A, float B) { return B > A + .05f ? 1 : B < A - .05f ? -1 : 0; }; const int32 r = Inv.Rechts ? 1 : 0; auto Rund = [](float x) { return FString::Printf(TEXT("%.0f"), x); };
	Wert(TEXT("Stufe"), 596, 340, Y + 13, FString::FromInt(W.Stufe), TEXT(""), 0); Wert(TEXT("Angriffskraft"), 596, 340, Y + 45, Rund(W.Angriff[r]), Rund(N.Angriff[r]), Vgl(W.Angriff[r], N.Angriff[r]));
	Wert(TEXT("Abwehr, physisch"), 986, 380, Y + 13, Komma(W.Abwehr.W[0]) + TEXT(" %"), Komma(N.Abwehr.W[0]) + TEXT(" %"), Vgl(W.Abwehr.W[0], N.Abwehr.W[0])); Wert(TEXT("Abwehr, Feuer"), 986, 380, Y + 45, Komma(W.Abwehr.W[2]) + TEXT(" %"), Komma(N.Abwehr.W[2]) + TEXT(" %"), Vgl(W.Abwehr.W[2], N.Abwehr.W[2]));
	Wert(TEXT("Traglast"), 1416, 388, Y + 13, Komma(W.Last) + TEXT(" / ") + Komma(W.LastMax), Komma(N.Last) + TEXT(" / ") + Komma(N.LastMax), Vgl(N.Last / N.LastMax * 100, W.Last / W.LastMax * 100)); Wert(TEXT("Beladung"), 1416, 388, Y + 45, W.LastName(), N.LastName(), FCString::Strcmp(W.LastName(), N.LastName()) ? Vgl(N.Last / N.LastMax, W.Last / W.LastMax - .001f) : 0);
}

void SWRInventar::MaleTasten(FMaler& M) const
{
	float X = 112; const float Y = 996; const bool bC = Lage.bController; const FName Id = Gewaehlt(); const FWRDing* D = WRKatalog::Finde(Id); const FWRInventar& Inv = *Wirt.Inv();
	auto Knopf = [&](const TCHAR* Pad, const TCHAR* Taste, const TCHAR* Was, ETat T)
	{
		const float x0 = X; const TCHAR* Z = bC ? Pad : Taste; const FSlateFontInfo F = M.Schrift(13); const bool bRund = bC && FCString::Strlen(Z) == 1; const FLinearColor Ff = Z[0] == 'A' ? FLinearColor(.20f, .55f, .16f) : Z[0] == 'B' ? FLinearColor(.70f, .12f, .09f) : Z[0] == 'X' ? FLinearColor(.12f, .28f, .80f) : FLinearColor(.75f, .56f, .08f);
		const float b = bRund ? 30 : FMath::Max(30.f, M.Weite(Z, F) + 18); if (bRund) M.Bild(TEXT("R_Knopf"), X, Y, 30, 30, Ff); else M.Rand(TEXT("R_Taste"), X, Y, b, 30, .32f); M.Text(Z, X + b / 2, Y + 5, F, Hell, .5f); X += b + 9; X += M.Text(Was, X, Y + 2, M.Schrift(16), FLinearColor(.58f, .56f, .50f)); if (T != ETat::Nichts) M.Feld(x0 - 6, Y - 6, X - x0 + 12, 42, T); X += 30;
	};
	if (bGross) { Knopf(TEXT("B"), TEXT("Esc"), TEXT("Zurück"), ETat::Zurueck); if (D && Id != TEXT("Flasche") && !D->bWichtig && (D->Art == EWRArt::Verbrauch || D->Art == EWRArt::Werkstoff)) Knopf(TEXT("X"), TEXT("Entf"), TEXT("Wegwerfen"), ETat::Wegwerfen); }
	else if (Seite == ESeite::Ausruestung)
	{
		if (bAuswahl) Knopf(TEXT("A"), TEXT("Enter"), Inv.Auf(Platz) == Id ? TEXT("Ablegen") : TEXT("Anlegen"), ETat::Ok); else if (!Gesperrt(Platz)) Knopf(TEXT("A"), TEXT("Enter"), TEXT("Auswählen"), ETat::Ok); Knopf(TEXT("B"), TEXT("Esc"), bAuswahl ? TEXT("Zurück") : TEXT("Schließen"), ETat::Zurueck); if (D && !bAuswahl) Knopf(TEXT("X"), TEXT("X"), TEXT("Ablegen"), ETat::Ablegen); if (D) Knopf(TEXT("Y"), TEXT("F"), TEXT("Betrachten"), ETat::Betrachten); if (bAuswahl) Knopf(TEXT("LS"), TEXT("R"), TEXT("Ordnen"), ETat::Sortieren);
	}
	else if (Seite == ESeite::Inventar)
	{
		if (D) Knopf(TEXT("A"), TEXT("Enter"), D->Art == EWRArt::Verbrauch ? TEXT("Benutzen") : !D->Tragbar() ? TEXT("Betrachten") : Inv.Wo(Id) != EWRPlatz::Zahl ? TEXT("Ablegen") : TEXT("Anlegen"), ETat::Ok); Knopf(TEXT("B"), TEXT("Esc"), TEXT("Schließen"), ETat::Zurueck); if (D && D->Art == EWRArt::Verbrauch) Knopf(TEXT("X"), TEXT("X"), Inv.Wo(Id) != EWRPlatz::Zahl ? TEXT("Aus dem Schnellzugriff") : TEXT("In den Schnellzugriff"), ETat::Ablegen); if (D && D->Tragbar()) Knopf(TEXT("Y"), TEXT("F"), TEXT("Betrachten"), ETat::Betrachten);
		Knopf(TEXT("LS"), TEXT("R"), TEXT("Ordnen"), ETat::Sortieren); Knopf(TEXT("RS"), TEXT("T"), TEXT("Filtern"), ETat::Filtern); Knopf(TEXT("LB RB"), TEXT("Q E"), TEXT("Reiter"), ETat::Nichts);
	}
	else Knopf(TEXT("B"), TEXT("Esc"), TEXT("Schließen"), ETat::Zurueck);
	Knopf(TEXT("LT RT"), TEXT("Tab"), TEXT("Seite wechseln"), ETat::Nichts);
	if (MeldungUhr < 2.6f) M.Text(Meldung, 1806, Y + 1, M.Schrift(17, true), FLinearColor(GoldHell.R, GoldHell.G, GoldHell.B, Weich(0, .15f, MeldungUhr) * (1 - Weich(2.1f, 2.6f, MeldungUhr))), 1);
}
