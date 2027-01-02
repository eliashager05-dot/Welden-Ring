#include "WRKampfmodus.h"
#include "WRAnzeige.h"
#include "WRDrache.h"
#include "WREffekte.h"
#include "WRLade.h"
#include "WRSpielstand.h"
#include "WRTon.h"
#include "WRVolk.h"
#include "PipelineStateCache.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/GameViewportClient.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/GameUserSettings.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"

DEFINE_LOG_CATEGORY_STATIC(LogWRK, Log, All);
static constexpr float H = 1 / 120.f; // fester Rechenschritt des Kampfes
static float Zf(float A, float B) { return FMath::FRandRange(A, B); }
static FVector Vorn(float G) { return FRotator(0, G, 0).Vector(); }
static float Winkel(const FVector& V) { return FMath::RadiansToDegrees(FMath::Atan2(V.Y, V.X)); }
static float Diff(float A, float B) { return FMath::FindDeltaAngleDegrees(A, B); }

// ---- Zahlen aus der Vorgabe ----
struct FHieb { EAkt A; float Schaden, Kosten, Haltung, Weiter, Weg; }; // Weiter: ab dann darf der naechste Hieb folgen, Weg: ab dann ausweichen
static const FHieb Leicht[3] = { { EAkt::R_Leicht1, 95, 18, 22, .41f, .40f }, { EAkt::R_Leicht2, 95, 18, 22, .40f, .39f }, { EAkt::R_Leicht3, 95, 18, 32, .58f, .54f } };
struct FAngriff { EAkt A; const TCHAR* Name; float Nah, Fern, Gewicht, Ruhe; int32 Phase; float Ideal; float Schaden[4]; float Kraft[4]; uint8 Parierbar; float Feuer; };
enum { AHieb, AVernichtung, ADreifach, AStoss, ASturm, ATritt, AWelle, ASprung, AAsche, AHinrichtung, AZahl };
static const FAngriff Angriffe[AZahl] = {
	{ EAkt::K_Hieb,        TEXT("Hieb"),          0, 430, 1.1f, 2,  1, 235, { 180 },                { 34 },             1, 0 },
	{ EAkt::K_Vernichtung, TEXT("Vernichtung"),   0, 420, .8f,  6,  1, 260, { 320 },                { 78 },             0, 0 },
	{ EAkt::K_Dreifach,    TEXT("Dreifach"),      0, 400, .9f,  8,  1, 235, { 120, 140, 220 },      { 24, 28, 55 },     3, 0 },
	{ EAkt::K_Stoss,       TEXT("Stoss"),       260, 640, 1.f,  5,  1, 250, { 210 },                { 40 },             1, 0 },
	{ EAkt::K_Sturm,       TEXT("Sturm"),       620, 2200, 1.4f, 9, 1, 230, { 250 },                { 50 },             1, 0 },
	{ EAkt::K_Tritt,       TEXT("Tritt"),         0, 235, .35f, 5,  1, 170, { 80 },                 { 95 },             0, 0 },
	{ EAkt::K_Welle,       TEXT("Flammenwelle"), 420, 1500, 1.2f, 9, 2, 400, { 240 },               { 45 },             0, 1 },
	{ EAkt::K_Sprung,      TEXT("Sprung"),      520, 1400, 1.1f, 12, 2, 0,  { 350 },                { 85 },             0, .4f },
	{ EAkt::K_Aschensturm, TEXT("Aschensturm"),   0, 700, .55f, 26, 2, 300, { 300 },                { 70 },             0, 1 },
	{ EAkt::K_Hinrichtung, TEXT("Hinrichtung"),   0, 420, .8f,  14, 2, 235, { 110, 120, 150, 230 }, { 24, 26, 32, 60 }, 7, .5f } };
static constexpr float RadS = 32, RadK = 66;
// ---- Ausweichen und Nachsetzen ----
// Der Dash ersetzt die Rolle: ein schneller Ruck in jede beliebige Richtung. Die Bewegung rechnet das Spiel, die Haltung mischt zwei von acht Clips.
static constexpr float RolleAb = .05f, RolleBis = .42f; // unverwundbar im Dash, genau wie frueher in der Rolle
static constexpr float RolleWeiter = .44f;              // ab hier darf der naechste Dash oder ein Hieb folgen
static constexpr float RolleKosten = 20, SchrittKosten = 12; // Schritt: Dash nach hinten bei losgelassenem Stick
static constexpr float RollePuffer = .35f;              // so frueh darf waehrend des Dashs schon gedrueckt werden
static constexpr float DashWeg = 430, DashZeit = .46f, DashEnde = .52f; // die Rolle trug ihn 350 cm weit
static constexpr float DashLenk = .07f;                 // so lange nach dem Druck darf der Stick die Richtung noch bestimmen
static constexpr float RolleNah = .70f;                 // Anteil des Wegs nah am anvisierten Gegner, ausser nach hinten
static float DashKurve(float T) { const float x = FMath::Clamp(T / DashZeit, 0.f, 1.f); return 1 - FMath::Pow(1 - x, 2.3f); } // sofort schnell, weich aus
static constexpr float SatzZiel = 185;                  // Abstand, aus dem ein Hieb sicher trifft
static constexpr float SatzNormal = 90, SatzNachRolle = 310; // Schritt zum anvisierten Koenig beim leichten Angriff
static constexpr float KomboAbstand = .72f;             // mindestens so viele Sekunden zwischen zwei Schlaegen einer Kombo

AWRKampfmodus::AWRKampfmodus() { PrimaryActorTick.bCanEverTick = true; DefaultPawnClass = nullptr; }

void AWRKampfmodus::InitGame(const FString& Karte, const FString& Opt, FString& F)
{
	Super::InitGame(Karte, Opt, F); Slot = UGameplayStatics::ParseOption(Opt, TEXT("Slot"));
}

void AWRKampfmodus::BeginPlay()
{
	Super::BeginPlay();
	if (FParse::Value(FCommandLine::Get(), TEXT("WRKampf="), TestOrdner)) { UWRSpielstand::bTest = true; FParse::Value(FCommandLine::Get(), TEXT("WRBot="), BotArt); if (BotArt.IsEmpty()) BotArt = TEXT("sieg"); FApp::SetUnfocusedVolumeMultiplier(1); int32 Saat = 7; FParse::Value(FCommandLine::Get(), TEXT("WRSaat="), Saat); FMath::RandInit(Saat); FMath::SRandInit(Saat); FParse::Value(FCommandLine::Get(), TEXT("WRMal="), TestMal); FParse::Value(FCommandLine::Get(), TEXT("WRNur="), TestNur); }
	FString Alt; if (FParse::Value(FCommandLine::Get(), TEXT("WRTest="), Alt)) UWRSpielstand::bTest = true;
	Einst = UWREinstellungen::Lade(); Stand = Slot.IsEmpty() ? nullptr : UWRSpielstand::Lade(Slot);
	if (!Stand) { Stand = Cast<UWRSpielstand>(UGameplayStatics::CreateSaveGameObject(UWRSpielstand::StaticClass())); Stand->Name = TEXT("Namenloser"); Stand->Inv.Bereite(false, false); Slot.Reset(); }
	if (!TestOrdner.IsEmpty()) { Einst->Musik = .25f; Einst->Klang = .3f; }

	FActorSpawnParameters SP; SP.ObjectFlags |= RF_Transient; UWorld* W = GetWorld();
	Welt = W->SpawnActor<AWRWelt>(SP); Welt->Baue();
	Fx = W->SpawnActor<AWREffekte>(SP); Fx->Baue(); Ton = W->SpawnActor<AWRTon>(SP); Ton->Baue();
	Ritter = W->SpawnActor<AWRFigur>(SP); Ritter->Baue(false); Koenig = W->SpawnActor<AWRFigur>(SP); Koenig->Baue(true); Drache = W->SpawnActor<AWRDrache>(SP); Drache->Baue(); Volk = W->SpawnActor<AWRVolk>(SP); Volk->Baue(); Volk->SetzeRabe(ERabe(FMath::Clamp(Stand->Rabe, 0, 2)));
	Kam = W->SpawnActor<ACameraActor>(SP); Kam->GetCameraComponent()->bConstrainAspectRatio = false; Kam->GetCameraComponent()->SetFieldOfView(Einst->Sichtfeld);

	APlayerController* P = W->GetFirstPlayerController(); UGameViewportClient* V = W->GetGameViewport();
	if (P) { P->bAutoManageActiveCameraTarget = false; P->SetViewTarget(Kam); P->SetShowMouseCursor(false); P->SetInputMode(FInputModeGameOnly()); }
	if (V) { V->bDisableWorldRendering = false; Anzeige = SNew(SWRAnzeige).Modus(this); V->AddViewportWidgetContent(Anzeige.ToSharedRef(), 10); FSlateApplication::Get().SetAllUserFocusToGameViewport(); }
	InventarBaue(); Abkling.SetNumZeroed(AZahl); Anwenden();
	NeuerVersuch(false);
}

/** Der Ritter erwacht im Ringhort: nach der Zwischenszene und bei jedem Spielstand, der den ersten Kampf hinter sich hat. */
void AWRKampfmodus::HubBeginn(bool bAmFeuer)
{
	bArena = false; NeuerVersuch(false); KZ = EKo::Fort; Koenig->SetActorHiddenInGame(true); Ort = WR::EOrt::Hub; Ritter->SetzeProthese(Stand->Inv.bProthese); Welt->bHub = true; Welt->Nebel(0, 0, 0); Ritter->SetzeHandAb(true); AusruestungAnwenden(true);
	S.P = S.Vorher = bAmFeuer ? WR::HubAltar + (WR::Hub - WR::HubAltar).GetSafeNormal2D() * 175 : WR::HubStart; if (bAmFeuer) S.Gier = S.GierVorher = KGier = Winkel(WR::HubAltar - S.P); S.Grund = Welt->Bodenhoehe(S.P, Ort); S.P.Z = S.Vorher.Z = S.Grund; SZ = ESp::Auf; KFokus = S.P + FVector(0, 0, 110); KNick = -4; Fx->AscheDichte = .8f; Fx->GlutDichte = .10f;
	Stand->bHandVerloren = true; Speichere(); Ortsname = TEXT("DER RINGHORT"); OrtUhr = -3.2f; Gehe(EAblauf::Hub);
}

void AWRKampfmodus::EndPlay(const EEndPlayReason::Type G)
{
	if (UGameViewportClient* V = GetWorld()->GetGameViewport(); V && Anzeige) { V->RemoveViewportWidgetContent(Anzeige.ToSharedRef()); if (Inventar) V->RemoveViewportWidgetContent(Inventar.ToSharedRef()); }
	Anzeige.Reset(); Inventar.Reset(); Super::EndPlay(G);
}
void AWRKampfmodus::Speichere() { if (!Slot.IsEmpty() && Stand) { Stand->Zuletzt = FDateTime::Now(); UGameplayStatics::SaveGameToSlot(Stand, Slot, 0); } }

void AWRKampfmodus::Anwenden()
{
	Ton->MusikLaut = Einst->Musik; Ton->KlangLaut = Einst->Klang; const int32 G = FMath::Clamp(Einst->Grafik, 0, 3);
	auto Var = [](const TCHAR* N, float V) { if (IConsoleVariable* C = IConsoleManager::Get().FindConsoleVariable(N)) C->Set(V, ECVF_SetByGameSetting); };
	Scalability::FQualityLevels Q; Q.SetFromSingleQualityLevel(G); Q.ResolutionQuality = G == 0 ? 50 : G == 1 ? 58 : G == 2 ? 62 : 77; Q.TextureQuality = FMath::Max(G, 1); Scalability::SetQualityLevels(Q);
	Var(TEXT("r.ScreenPercentage"), Q.ResolutionQuality); Var(TEXT("r.Lumen.TraceMeshSDFs"), G >= 3 ? 1 : 0); Var(TEXT("r.Shadow.Virtual.ResolutionLodBiasLocal"), G >= 2 ? .5f : 1.5f); Var(TEXT("r.VolumetricFog.GridPixelSize"), G >= 3 ? 8 : 16); Var(TEXT("r.MotionBlurQuality"), 0);
	Welt->SetzeGuete(G);
}

// ---------------------------------------------------------------- Ablauf
void AWRKampfmodus::Rede(float D)
{
	static const TCHAR* Zeilen[] = { TEXT("Vladek, gibt's die noch?"), TEXT("Nee, die sind alle tot."), TEXT("Och Mensch."), TEXT("Und Arnold auch, ne?"), TEXT("Arnold ist auch tot."), TEXT("Och Mensch.") };
	constexpr int32 Zahl = UE_ARRAY_COUNT(Zeilen); SatzUhr += D; if (SatzUhr > SatzDauer) Satz.Reset();
	if ((RedeIn -= D) > 0) return;
	RedeIn += 10; const int32 i = SatzNr < Zahl ? SatzNr : FMath::RandRange(0, Zahl - 1); ++SatzNr;
	Satz = Zeilen[i]; SatzUhr = 0; SatzDauer = Ton->Stimme(*FString::Printf(TEXT("Vladek%d"), i + 1), 1.5f); Protokoll(FString::Printf(TEXT("REDE %d: %s"), i + 1, *Satz));
}
void AWRKampfmodus::NeuerVersuch(bool bVorTor)
{
	RedeIn = 3; // welche Zeilen schon dran waren, bleibt ueber den Tod hinaus gemerkt
	auto Voll = [](FKoerper& X, float L, float Ha, const FVector& P, float G) { const int32 N = X.Schnitt + 1; X = FKoerper(); X.Schnitt = N; X.Leben = X.LebenMax = L; X.Haltung = X.HaltungMax = Ha; X.P = X.Vorher = P; X.Gier = X.GierVorher = G; X.Uebergang = 0; };
	Voll(S, Wert.Leben, 100, bVorTor ? WR::VorTor : WR::Start, 0); Voll(K, 4500, 300, WR::KoenigStart, 180);
	Ausdauer = AusdauerMax; Mana = ManaMax; KrautUhr = 0; Nimmt = NAME_None; SpurLeben = S.LebenMax; SpurKoenig = 4500; Flaschen = 3; Phase = 1; KoenigBalken = 0; bZiel = false; Wunsch = EWunsch::Nichts; Laden = HeilRest = Stopp = Beben = BlockGewicht = LaufTempo = KoenigTempo = 0; Zeitlupe = 1; bBlock = bRennt = bAufgeladen = false; TrefferRot = 0;
	KZ = EKo::Schlaf; Spiele(K, EAkt::K_Knien, 1, 0); Angriff = Letzter = Vorletzter = -1; for (float& A : Abkling) A = 0; Welle = FWelle(); Ring = FRing(); bWellen = bLandung = bSiegLohn = false; Glut = 1.3f; Koenig->SetActorHiddenInGame(false); Koenig->Zuruecksetzen(); Koenig->Zerfall(0); Koenig->SetzeGlut(Glut); Ritter->Zuruecksetzen(); Ritter->SetzeHandAb(false); Ritter->Neigung = FRotator::ZeroRotator; bRegie = bLiegend = bWurf = false; Welt->bHub = false; Welt->SetzeMauer(false); Ritter->SetzeProthese(false); Ritter->bSchwertGurt = false; BossBalken = RauchDecke = 0; BossNr = ZielNr = -1; Balkenliste.Reset(); Drache->SetActorHiddenInGame(true); for (int32 i = 0; i < 2; ++i) Welt->Wurfteil(i, FTransform::Identity, false);
	Fx->Leere(); Fx->GlutDichte = 0; Fx->AscheDichte = 1; Welt->TorZu = 0; Welt->AusgangAuf = 0; Welt->Wut = 0; Welt->Tag = 0; Welt->Nebel(0, 0, 1); Ort = WR::EOrt::Gruft; Ton->Dunkelfeuer = 0; Ton->Wind = 1; Ton->Musik(0, 3);
	if (bVorTor) { SZ = ESp::Frei; Spiele(S, EAkt::Keine); } else { SZ = ESp::Auf; Spiele(S, EAkt::R_Aufstehen, .8f, 0); }
	AusruestungAnwenden(true);
	KGier = 0; KNick = -7; KWeite = 420; Film = 0; KFokus = S.P + FVector(0, 0, 148); Hinweis.Reset(); Meldung.Reset();
	FPostProcessSettings& N = Welt->Nach->Settings; N.bOverride_ColorSaturation = true; N.ColorSaturation = FVector4(.93, .93, .93, 1);
	Schwarz = 1; Gehe(EAblauf::Einblenden); Ortsname = bVorTor ? FString() : FString(TEXT("DIE GRUFT DER VERGESSENEN")); OrtUhr = -1.2f;
}
void AWRKampfmodus::Gehe(EAblauf A) { Ablauf = A; AblaufUhr = 0; bUebersprungen = false; }

void AWRKampfmodus::AblaufSchritt(float D)
{
	AblaufUhr += D; OrtUhr += D; MeldungUhr += D; Hinweis.Reset(); const bool bWeiter = E.bHandeln || E.bOk || E.bAusweich;
	auto Film_ = [this](const FVector& O, const FVector& B, float W) { FilmOrt = O; FilmBlick = B; Film = W; };
	if (Ablauf != EAblauf::Verloren) Schwarz = FMath::Max(0.f, Schwarz - D * .7f);
	switch (Ablauf)
	{
	case EAblauf::Einblenden: if (AblaufUhr > .3f) Gehe(EAblauf::Gruft); break;
	case EAblauf::Gruft:
	{
		const float Tor = FMath::Clamp((S.P.X - 3300) / 1000, 0.f, 1.f); Welt->Nebel(Tor * .25f, 0, 1, S.P.Y, 130);
		if (SZ == ESp::Rast) { if (S.T > 1.2f && !MenueOffen()) FeuerMenue(); break; }
		if (SZ != ESp::Frei) break;
		if (S.P.X > WR::GruftX - 330 && FMath::Abs(S.P.Y) < 190)
		{
			Hinweis = bController ? TEXT("[Y] Nebelschleier durchschreiten") : TEXT("[E] Nebelschleier durchschreiten");
			if (E.bHandeln) { SZ = ESp::Nebel; S.P = S.Vorher = FVector(WR::GruftX - 92, 0, 0); S.Gier = S.GierVorher = 0; Spiele(S, EAkt::R_Nebel, 1, .3f); bZiel = false; Ton->Klang(TEXT("Nebel"), .9f); Ton->Musik(3, 2); Gehe(EAblauf::Nebel); }
		}
		else if (FVector::Dist2D(S.P, WR::Altar) < 190)
		{
			Hinweis = bController ? TEXT("[Y] Am Leuchtfeuer rasten") : TEXT("[E] Am Leuchtfeuer rasten");
			if (E.bHandeln) Rasten(WR::Altar);
		}
		break;
	}
	case EAblauf::Nebel:
	{
		if (Versuche > 0) { if (AblaufUhr > .4f) Hinweis = TEXT("[E] Überspringen"); if (bWeiter && !bUebersprungen && AblaufUhr > .4f && AblaufUhr < 2.2f) { bUebersprungen = true; S.T = FMath::Max(S.T, 2.f); AblaufUhr = FMath::Max(AblaufUhr, 2.f); } }
		const float T = AblaufUhr, An = FMath::SmoothStep(.55f, 1.15f, T); Welt->Nebel(An * (1 - FMath::SmoothStep(2.2f, 3.2f, T)) * 1.0f + .2f, FMath::SmoothStep(1.2f, 2.6f, T) * .42f, 1, 0, 132);
		if (S.T >= AWRFigur::Clip(EAkt::R_Nebel).Dauer - .02f && S.Akt == EAkt::R_Nebel) { Spiele(S, EAkt::Keine, 1, .25f); }
		if (S.Akt == EAkt::Keine) { S.P.X += 190 * D; S.Gang += 190 * D / (AWRFigur::Clip(EAkt::R_Geh0).Schritt * 1.02f); LaufTempo = 190; LaufWinkel = 0; }
		const float A = FMath::SmoothStep(0.f, 1.2f, T), B_ = FMath::SmoothStep(2.3f, 3.4f, T); const FVector Sch = S.P + FVector(0, 0, 150);
		const FVector O1 = Sch + FVector(-270, 95, 22), O2(WR::GruftX - 50, 40, 158), O3(WR::SaalX + 250, 260, 210);
		if (T < 3.0f) Film_(FMath::Lerp(O1, O2, FMath::SmoothStep(1.4f, 3.0f, T)), Sch + FVector(120, -10, -12), A); else { Film = 1; FilmOrt = O3; FilmBlick = FVector(WR::SaalX + 10, 0, 150); }
		Schwarz = 0; Weissblende_ = FMath::SmoothStep(2.45f, 3.0f, T) * (1 - FMath::SmoothStep(3.1f, 3.9f, T));
		if (T > 2.9f && Ort != WR::EOrt::Saal) { Ort = WR::EOrt::Saal; S.P.X = S.Vorher.X = WR::SaalX + 25; }
		if (T > 4.2f)
		{
			Spiele(S, EAkt::Keine, 1, .3f); SZ = ESp::Film; Ton->Klang(TEXT("Tor"), .9f); ++Versuche; ++Stand->Versuche; Speichere(); Weissblende_ = 0; Gehe(EAblauf::Auftritt); Ortsname = TEXT("KATHEDRALE DES GEBROCHENEN EIDS"); OrtUhr = -.4f;
		}
		break;
	}
	case EAblauf::Auftritt:
	{
		const bool bKurz = Versuche > 1; const float T = AblaufUhr; LaufTempo = 0;
		Welt->TorZu = FMath::SmoothStep(0.f, 1.9f, T); Welt->Nebel(0, .42f, 1 - FMath::SmoothStep(.8f, 1.8f, T)); if (T - D < 1.8f && T >= 1.8f) { Wackel(.45f); Fx->Staub(FVector(WR::SaalX + 30, 0, 10), 24, 160, 60); }
		if (KZ == EKo::Schlaf && T > (bKurz ? .3f : 1.5f)) { KZ = EKo::Erwacht; Spiele(K, EAkt::K_Erwachen, 1, .3f, bKurz ? 1.7f : 0); Ton->Klang(TEXT("Erwachen"), .9f); Ton->Musik(1, 2.5f); }
		if (!bKurz && T < 6.2f) { const float A = FMath::SmoothStep(1.0f, 5.8f, T); if (T > 1.3f) Film_(K.P + FMath::Lerp(FVector(-760, -330, 95), FVector(-470, 210, 210), A), K.P + FVector(0, 0, FMath::Lerp(170.f, 265.f, A)), 1); else Film = 1; } else Film = FMath::Max(0.f, Film - D * 1.6f);
		if (!bKurz && bWeiter && T > 1.6f && T < 5.f) AblaufUhr = 6.2f;
		if (KZ == EKo::Erwacht) KoenigBalken = FMath::Min(1.f, KoenigBalken + D * .7f);
		if (T > (bKurz ? .6f : 6.2f)) { if (SZ == ESp::Film) { SZ = ESp::Frei; bZiel = true; Hinweis.Reset(); } if (T > (bKurz ? 1.9f : 6.9f)) { Film = 0; Gehe(EAblauf::Kampf); if (Versuche == 1) { Meldung = bController ? TEXT("Rechter Stick fasst den König ins Auge") : TEXT("Q fasst den König ins Auge, Leertaste weicht aus, F pariert"); MeldungUhr = 0; } } }
		break;
	}
	case EAblauf::Kampf: Rede(D); Film = FMath::Max(0.f, Film - D * 2.5f); KoenigBalken = FMath::Min(1.f, KoenigBalken + D); if (KZ == EKo::Kritisch) { const FVector M = (S.P + K.P) * .5, Q = FRotator(0, S.Gier + 90, 0).Vector(); Film_(M + Q * 330 - Vorn(S.Gier) * 130 + FVector(0, 0, 150), M + FVector(0, 0, 135), FMath::Min(1.f, Film + D * 6)); } break;
	case EAblauf::Verloren:
	{
		const float T = AblaufUhr; Zeitlupe = T < 1.5f ? .35f : 1; FPostProcessSettings& N = Welt->Nach->Settings; const float G = FMath::Lerp(.93f, .12f, FMath::SmoothStep(.2f, 2.2f, T)); N.ColorSaturation = FVector4(G, G, G, 1);
		Film_(S.P - Vorn(KGier) * (330 + T * 38) + FVector(0, 0, 210 + T * 45), S.P + FVector(0, 0, 40), FMath::SmoothStep(.0f, 1.8f, T)); Schwarz = FMath::SmoothStep(3.f, 3.9f, T);
		if (T > 4.1f) { if (Ort == WR::EOrt::Mauer) MauerWieder(); else RegieBeginn(true); }
		break;
	}
	case EAblauf::Sieg:
	{
		// Vladek faellt, der Eid bricht. Doch gerade der gebrochene Eid laesst ihn nicht sterben: er steht wieder auf.
		constexpr float Auf = 12.2f; const float T = AblaufUhr; Zeitlupe = T < 1.2f ? .3f : 1; const float A = FMath::SmoothStep(.5f, 5.f, T), Ho = FMath::SmoothStep(Auf + .6f, Auf + 3.6f, T); const float Wi = Winkel(S.P - K.P);
		Film_(K.P + FRotator(0, Wi + FMath::Lerp(62.f, 98.f, A) - 60 * Ho, 0).RotateVector(FVector(470 + 90 * Ho, 0, 150 - 50 * Ho)), K.P + FVector(0, 0, 150 - 50 * A + 130 * Ho), FMath::SmoothStep(.0f, 1.2f, T));
		Glut = T < Auf ? FMath::Lerp(9.f, .6f, FMath::SmoothStep(2.f, 5.f, T)) : FMath::Lerp(.6f, 14.f, Ho); Koenig->SetzeGlut(Glut); LebtAscheUhr += D; if (T > 2.4f && T < 5.f) while (LebtAscheUhr > .03f) { LebtAscheUhr -= .03f; Fx->Asche(Koenig->Knochen(FMath::RandBool() ? TEXT("spine_05") : TEXT("pelvis")) + FMath::VRand() * 55, 20, 2); }
		if (T - D < 2.6f && T >= 2.6f) Ton->Klang(TEXT("Zerfall"), .7f); if (T - D < 5.2f && T >= 5.2f) Ton->Musik(4);
		if (T > 7.4f && !bSiegLohn) { bSiegLohn = true; Stand->bKoenigBesiegt = true; Stand->Aschenseelen += 5000; ++Stand->Siege; Stand->bKrone = Stand->bGrossschwert = true; Stand->Inv.Bereite(true, true); Speichere(); }
		if (T - D < Auf && T >= Auf) { SZ = ESp::Film; Spiele(S, EAkt::Keine, 1, .3f); LaufTempo = 0; Spiele(K, EAkt::K_Erwachen, 1, .5f); Ton->Musik(3, 1); Ton->Klang(TEXT("Erwachen"), 1, .85f); Meldung = TEXT("Der Eid ist gebrochen. Darum darf Vladek nicht sterben."); MeldungUhr = 0; }
		if (T > Auf) { Welt->Wut = Ho; Beben = FMath::Max(Beben, .22f * Ho); if (FMath::FRand() < .6f) Fx->Glut(K.P + FMath::VRand() * 160, 20, 2, 240); } else Welt->Wut = FMath::Max(0.f, Welt->Wut - D * .2f);
		Ton->Dunkelfeuer = Welt->Wut; Fx->GlutDichte = Welt->Wut * .6f; if (T > Auf + 3.4f) Schwarz = FMath::SmoothStep(Auf + 3.4f, Auf + 4.1f, T); if (T > Auf + 4.2f) RegieBeginn(false);
		break;
	}
	case EAblauf::Schlag: case EAblauf::Hof: case EAblauf::Flug: RegieSchritt(D); break;
	case EAblauf::Medaillon: MedaillonSchritt(D); break;
	case EAblauf::Blendung: case EAblauf::Traumwach: case EAblauf::Traum: TraumAblauf(D); break;
	case EAblauf::Beten: case EAblauf::Reise: case EAblauf::Erwachen: case EAblauf::Mauer: MauerAblauf(D); break;
	case EAblauf::Hub:
	{
		const float T = AblaufUhr; Schwarz = 1 - FMath::SmoothStep(.6f, 3.f, T); if (T < 6.5f) Film_(WR::Hub + FMath::Lerp(FVector(-2150, 420, 760), FVector(-1840, 120, 260), FMath::SmoothStep(.5f, 6.f, T)), WR::Hub + FVector(-400, 0, FMath::Lerp(420.f, 170.f, FMath::SmoothStep(1.f, 6.f, T))), 1 - FMath::SmoothStep(4.2f, 6.4f, T)); else Film = 0;
		if (SZ == ESp::Auf && S.Akt == EAkt::R_Aufstehen) S.Rate = T < 2.2f ? .0f : .6f;
		if (SZ == ESp::Rast) { if (S.T > 1.2f && !MenueOffen()) FeuerMenue(); break; }
		if (SZ != ESp::Frei) break;
		const int32 Rs = RingsteinNah(); // steht er zwischen Feuer und Stein, gilt das, wohin er schaut
		auto Weg = [this](const FVector& O) { return FMath::Abs(FMath::FindDeltaAngleDegrees(S.Gier, Winkel(O - S.P))); };
		if (FVector::Dist2D(S.P, WR::HubAltar) < (Rs < 0 ? 190 : 230) && (Rs < 0 || Weg(WR::HubAltar) <= Weg(WR::Ringsteine[Rs].Ort()))) { Hinweis = bController ? TEXT("[Y] Am Leuchtfeuer rasten") : TEXT("[E] Am Leuchtfeuer rasten"); if (E.bHandeln) Rasten(WR::HubAltar); }
		else if (FVector::Dist2D(S.P, WR::HubStein) < 250 && !Stand->bMaiden) Hinweis = TEXT("Der Stein bleibt kalt. In der Halle wartet jemand auf dich.");
		else if (FVector::Dist2D(S.P, WR::HubStein) < 250) { Hinweis = bController ? TEXT("[Y] Am Reisestein beten") : TEXT("[E] Am Reisestein beten"); if (E.bHandeln) BetenBeginn(false); }
		else if (Ringhort()) {}
		else if (Rs >= 0)
		{
			const bool bVladek = Rs == WR::SteinVladek; if (!Stand->bMaiden && !bVladek) { Hinweis = TEXT("Der Stein bleibt kalt. In der Halle wartet jemand auf dich."); break; }
			Hinweis = FString(bController ? TEXT("[Y] ") : TEXT("[E] ")) + (!bVladek ? TEXT("Am Ringstein reisen") : Stand->bMaiden ? TEXT("Am Ringstein reisen oder erneut vor Vladek treten") : TEXT("In der Erinnerung erneut vor Vladek treten"));
			if (E.bHandeln) { if (Stand->bMaiden) RingsteinMenue(Rs); else Erinnerung(); }
		}
		break;
	}
	}
	if (Welt->Wut < 1 && Phase == 2 && KZ != EKo::Tod && Ablauf == EAblauf::Kampf) Welt->Wut = FMath::Min(1.f, Welt->Wut + D * .28f);
}

void AWRKampfmodus::Rasten(const FVector& Altar)
{
	SZ = ESp::Rast; S.Gier = Winkel(Altar - S.P); Spiele(S, EAkt::R_Rast, 1, .25f); S.Leben = S.LebenMax; Ausdauer = AusdauerMax; Mana = ManaMax; Flaschen = 3; Ton->Klang(TEXT("Rast"), .8f); Fx->Glut(Altar + FVector(0, 0, 80), 30, 60, 160); Meldung = TEXT("Asche bewahrt deinen Weg. Leben und Flaschen sind erneuert."); MeldungUhr = 0; ++Stand->Rasten; for (int32 i = 0; i < UE_ARRAY_COUNT(WR::MauerAltar); ++i) if (Altar == WR::MauerAltar[i]) Stand->LetztesFeuer = 2 + i; if (Altar == WR::HubAltar) Stand->LetztesFeuer = 1; Stand->Feuer |= 1 << (Altar == WR::Altar ? 5 : Stand->LetztesFeuer); Speichere();
}

// ---------------------------------------------------------------- Zwischenszene
// Eine Uhr laeuft durch alle drei Abschnitte. Zeiten in Sekunden seit dem Anfang.
namespace RG
{
	constexpr float HiebAb = 1.1f, Treffer = 2.03f, WurfAb = 2.22f, WurfDauer = 1.5f, Draussen = 3.0f, Landung = WurfAb + WurfDauer, Heran = 4.9f, Nah = 8.3f, Griff = 10.5f, Weg = 11.0f, Dunkel = 16.6f, Ende = 17.8f;
	const FVector Hier(7830, 0, 0), Beute(9985, 0, 60); // wo der Hieb trifft, wo der Koerper im Hof liegt
	static FInterpCurveVector Bahn()
	{
		FInterpCurveVector C; for (const auto& [t, P] : { TPair<float, FVector>(-3.4f, FVector(10900, -8600, 4100)), { -1.7f, FVector(10300, -3800, 1650) }, { -.6f, FVector(10010, -1250, 600) }, { 0.f, Beute + FVector(0, -75, 262) }, { .8f, FVector(9990, 1450, 660) }, { 2.f, FVector(10600, 4200, 1500) }, { 4.f, FVector(15000, 8200, 2900) }, { 7.5f, FVector(28500, 9300, 4500) } }) { const int32 i = C.AddPoint(t, P); C.Points[i].InterpMode = CIM_CurveAuto; } C.AutoSetTangents(); return C;
	}
}
void AWRKampfmodus::RegieBeginn(bool bVerl)
{
	bRegie = true; bLiegend = bWurf = false; RegieUhr = 0; bZiel = false; Stopp = Beben = 0; Zeitlupe = 1; Schwarz = 1; Ort = WR::EOrt::Saal; Wunsch = EWunsch::Nichts; Hinweis.Reset(); Meldung.Reset(); BlockGewicht = LaufTempo = KoenigTempo = 0; KLauf = FVector2D(1, 0);
	Fx->Leere(); Fx->GlutDichte = .5f; Welt->TorZu = 1; Welt->AusgangAuf = 0; Welt->Tag = 0; Welt->Wut = .6f; Welt->Nebel(0, 0, 0); FPostProcessSettings& N = Welt->Nach->Settings; N.ColorSaturation = FVector4(.93, .93, .93, 1); Ton->Musik(2, .8f); Ton->Dunkelfeuer = .5f;
	RegieP = RG::Hier; S.Gier = S.GierVorher = 180; S.V = FVector::ZeroVector; SZ = ESp::Film; if (bVerl) Spiele(S, EAkt::R_Aufstehen, 1.15f, 0); else Spiele(S, EAkt::Keine, 1, 0); Ritter->Zuruecksetzen(); Ritter->SetzeHandAb(false); Ritter->Neigung = FRotator::ZeroRotator;
	KZ = EKo::Frei; Angriff = -1; Koenig->SetActorHiddenInGame(false); Koenig->Zuruecksetzen(); K.P = K.Vorher = FVector(7395, 0, 0); K.Gier = K.GierVorher = 0; Spiele(K, EAkt::Keine, 1, 0); Glut = 9; Gehe(EAblauf::Schlag);
}
void AWRKampfmodus::RegieSchritt(float D)
{
	using namespace RG; static const FInterpCurveVector Flugbahn = Bahn(); const bool bGesehen = Stand->bHandVerloren;
	if (bGesehen && RegieUhr > 1) { Hinweis = bController ? TEXT("[Y] Überspringen") : TEXT("[E] Überspringen"); if (E.bHandeln || E.bOk) { HubBeginn(); return; } }
	const float Z = D * Zeitlupe, V = RegieUhr; RegieUhr += Z; const float U = RegieUhr; auto Bei = [&](float X) { return V < X && U >= X; }; auto Bild = [this](const FVector& O, const FVector& B) { FilmOrt = O; FilmBlick = B; Film = 1; };
	Film = 1; Schwarz = FMath::Max(1 - FMath::SmoothStep(0.f, .5f, U), FMath::SmoothStep(Dunkel, Dunkel + .9f, U)); S.GierVorher = S.Gier; K.GierVorher = K.Gier; const FVector Oben(0, 0, 1);
	auto Geh = [&](float Tempo) { KoenigTempo = Tempo; K.P.X += Tempo * Z; const double Alt = K.Gang; K.Gang += Tempo * Z / (AWRFigur::Clip(EAkt::K_Geh0).Schritt * Koenig->Mass); if (FMath::FloorToInt(Alt * 2 + .5) != FMath::FloorToInt(K.Gang * 2 + .5)) { Ton->Eins(TEXT("SchrittK"), 3, 1.f, &K.P); Wackel(.14f); Fx->Staub(K.P, 4, 60, 30); } };

	// ---- Der Hieb in der Kathedrale ----
	if (U < HiebAb) Geh(175); if (Bei(HiebAb)) { KoenigTempo = 0; Spiele(K, EAkt::K_Hieb, 1, .2f); Ton->Eins(TEXT("Knurren"), 3, .9f); }
	if (Bei(.85f)) Spiele(S, EAkt::R_Blocktreffer, 0, .3f); // hebt den Schild
	if (Bei(HiebAb + .8f)) Ton->Eins(TEXT("SchwungK"), 2, 1);
	if (Bei(Treffer))
	{
		const FVector Ha = Ritter->Knochen(TEXT("hand_l")); Ritter->SetzeHandAb(true); bWurf = true; WurfP[0] = Ha; WurfP[1] = Ha + FVector(-10, 0, 5); WurfV[0] = FVector(150, -230, 420); WurfV[1] = FVector(380, 330, 360); WurfR[0] = WurfR[1] = FRotator::ZeroRotator;
		Fx->Blut(Ha, FVector(.7, -.5, .5), 60, 1); Fx->Blut(Ha, FVector(.2, .3, 1), 40, 1); Fx->Funken(Ha, FVector(.6, 0, .6), 30); Ton->Klang(TEXT("Kritisch"), 1); Ton->Eins(TEXT("Treffer"), 3, 1); Ton->Klang(TEXT("Bruch"), .8f); Halt(.10f); Wackel(.8f); Spiele(S, EAkt::R_Taumeln, .8f, .05f);
	}
	Zeitlupe = U > Treffer && U < WurfAb ? .16f : U > Griff - .25f && U < Griff + .12f ? .45f : 1;
	if (bWurf) for (int32 i = 0; i < 2; ++i)
	{
		WurfV[i].Z -= 980 * Z; WurfP[i] += WurfV[i] * Z; if (WurfP[i].Z < 5) { WurfP[i].Z = 5; WurfV[i] *= FVector(.5, .5, -.3); if (FMath::Abs(WurfV[i].Z) < 40) WurfV[i] = FVector::ZeroVector; } const float Dr = FMath::Min(1.f, float(WurfV[i].Size()) / 200); WurfR[i] += FRotator(420, 260, i ? 500 : 180) * Dr * Z; if (WurfV[i].IsNearlyZero()) { WurfR[i].Pitch = 0; WurfR[i].Roll = i ? 84 : 0; }
		Welt->Wurfteil(i, FTransform(WurfR[i], WurfP[i], FVector(i ? 1.f : 1.15f)), true); if (i == 0 && WurfV[0].Size() > 150 && FMath::FRand() < .5f) Fx->Blut(WurfP[0], -WurfV[0], 1, 1);
	}
	if (Bei(WurfAb)) { const FVector O(8200, 0, 120); Ton->Klang(TEXT("Explosion"), 1, .9f); Ton->Klang(TEXT("Tor"), 1); Wackel(1); Fx->Staub(O, 60, 420, 110); Fx->Funken(S.P + FVector(0, 0, 120), FVector(1, 0, .3), 60, true, 1.4f); Fx->Glut(O, 160, 90, 380); Fx->Blitz(S.P + FVector(-60, 0, 130), FLinearColor(1, .4f, .1f), 500, .4f); Welt->Tag = .42f; }
	if (U > Treffer) Welt->AusgangAuf = FMath::Clamp((U - Treffer - .05f) / .28f, 0.f, 1.f); // die Wucht reisst Thron und Tor aus dem Weg

	// ---- Der Wurf durch das Tor ----
	const FVector Ziel(WR::Hof.X, 0, 14);
	if (U >= WurfAb && U < Griff)
	{
		const float f = FMath::Clamp((U - WurfAb) / WurfDauer, 0.f, 1.f), Ru = 1 - FMath::Exp(-3.2f * FMath::Max(0.f, U - Landung)); bLiegend = true; S.Rate = S.T > .42f ? 0 : .8f;
		RegieP = FMath::Lerp(Hier, Ziel, f) + FVector(Ru * 150, 0, 4 * 215 * f * (1 - f)); Ritter->Neigung = FRotator(FMath::Lerp(0.f, 84.f, FMath::SmoothStep(0.f, .85f, f)), 0, FMath::Sin(f * PI) * 22);
		if (f < 1 && FMath::FRand() < .7f) Fx->Blut(Ritter->Knochen(TEXT("lowerarm_l")), FVector(-1, 0, .3), 2, 1); if (U > Landung && U < Landung + .5f) Fx->Staub(RegieP + FVector(60, 0, 0), 2, 70, 45);
		if (Bei(Landung)) { Ton->Klang(TEXT("Boden"), 1, 1.15f); Ton->Eins(TEXT("Treffer"), 3, .8f); Wackel(.7f); Fx->Staub(RegieP + FVector(70, 0, 5), 34, 260, 70); Fx->Fleck(FVector(RegieP.X + 60, 40, 1), 60, false); Ton->Musik(3, 2); }
	}
	if (Bei(Draussen)) { Ort = WR::EOrt::Hof; Gehe(EAblauf::Hof); }

	// ---- Vladek kommt nach ----
	if (Bei(4.75f)) { K.P = K.Vorher = FVector(8895, 0, 0); K.Gier = K.GierVorher = 0; Spiele(K, EAkt::Keine, 1, 0); KoenigTempo = 0; }
	if (U > Heran && U < Nah) Geh((9665 - 8895) / (Nah - Heran)); if (Bei(Nah)) { KoenigTempo = 0; Spiele(K, EAkt::K_Vernichtung, 1.41f / (Griff - Nah), .3f); K.WegMal = .25f; Ton->Eins(TEXT("Knurren"), 3, 1); }
	if (Bei(Griff)) { const FVector O(9950, 0, 5); Ton->Klang(TEXT("Boden"), 1); Fx->Funken(O, Oben, 50, true); Fx->Fleck(FVector(O.X, O.Y, 1), 120, true); Wackel(1); K.Rate = 1; } if (Bei(Griff + .22f)) { Spiele(K, EAkt::K_Zurueck, .8f, .12f); Fx->Staub(K.P, 40, 420, 90); }

	// ---- Der Drache ----
	const float t = U - Griff;
	if (t > -3.4f)
	{
		const FVector P = Flugbahn.Eval(t), Fa = Flugbahn.EvalDerivative(t); const FRotator R = Fa.Rotation(); const float Kurve = Diff(R.Yaw, Flugbahn.EvalDerivative(t + .35f).Rotation().Yaw) / .35f; Drache->SetActorHiddenInGame(false);
		Drache->Biegung = FMath::Clamp(Kurve * .8f, -45.f, 45.f); Drache->Beine = FMath::SmoothStep(-1.5f, -.4f, t); Drache->Krallen = FMath::SmoothStep(-.06f, .06f, t); Drache->Maul = FMath::SmoothStep(-2.6f, -2.2f, t) * (1 - FMath::SmoothStep(-1.3f, -.9f, t)) + FMath::SmoothStep(1.9f, 2.2f, t) * (1 - FMath::SmoothStep(3.2f, 3.6f, t)); Drache->Blick = 40 * FMath::SmoothStep(-1.6f, -.8f, t) * (1 - FMath::SmoothStep(.0f, .7f, t));
		Drache->Kraft = t < -.9f ? .30f : t < .2f ? FMath::Lerp(.30f, 1.f, FMath::SmoothStep(-.9f, -.2f, t)) : t < 4.6f ? 1.f : .65f; Drache->Tempo = t < 2.5f ? 1.35f : 1.05f;
		const float Nick = FMath::Clamp(R.Pitch * (t < 0 ? .7f : .8f), -32.f, 32.f) * (1 - .8f * FMath::Exp(-FMath::Square(t / .35f))); const FRotator Lage(Nick, R.Yaw, FMath::Clamp(Kurve * .55f, -34.f, 34.f));
		// Die Klauen schliessen sich um beide Unterarme. Ab da haengt der Ritter an ihnen: seine Lage folgt den Klauen, und die Klauen folgen jedem Bild genau seinen Armen
		auto Arm = [this](const TCHAR* Se, FVector& Achse) { const FVector A = Ritter->Knochen(*FString::Printf(TEXT("lowerarm_%s"), Se)), B = Ritter->Knochen(*FString::Printf(TEXT("hand_%s"), Se)); Achse = (B - A).GetSafeNormal(); return FMath::Lerp(A, B, .55f); };
		FVector Ac[2]; const FVector Ar[2] = { Arm(TEXT("l"), Ac[0]), Arm(TEXT("r"), Ac[1]) }, RO = Ritter->GetActorLocation(); const FQuat RQ = Ritter->GetActorQuat(); FQuat Neu = RQ; FVector NO = RO;
		if (t >= 0)
		{
			const FVector Klaue = FTransform(Lage, P).TransformPosition(Drache->GetActorTransform().InverseTransformPosition(Drache->Griff())); const float a = FMath::SmoothStep(.05f, .8f, t), Zugleich = FMath::SmoothStep(0.f, .35f, t);
			if (Bei(Griff)) { Spiele(S, EAkt::R_Getragen, 1, .22f); Ritter->bSchwertGurt = true; Haengt = RO - Klaue; Ton->Klang(TEXT("Block1"), .7f, .6f); Ton->Eins(TEXT("Hieb"), 4, .7f); } S.T = FMath::Fmod(t, AWRFigur::Clip(EAkt::R_Getragen).Dauer); S.Rate = 0;
			S.Gier = S.GierVorher = 180 + Diff(180, R.Yaw) * a; Ritter->Neigung = FRotator(FMath::Lerp(84.f, -17.f, a) + 7 * FMath::Sin(t * 2.7f) * a - Nick * .25f * a, 0, (6 * FMath::Sin(t * 1.9f + .6f) + FMath::Clamp(Kurve * .3f, -16.f, 16.f)) * a);
			Neu = FRotator(0, S.Gier, 0).Quaternion() * Ritter->Neigung.Quaternion(); NO = Klaue - Neu.RotateVector(RQ.UnrotateVector((Ar[0] + Ar[1]) * .5 - RO)); NO = FMath::Lerp(Klaue + Haengt, NO, Zugleich); if (t < .8f) NO.Z = FMath::Max(NO.Z, 8.); RegieP = NO;
		}
		for (int32 i = 0; i < 2; ++i) { Drache->GreifZiel[i] = NO + Neu.RotateVector(RQ.UnrotateVector(Ar[i] - RO)); Drache->GreifAchse[i] = Neu.RotateVector(RQ.UnrotateVector(Ac[i])); } Drache->Greifen = FMath::SmoothStep(-.35f, .06f, t);
		Drache->Zeige(P, Lage, Z);
		if (!TestOrdner.IsEmpty() && t > .5f && int32(V * 2) != int32(U * 2)) Protokoll(FString::Printf(TEXT("  GETRAGEN %.1f s: Klaue zum Arm links %.0f cm, rechts %.0f cm"), t, FVector::Dist(Drache->Fussmitte(0), Drache->GreifZiel[0]), FVector::Dist(Drache->Fussmitte(1), Drache->GreifZiel[1])));
		if (Drache->bSchlag) { Ton->Klang(TEXT("SchwungK1"), t < 1.5f ? 1 : .6f, .42f); if (P.Z < 900) Fx->Staub(FVector(P.X, P.Y, 5), 26, 700, 110); }
		if (Bei(Griff - 2.5f)) { Ton->Klang(TEXT("Erwachen"), 1, .55f); Ton->Klang(TEXT("Knurren1"), 1, .45f); Ton->Musik(1, 1); } if (Bei(Griff + 2.f)) { Ton->Klang(TEXT("Knurren2"), .9f, .5f); Ton->Klang(TEXT("Erwachen"), .6f, .62f); }
		if (t > -1 && t < .6f) Beben = FMath::Max(Beben, .4f);
	}
	if (Bei(Weg)) Gehe(EAblauf::Flug);

	// ---- Kamera ----
	const FVector D0 = Drache->GetActorLocation(), Df = Drache->GetActorForwardVector(), Dr = FVector::CrossProduct(Oben, Df).GetSafeNormal();
	if (U < 1.72f) Bild(Hier + FVector(330 - 40 * U, -175, 128), FVector(K.P.X + 60, 0, 190));
	else if (U < WurfAb + .05f) Bild(Hier + FVector(-40, -400, 112), Hier + FVector(-70, 0, 142));
	else if (U < Draussen) Bild(FVector(7560, -330, 215), FVector(S.P.X, 0, S.P.Z + 90));
	else if (U < 4.75f) Bild(FVector(10360, -470, 95), FVector(FMath::Min(S.P.X + 60, 9950.), 0, S.P.Z * .6f + 60));
	else if (U < 7.5f) Bild(FVector(10290 - (U - 4.75f) * 16, 118, 88), FVector(8900, -10, 175));
	else if (U < Griff - 1.45f) Bild(FVector(9830, 640, 70), FVector(9740, 0, 175));
	else if (U < Griff + .5f) { const float f = FMath::SmoothStep(-1.3f, -.35f, t); Bild(FVector(10480, 880, 150), FMath::Lerp(FMath::Lerp(FVector(9800, 0, 230), D0, .62f), FVector(9900, 0, 240), f)); }
	else if (t < 1.9f) Bild(FVector(9250, -1050, 210), FMath::Lerp(FVector(9950, 300, 320), D0, FMath::SmoothStep(.45f, 1.0f, t)));
	else if (t < 3.9f) Bild(D0 + Df * 760 + Dr * 380 - Oben * 330, Drache->Griff() + Df * 40 - Oben * 25); // von schraeg vorn, damit beide Arme und der ganze Ritter zu sehen sind
	else Bild(D0 - Df * (2100 + (t - 3.9f) * 120) + Dr * 420 - Oben * 260, D0 + Df * 1500 + Oben * 330);
	if (U > Ende) HubBeginn();
}

// ---------------------------------------------------------------- Takt
void AWRKampfmodus::Tick(float D)
{
	Super::Tick(D); if (!Welt) return; D = FMath::Min(D, .1f);
	if (!TestOrdner.IsEmpty()) TestSchritt(D);
	if (!bGeladen) { LadeSchritt(D); return; }
	E = !TestOrdner.IsEmpty() ? Bot(D) : Lies(D);
	if (MenueOffen() && !bPause) { const FWREingabe X = E; E = FWREingabe(); LeerDruck = 0; MenueSchritt(D, X); }
	if (!bPause) InventarSchritt(D);
	Ton->StimmePause(bPause); if (bPause) { PauseSchritt(E); Ton->Schritt(D, KOrt, KDreh.RotateVector(FVector::RightVector), Welt->Feuer); return; }
	if (E.bPause && Ablauf != EAblauf::Verloren && !bRegie) { bPause = true; PauseBaue(0); if (APlayerController* P = GetWorld()->GetFirstPlayerController()) { P->SetShowMouseCursor(true); P->SetInputMode(FInputModeGameAndUI().SetHideCursorDuringCapture(false)); } return; }
	if (Ablauf != EAblauf::Kampf && !(bArena && Osric.Stufe >= 3 && Ablauf == EAblauf::Mauer) && !Satz.IsEmpty()) { Satz.Reset(); Ton->StimmeAus(); }
	AblaufSchritt(D);

	WunschAlter += D; if (E.bLeicht) { Wunsch = EWunsch::Leicht; WunschAlter = 0; } if (E.bSchwer) { Wunsch = EWunsch::Schwer; WunschAlter = 0; } if (E.bAusweich) { Wunsch = EWunsch::Ausweich; WunschAlter = 0; } if (E.bParade) { Wunsch = EWunsch::Parade; WunschAlter = 0; } if (E.bTrank) { Wunsch = EWunsch::Trank; WunschAlter = 0; }
	if (E.bZiel && Ort == WR::EOrt::Mauer) { if (bZiel) bZiel = false; else { SucheZiel(false); if (!bZiel) KGier = S.Gier; } }
	else if (E.bZiel) { const bool bDa = KZ != EKo::Fort && KZ != EKo::Tod && KZ != EKo::Schlaf && Ort == WR::EOrt::Saal && FVector::Dist2D(S.P, K.P) < 2600; bZiel = bDa && !bZiel; if (!bDa) KGier = S.Gier; }
	{ const FRotator G(0, KGier, 0); const FVector L = G.RotateVector(FVector(E.Lauf.Y, E.Lauf.X, 0)); LaufWelt = FVector2D(L).GetClampedToMaxSize(1); }

	float Z = D * Zeitlupe; if (Stopp > 0) { const float N = FMath::Min(Stopp, Z); Stopp -= N; Z -= N; }
	Rest = FMath::Min(Rest + Z, .12f); float Gerechnet = 0; while (Rest >= H) { Rest -= H; Gerechnet += H; Sim(H); }
	FundUhr += D; SpurLeben = S.Leben > SpurLeben ? S.Leben : FMath::Max(S.Leben, SpurLeben - (S.Getroffen >= 0 ? D * 260 : 0)); SpurKoenig = K.Leben > SpurKoenig ? K.Leben : FMath::Max(K.Leben, SpurKoenig - D * 620); TrefferRot = FMath::Max(0.f, TrefferRot - D * 2.2f); AusdauerFehlt = FMath::Max(0.f, AusdauerFehlt - D * 2.5f);
	Zeichne(Z, FMath::Clamp(Rest / H, 0.f, 1.f)); VolkSchritt(D); Kamera(D, FMath::Clamp(Rest / H, 0.f, 1.f), E);
}

/** Zeichnet unter schwarzem Bild jeden Ort und jeden Effekt einmal, bis alle Shader bereit sind. Sonst fehlen anfangs Waende und es ruckelt im Kampf. */
void AWRKampfmodus::LadeSchritt(float D)
{
	if (LadeAb == 0) LadeAb = FPlatformTime::Seconds(); const float Alt = LadeUhr, Echt = FPlatformTime::Seconds() - LadeAb; LadeUhr += D; Schwarz = 1; struct FBlick { FVector O, Z; };
	static const FBlick B[] = { { WR::Hub + FVector(-1500, 0, 230), WR::Hub + FVector(1500, 0, 300) }, { WR::Hub + FVector(1700, 900, 700), WR::Hub + FVector(-1500, -500, 200) }, { WR::Schmiede(130, 150, 190), WR::Schmiede(560, -60, 100) }, { { 10900, -700, 260 }, { 8700, 200, 250 } }, { { 150, 0, 220 }, { 1500, 0, 120 } }, { { 3300, -100, 200 }, { 4500, 0, 250 } }, { { 4800, -900, 260 }, { 7600, 300, 200 } }, { { 7900, 700, 300 }, { 5200, -700, 150 } }, { { 8900, 0, 250 }, { 21500, 1100, 1500 } } };
	if (!TestOrdner.IsEmpty()) { static float Laengst = 0; Laengst = FMath::Max(Laengst, D); for (const float t : { .6f, 1.2f, 1.8f, 2.4f }) if (Alt < t && LadeUhr >= t) { Foto(TEXT("Ladebild")); Protokoll(FString::Printf(TEXT("LADEBILD Kartenwechsel %d mal gezeichnet, laengster Schritt %.0f ms"), FWRLadezeichen::Gemalt, Laengst * 1000)); } }
	const int32 i = int32(LadeUhr / .35f) % UE_ARRAY_COUNT(B); Welt->bHub = i < 3; const FVector O = B[i].O, Z = B[i].Z, V = O + (Z - O).GetSafeNormal() * 420; Kam->SetActorLocationAndRotation(O, (Z - O).Rotation());
	if (int32(Alt / .35f) != int32(LadeUhr / .35f))
	{
		S.P = S.Vorher = V + FVector(0, -90, 0); K.P = K.Vorher = V + FVector(0, 160, 0); S.P.Z = K.P.Z = S.Vorher.Z = K.Vorher.Z = 0; const FVector U(0, 0, 1); Drache->SetActorHiddenInGame(i != 3); Drache->Zeige(V + FVector(-300, 300, 300), FRotator(0, 60, 0), .1f); Ritter->SetzeHandAb(i < 3); for (int32 k = 0; k < 2; ++k) Welt->Wurfteil(k, FTransform(V + FVector(60 * k, 0, 0)), true);
		Fx->Funken(V, U, 12, true); Fx->Blut(V, U, 8, 1); Fx->Staub(V, 6, 60, 40); Fx->Glut(V, 40, 8, 60); Fx->Asche(V, 40, 8); Fx->Flamme(V, U, 40); Fx->Blitz(V, FLinearColor(1, .5f, .2f), 50, .3f); Fx->Fleck(FVector(V.X, V.Y, 1), 80, i % 2 == 0); Fx->Zone(0, FVector(V.X, V.Y, 0), 200, .5f, 1, 0); Fx->Zone(1, FVector(V.X, V.Y, 0), 300, .5f, 1, 0); Fx->Welle(0, FVector(V.X, V.Y, 0), 0, FVector(1, 300, 200), 1); Fx->Welle(1, FVector(V.X, V.Y, 0), 0, FVector(200, 200, 150), 1);
	}
	const FVector Q = V + FVector(0, 0, 60 * FMath::Sin(LadeUhr * 9)); Ritter->SpurPunkt(Q, Q + FVector(0, 80, 40), .5f); Koenig->SpurPunkt(Q, Q + FVector(0, -80, 40), .5f); Fx->GlutDichte = 1; Zeichne(D, 1); Volk->Schritt(D, i < 3, false, V, V, 0, i == 1, *Ton, *Fx);
	LadeRuhe = PipelineStateCache::NumActivePrecacheRequests() == 0 ? LadeRuhe + D : 0;
	if ((LadeUhr > 5.8f && LadeRuhe > 1.f) || Echt > 40)
	{
		UE_LOG(LogWRK, Display, TEXT("Vorbereitet nach %.1f s"), LadeUhr); if (!TestOrdner.IsEmpty()) Protokoll(FString::Printf(TEXT("GELADEN nach %.1f s, offen %u"), Echt, PipelineStateCache::NumActivePrecacheRequests())); bGeladen = true;
		if (Stand->bHandVerloren || Stand->bKoenigBesiegt || BotArt == TEXT("hub") || BotArt == TEXT("haltung") || BotArt == TEXT("flasche") || BotArt == TEXT("ringhort") || BotArt == TEXT("steine") || BotArt.StartsWith(TEXT("mauer"))) HubBeginn(); else NeuerVersuch(BotArt == TEXT("rolle"));
	}
}

/** Mit dem Grossschwert hat der Ritter eigene Hiebe und Treffer, die von der Schulter kommen und dorthin zurueckkehren; Zeiten und Fenster sind dieselben */
static EAkt Beidhaendig(EAkt A)
{
	switch (A)
	{
	case EAkt::R_Leicht1: return EAkt::Z_Leicht1; case EAkt::R_Leicht2: return EAkt::Z_Leicht2; case EAkt::R_Leicht3: return EAkt::Z_Leicht3; case EAkt::R_Schwer: return EAkt::Z_Schwer; case EAkt::R_Kritisch: return EAkt::Z_Kritisch;
	case EAkt::R_Treffer: return EAkt::Z_Treffer; case EAkt::R_Taumeln: return EAkt::Z_Taumeln; default: return A;
	}
}
void AWRKampfmodus::Spiele(FKoerper& X, EAkt A, float R, float U, float T) { if (&X == &S && Tragart == 2) { A = Beidhaendig(A); U = FMath::Max(U, .10f); } X.Akt = A; X.T = T; X.Rate = R; X.Uebergang = U; ++X.Schnitt; X.Getroffen = 0; X.WegMal = 1; X.bKlinge = false; }
void AWRKampfmodus::Vor(FKoerper& X, float H_, float M)
{
	if (X.Akt == EAkt::Keine) return; const FWRClip& C = AWRFigur::Clip(X.Akt); const float N = X.T + H_ * X.Rate; const FVector W = C.WegBei(N) - C.WegBei(X.T);
	X.P += Vorn(X.Gier) * W.X * M * X.WegMal + Vorn(X.Gier + 90) * W.Y * M * X.WegMal; X.P.Z = X.Grund + C.WegBei(N).Z * M; X.T = N;
}
void AWRKampfmodus::Drehe(FKoerper& X, float Z, float G) { X.Gier = FRotator::NormalizeAxis(X.Gier + FMath::Clamp(Diff(X.Gier, Z), -G, G)); }
bool AWRKampfmodus::Nimm(float K_) { if (Ausdauer < K_) { AusdauerFehlt = 1; return false; } Ausdauer -= K_; AusPause = .7f; return true; }

void AWRKampfmodus::Sim(float H_)
{
	S.Vorher = S.P; S.GierVorher = S.Gier; K.Vorher = K.P; K.GierVorher = K.Gier;
	if (bRegie) // die Zwischenszene setzt Orte und Bewegungen selbst
	{
		S.T += H_ * S.Rate; if (K.Akt != EAkt::Keine) Vor(K, H_, Koenig->Mass); Koenig->SetzeGlut(Glut * (.92f + .12f * FMath::Sin(GetWorld()->GetTimeSeconds() * 7))); return;
	}
	SpielerSchritt(H_); if (KZ != EKo::Fort) KoenigSchritt(H_); if (Ort == WR::EOrt::Mauer) GegnerSchritt(H_);
	// Die beiden schieben sich nicht ineinander, und nichts geht durch Waende
	if (KZ != EKo::Fort && KZ != EKo::Kritisch && Ort == WR::EOrt::Saal)
	{
		FVector d = S.P - K.P; const double Hoch = K.P.Z; d.Z = 0; const double l = d.Size(), m = RadS + RadK; if (l < m && Hoch < 120) S.P += (l > 1 ? d / l : -Vorn(K.Gier)) * (m - l) * .5;
		K.P = Welt->Raus(K.P, RadK, WR::EOrt::Saal); K.P.Z = Hoch;
	}
	if (Ort == WR::EOrt::Hub || Ort == WR::EOrt::Traum || (Ort == WR::EOrt::Mauer && S.Akt != EAkt::M_Tuer && SZ != ESp::Haken && SZ != ESp::Sprung)) // Stufen, Treppen und Empore: der Boden folgt weich
	{
		FVector Q(S.P.X, S.P.Y, S.Grund); Q = Welt->Raus(Q, RadS, Ort); const float Soll = Welt->Bodenhoehe(Q, Ort), Neu = FMath::FInterpConstantTo(S.Grund, Soll, H_, Soll > S.Grund ? (SZ == ESp::Rolle ? 1500 : 420) : 620); S.P = FVector(Q.X, Q.Y, S.P.Z + Neu - S.Grund); S.Grund = Neu;
	}
	else if (Ablauf != EAblauf::Nebel && Ort != WR::EOrt::Mauer) S.P = Welt->Raus(S.P, RadS, Ort);
	if (Ablauf == EAblauf::Kampf || Ablauf == EAblauf::Auftritt) { Klingen(H_); Gefahren(H_); } if (Ablauf == EAblauf::Mauer) KlingenMauer(H_);
	S.Stoss *= FMath::Exp(-9 * H_); K.Stoss *= FMath::Exp(-8 * H_);
}

// ---------------------------------------------------------------- Spieler
const AWRKampfmodus::FTrage& AWRKampfmodus::Trage() const
{
	static const FTrage Arten[3] = { { EAkt::R_Ruhe, EAkt::R_Geh0, EAkt::R_Lauf0, EAkt::R_Sprint }, { EAkt::E_Ruhe, EAkt::E_Geh0, EAkt::E_Lauf0, EAkt::E_Sprint }, { EAkt::Z_Ruhe, EAkt::Z_Geh0, EAkt::Z_Lauf0, EAkt::Z_Sprint } }; return Arten[Tragart];
}
bool AWRKampfmodus::OhneHand() const { return Ritter && Ritter->bHandAb && !Ritter->bProthese; }
FWRAusruestung AWRKampfmodus::Ausruestung() const
{
	FWRAusruestung A; const FWRInventar& I = Stand->Inv; const FWRDing* W = I.Ding(I.RechterPlatz());
	if (bTestZweihand || W) A.Haupt = bTestZweihand || W->bZweihand ? &WRDinge::Grossschwert : &WRDinge::Schwert; if (SchildDa() && !bTestZweihand) A.Neben = &WRDinge::Schild;
	const FName V = I.Auf(I.SchnellPlatz()); A.Verbrauch = V == TEXT("Flasche") ? &WRDinge::Flasche : V == TEXT("Aschenkraut") ? &WRDinge::Kraut : V == TEXT("BlasseTraene") ? &WRDinge::Traene : V == TEXT("Seelensplitter") ? &WRDinge::Splitter : V == TEXT("HomewardMedaillon") ? &WRDinge::Medaillon : V == TEXT("Vogelkoeder") ? &WRDinge::Koeder : nullptr; A.VerbrauchZahl = V == TEXT("Flasche") ? Flaschen : I.Zahl(V); return A;
}
bool AWRKampfmodus::Unverwundbar() const
{
	if (SZ == ESp::Rolle) return S.T >= RolleAb && S.T <= RolleBis; if (SZ == ESp::Haken || SZ == ESp::Sprung) return true;
	return SZ == ESp::Kritisch || SZ == ESp::Tod || SZ == ESp::Nebel || SZ == ESp::Film;
}
bool AWRKampfmodus::Kritbar() const { if (Ort == WR::EOrt::Mauer) return KritGegner() >= 0; return KZ == EKo::Bruch && K.T > .5f && K.T < 4.25f && SZ == ESp::Frei && Ritter->bWaffe && FVector::Dist2D(S.P, K.P) < 270 && FMath::Abs(Diff(S.Gier, Winkel(K.P - S.P))) < 80; }

void AWRKampfmodus::SpielerSchritt(float H_)
{
	const FKoerper& Zi = ZielK(); const bool bLock = bZiel && ZielDa(); const float Zum = Winkel(Zi.P - S.P); const float Rn = LaufWelt.Size(); const float LW = Rn > .1f ? Winkel(FVector(LaufWelt, 0)) : S.Gier;
	SeitRolle += H_; AusPause -= H_; if (AusPause <= 0 && Ausdauer < AusdauerMax && SZ != ESp::Tod) Ausdauer = FMath::Min(AusdauerMax, Ausdauer + 28 * (bBlock ? .4f : 1) * Wert.Erholung() * (KrautUhr > 0 ? 1.4f : 1) * H_); KrautUhr = FMath::Max(0.f, KrautUhr - H_);
	S.HaltungRuhe += H_; if (S.HaltungRuhe > 4) S.Haltung = FMath::Min(100.f, S.Haltung + 40 * H_);
	if (HeilRest > 0) { const float h = FMath::Min(HeilRest, 450 / .55f * H_); HeilRest -= h; S.Leben = FMath::Min(S.LebenMax, S.Leben + h); }
	auto Will = [this](EWunsch W, float Frist = .15f) { return Wunsch == W && WunschAlter <= (W == EWunsch::Ausweich ? FMath::Max(Frist, .25f) : Frist); };
	auto Leer = [this] { if (Ritter->bWaffe) return false; Meldung = TEXT("Deine rechte Hand ist leer."); MeldungUhr = 0; return true; };
	auto Schlage = [&](int32 Nr) { Wunsch = EWunsch::Nichts; if (Leer() || !Nimm(Leicht[Nr].Kosten * Wert.KostenMal)) return false; const bool bNach = SeitRolle < 1.1f; SeitRolle = 9; SZ = ESp::Leicht; Laden = Nr; Spiele(S, Leicht[Nr].A, 1, .07f); SatzRest = bLock ? (bNach ? SatzNachRolle : SatzNormal) : 0; bNachRolle = bNach && bLock; if (bNachRolle) { S.Rate = .8f; NachAb = FVector::Dist2D(S.P, Zi.P); } return true; };
	auto Schwer = [&] { Wunsch = EWunsch::Nichts; if (Leer() || !Nimm(32 * Wert.KostenMal)) return false; SZ = ESp::Schwer; bAufgeladen = false; Laden = 0; Spiele(S, EAkt::R_Schwer, 1, .1f); return true; };
	auto Rest_ = [this](float K_) { return Nimm(Ausdauer >= 4 ? FMath::Min(K_, Ausdauer) : K_); }; // ausweichen geht, solange noch etwas Ausdauer da ist
	auto Weiche = [&]
	{
		Wunsch = EWunsch::Nichts; bDashZurueck = Rn < .2f; if (!Rest_(bDashZurueck ? SchrittKosten : RolleKosten)) return false; SZ = ESp::Rolle; DashGier = bDashZurueck ? S.Gier + 180 : LW; Spiele(S, EAkt::R_Dash0, 1, .055f); HaltungDash = Diff(S.Gier, DashGier); DashNah = bLock && FVector::Dist2D(S.P, Zi.P) < 450;
		Ton->Klang(TEXT("Dash"), .75f); Fx->Staub(S.P, 6, 40, 28); if (APlayerController* P = GetWorld()->GetFirstPlayerController(); P && bController && Einst->Wackeln > .01f) P->PlayDynamicForceFeedback(.30f * Einst->Wackeln, .07f, true, true, false, false);
		SeitRolle = 0; ++TestRolle; return true;
	};
	auto Pariere = [&] { Wunsch = EWunsch::Nichts; if (!SchildDa()) { Meldung = OhneHand() ? TEXT("Ohne die linke Hand hältst du keinen Schild.") : TEXT("Du hältst keinen Schild."); MeldungUhr = 0; return false; } SZ = ESp::Parade; bPariert = false; Spiele(S, EAkt::R_Parade, 1, .05f); Ton->Eins(TEXT("Schwung"), 3, .35f); return true; };
	auto Trinke = [&] { Wunsch = EWunsch::Nichts; if (Nimmt.IsNone()) Nimmt = Stand->Inv.Auf(Stand->Inv.SchnellPlatz()); if (Nimmt == TEXT("HomewardMedaillon")) { Nimmt = NAME_None; Medaillon(); return false; } const bool bFl = Nimmt == TEXT("Flasche"); if (Nimmt.IsNone() || (bFl ? Flaschen : Stand->Inv.Zahl(Nimmt)) <= 0) { Meldung = bFl ? TEXT("Die Flaschen sind leer.") : TEXT("Es liegt kein Gegenstand bereit."); MeldungUhr = 0; Nimmt = NAME_None; return false; } SZ = ESp::Trank; bGeheilt = false; Spiele(S, EAkt::R_Trank, 1, .12f); if (Ritter->Flasche && (bFl || Nimmt == TEXT("BlasseTraene"))) { Ritter->Flasche->SetVisibility(true); Ritter->ZeigeSchwert(false); } return true; };
	auto Frei = [&](float U = .15f) { SZ = ESp::Frei; Spiele(S, EAkt::Keine, 1, U); LaufTempo = 0; };
	bBlock = false; bRennt = false;

	const float Vort = S.T; if (SZ == ESp::Schwer && !bAufgeladen && Vort >= .42f && E.bAngriffHalten && Laden < 1.5f) { Laden += H_; if (Laden > .12f && FMath::RandRange(0, 9) == 0) Fx->Glut(Ritter->KlingenPunkt(Zf(.2f, 1)), 4, 1, 40); if (Laden >= 1.5f) { if (Ausdauer >= 13) { Ausdauer -= 13; bAufgeladen = true; Ton->Klang(TEXT("Funken"), .8f); Fx->Blitz(Ritter->KlingenPunkt(.7f), FLinearColor(1, .55f, .2f), 90, .3f); } else Laden = 9; } }
	else if (S.Akt != EAkt::Keine) Vor(S, H_, Ritter->Mass);
	const float T = S.T, Ende = S.Akt == EAkt::Keine ? 0 : AWRFigur::Clip(S.Akt).Dauer;

	switch (SZ)
	{
	case ESp::Frei:
	{
		bBlock = E.bBlock && Ausdauer > 0 && SchildDa(); BlockZeit += bBlock ? H_ : -H_ * .4f; BlockZeit = FMath::Clamp(BlockZeit, 0.f, 6.f);
		if (Will(EWunsch::Leicht) && Kritbar())
		{
			if (Ort == WR::EOrt::Mauer) { KritBeginn(KritGegner()); return; }
			Wunsch = EWunsch::Nichts; SZ = ESp::Kritisch; KZ = EKo::Kritisch; const FVector V = Vorn(K.Gier); S.P = K.P + V * 232; S.P.Z = 0; S.Gier = FRotator::NormalizeAxis(K.Gier + 180); Spiele(S, EAkt::R_Kritisch, 1, .12f); S.WegMal = .55f; Spiele(K, EAkt::K_Kritgetroffen, 1, .1f); return;
		}
		if (Will(EWunsch::Ausweich) && Weiche()) return; if (Will(EWunsch::Leicht) && Schlage(0)) return; if (Will(EWunsch::Schwer) && Schwer()) return; if (Will(EWunsch::Parade) && Pariere()) return; if (Will(EWunsch::Trank) && Trinke()) return;
		bRennt = E.bSprint && !Wert.Ueberladen() && Rn > .5f && !bBlock; // Rennen kostet nichts, nur Ausweichen und Schlagen
		const float Soll = Rn < .1f ? 0 : bRennt ? 610 : bBlock ? 175 : Rn < .55f ? 165 : bLock ? 335 : 385; LaufTempo = FMath::FInterpConstantTo(LaufTempo, Soll, H_, Soll > LaufTempo ? 1500 : 2200);
		if (Rn > .1f || LaufTempo > 5)
		{
			if (bLock && !bRennt) { Drehe(S, Zum, 620 * H_); const float R_ = Rn > .1f ? LW : S.Gier + LaufWinkel; LaufWinkel = FRotator::NormalizeAxis(LaufWinkel + FMath::Clamp(Diff(LaufWinkel, R_ - S.Gier), -900 * H_, 900 * H_)); S.P += Vorn(S.Gier + LaufWinkel) * LaufTempo * H_; }
			else { if (Rn > .1f) Drehe(S, LW, 640 * H_); LaufWinkel = FMath::FInterpTo(LaufWinkel, 0, H_, 12); S.P += Vorn(S.Gier) * LaufTempo * H_; }
			const float Sch = AWRFigur::Clip(bRennt ? Trage().Renn : LaufTempo > 260 ? Trage().Lauf : Trage().Geh).Schritt * Ritter->Mass; const double Alt = S.Gang; S.Gang += LaufTempo * H_ / Sch;
			if (FMath::FloorToInt(Alt * 2 + .5) != FMath::FloorToInt(S.Gang * 2 + .5)) { Ton->Eins(TEXT("Schritt"), 4, bRennt ? .5f : bBlock ? .2f : .34f); if (bRennt) Fx->Staub(S.P, 2, 24, 16); }
		}
		else if (bLock) Drehe(S, Zum, 360 * H_);
		break;
	}
	case ESp::Leicht:
	{
		const int32 N = int32(Laden); const FHieb& L = Leicht[N]; const float Ab = AWRFigur::Clip(L.A).Fenster[0].X; if (T < (bNachRolle ? Ab : .16f)) Drehe(S, bLock ? Zum : LW, (bNachRolle ? 1200 : 560) * H_);
		// Mit Zielerfassung ein Schritt zum Koenig, nach dem Ausweichen ein weiter: so trifft der Gegenschlag ohne Nachlaufen
		if (bLock && SatzRest > 0 && T < Ab)
		{
			const FWRClip& C = AWRFigur::Clip(L.A); const float Fehlt = FVector::Dist2D(S.P, Zi.P) - (Ort == WR::EOrt::Mauer ? 150 : SatzZiel) - (C.WegBei(Ab).X - C.WegBei(T).X) * Ritter->Mass; const float Zeit = FMath::Max((Ab - T) / S.Rate, H_);
			if (Fehlt > 0) { const float W = FMath::Min(FMath::Min(Fehlt, SatzRest) * H_ / Zeit, 1300 * H_); SatzRest -= W; S.P += Vorn(Zum) * W; }
		}
		if (T >= Ab) S.Rate = 1;
		if (bNachRolle && T >= AWRFigur::Clip(L.A).Fenster[0].Y) { bNachRolle = false; if (KZ != EKo::Phase && KZ != EKo::Erwacht) { ++TestNach; TestNachTreffer += S.Getroffen & 1; if (!TestOrdner.IsEmpty()) Protokoll(FString::Printf(TEXT("  GEGENSCHLAG %s: Abstand vorher %.0f, beim Schlag %.0f"), S.Getroffen & 1 ? TEXT("trifft") : TEXT("DANEBEN"), NachAb, FVector::Dist2D(S.P, K.P))); } }
		if (T - H_ < AWRFigur::Clip(L.A).Fenster[0].X && T >= AWRFigur::Clip(L.A).Fenster[0].X) Ton->Eins(TEXT("Schwung"), 3, .6f);
		if (T >= L.Weg && Will(EWunsch::Ausweich) && Weiche()) return; if (T >= L.Weg && Will(EWunsch::Parade) && Pariere()) return;
		if (T >= L.Weiter) { if (Will(EWunsch::Leicht) && N < 2 && Schlage(N + 1)) return; if (Will(EWunsch::Schwer) && Schwer()) return; if (N == 2 && T > .66f && Will(EWunsch::Leicht) && Schlage(0)) return; if (E.bBlock && T > L.Weiter + .08f) { Frei(); return; } }
		if (T >= (Tragart == 2 ? Ende - .05f : FMath::Min(Ende, .65f + N * .04f)) || (Tragart == 2 && T > .70f + N * .04f && Rn > .3f)) Frei(Tragart == 2 ? .28f : .15f); break;
	}
	case ESp::Schwer:
		if (T < .44f) Drehe(S, bLock ? Zum : LW, 420 * H_); if (T - H_ < .5f && T >= .5f) Ton->Klang(TEXT("SchwungK1"), .55f, 1.35f);
		if (T >= .86f && Will(EWunsch::Ausweich) && Weiche()) return; if (T >= .98f && Will(EWunsch::Leicht) && Schlage(0)) return; if (T >= Ende) Frei(); break;
	case ESp::Kritisch: if (T - H_ < .5f && T >= .5f) { Halt(.09f); if (Ort == WR::EOrt::Mauer) TriffGegner(KritNr, 550, 0, Ritter->KlingenPunkt(.8f), true); else TriffKoenig(550, 0, Ritter->KlingenPunkt(.8f), true); } if (T >= (Tragart == 2 ? 2.2f : 2.05f)) Frei(.28f); break;
	case ESp::Rolle:
	{
		if (T < DashLenk && Rn > .25f) { if (bDashZurueck) { bDashZurueck = false; DashGier = LW; } else DashGier += Diff(DashGier, LW) * .3f; } // Stick und Taste kommen selten im selben Bild an
		if (bLock) Drehe(S, Zum, 900 * H_); else if (!bDashZurueck) Drehe(S, DashGier, 1500 * H_); // anvisiert bleibt der Blick am Gegner, sonst dreht er sich in den Dash hinein
		const bool bWegVomZiel = bLock && FMath::Abs(Diff(DashGier, Zum)) > 115; S.P += Vorn(DashGier) * (DashKurve(T) - DashKurve(Vort)) * DashWeg * (bDashZurueck ? .8f : 1) * (DashNah && !bWegVomZiel ? RolleNah : 1);
		HaltungDash = FRotator::NormalizeAxis(HaltungDash + FMath::Clamp(Diff(HaltungDash, Diff(S.Gier, DashGier)), -1800 * H_, 1800 * H_)); if (T > .30f && Vort <= .30f) { Ton->Eins(TEXT("Schritt"), 4, .4f); Fx->Staub(S.P, 3, 30, 20); }
		if (T >= RolleWeiter) { if (Will(EWunsch::Ausweich, RollePuffer) && Weiche()) return; if (Will(EWunsch::Leicht, RollePuffer) && Schlage(0)) return; if (Will(EWunsch::Schwer, RollePuffer) && Schwer()) return; if (Will(EWunsch::Parade) && Pariere()) return; if (Rn > .3f) { Frei(.18f); LaufTempo = E.bSprint && !bLock ? 560 : bLock ? 300 : 350; LaufWinkel = bLock ? Diff(S.Gier, LW) : 0; break; } } // haelt er den Stick, laeuft er ohne Halt weiter
		if (T >= DashEnde) Frei(.16f); break;
	}
	case ESp::Haken: HakenSchritt(H_); break;
	case ESp::Sprung: SprungSchritt(H_); break;
	case ESp::Parade: if (bPariert) { if (Wunsch == EWunsch::Leicht) WunschAlter = 0; if (T > .45f) { Frei(); break; } } if (T < .1f && bLock) Drehe(S, Zum, 700 * H_); if (T > .52f && Will(EWunsch::Ausweich) && Weiche()) return; if (T > .56f && Will(EWunsch::Leicht) && Schlage(0)) return; if (T >= Ende) Frei(); break;
	case ESp::Trank:
	{
		if (!bGeheilt && T >= .72f && Nimmt == TEXT("Vogelkoeder")) { bGeheilt = true; Wirke(Nimmt); Nimmt = NAME_None; }
		if (!bGeheilt && T >= .72f) { bGeheilt = true; Wirke(Nimmt); Nimmt = NAME_None; Ton->Klang(TEXT("Trank"), .8f); Fx->Glut(S.P + FVector(0, 0, 120), 38, 34, 90); Fx->Blitz(S.P + Vorn(S.Gier) * 40 + FVector(0, 0, 160), FLinearColor(1, .66f, .25f), 45, .8f); }
		if (T > .72f && T < 1.25f && FMath::RandRange(0, 7) == 0) Fx->Glut(S.P + FVector(0, 0, 90), 45, 1, 110);
		if (T > 1.2f && Ritter->Flasche && Ritter->Flasche->IsVisible()) { Ritter->Flasche->SetVisibility(false); Ritter->ZeigeSchwert(true); }
		if (Rn > .1f) { S.P += FVector(LaufWelt, 0) * 95 * H_; S.Gang += 95 * H_ / 230; if (!bLock) Drehe(S, LW, 200 * H_); } if (T >= 1.27f && Will(EWunsch::Ausweich) && Weiche()) return; if (T >= Ende) Frei(.2f); break;
	}
	case ESp::Treffer: if (T >= .34f && Will(EWunsch::Ausweich) && Weiche()) return; if (T >= Ende) Frei(); break;
	case ESp::Block: if (E.bBlock) BlockZeit = FMath::Min(6.f, BlockZeit + H_); bBlock = E.bBlock && Ausdauer > 0; if (T >= .22f && Will(EWunsch::Ausweich) && Weiche()) return; if (T >= .24f && Will(EWunsch::Leicht) && Schlage(0)) return; if (T >= Ende) Frei(.1f); break;
	case ESp::Taumel: if (T >= Ende) Frei(.2f); break;
	case ESp::Auf: if (T >= Ende - .05f) Frei(.25f); break;
	default: break;
	}
	if (SZ != ESp::Trank && Ritter->Flasche && Ritter->Flasche->IsVisible()) { Ritter->Flasche->SetVisibility(false); Ritter->ZeigeSchwert(true); }
}

AWRKampfmodus::EErgebnis AWRKampfmodus::TriffSpieler(float Sch, float Feuer, float Kraft, bool bPar, const FVector& Von, const FVector& Pkt, bool bKurz)
{
	if (SZ == ESp::Tod || Unverwundbar()) return EErgebnis::Verfehlt;
	const FVector R = (Von - S.P).GetSafeNormal2D(); const float W = FMath::Abs(Diff(S.Gier, Winkel(R))); const FVector Hier = S.P + FVector(0, 0, 120) + R * 34;
	if (SZ == ESp::Parade && bPar && S.T >= .06f && S.T <= .34f && W < 75 && Ort == WR::EOrt::Mauer) // ParierNr -1: ein Pfeil
	{
		++TestParade; Ton->Klang(TEXT("Parade"), 1); Fx->Funken(Hier + FVector(0, 0, 20), R + FVector(0, 0, .4), 60, true, 1.2f); Halt(.09f); Wackel(.35f); Fx->Blitz(Hier, FLinearColor(1, .8f, .4f), 420, .35f); Ausdauer = FMath::Min(AusdauerMax, Ausdauer + 15); GegnerPariert(ParierNr, R); return EErgebnis::Parade;
	}
	if (SZ == ESp::Parade && bPar && S.T >= .12f && S.T <= .30f && W < 75 && Ort != WR::EOrt::Mauer)
	{
		++TestParade; Ton->Klang(TEXT("Parade"), 1); Fx->Funken(Hier + FVector(0, 0, 20), R + FVector(0, 0, .4), 60, true, 1.2f); Halt(.09f); Wackel(.35f); Fx->Blitz(Hier, FLinearColor(1, .8f, .4f), 420, .35f);
		KZ = EKo::Zurueck; Angriff = -1; Spiele(K, EAkt::K_Zurueck, 1, .06f); K.Gier = Winkel(S.P - K.P); Ausdauer = FMath::Min(AusdauerMax, Ausdauer + 15); TriffKoenig(0, 110, Hier, false); return EErgebnis::Parade;
	}
	Sch *= FMath::Lerp(Wert.Erlitten.W[0], Wert.Erlitten.W[2], FMath::Clamp(Feuer, 0.f, 1.f)); // die Ruestung faengt einen Teil ab
	if ((bBlock || (SZ == ESp::Block && E.bBlock)) && W < 60 && Ausdauer > 0)
	{
		const float Durch = Sch * ((1 - Feuer) * .05f + Feuer * .35f); S.Leben -= Durch; Ausdauer -= Kraft; AusPause = .7f; ++TestSchlag; Ton->Eins(TEXT("Block"), 2, .9f); Fx->Funken(Hier, R, 26); Halt(.05f); Wackel(.12f + Kraft * .003f); S.P -= R * Kraft * .35f;
		if (Ausdauer <= 0) { Ausdauer = 0; SZ = ESp::Taumel; Spiele(S, EAkt::R_Taumeln, 1, .06f); S.Gier = Winkel(R); Ton->Klang(TEXT("Bruch"), .9f); Wackel(.4f); Fx->Funken(Hier, R, 40, true); }
		else { SZ = ESp::Block; Spiele(S, EAkt::R_Blocktreffer, 1, .04f); }
		if (S.Leben > 0) return EErgebnis::Block;
	}
	else
	{
		if (BotArt == TEXT("rolle")) Protokoll(FString::Printf(TEXT("  GETROFFEN von Angriff %d bei %.2f: Zustand %d, Zeit %.2f, Ausdauer %.0f, Abstand %.0f"), Angriff, K.T, int32(SZ), S.T, Ausdauer, FVector::Dist2D(S.P, K.P))); S.Leben -= Sch; ++TestTreffer; HeilRest = 0; Ton->Eins(TEXT("Treffer"), 3, .55f); Ton->Eins(Sch >= 250 ? TEXT("Wucht") : TEXT("Hieb"), 3, .9f); { const FVector q = KDreh.UnrotateVector(-R); Ruck += FVector2D(-.6, q.Y * 1.4) * FMath::Clamp(Sch / 220, .5f, 1.6f); } Fx->Blut(Hier, -R, 16, S.Grund + 1); if (Feuer > 0) { Fx->Glut(Hier, 30, 24, 120); Fx->Blitz(Hier, FLinearColor(1, .3f, .06f), 160, .3f); } Halt(FMath::Clamp(.04f + Sch * .00015f, .04f, .09f)); Wackel(.25f + Sch * .0012f); TrefferRot = 1; S.Stoss = FVector(0, 0, 0);
		if (S.Leben > 0) { S.Gier = FMath::Abs(Diff(S.Gier, Winkel(R))) < 100 ? Winkel(R) : S.Gier; S.Haltung = 100; const bool bHart = Sch >= 300; SZ = bHart ? ESp::Taumel : ESp::Treffer; Spiele(S, bHart ? EAkt::R_Taumeln : EAkt::R_Treffer, bHart ? 1.35f : bKurz ? 1.4f : 1, .05f); }
	}
	if (S.Leben <= 0)
	{
		S.Leben = 0; SZ = ESp::Tod; Spiele(S, EAkt::R_Tod, 1, .12f); Ton->Klang(TEXT("Erloschen"), .9f); Ton->Musik(3, 1.5f); bZiel = false; ++TestTode; ++Stand->Tode; Speichere(); Welle.bAn = false; Ring.bAn = false; Fx->Welle(0, FVector::ZeroVector, 0, FVector::ZeroVector, 0); Fx->Welle(1, FVector::ZeroVector, 0, FVector::ZeroVector, 0); for (int32 i = 0; i < 4; ++i) Fx->ZoneAus(i); Gehe(EAblauf::Verloren);
	}
	return EErgebnis::Treffer;
}

void AWRKampfmodus::Wucht(int32 Wen, float Sch, const FVector& Pkt, const FVector& R, bool bKrit, bool bTot, float Boden)
{
	const float k = bKrit ? 1 : FMath::Clamp((Sch / FMath::Max(Wert.SchadenMal, .1f) - 60) / 250 + (Tragart == 2 ? .15f : 0) + (bTot ? .15f : 0), .15f, .95f); const FVector Quer = HiebR.IsNearlyZero() ? -R : HiebR; // Quer: so zieht die Klinge durch
	Einschlag.Uhr = 0; Einschlag.Kraft = k; Einschlag.Dauer = FMath::Lerp(.034f, .085f, k); Einschlag.P = Pkt; Einschlag.R = Quer; Einschlag.Wen = Wen; Einschlag.bKrit = bKrit; Halt(bKrit ? .17f : FMath::Lerp(.05f, .13f, k)); Wackel(FMath::Lerp(.22f, .62f, k));
	const FVector q = KDreh.UnrotateVector(Quer); Ruck += FVector2D(q.Z, q.Y) * FMath::Lerp(.7f, 2.6f, k); Zoom = FMath::Max(Zoom, FMath::Lerp(1.4f, 6.5f, k));
	if (bKrit) Ton->Klang(TEXT("HiebTief"), 1); else if (k > .42f) Ton->Eins(TEXT("Wucht"), 3, 1, &Pkt); else Ton->Eins(TEXT("Hieb"), 4, .95f, &Pkt);
	Fx->Blut(Pkt, R + FVector(0, 0, .1), 8 + int32(22 * k), Boden, 1 + .5f * k); Fx->Blut(Pkt, Quer + R * .35, 8 + int32(34 * k), Boden, 1.3f + .9f * k); Fx->Funken(Pkt, Quer + R * .5, 3 + int32(7 * k), false, .8f);
	if (static int32 Zahl = 0; !TestOrdner.IsEmpty() && FotoNr < 145 && (bKrit || Zahl++ % 5 == 0)) Foto(bKrit ? TEXT("TrefferKrit") : k > .42f ? TEXT("TrefferSchwer") : TEXT("Treffer"));
	if (APlayerController* P = GetWorld()->GetFirstPlayerController(); P && bController && Einst->Wackeln > .01f) P->PlayDynamicForceFeedback(FMath::Lerp(.35f, 1.f, k) * Einst->Wackeln, FMath::Lerp(.08f, .24f, k), true, true, true, true);
}

void AWRKampfmodus::TriffKoenig(float Sch, float Ha, const FVector& Pkt, bool bKrit)
{
	if (KZ == EKo::Tod || KZ == EKo::Fort || KZ == EKo::Phase) return; Sch *= Wert.SchadenMal; // Waffe, Attribute und Talismane
	const FVector R = (S.P - K.P).GetSafeNormal2D();
	if (Sch > 0)
	{
		K.Leben -= Sch * TestMal; Wucht(-2, Sch, Pkt, R, bKrit, K.Leben <= 0, 1);
		if (Phase == 2 || bKrit) Fx->Glut(Pkt, 20, 14, 140); const FVector Ax = FVector::CrossProduct(FVector::UpVector, FRotator(0, -K.Gier + 90, 0).RotateVector(-R)); K.Stoss += Ax * FMath::Min(20.f, Sch * .075f);
	}
	K.HaltungRuhe = 0; const bool bOffen = KZ == EKo::Bruch || KZ == EKo::Kritisch; if (!bOffen) K.Haltung -= Ha;
	if (K.Leben <= 0)
	{
		K.Leben = 0; KZ = EKo::Tod; Angriff = -1; if (bKrit) SZ = ESp::Kritisch; Spiele(K, EAkt::K_Tod, 1, .15f); K.P.Z = 0; Ton->Klang(TEXT("Koenigstod"), 1); Ton->Musik(3, 1.f); bZiel = false; Welle.bAn = Ring.bAn = false; Fx->Welle(0, FVector::ZeroVector, 0, FVector::ZeroVector, 0); Fx->Welle(1, FVector::ZeroVector, 0, FVector::ZeroVector, 0); for (int32 i = 0; i < 4; ++i) Fx->ZoneAus(i); Halt(.09f); Wackel(.7f); Gehe(EAblauf::Sieg); return;
	}
	if (Phase == 1 && K.Leben <= K.LebenMax * .5f && KZ != EKo::Kritisch) { Phase = 2; KZ = EKo::Phase; Angriff = -1; K.P.Z = 0; Spiele(K, EAkt::K_Phase, 1, .2f); Ton->Klang(TEXT("Knurren1"), 1); Ton->Musik(3, 1.f); for (int32 i = 0; i < 4; ++i) Fx->ZoneAus(i); K.Haltung = K.HaltungMax; return; }
	if (K.Haltung <= 0 && !bOffen) { K.Haltung = K.HaltungMax; KZ = EKo::Bruch; Angriff = -1; K.P.Z = 0; for (int32 i = 0; i < 4; ++i) Fx->ZoneAus(i); Spiele(K, EAkt::K_Bruch, 1, .08f); Ton->Klang(TEXT("Bruch"), 1); Wackel(.55f); Halt(.08f); Fx->Funken(K.P + FVector(0, 0, 230), R, 60, true); }
}

// ---------------------------------------------------------------- Koenig
void AWRKampfmodus::Greife(int32 N)
{
	const FAngriff& A = Angriffe[N]; Angriff = N; Vorletzter = Letzter; Letzter = N; Abkling[N] = A.Ruhe; KZ = EKo::Angriff; bWellen = bLandung = false; const float R = Phase == 2 ? 1.15f : 1; Spiele(K, A.A, N == AAsche ? 1 : R, .2f); K.bKlinge = false;
	// Der Schritt im Schlag passt sich in Grenzen an die Entfernung an, damit nichts durch den Spieler hindurch oder ins Leere geht
	const float d = FVector::Dist2D(S.P, K.P), Weg = AWRFigur::Clip(A.A).Weg.Last().X * Koenig->Mass; if (N == ASprung) { SprungZiel = S.P; } else if (N == AStoss) K.WegMal = FMath::Clamp((d - A.Ideal + 60) / FMath::Max(Weg, 1.f), .5f, 1.9f); else if (Weg > 20) K.WegMal = FMath::Clamp((d - A.Ideal * .55f) / (Weg * .6f), .35f, 1.35f);
	if (N == ATritt || N == AAsche) K.WegMal = N == AAsche ? 1 : FMath::Clamp((d - 130) / 60.f, .3f, 1.5f);
	FIntPoint& Z = TestAngriffe.FindOrAdd(N); ++Z.X; if (FMath::RandRange(0, 2) == 0 || N == AVernichtung) Ton->Eins(TEXT("Knurren"), 3, .55f, &K.P);
}

void AWRKampfmodus::KoenigDenkt(float H_)
{
	const float d = FVector::Dist2D(S.P, K.P), Zum = Winkel(S.P - K.P), Wi = FMath::Abs(Diff(K.Gier, Zum)); Geduld -= H_; if (d < 190) WenigNah += H_; else WenigNah = FMath::Max(0.f, WenigNah - H_);
	// Bewegung: heran, umkreisen oder Abstand nehmen
	if ((SeiteUhr -= H_) < 0) { SeiteUhr = Zf(1.2f, 3.f); Seite = FMath::RandBool() ? 1 : -1; }
	FVector2D L(0, 0); float V = 0; if (d > 560) { L = FVector2D(1, Seite * .15f); V = Phase == 2 ? 300 : 255; } else if (d > 330) { L = FVector2D(.55f, Seite); V = 190; } else if (d < 165) { L = FVector2D(-1, Seite * .4f); V = 170; } else { L = FVector2D(.05f, Seite); V = 160; }
	KLauf = FMath::Lerp(KLauf, L.GetSafeNormal(), 1 - FMath::Exp(-4 * H_)); KoenigTempo = FMath::FInterpConstantTo(KoenigTempo, V, H_, 420); Drehe(K, Zum, (Wi > 70 ? 190 : 125) * H_);
	bool bT = false; const FVector Neu = K.P + (Vorn(K.Gier) * KLauf.X + Vorn(K.Gier + 90) * KLauf.Y) * KoenigTempo * H_; K.P = Welt->Raus(Neu, RadK + 20, WR::EOrt::Saal, &bT); if (bT && SeiteUhr < 2.4f) { Seite = -Seite; SeiteUhr = 2.5f; }
	if (Geduld > 0 || S.Leben <= 0 || Ablauf != EAblauf::Kampf) return;
	// Angriff waehlen: Entfernung, Ruhezeiten, Wiederholung und sichtbares Verhalten des Spielers
	float G[AZahl], Sum = 0; const bool bTrinkt = SZ == ESp::Trank && S.T > .35f, bHinten = Wi > 105;
	for (int32 i = 0; i < AZahl; ++i)
	{
		const FAngriff& A = Angriffe[i]; G[i] = 0; if (A.Phase > Phase || Abkling[i] > 0 || d < A.Nah || d > A.Fern) continue; float g = A.Gewicht; if (i == Letzter) g *= .15f; else if (i == Vorletzter) g *= .5f;
		if (i == ATritt) g *= 1 + BlockZeit * 1.3f + (WenigNah > 2.5f ? 1.5f : 0); if (i == AVernichtung && BlockZeit > 2) g *= 1.7f; if (bTrinkt && (i == AStoss || i == ASturm || i == ASprung)) g *= 2.2f; if (bHinten) g *= i == AHieb || i == AAsche ? 1.3f : .1f; if (i == AAsche && (K.Leben / K.LebenMax > .42f)) g *= .4f;
		if ((i == ASturm || i == ASprung) && Welt->Sicht(K.P + FVector(0, 0, 150), S.P + FVector(0, 0, 150), WR::EOrt::Saal) < .97f) g = 0; G[i] = g; Sum += g;
	}
	if (BotArt == TEXT("rolle") && TestNur >= 0 && Phase >= Angriffe[TestNur].Phase) { if (d >= Angriffe[TestNur].Nah && d <= Angriffe[TestNur].Fern && Wi < 40) Greife(TestNur); return; }
	if (TestNur >= 0) { if (Phase == 1) K.Leben = FMath::Min(K.Leben, K.LebenMax * .5f + 1); else if (d > 500 && Wi < 40) { Greife(TestNur); return; } } // Selbsttest: nur dieser Angriff
	if (Sum <= 0 || (Wi > 60 && !bHinten)) { Geduld = .15f; return; }
	float r = FMath::FRand() * Sum; for (int32 i = 0; i < AZahl; ++i) if (G[i] > 0 && (r -= G[i]) <= 0) { if (i == ASturm) { KZ = EKo::Anlauf; Anlauf = 0; Spiele(K, EAkt::Keine, 1, .25f); Ton->Eins(TEXT("Knurren"), 3, .7f, &K.P); } else Greife(i); return; }
}

/** Tempo des Koenigs an einer Stelle seines Angriffs. In Kombos holt er zwischen zwei Schlaegen so langsam aus, dass jeder einzeln mit der Rolle zu schaffen ist. */
float AWRKampfmodus::KoenigRate(float T) const
{
	const float R = Phase == 2 ? 1.15f : 1; if (Angriff == AAsche) return 1; if (Angriff != ADreifach && Angriff != AHinrichtung) return R;
	const TArray<FVector2f>& F = AWRFigur::Clip(Angriffe[Angriff].A).Fenster;
	for (int32 i = 1; i < F.Num(); ++i) { const float Von = F[i - 1].Y, Bis = F[i].X - .04f; if (T >= Von && T < Bis) return FMath::Min(R, (Bis - Von) / (KomboAbstand - (F[i].X - F[i - 1].X - Bis + Von) / R)); }
	return R;
}

void AWRKampfmodus::KoenigSchritt(float H_)
{
	if (KZ == EKo::Angriff && Angriff >= 0) K.Rate = KoenigRate(K.T);
	for (float& A : Abkling) A = FMath::Max(0.f, A - H_); K.HaltungRuhe += H_; if (K.HaltungRuhe > 6) K.Haltung = FMath::Min(K.HaltungMax, K.Haltung + 30 * H_);
	const float Zum = Winkel(S.P - K.P); const float Ta = K.T; if (K.Akt != EAkt::Keine) { if (Angriff == ASprung) { K.T += H_ * K.Rate; } else Vor(K, H_, Koenig->Mass); } const float T = K.T, Ende = K.Akt == EAkt::Keine ? 0 : AWRFigur::Clip(K.Akt).Dauer;
	auto Bei = [&](float X) { return Ta < X && T >= X; }; auto Frei = [&](float G) { KZ = EKo::Frei; Angriff = -1; K.P.Z = 0; Spiele(K, EAkt::Keine, 1, .3f); Geduld = G; KoenigTempo = 0; };
	auto Gang = [&](float V, EAkt A) { const double Alt = K.Gang; K.Gang += V * H_ / (AWRFigur::Clip(A).Schritt * Koenig->Mass); if (FMath::FloorToInt(Alt * 2 + .5) != FMath::FloorToInt(K.Gang * 2 + .5) && V > 40) { Ton->Eins(TEXT("SchrittK"), 3, .55f, &K.P); const float d = FVector::Dist2D(S.P, K.P); if (d < 700) Wackel(.05f * (1 - d / 700)); Fx->Staub(K.P, 2, 50, 26); } };
	switch (KZ)
	{
	case EKo::Schlaf: if (T >= Ende) K.T = 0; break;
	case EKo::Erwacht: Glut = FMath::FInterpTo(Glut, 2.6f, H_, 1.2f); if (T >= Ende - .05f) { Glut = 2.6f; Frei(1.f); break; } if (Bei(2.2f)) { Ton->Klang(TEXT("Bruch"), .5f, .8f, &K.P); Fx->Funken(K.P + Vorn(K.Gier) * 65, FVector(0, 0, 1), 30); Wackel(.2f); } break;
	case EKo::Frei: KoenigDenkt(H_); if (KZ == EKo::Frei) Gang(KoenigTempo, EAkt::K_Geh0); break;
	case EKo::Anlauf:
	{
		Anlauf += H_; const float d = FVector::Dist2D(S.P, K.P); KoenigTempo = FMath::FInterpConstantTo(KoenigTempo, Phase == 2 ? 760 : 680, H_, 900); KLauf = FVector2D(1, 0); Drehe(K, Zum, 105 * H_); K.P += Vorn(K.Gier) * KoenigTempo * H_; Gang(KoenigTempo, EAkt::K_Renn); bool bT; Welt->Raus(K.P, RadK, WR::EOrt::Saal, &bT);
		if (d < 440 && FMath::Abs(Diff(K.Gier, Zum)) < 50) Greife(ASturm); else if (Anlauf > 3.f || bT) Frei(.4f); break;
	}
	case EKo::Angriff:
	{
		const FAngriff& A = Angriffe[Angriff]; const TArray<FVector2f>& F = AWRFigur::Clip(A.A).Fenster; const float Sperre = Angriff == AVernichtung ? .24f : .13f;
		// Dem Spieler folgen nur zwischen den Schlaegen, nie im Schwung
		if (Angriff != ASprung && Angriff != AAsche) for (int32 i = 0; i < F.Num(); ++i) if (T < F[i].X - Sperre && T > (i ? F[i - 1].Y + .12f : -1.f)) { Drehe(K, Zum, (Phase == 2 ? 165 : 140) * H_); break; }
		for (int32 i = 0; i < F.Num(); ++i) if (Bei(F[i].X - .03f)) { Ton->Eins(TEXT("SchwungK"), 2, .85f, &K.P); if (Phase == 2) Ton->Klang(TEXT("Feuerwelle"), .28f, 1.4f, &K.P); }
		if ((Angriff == AVernichtung && Bei(1.52f)) || (Angriff == ADreifach && Bei(2.49f)) || (Angriff == AHinrichtung && Bei(3.57f))) { const FVector O = K.P + Vorn(K.Gier) * 330; Ton->Klang(TEXT("Boden"), .95f, 1, &O); Wackel(.6f); Fx->Staub(O, 26, 200, 60); Fx->Fleck(FVector(O.X, O.Y, 1), 110, true); Fx->Funken(O, FVector(0, 0, 1), 30); }
		if (Angriff == AWelle && Bei(1.24f)) { Welle.bAn = true; Welle.bGetroffen = false; Welle.R = Vorn(K.Gier); Welle.P = K.P + Welle.R * 220; Welle.P.Z = 0; Welle.Weg = 0; Ton->Klang(TEXT("Feuerwelle"), 1, 1, &K.P); Wackel(.35f); }
		if (Angriff == ASprung)
		{
			constexpr float Ab = .62f, An = 1.45f; const FWRClip& C = AWRFigur::Clip(A.A); if (T < Ab) { Drehe(K, Zum, 170 * H_); SprungZiel = S.P + FVector(S.P - S.Vorher).GetClampedToMaxSize(4) / H_ * .25f; SprungZiel = Welt->Raus(SprungZiel - Vorn(K.Gier) * 150, RadK, WR::EOrt::Saal); SprungZiel.Z = 0; }
			else if (T < An) { const float t0 = (Ta - Ab) / (An - Ab), t1 = (T - Ab) / (An - Ab); K.P += (SprungZiel - FVector(K.P.X, K.P.Y, 0)) * FMath::Clamp((t1 - t0) / FMath::Max(1 - t0, .01f), 0.f, 1.f); K.P.Z = C.WegBei(T).Z * Koenig->Mass; Drehe(K, Winkel(SprungZiel - K.P), 60 * H_); }
			else K.P.Z = 0;
			const FVector L = SprungZiel + Vorn(K.Gier) * 150; if (T > .35f && T < An) Fx->Zone(0, L, 270, FMath::Clamp((T - .35f) / (An - .35f), 0.f, 1.f), 1, 0);
			if (Bei(An)) { bLandung = true; Fx->Zone(0, L, 270, 1, 0, 1); if (FVector::Dist2D(S.P, L) < 270) TriffSpieler(350, A.Feuer, A.Kraft[0], false, K.P, L); Ring = { true, false, L, 200, 640, 900, 130 }; Ton->Klang(TEXT("Explosion"), .9f, 1.2f, &L); Wackel(.9f); Fx->Staub(L, 40, 330, 75); Fx->Fleck(FVector(L.X, L.Y, 1), 190, true); Fx->Glut(L, 90, 60, 260); Fx->Blitz(L + FVector(0, 0, 90), FLinearColor(1, .32f, .07f), 700, .5f); }
			if (T > An) Fx->Zone(0, L, 270, 1, 0, FMath::Max(0.f, 1 - (T - An) * 3.5f));
		}
		if (Angriff == AAsche)
		{
			constexpr float R_ = 900; if (Bei(.66f)) { Ton->Klang(TEXT("Bruch"), .8f, .8f, &K.P); Wackel(.4f); } if (T > .62f && T < 3.14f) { const float f = (T - .62f) / 2.52f; Fx->Zone(1, K.P, R_, f, FMath::Min(1.f, f * 5), 0); Beben = FMath::Max(Beben, .10f + f * .16f); if (FMath::FRand() < .5f) { const float a = Zf(0, 2 * PI), r = Zf(300, 900); Fx->Glut(K.P + FVector(FMath::Cos(a) * r, FMath::Sin(a) * r, 10), 10, 1, 190); } }
			if (Bei(3.14f)) { Ring = { true, false, K.P, 40, R_, 2600, 300 }; Ton->Klang(TEXT("Explosion"), 1, .9f, &K.P); Wackel(1); Fx->Blitz(K.P + FVector(0, 0, 160), FLinearColor(1, .34f, .08f), 1500, .8f); Fx->Glut(K.P + FVector(0, 0, 60), 180, 130, 420); Fx->Staub(K.P, 50, 700, 95); Fx->Fleck(FVector(K.P.X, K.P.Y, 1), 420, true); } if (T > 3.14f) Fx->Zone(1, K.P, R_, 1, 0, FMath::Max(0.f, 1 - (T - 3.14f) * 3));
		}
		if (!TestOrdner.IsEmpty() && T >= Ende - .04f && FVector::Dist2D(S.P, K.P) < 500) Protokoll(FString::Printf(TEXT("  %s: getroffen %d von %d, Abstand %.0f, Winkel %.0f"), A.Name, FMath::CountBits(K.Getroffen), F.Num(), FVector::Dist2D(S.P, K.P), Diff(K.Gier, Zum)));
		if (T >= Ende - .04f) { for (int32 i = 0; i < 2; ++i) Fx->ZoneAus(i); Frei(Phase == 2 ? Zf(.10f, .65f) : Zf(.35f, 1.25f)); }
		break;
	}
	case EKo::Zurueck: if (T >= Ende - .05f) Frei(.35f); break;
	case EKo::Bruch: if (T >= Ende - .05f) Frei(.5f); break;
	case EKo::Kritisch: if (T >= Ende - .05f) { K.Haltung = K.HaltungMax; if (Phase == 1 && K.Leben <= K.LebenMax * .5f) { Phase = 2; KZ = EKo::Phase; Spiele(K, EAkt::K_Phase, 1, .25f); Ton->Musik(3, 1); } else Frei(.7f); } break;
	case EKo::Phase:
		if (Bei(.6f)) { Ton->Klang(TEXT("Boden"), 1, .8f, &K.P); Wackel(.8f); Fx->Staub(K.P, 40, 420, 80); Fx->Funken(K.P + Vorn(K.Gier) * 60, FVector(0, 0, 1), 60, true); }
		if (T > .7f && T < 3.6f) { Beben = FMath::Max(Beben, .22f); Glut = FMath::Lerp(2.6f, 9.f, (T - .7f) / 2.9f); Welt->Wut = FMath::Max(Welt->Wut, (T - .7f) / 3.6f * .9f); if (FMath::FRand() < .7f) { const float a = Zf(0, 2 * PI), r = Zf(60, 500); Fx->Glut(K.P + FVector(FMath::Cos(a) * r, FMath::Sin(a) * r, 8), 8, 1, 230); Fx->Asche(K.P + FVector(FMath::Cos(a) * r, FMath::Sin(a) * r, 8), 8, 1); } }
		if (Bei(3.0f)) { Ton->Klang(TEXT("Erwachen"), 1, 1.1f); Ton->Musik(2, 1.2f); } if (Bei(3.7f)) { Wackel(.9f); Fx->Blitz(K.P + FVector(0, 0, 200), FLinearColor(1, .3f, .06f), 1200, .9f); Ton->Klang(TEXT("Feuerwelle"), 1); Fx->Glut(K.P + FVector(0, 0, 150), 120, 120, 320); { const FVector R = (S.P - K.P).GetSafeNormal2D(); if (FVector::Dist2D(S.P, K.P) < 330) S.P += R * 60; } }
		if (T >= Ende - .05f) { Glut = 9; Frei(.4f); Abkling[AAsche] = 12; } break;
	default: break;
	}
	if (Phase == 2 && KZ != EKo::Tod) { Fx->GlutDichte = Welt->Wut; Ton->Dunkelfeuer = Welt->Wut; }
	Koenig->SetzeGlut(Glut * (.92f + .12f * FMath::Sin(GetWorld()->GetTimeSeconds() * 7)));
}

// ---------------------------------------------------------------- Treffer
static bool KlingeTrifft(const FVector& A0, const FVector& B0, const FVector& A1, const FVector& B1, const FVector& U, const FVector& O, float R, FVector& Wo)
{
	double Best = 1e9; for (int32 i = 0; i <= 4; ++i) { const float t = i / 4.f; FVector p, q; FMath::SegmentDistToSegmentSafe(FMath::Lerp(A0, A1, t), FMath::Lerp(B0, B1, t), U, O, p, q); const double d = FVector::Dist(p, q); if (d < Best) { Best = d; Wo = q + (p - q).GetSafeNormal() * R * .8f; } } return Best < R;
}
void AWRKampfmodus::Klingen(float H_)
{
	auto Lage = [this](FKoerper& X, const AWRFigur& F, FVector& G, FVector& Sp) { F.Klinge(X.P, X.Gier, AWRFigur::Clip(X.Akt).WaffeBei(X.T), G, Sp); };
	// Spieler gegen Koenig
	if (SZ == ESp::Leicht || SZ == ESp::Schwer)
	{
		FVector G, Sp; Lage(S, *Ritter, G, Sp); const TArray<FVector2f>& F = AWRFigur::Clip(S.Akt).Fenster; const bool bAn = F.Num() && S.T >= F[0].X && S.T <= F[0].Y;
		if (F.Num() && S.T > F[0].X - .06f && S.T < F[0].Y + .05f) Ritter->SpurPunkt(G, Sp, bAufgeladen ? .5f : .28f);
		if (S.bKlinge && !Sp.Equals(S.KlingeS, .5)) HiebR = (Sp - S.KlingeS).GetSafeNormal();
		if (bAn && S.bKlinge && !(S.Getroffen & 1) && KZ != EKo::Fort && KZ != EKo::Tod && KZ != EKo::Schlaf)
		{
			FVector Wo; const float Mass = Koenig->Mass; if (KlingeTrifft(S.KlingeG, S.KlingeS, G, Sp, K.P + FVector(0, 0, 25 * Mass), K.P + FVector(0, 0, (KZ == EKo::Bruch ? 105 : 160) * Mass), 36 * Mass + 8, Wo)) { S.Getroffen |= 1; if (KZ != EKo::Phase && KZ != EKo::Erwacht) { if (SZ == ESp::Leicht) TriffKoenig(95, Leicht[int32(Laden)].Haltung, Wo, false); else TriffKoenig(bAufgeladen ? 300 : 190, bAufgeladen ? 125 : 62, Wo, false); } else { Fx->Funken(Wo, S.P - K.P, 20); Ton->Eins(TEXT("Block"), 2, .5f); } }
		}
		S.KlingeG = G; S.KlingeS = Sp; S.bKlinge = true;
	}
	else S.bKlinge = false;
	// Koenig gegen Spieler
	if (KZ == EKo::Angriff && Angriff >= 0)
	{
		const FAngriff& A = Angriffe[Angriff]; FVector G, Sp; Lage(K, *Koenig, G, Sp); const FVector Hand = G; G -= (Sp - G).GetSafeNormal() * 55; /* auch Heft und Unterarm treffen, sonst waere ganz nah am Koenig ein sicherer Fleck */ const TArray<FVector2f>& F = AWRFigur::Clip(K.Akt).Fenster;
		for (int32 i = 0; i < F.Num(); ++i)
		{
			if (Angriff == AAsche || Angriff == ATritt) break; if (K.T > F[i].X - .08f && K.T < F[i].Y + .06f) Koenig->SpurPunkt(Hand, Sp, Phase == 2 ? .34f : .30f);
			if (Angriff == ASprung || K.T < F[i].X || K.T > F[i].Y || !K.bKlinge || (K.Getroffen & (1 << i))) continue;
			const bool bTief = SZ == ESp::Rolle && S.T < .42f; FVector Wo; if (!KlingeTrifft(K.KlingeG, K.KlingeS, G, Sp, S.P + FVector(0, 0, 18), S.P + FVector(0, 0, bTief ? 120 : 158), 33 + 9, Wo)) continue;
			if (Welt->Sicht(K.P + FVector(0, 0, 120), S.P + FVector(0, 0, 120), WR::EOrt::Saal) < .9f) continue; // Saeule dazwischen
			const EErgebnis Er = TriffSpieler(A.Schaden[i], Phase == 2 ? FMath::Max(A.Feuer, .3f) : A.Feuer, A.Kraft[i], (A.Parierbar >> i) & 1, K.P, Wo); if (Er != EErgebnis::Verfehlt) { K.Getroffen |= 1 << i; if (Er == EErgebnis::Treffer) ++TestAngriffe.FindOrAdd(Angriff).Y; } if (Angriff < 0) return;
		}
		if (Angriff == ATritt && K.T >= F[0].X && K.T <= F[0].Y && !(K.Getroffen & 1)) { const float d = FVector::Dist2D(S.P, K.P); if (d < 235 && FMath::Abs(Diff(K.Gier, Winkel(S.P - K.P))) < 42) { const EErgebnis Er = TriffSpieler(A.Schaden[0], 0, A.Kraft[0], false, K.P, S.P); if (Er != EErgebnis::Verfehlt) { K.Getroffen |= 1; if (Er == EErgebnis::Treffer) ++TestAngriffe.FindOrAdd(Angriff).Y; S.P += (S.P - K.P).GetSafeNormal2D() * 25; } } }
		K.KlingeG = G; K.KlingeS = Sp; K.bKlinge = true;
	}
	else K.bKlinge = false;
}
void AWRKampfmodus::Gefahren(float H_)
{
	if (Welle.bAn)
	{
		const float V = 1250; Welle.P += Welle.R * V * H_; Welle.Weg += V * H_; const float A = FMath::Min(1.f, Welle.Weg / 150) * FMath::Clamp((2100 - Welle.Weg) / 500, 0.f, 1.f); Fx->Welle(0, Welle.P, Winkel(Welle.R), FVector(1, 440, 230 * FMath::Min(1.f, Welle.Weg / 200)), A);
		if (FMath::FRand() < .5f) { const FVector Q(-Welle.R.Y, Welle.R.X, 0); Fx->Flamme(Welle.P + Q * Zf(-200, 200) + FVector(0, 0, 25), Welle.R * 300, 42); }
		const FVector d = S.P - Welle.P; const float Tief_ = d | Welle.R, Quer = FMath::Abs(d.X * -Welle.R.Y + d.Y * Welle.R.X); if (!Welle.bGetroffen && FMath::Abs(Tief_) < 50 && Quer < 205) { if (TriffSpieler(240, 1, 45, false, Welle.P - Welle.R * 200, S.P) != EErgebnis::Verfehlt) { Welle.bGetroffen = true; ++TestAngriffe.FindOrAdd(AWelle).Y; } }
		bool bT; Welt->Raus(Welle.P, 5, WR::EOrt::Saal, &bT); if (Welle.Weg > 2100 || (bT && (FMath::Abs(Welle.P.Y) > 1540 || Welle.P.X > 8500 || Welle.P.X < 4600))) { Welle.bAn = false; Fx->Welle(0, Welle.P, 0, FVector::OneVector, 0); }
	}
	if (Ring.bAn)
	{
		Ring.R += Ring.Tempo * H_; const float A = FMath::Clamp((Ring.Bis - Ring.R) / (Ring.Bis * .35f), 0.f, 1.f); Fx->Welle(1, Ring.P, 0, FVector(Ring.R, Ring.R, Ring.Schaden > 200 ? 260 : 110), A);
		if (!Ring.bGetroffen && FMath::Abs(FVector::Dist2D(S.P, Ring.P) - Ring.R) < FMath::Max(35.f, Ring.Tempo * H_ * 1.5f)) { const EErgebnis Er = TriffSpieler(Ring.Schaden, 1, Ring.Schaden * .23f, false, Ring.P, S.P, true); if (Er != EErgebnis::Verfehlt) { Ring.bGetroffen = true; ++TestAngriffe.FindOrAdd(Ring.Schaden > 200 ? AAsche : ASprung).Y; } }
		if (Ring.R >= Ring.Bis) { Ring.bAn = false; Fx->Welle(1, Ring.P, 0, FVector::OneVector, 0); }
	}
}

// ---------------------------------------------------------------- Bild
void AWRKampfmodus::HaltungSetzen(AWRFigur& F, FKoerper& X, bool bK, float Z)
{
	FWRHaltung& A = F.Haltung(); A.Unten.Reset(); A.Schnitt = X.Schnitt; A.Uebergang = FMath::Max(X.Uebergang, .001f); A.Stoss = X.Stoss; A.KopfGroesse = bK ? .92f : 1; A.ObenGewicht = 0;
	auto Laeufe = [&](EAkt Basis, int32 Je, float Wi, double Gang, float G) { const float w = FMath::Fmod(Wi / 45 + 16, 8.f); const int32 a = int32(w) % 8, b = (a + 1) % 8; const float f = w - FMath::FloorToFloat(w); for (const auto& [n, g] : { TPair<int32, float>(a, 1 - f), TPair<int32, float>(b, f) }) if (g * G > .01f) A.Unten.Add({ AWRFigur::Clip(EAkt(int32(Basis) + n * Je)).Folge, FMath::Fmod(Gang, 1.) * AWRFigur::Clip(EAkt(int32(Basis) + n * Je)).Laenge, g * G, true }); };
	const float Ruhe = GetWorld()->GetTimeSeconds();
	if (bK)
	{
		if (X.Akt != EAkt::Keine) { const FWRClip& C = AWRFigur::Clip(X.Akt); A.Unten.Add({ C.Folge, C.FolgeZeit(X.T), 1, X.Akt == EAkt::K_Knien }); return; }
		const float v = KoenigTempo, G = FMath::Clamp(v / 150, 0.f, 1.f); if (KZ == EKo::Anlauf) { const float r = FMath::Clamp((v - 250) / 300, 0.f, 1.f); A.Unten.Add({ AWRFigur::Clip(EAkt::K_Renn).Folge, FMath::Fmod(X.Gang, 1.) * AWRFigur::Clip(EAkt::K_Renn).Laenge, r, true }); Laeufe(EAkt::K_Geh0, 1, 0, X.Gang, 1 - r); return; }
		if (G < 1) A.Unten.Add({ AWRFigur::Clip(EAkt::K_Ruhe).Folge, Ruhe, 1 - G, true }); if (G > 0) Laeufe(EAkt::K_Geh0, 1, FMath::RadiansToDegrees(FMath::Atan2(KLauf.Y, KLauf.X)), X.Gang, G); return;
	}
	const FTrage& Tr = Trage(); const bool bTrank = SZ == ESp::Trank; BlockGewicht = FMath::FInterpConstantTo(BlockGewicht, bBlock && SZ == ESp::Frei ? 1.f : 0.f, Z, 9);
	if (SZ == ESp::Rolle) // Dash: die zwei naechsten der acht Richtungen, stufenlos gemischt
	{
		const int32 Basis = int32(Tragart == 2 ? EAkt::Z_Dash0 : EAkt::R_Dash0); const float w = FMath::Fmod(HaltungDash / 45 + 16, 8.f); const int32 a = int32(w) % 8; const float f = w - FMath::FloorToFloat(w);
		for (const auto& [n, g] : { TPair<int32, float>(a, 1 - f), TPair<int32, float>((a + 1) % 8, f) }) if (g > .01f) { const FWRClip& C = AWRFigur::Clip(EAkt(Basis + n)); A.Unten.Add({ C.Folge, C.FolgeZeit(X.T), g, false }); } return;
	}
	if (X.Akt != EAkt::Keine && !bTrank) { const FWRClip& C = AWRFigur::Clip(X.Akt); A.Unten.Add({ C.Folge, C.FolgeZeit(X.T), 1, false }); if (BlockGewicht > 0) { A.Oben = { AWRFigur::Clip(EAkt::R_Block).Folge, 0, 1, false }; A.ObenGewicht = BlockGewicht; } return; }
	const float v = bTrank ? LaufWelt.Size() * 95 : LaufTempo, G = FMath::Clamp(v / 110, 0.f, 1.f), L = FMath::Clamp((v - 190) / 90, 0.f, 1.f), R = FMath::Clamp((v - 430) / 120, 0.f, 1.f); const float Wi = bTrank && v > 1 ? Winkel(FVector(LaufWelt, 0)) - S.Gier : LaufWinkel;
	if (G < 1) A.Unten.Add({ AWRFigur::Clip(Tr.Ruhe).Folge, Ruhe, 1 - G, true }); if (G * (1 - L) > 0) Laeufe(Tr.Geh, 2, Wi, X.Gang, G * (1 - L)); if (L * (1 - R) > 0) Laeufe(Tr.Lauf, 2, Wi, X.Gang, L * (1 - R)); if (R > 0) A.Unten.Add({ AWRFigur::Clip(Tr.Renn).Folge, FMath::Fmod(X.Gang, 1.) * AWRFigur::Clip(Tr.Renn).Laenge, R, true });
	if (bTrank) { const FWRClip& C = AWRFigur::Clip(EAkt::R_Trank); A.Oben = { C.Folge, C.FolgeZeit(X.T), 1, false }; A.ObenGewicht = 1; } else if (BlockGewicht > 0) { A.Oben = { AWRFigur::Clip(EAkt::R_Block).Folge, 0, 1, false }; A.ObenGewicht = BlockGewicht; }
}

void AWRKampfmodus::Zeichne(float Z, float A)
{
	if (bRegie) S.P = S.Vorher = RegieP + FVector(0, 0, S.Akt == EAkt::Keine || bLiegend ? 0 : AWRFigur::Clip(S.Akt).WegBei(S.T).Z * Ritter->Mass); Fx->Grund = Ort == WR::EOrt::Mauer || Ort == WR::EOrt::Traum ? S.Grund : 0; Ritter->Boden = Ort == WR::EOrt::Hub || Ort == WR::EOrt::Traum || Ort == WR::EOrt::Mauer ? S.Grund : Ablauf == EAblauf::Flug ? -1e5f : 0;
	HaltungSetzen(*Ritter, S, false, Z); if (KZ != EKo::Fort) HaltungSetzen(*Koenig, K, true, Z);
	const FVector Zug = Ablauf == EAblauf::Flug ? -Drache->GetActorForwardVector() * 900 : Ort == WR::EOrt::Hof ? FVector(-160, 60, 0) : Ort == WR::EOrt::Mauer && S.P.X > WR::Mauer.X + 600 ? FVector(-70, 110, 0) : FVector(-26, 12, 0); Ritter->Wind = Zug; Koenig->Wind = FVector(-30, 15, Phase == 2 ? 90 : 0);
	Ritter->Zeige(FMath::Lerp(S.Vorher, S.P, A), S.GierVorher + Diff(S.GierVorher, S.Gier) * A, Z); if (KZ != EKo::Fort) Koenig->Zeige(FMath::Lerp(K.Vorher, K.P, A) + Zittern(-2), K.GierVorher + Diff(K.GierVorher, K.Gier) * A, Z);
	if (Phase == 2 && KZ != EKo::Fort && KZ != EKo::Tod && Z > 0 && (KZ != EKo::Phase || K.T > 2.4f)) { LebtAscheUhr += Z; while (LebtAscheUhr > .008f) { LebtAscheUhr -= .008f; const float a = FMath::FRand(); Fx->Flamme(Koenig->KlingenPunkt(a) + FMath::VRand() * 5, FVector::ZeroVector, FMath::Lerp(17.f, 11.f, a)); } }
	Welt->Schritt(Z, KOrt); Fx->Schritt(Z, KOrt, KFokus + KDreh.Vector() * 500 - FVector(0, 0, 100)); if (Truppe.Num()) ZeichneMauer(Z, A); if (Ort != WR::EOrt::Mauer) ZielPunkt = Koenig->Knochen(TEXT("spine_04"));
}

void AWRKampfmodus::Kamera(float D, float A, const FWREingabe& In)
{
	const FVector P = FMath::Lerp(S.Vorher, S.P, A) + FVector(0, 0, SZ == ESp::Rast ? 110 : 150); KFokus.X = FMath::FInterpTo(KFokus.X, P.X, D, 14); KFokus.Y = FMath::FInterpTo(KFokus.Y, P.Y, D, 14); KFokus.Z = FMath::FInterpTo(KFokus.Z, P.Z, D, 7); const bool bLock = bZiel && ZielDa(); const FKoerper& Zi = ZielK();
	if (bLock)
	{
		const FVector Q = FMath::Lerp(Zi.Vorher, Zi.P, A) - P; const float d = FMath::Max(Q.Size2D(), 120.), Soll = Winkel(Q); KGier += Diff(KGier, Soll) * (1 - FMath::Exp(-7.5f * D)); const float N = FMath::Clamp(-13.f + 7 * FMath::Clamp((d - 200) / 700, 0.f, 1.f), -16.f, -4.f); KNick = FMath::FInterpTo(KNick, S.P.Z - Zi.P.Z > 400 ? FMath::Clamp(-FMath::RadiansToDegrees(FMath::Atan2(float(S.P.Z - Zi.P.Z), d)) + 6, -58.f, -8.f) : N, D, 5); KWeiteSoll = FMath::Lerp(500.f, 440.f, FMath::Clamp((d - 250) / 500, 0.f, 1.f));
	}
	else { KGier += In.Blick.X; KNick = FMath::Clamp(KNick + In.Blick.Y, -62.f, 38.f); KWeiteSoll = 400; }
	const bool bGw = bLock && Ort == WR::EOrt::Mauer; const bool bEmpore = AufEmpore(); if (bEmpore) KWeiteSoll = 185; else if (bGw) KWeiteSoll = FMath::Max(KWeiteSoll, 440.f); // dahinter ist gleich die Wand, er schaut ueber die Schulter hinab
	KGier = FRotator::NormalizeAxis(KGier); const FRotator R(KNick, KGier, 0); const FVector Schulter = KFokus + FRotator(0, KGier, 0).RotateVector(FVector(0, bEmpore ? 62 : bGw ? 104 : bLock ? 74 : 36, bEmpore ? 42 : bGw ? 46 : bLock ? 30 : 16)), Ziel = Schulter - R.Vector() * KWeiteSoll;
	const float Seitlich = Welt->Sicht(KFokus, Schulter, Ort); const FVector Sch = FMath::Lerp(KFokus, Schulter, Seitlich); const float T = Welt->Sicht(Sch, Ziel, Ort) * KWeiteSoll; KWeite = T < KWeite ? FMath::FInterpTo(KWeite, T, D, 26) : FMath::FInterpTo(KWeite, T, D, 4.5f);
	FVector O = Sch - R.Vector() * FMath::Min(KWeite, T + 6); FRotator B = R; float Fov = Einst->Sichtfeld + (bRennt ? 4 : 0);
	if (Film > 0) { const float f = FMath::SmoothStep(0.f, 1.f, Film); O = FMath::Lerp(O, FilmOrt, f); B = FQuat::Slerp(B.Quaternion(), (FilmBlick - O).Rotation().Quaternion(), f).Rotator(); Fov = FMath::Lerp(Fov, 58.f, f); }
	Beben = FMath::Max(0.f, Beben - D * 1.5f); const float w = Beben * Beben * Einst->Wackeln; const double t = GetWorld()->GetTimeSeconds() * 19; O += B.RotateVector(FVector(0, FMath::PerlinNoise1D(t) * 20, FMath::PerlinNoise1D(t + 40) * 20)) * w; B.Pitch += FMath::PerlinNoise1D(t + 80) * 3.2f * w; B.Yaw += FMath::PerlinNoise1D(t + 120) * 3.2f * w; B.Roll = FMath::PerlinNoise1D(t + 160) * 2.4f * w;
	KFov = FMath::FInterpTo(KFov, Fov, D, 5); KOrt = O; KDreh = B; // der Ruck eines Treffers kommt obendrauf und klingt schnell ab
	Einschlag.Uhr += D; if (Stopp <= 0) { Ruck *= FMath::Exp(-10 * D); Zoom *= FMath::Exp(-8 * D); } B.Pitch += Ruck.X * Einst->Wackeln; B.Yaw += Ruck.Y * Einst->Wackeln; Kam->SetActorLocationAndRotation(O, B); Kam->GetCameraComponent()->SetFieldOfView(KFov - Zoom * Einst->Wackeln);
	{ // helles Bild: fuer einen Augenblick fast nur Schwarz und Weiss, hart im Kontrast
		UCameraComponent* C = Kam->GetCameraComponent(); FPostProcessSettings& N = C->PostProcessSettings; const float g = EinschlagBild() * FMath::Lerp(.45f, 1.f, Einschlag.Kraft) * Einst->Einschlag; C->PostProcessBlendWeight = g;
		N.bOverride_ColorSaturation = N.bOverride_ColorContrast = N.bOverride_ColorGain = N.bOverride_VignetteIntensity = true; N.ColorSaturation = FVector4(.04, .04, .04, 1); N.ColorContrast = FVector4(1.65, 1.65, 1.65, 1); N.ColorGain = Einschlag.bKrit ? FVector4(1.9, 1.25, 1.15, 1) : FVector4(1.6, 1.6, 1.6, 1); N.VignetteIntensity = 1.1f;
		if (g <= .01f && FeuerFilm > 0) { C->PostProcessBlendWeight = FMath::SmoothStep(0.f, 1.f, FeuerFilm); N.ColorSaturation = FVector4(.93, .93, .93, 1); N.ColorContrast = FVector4(1, 1, 1, 1); N.ColorGain = FVector4(.42, .42, .44, 1); N.VignetteIntensity = .7f; } // so nah am Feuer waere alles ueberstrahlt
	}
	Ritter->SetActorHiddenInGame((FVector::Dist(O, KFokus) < 62 && Film < .1f) || RedeFilm > .45f); Ton->Wind = Ablauf == EAblauf::Flug ? 2.f : Ort == WR::EOrt::Hof ? 1.5f : Ort == WR::EOrt::Hub ? .35f : Ort == WR::EOrt::Traum ? .55f : Ort == WR::EOrt::Mauer ? 1.5f : 1; Ton->Schritt(D, O, B.RotateVector(FVector::RightVector), Welt->Feuer);
}

// ---------------------------------------------------------------- Eingabe und Pause
FWREingabe AWRKampfmodus::Lies(float D)
{
	FWREingabe X; APlayerController* P = GetWorld()->GetFirstPlayerController(); if (!P) return X;
	auto An = [P](const FKey& K_) { return P->IsInputKeyDown(K_); }; auto Neu = [P](const FKey& K_) { return P->WasInputKeyJustPressed(K_); }; auto Los = [P](const FKey& K_) { return P->WasInputKeyJustReleased(K_); };
	const FVector2D Ls(P->GetInputAnalogKeyState(EKeys::Gamepad_LeftX), P->GetInputAnalogKeyState(EKeys::Gamepad_LeftY)), Rs(P->GetInputAnalogKeyState(EKeys::Gamepad_RightX), P->GetInputAnalogKeyState(EKeys::Gamepad_RightY)); auto Tot = [](FVector2D V) { const double l = V.Size(); return l < .18 ? FVector2D::ZeroVector : V / l * FMath::Min(1., (l - .18) / .77); };
	X.Lauf = Tot(Ls) + FVector2D((An(EKeys::D) ? 1 : 0) - (An(EKeys::A) ? 1 : 0), (An(EKeys::W) ? 1 : 0) - (An(EKeys::S) ? 1 : 0)); if (X.Lauf.SizeSquared() > 1) X.Lauf.Normalize();
	float MX = 0, MY = 0; P->GetInputMouseDelta(MX, MY); X.Blick = FVector2D(MX, MY) * Einst->Maus * 1.5f + FVector2D(Tot(Rs).X * FMath::Abs(Tot(Rs).X) * 190, Tot(Rs).Y * 110) * D * FMath::Lerp(.6f, 1.6f, Einst->Maus / 2);
	if (!Tot(Ls).IsZero() || !Tot(Rs).IsZero() || Neu(EKeys::Gamepad_FaceButton_Bottom) || Neu(EKeys::Gamepad_RightShoulder)) bController = true; if (FMath::Abs(MX) + FMath::Abs(MY) > .5f || An(EKeys::W) || Neu(EKeys::LeftMouseButton)) bController = false;
	const bool bShift = An(EKeys::LeftShift) || An(EKeys::RightShift); const bool bSchwerPad = Neu(EKeys::Gamepad_RightTrigger);
	X.bLeicht = (Neu(EKeys::LeftMouseButton) && !bShift) || Neu(EKeys::Gamepad_RightShoulder); X.bSchwer = (Neu(EKeys::LeftMouseButton) && bShift) || bSchwerPad; X.bAngriffHalten = An(EKeys::LeftMouseButton) || An(EKeys::Gamepad_RightTrigger); X.bBlock = An(EKeys::RightMouseButton) || An(EKeys::Gamepad_LeftShoulder);
	// Leertaste oder B: der Dash kommt sofort beim Druck, weiter gehalten geht er ins Rennen ueber
	X.bAusweich = Neu(EKeys::SpaceBar) || Neu(EKeys::Gamepad_FaceButton_Right); const bool bL = An(EKeys::SpaceBar) || An(EKeys::Gamepad_FaceButton_Right); LeerDruck = bL ? LeerDruck + D : 0; X.bSprint = LeerDruck > .2f && X.Lauf.SizeSquared() > .2; X.bHaken = Neu(EKeys::C) || Neu(EKeys::Gamepad_FaceButton_Bottom);
	X.bParade = Neu(EKeys::F) || Neu(EKeys::Gamepad_LeftTrigger); X.bTrank = Neu(EKeys::R) || Neu(EKeys::Gamepad_FaceButton_Left); X.bHandeln = Neu(EKeys::E) || Neu(EKeys::Gamepad_FaceButton_Top); X.bZiel = Neu(EKeys::Q) || Neu(EKeys::MiddleMouseButton) || Neu(EKeys::Gamepad_RightThumbstick); X.bPause = Neu(EKeys::Escape) || Neu(EKeys::Gamepad_Special_Right);
	X.bTasche = Neu(EKeys::Tab) || Neu(EKeys::I) || Neu(EKeys::Gamepad_Special_Left); X.bWaffe = Neu(EKeys::Right) || Neu(EKeys::Gamepad_DPad_Right); X.bSchnell = Neu(EKeys::Down) || Neu(EKeys::Gamepad_DPad_Down);
	{ // Menues: Steuerkreuz, Tasten oder linker Stick; gehalten wiederholt es sich nach einer kurzen Pause
		const bool bQuer = FMath::Abs(Ls.X) > FMath::Abs(Ls.Y); const int32 R = An(EKeys::Up) || An(EKeys::W) || An(EKeys::Gamepad_DPad_Up) || (!bQuer && Ls.Y > .55) ? 1 : An(EKeys::Down) || An(EKeys::S) || An(EKeys::Gamepad_DPad_Down) || (!bQuer && Ls.Y < -.55) ? 2 : An(EKeys::Left) || An(EKeys::A) || An(EKeys::Gamepad_DPad_Left) || (bQuer && Ls.X < -.55) ? 3 : An(EKeys::Right) || An(EKeys::D) || An(EKeys::Gamepad_DPad_Right) || (bQuer && Ls.X > .55) ? 4 : 0;
		bool bLos = false; if (R != MenRichtung) { MenRichtung = R; MenHalten = .36f; bLos = R != 0; } else if (R && (MenHalten -= D) <= 0) { MenHalten += .10f; bLos = true; } if (bLos) { X.bHoch = R == 1; X.bRunter = R == 2; X.bLinks = R == 3; X.bRechts = R == 4; }
		static FVector2D Zeiger = FVector2D::ZeroVector; const FVector2D Jetzt = FSlateApplication::Get().GetCursorPos(); X.bMaus = (Jetzt - Zeiger).SizeSquared() > 2; Zeiger = Jetzt; X.Rad = (Neu(EKeys::MouseScrollUp) ? 1 : 0) - (Neu(EKeys::MouseScrollDown) ? 1 : 0); X.bFest = Neu(EKeys::Enter) || Neu(EKeys::Gamepad_FaceButton_Left);
		if (MenueOffen() || bPause) { if (Neu(EKeys::Gamepad_DPad_Up) || Neu(EKeys::Gamepad_DPad_Down) || Neu(EKeys::Gamepad_DPad_Left) || Neu(EKeys::Gamepad_DPad_Right) || Neu(EKeys::Gamepad_FaceButton_Left) || Neu(EKeys::Gamepad_FaceButton_Right)) bController = true; else if (X.bMaus || Neu(EKeys::Enter) || Neu(EKeys::Up) || Neu(EKeys::Down) || Neu(EKeys::Left) || Neu(EKeys::Right)) bController = false; }
	} X.bOk = Neu(EKeys::Enter) || Neu(EKeys::Gamepad_FaceButton_Bottom); X.bWeg = Neu(EKeys::Escape) || Neu(EKeys::Gamepad_FaceButton_Right); X.bKlick = Neu(EKeys::LeftMouseButton);
	return X;
}

void AWRKampfmodus::PauseBaue(int32 Seite_, int32 Wahl)
{
	PausenSeite = Seite_; PausenWahl = Wahl; Punkte.Reset(); PunktFlaechen.Reset();
	auto Zu = [this](int32) { bPause = false; Einst->Speichere(); if (APlayerController* P = GetWorld()->GetFirstPlayerController()) { P->SetShowMouseCursor(false); P->SetInputMode(FInputModeGameOnly()); P->FlushPressedKeys(); } LeerDruck = 0; };
	auto Pr = [](float W) { return FString::Printf(TEXT("%d %%"), FMath::RoundToInt(W * 100)); };
	if (Seite_ == 0)
	{
		Punkte.Add({ TEXT("WEITER"), TEXT(""), Zu }); Punkte.Add({ TEXT("EINSTELLUNGEN"), TEXT(""), [this](int32) { PauseBaue(1); } }); Punkte.Add({ TEXT("STEUERUNG"), TEXT(""), [this](int32) { PauseBaue(2); } });
		Punkte.Add({ TEXT("ZUM TITELBILD"), TEXT(""), [this](int32) { Einst->Speichere(); Speichere(); Ton->Stopp(.3f); FWRLadezeichen::Kartenwechsel(); UGameplayStatics::OpenLevel(this, TEXT("/Engine/Maps/Entry"), true, TEXT("game=/Script/WeldenRing.WRSpielmodus?Menue=1")); } });
	}
	else if (Seite_ == 1)
	{
		static const TCHAR* G[] = { TEXT("NIEDRIG"), TEXT("MITTEL"), TEXT("HOCH"), TEXT("ULTRA") }; UGameUserSettings* U = UGameUserSettings::GetGameUserSettings();
		auto Schieb = [this](const TCHAR* T, const FString& W, TFunction<void(int32)> F) { Punkte.Add({ T, W, [this, F](int32 R) { F(R ? R : 1); Anwenden(); PauseBaue(1, PausenWahl); }, true }); };
		Schieb(TEXT("GRAFIK"), G[Einst->Grafik], [this](int32 R) { Einst->Grafik = (Einst->Grafik + R + 4) % 4; }); Schieb(TEXT("MAUSTEMPO"), Pr(Einst->Maus), [this](int32 R) { Einst->Maus = FMath::Clamp(Einst->Maus + R * .1f, .1f, 3.f); }); Schieb(TEXT("SICHTFELD"), FString::Printf(TEXT("%d°"), FMath::RoundToInt(Einst->Sichtfeld)), [this](int32 R) { Einst->Sichtfeld = FMath::Clamp(Einst->Sichtfeld + R, 60.f, 85.f); });
		Schieb(TEXT("TREFFERBLITZ"), Pr(Einst->Einschlag), [this](int32 R) { Einst->Einschlag = FMath::Clamp(Einst->Einschlag + R * .1f, 0.f, 1.f); });
		Schieb(TEXT("KAMERAWACKELN"), Pr(Einst->Wackeln), [this](int32 R) { Einst->Wackeln = FMath::Clamp(Einst->Wackeln + R * .1f, 0.f, 1.f); }); Schieb(TEXT("MUSIK"), Pr(Einst->Musik), [this](int32 R) { Einst->Musik = FMath::Clamp(Einst->Musik + R * .1f, 0.f, 1.f); }); Schieb(TEXT("KLÄNGE"), Pr(Einst->Klang), [this](int32 R) { Einst->Klang = FMath::Clamp(Einst->Klang + R * .1f, 0.f, 1.f); });
		Schieb(TEXT("VSYNC"), U->IsVSyncEnabled() ? TEXT("AN") : TEXT("AUS"), [U](int32) { U->SetVSyncEnabled(!U->IsVSyncEnabled()); U->ApplyNonResolutionSettings(); U->SaveSettings(); }); Punkte.Add({ TEXT("ZURÜCK"), TEXT(""), [this](int32) { Einst->Speichere(); PauseBaue(0, 1); } });
	}
	else Punkte.Add({ TEXT("ZURÜCK"), TEXT(""), [this](int32) { PauseBaue(0, 2); } });
}
void AWRKampfmodus::PauseSchritt(const FWREingabe& X)
{
	const int32 N = Punkte.Num(), Alt = PausenWahl; if (X.bHoch) PausenWahl = (PausenWahl + N - 1) % N; if (X.bRunter) PausenWahl = (PausenWahl + 1) % N;
	int32 Maus = -1; if (Anzeige) Maus = Anzeige->PunktUnterMaus(); if (Maus >= 0 && (X.bMaus || X.bKlick)) PausenWahl = Maus; if (PausenWahl != Alt) Ton->Klang(TEXT("Wahl"), .5f);
	if (X.bWeg || X.bPause) { Ton->Klang(TEXT("Ok"), .4f); if (PausenSeite) { Einst->Speichere(); PauseBaue(0, PausenSeite); } else { auto F = Punkte[0].Tu; F(0); } return; }
	const FPunkt Q = Punkte[PausenWahl]; if ((X.bLinks || X.bRechts) && Q.bSchieb) { Ton->Klang(TEXT("Wahl"), .5f); Q.Tu(X.bRechts ? 1 : -1); } else if (X.bOk || (X.bKlick && Maus == PausenWahl)) { Ton->Klang(TEXT("Ok"), .5f); Q.Tu(0); }
}
