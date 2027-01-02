// Die Hohe Mauer im Spiel: Reise ueber den Stein, Erwachen, Tuer, Gegner, Pfeile, Waechter und ihre Scherben. Teil von AWRKampfmodus.
#include "WRKampfmodus.h"
#include "WRVolk.h"
#include "WRMauerBits.h"
#include "WREffekte.h"
#include "WRSpielstand.h"
#include "WRTon.h"
#include "PipelineStateCache.h"
#include "Components/PostProcessComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"

static float Zf(float A, float B) { return FMath::FRandRange(A, B); }
static FVector Vorn(float G) { return FRotator(0, G, 0).Vector(); }
static float Winkel(const FVector& V) { return FMath::RadiansToDegrees(FMath::Atan2(V.Y, V.X)); }
static float Diff(float A, float B) { return FMath::FindDeltaAngleDegrees(A, B); }
static FVector Me(float X, float Y, float Z = 0) { return WR::Mauer + FVector(X, Y, Z) * 100; }

static int32 WaechterBit(int32 w) { return w == 0 ? M_WAECHTER : w == 1 ? M_HALLE : w == 2 ? M_GWEN : 0; }
struct FGArt { float Leben, Haltung, Rad, Ideal, Geh, Lauf, Sicht; int32 Seelen; EAkt Ruhe, GehA, LaufA; };
static const FGArt Arten[8] = {
	{ 240, 40, 34, 165, 150, 335, 1400, 60, EAkt::M_SRuhe, EAkt::M_SGeh, EAkt::M_SLauf }, { 260, 70, 34, 165, 140, 300, 1400, 80, EAkt::M_SRuhe, EAkt::M_SGeh, EAkt::M_SLauf }, { 220, 40, 34, 255, 150, 335, 1500, 70, EAkt::M_PRuhe, EAkt::M_PGeh, EAkt::M_PLauf },
	{ 150, 30, 34, 1100, 130, 130, 2500, 60, EAkt::M_BRuhe, EAkt::M_BGeh, EAkt::M_BGeh }, { 2300, 190, 52, 300, 175, 235, 1700, 1500, EAkt::M_HRuhe, EAkt::M_HGeh, EAkt::M_HGeh }, { 2000, 170, 54, 235, 185, 255, 1700, 1500, EAkt::K_Ruhe, EAkt::K_Geh0, EAkt::K_Geh0 }, { 3300, 190, 34, 200, 225, 470, 0, 6000, EAkt::G_Ruhe, EAkt::G_Geh0, EAkt::G_Lauf },
	{ 4600, 210, 55, 200, 240, 620, 0, 0, EAkt::O_Ruhe, EAkt::O_Geh0, EAkt::O_Lauf } }; // zuletzt Lady Gwen und Osric, ihr Verhalten steht in WRGwen.cpp und WROsric.cpp
struct FGAngriff { int32 Art; EAkt A; float Nah, Fern, Gewicht, Schaden[3], Kraft, Ruhe; };
static const FGAngriff GAngriffe[] = {
	{ 0, EAkt::M_SHieb, 0, 240, 1, { 95 }, 26, 1.4f }, { 0, EAkt::M_SDoppel, 0, 225, .7f, { 70, 85 }, 24, 1.8f }, { 1, EAkt::M_SHieb, 0, 240, 1.2f, { 95 }, 26, 1.6f }, { 1, EAkt::M_SDoppel, 0, 225, .4f, { 70, 85 }, 24, 2.f },
	{ 2, EAkt::M_PStich, 90, 350, 1, { 100 }, 26, 1.5f }, { 2, EAkt::M_PDoppel, 0, 310, .8f, { 70, 80 }, 22, 1.8f }, { 3, EAkt::M_Bogen, 0, 2600, 1, { 0 }, 0, 1.1f },
	{ 4, EAkt::M_HRund, 0, 370, 1, { 190 }, 45, .9f }, { 4, EAkt::M_HStich, 170, 480, 1, { 175 }, 40, .8f }, { 4, EAkt::M_HOben, 0, 390, .8f, { 270 }, 65, 1.3f },
	{ 5, EAkt::K_Hieb, 0, 350, 1, { 165 }, 36, .8f }, { 5, EAkt::K_Dreifach, 0, 330, .7f, { 105, 120, 190 }, 40, 1.4f }, { 5, EAkt::K_Vernichtung, 0, 350, .6f, { 280 }, 70, 1.4f }, { 5, EAkt::K_Stoss, 220, 540, 1, { 185 }, 40, .9f } };
static const TCHAR* WaechterName[4] = { TEXT("Harn, Wächter der Mauer"), TEXT("Oswin, Hüter der Halle"), TEXT("Lady Gwen of the Astral Clock Tower"), TEXT("Osric") /* wechselt, siehe OsricHeisst */ };
struct FGPlatz { int32 Art; float X, Y, Z, G; };
static const FGPlatz Plaetze[] = {
	{ 0, 14, -30, -4, 90 }, { 2, 14.9f, -43, -4, 90 }, { 0, 13, -52, -4, 60 }, { 3, 14, -73.5f, -4, 90 },                    // erster Wehrgang, Schuetze auf dem Eckturm
	{ 0, -7, -71, -4, 0 }, { 2, 33, -70, -4, 180 }, { 1, 41, -72, -4, 180 }, { 3, 63, -70.9f, -4, 180 },                      // totes Ende, Weg zur Burg
	{ 1, 78, -40, -10, -90 }, { 0, 68, -41, -10, -60 }, { 2, 83, -27, -10, 180 }, { 3, 65, -24, -10, -45 },                   // Hof
	{ 2, 76.9f, 1, -4, -90 }, { 1, 58, 19.4f, -4, 0 }, { 3, 40, 19.4f, -4, 0 },                                                 // rechte Mauer
	{ 4, 115, -35.4f, -10, 180 }, { 5, 102, -70.9f, -4, 180 }, { 6, 118, 125.6f, 20, -90 }, { 7, -383.5f, 60, 0, 0 } };                                                              // Terrasse und Halle
static constexpr int32 Waechter1 = 15; // Platz des ersten Waechters

const FKoerper& AWRKampfmodus::ZielK() const { return Ort == WR::EOrt::Mauer && Gegner.IsValidIndex(ZielNr) ? Gegner[ZielNr].K : K; }
bool AWRKampfmodus::ZielDa() const { return Ort == WR::EOrt::Mauer ? Gegner.IsValidIndex(ZielNr) && Gegner[ZielNr].Lebt() && (Gegner[ZielNr].Art != 6 || Gwen.Stufe != 4 || !Gwen.bWeg) : KZ != EKo::Fort && KZ != EKo::Tod; }

// ---------------------------------------------------------------- Reise
void AWRKampfmodus::BetenBeginn(bool bZurueck)
{
	bHeimreise = bZurueck; ReiseZiel = 0; const FVector Stein = bZurueck ? WR::Mauer : WR::HubStein; FVector V = bZurueck ? (S.P - Stein).GetSafeNormal2D() : (WR::Hub - WR::HubStein).GetSafeNormal2D(); if (V.IsNearlyZero()) V = FVector(1, 0, 0);
	const FVector O = Stein + V * (bZurueck ? 330 : 152); S.P.X = O.X; S.P.Y = O.Y; S.P.Z = S.Grund; S.Gier = Winkel(-V); LaufTempo = 0; bZiel = false; Wunsch = EWunsch::Nichts; SZ = ESp::Film; Spiele(S, EAkt::M_Beten, 1, .4f); Hinweis.Reset(); Meldung.Reset(); Ton->Musik(3, 3); Ton->Klang(TEXT("Rast"), .55f, .75f); Gehe(EAblauf::Beten);
}
void AWRKampfmodus::BaueTruppe()
{
	if (Truppe.Num() >= UE_ARRAY_COUNT(Plaetze)) return; FActorSpawnParameters SP; SP.ObjectFlags |= RF_Transient; const int32 i = Truppe.Num();
	AWRFigur* F = GetWorld()->SpawnActor<AWRFigur>(SP); F->BaueGegner(Plaetze[i].Art); Truppe.Add(F); FGegner G; G.Art = Plaetze[i].Art; G.Heim = Me(Plaetze[i].X, Plaetze[i].Y, Plaetze[i].Z); G.HeimGier = Plaetze[i].G; G.Waechter = i - Waechter1; Gegner.Add(G); if (i) return;
	auto Lose = [this](const TCHAR* N) { UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Welt); C->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/WR/Welt/Netze/SM_%s.SM_%s"), N, N))); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetupAttachment(Welt->GetRootComponent()); C->RegisterComponent(); C->SetVisibility(false); return C; };
	for (int32 k = 0; k < 10; ++k) { PfeilNetz.Add(Lose(TEXT("Pfeil_frei"))); Pfeile.AddDefaulted(); }
	for (int32 k = 0; k < 3; ++k) { FundNetz.Add(Lose(TEXT("Mauer_Scherbe"))); UPointLightComponent* L = NewObject<UPointLightComponent>(Welt); L->SetupAttachment(Welt->GetRootComponent()); L->SetIntensityUnits(ELightUnits::Candelas); L->SetIntensity(0); L->SetLightColor(k < 2 ? FLinearColor(.55f, .72f, 1) : FLinearColor(1, .66f, .3f)); L->SetAttenuationRadius(520); L->SetCastShadows(false); L->RegisterComponent(); FundLicht.Add(L); Funde.AddDefaulted(); }
}
/** Alle Gegner stehen wieder auf ihren Plaetzen. Besiegte Waechter bleiben fort, ihre Scherben liegen bereit, bis sie jemand aufhebt. */
void AWRKampfmodus::GegnerNeu()
{
	for (int32 i = 0; i < Gegner.Num(); ++i)
	{
		FGegner& G = Gegner[i]; const FGArt& A = Arten[G.Art]; const int32 N = G.K.Schnitt + 1; G.K = FKoerper(); G.K.Schnitt = N; G.K.P = G.K.Vorher = G.Heim; G.K.Grund = G.Heim.Z; G.K.Gier = G.K.GierVorher = G.HeimGier; G.K.Leben = G.K.LebenMax = G.Spur = A.Leben; G.K.Haltung = G.K.HaltungMax = A.Haltung; G.K.Uebergang = 0; G.K.Gang = FMath::FRand();
		G.Z = EGe::Ruhe; G.Nr = G.Letzter = -1; G.Geduld = Zf(.3f, 1); G.Tempo = G.Uhr = G.Blind = 0; G.Balken = 9; G.bWach = false; Truppe[i]->Zuruecksetzen(); Truppe[i]->Zerfall(0); Truppe[i]->bGespannt = Truppe[i]->bPfeilDa = false; if (G.Waechter >= 0 && (Stand->MauerStand & WaechterBit(G.Waechter))) G.Z = EGe::Fort; if (G.Art == 6) GwenNeu(G); if (G.Art == 7) OsricNeu(G);
	}
	for (FPfeil& P : Pfeile) P.Alter = 99; ZielNr = -1; bZiel = false; BossNr = -1; BossBalken = 0; for (int32 i = 0; i < 2; ++i) Funde[i].bDa = (Stand->MauerStand & (M_WAECHTER << i)) && !(Stand->MauerStand & (M_SCHERBE1 << i)); if (Funde[0].P.IsZero()) Funde[0].P = Gegner[Waechter1].Heim; if (Funde[1].P.IsZero()) Funde[1].P = Gegner[Waechter1 + 1].Heim; Funde[2].P = Me(-10.2f, -70.6f, -4); Funde[2].bDa = !(Stand->MauerStand & M_FUND);
}
void AWRKampfmodus::MauerOrt(const FVector& P, float Gier, bool bTuerOffen)
{
	Ort = WR::EOrt::Mauer; Welt->bHub = false; Welt->SetzeMauer(true); Welt->SetzeArena(bArena); Welt->MauerTuer = bTuerOffen ? 1 : 0; Welt->MauerGitter = Stand->MauerStand & M_GITTER ? 1 : 0; Welt->AscheGlimmen = 0; Ritter->bSchwertGurt = false; Ritter->Zuruecksetzen(); Ritter->SetzeHandAb(true); Ritter->SetzeProthese(Stand->Inv.bProthese); AusruestungAnwenden(true);
	S.P = S.Vorher = P; S.Grund = Welt->Bodenhoehe(P, Ort); S.P.Z = S.Vorher.Z = S.Grund; S.Gier = S.GierVorher = Gier; S.V = FVector::ZeroVector; S.Leben = SpurLeben = S.LebenMax; S.Haltung = 100; Ausdauer = AusdauerMax; Mana = ManaMax; Flaschen = 3; KrautUhr = 0; Nimmt = NAME_None; HeilRest = Stopp = Beben = LaufTempo = 0; Zeitlupe = 1; Wunsch = EWunsch::Nichts; KFokus = S.P + FVector(0, 0, 120); KGier = Gier; KNick = -6; KWeite = 400;
	Fx->Leere(); Fx->AscheDichte = .45f; Fx->GlutDichte = 0; FPostProcessSettings& N = Welt->Nach->Settings; N.ColorSaturation = FVector4(.95, .95, .95, 1); GegnerNeu(); Ton->Dunkelfeuer = 0;
}
/** Nach dem Tod: am letzten Leuchtfeuer, an dem er gerastet hat */
void AWRKampfmodus::MauerWieder() { if (bArena) { OsricOrt(); return; } const int32 i = FMath::Clamp(MauerRast, 0, int32(UE_ARRAY_COUNT(WR::MauerAltar)) - 1); const FVector V = i ? FVector(-1, -.6, 0).GetSafeNormal() : FVector(1, -1.2, 0).GetSafeNormal(); MauerOrt(WR::MauerAltar[i] + V * 170, Winkel(-V), true); SZ = ESp::Auf; Spiele(S, EAkt::R_Aufstehen, .8f, 0); Ton->Musik(3, 2); Schwarz = 1; Film = 0; Gehe(EAblauf::Mauer); }

void AWRKampfmodus::GibScherben(int32 Zahl)
{
	// Einzige Stelle, an der Grosse Scherben ins Inventar gehen
	FundZeigen(TEXT("GrosseScherbe"), Zahl); UE_LOG(LogTemp, Display, TEXT("WR Grosse Scherben: %d"), Zahl); if (!TestOrdner.IsEmpty()) Protokoll(FString::Printf(TEXT("SCHERBEN +%d"), Zahl));
}

void AWRKampfmodus::MauerAblauf(float D)
{
	auto Film_ = [this](const FVector& O, const FVector& B, float W) { FilmOrt = O; FilmBlick = B; Film = W; }; const float T = AblaufUhr; auto Bei = [&](float X) { return T - D < X && T >= X; }; auto Taste = [this](const TCHAR* X) { return FString(bController ? TEXT("[Y] ") : TEXT("[E] ")) + X; };
	switch (Ablauf)
	{
	case EAblauf::Beten: // hinknien, beten, Rauch steigt auf, das Bild versinkt
	{
		const float W = S.Gier + 118 + T * 7; const float a = FMath::SmoothStep(0.f, 5.f, T); Film_(S.P + Vorn(W) * FMath::Lerp(390.f, 300.f, a) + FVector(0, 0, FMath::Lerp(170.f, 105.f, a)), S.P + Vorn(S.Gier) * 40 + FVector(0, 0, FMath::Lerp(115.f, 85.f, a)), FMath::SmoothStep(0.f, .9f, T));
		if (Bei(2.f)) Ton->Klang(TEXT("Nebel"), .8f, .7f); if (Bei(4.2f)) Ton->Klang(TEXT("Erwachen"), .35f, .6f); if (T > 1.9f && T < 7.4f) { RauchRest += D * FMath::Lerp(16.f, 78.f, FMath::SmoothStep(1.9f, 5.f, T)); const int32 n = int32(RauchRest); RauchRest -= n; Fx->Rauch(S.P + FVector(0, 0, 4), FMath::Lerp(90.f, 330.f, FMath::SmoothStep(2.f, 5.f, T)), n); }
		RauchDecke = FMath::SmoothStep(4.0f, 6.9f, T); Schwarz = FMath::SmoothStep(6.6f, 7.9f, T); if (T > 8.f) { ReiseSchritt = 0; Gehe(EAblauf::Reise); } break;
	}
	case EAblauf::Reise: // Ladebild; darunter entstehen die Gegner und jeder Blick wird einmal gezeichnet
	{
		if (ReiseZiel == TraumZiel) { TraumAblauf(D); break; } Schwarz = 1; Film = 1; RauchDecke = 0; if (T < .25f) break; if (bHeimreise) { if (T > 2.4f) { const bool bFeuer = ReiseZiel == 1; ReiseZiel = 0; Welt->SetzeMauer(false); Ritter->bSchwertGurt = false; HubBeginn(bFeuer); } break; }
		if (Truppe.Num() < UE_ARRAY_COUNT(Plaetze)) { BaueTruppe(); ReiseUhr = 0; break; }
		if (ReiseSchritt == 0) { ReiseSchritt = 1; ReiseUhr = 0; LadeRuhe = 0; if (BotArt == TEXT("mauertraum")) Stand->MauerStand |= M_GWEN | M_TOR | M_TURM; if (BotArt.StartsWith(TEXT("mauerosric"))) ReiseZiel = ArenaZiel; bArena = ReiseZiel == ArenaZiel; MauerOrt(WR::Mauer, 0, false); SZ = ESp::Film; Spiele(S, EAkt::M_Erwachen, 0, 0); }
		static const float B[][6] = { { 3, 2, 2, 0, 0, 1 }, { 8, 0, 2, 60, 0, 6 }, { 14, -14, 0, 14, -60, -3 }, { 14, -66, -1, 70, -70, -3 }, { 76, -56, -2, 76, -20, -9 }, { 101, -36, -8, 122, -34, -9 }, { 86, -71, -2, 106, -71, -3 }, { 76, -4, -2, 60, 20, -3 }, { 60, 19, -2, 20, 19, -3 }, { 86, 8, -2, 118, 40, 14 }, { 118, 12, -1, 118, 60, 26 }, { 118, 74, 22, 118, 90, 30 }, { 118, 93, 22, 118, 126, 23 }, { 113, 119, 22, 122, 131, 26 }, { 118, 124, 24, 118, 92, 33 } }; ReiseUhr += D; const int32 i = int32(ReiseUhr / .26f) % UE_ARRAY_COUNT(B); FilmOrt = Me(B[i][0], B[i][1], B[i][2]); FilmBlick = Me(B[i][3], B[i][4], B[i][5]); if (bArena) { const float w = i * .9f; FilmOrt = WR::OsricOrt + FVector(-FMath::Cos(w) * 700, FMath::Sin(w) * 700, 170); FilmBlick = WR::OsricOrt + FVector(150, 0, 90); } if (i == 1) Fx->Rauch(FilmBlick * .1f + FilmOrt * .9f, 80, 1);
		LadeRuhe = PipelineStateCache::NumActivePrecacheRequests() == 0 ? LadeRuhe + D : 0; if ((ReiseUhr > 4.3f && LadeRuhe > .4f) || ReiseUhr > 20)
		{
			if (!TestOrdner.IsEmpty()) Protokoll(FString::Printf(TEXT("REISE fertig nach %.1f s"), T)); if (ReiseZiel == ArenaZiel) { ReiseZiel = 0; OsricOrt(); break; } Stand->MauerStand |= M_DORT; Speichere(); if (ReiseZiel > 1) { MauerRast = ReiseZiel - 2; ReiseZiel = 0; MauerWieder(); break; } MauerOrt(WR::Mauer, 0, false); Ritter->Boden = S.Grund; SZ = ESp::Film; Spiele(S, EAkt::M_Erwachen, 0, 0); Ton->Musik(3, 1); Gehe(EAblauf::Erwachen);
			if (BotArt == TEXT("mauerbild") || BotArt == TEXT("mauerturm") || BotArt == TEXT("mauerstadt") || BotArt == TEXT("mauergwen") || BotArt == TEXT("mauertraum")) { SZ = ESp::Frei; Spiele(S, EAkt::Keine); Welt->MauerTuer = 1; Gehe(EAblauf::Mauer); if (BotArt == TEXT("mauergwen")) { S.P = S.Vorher = Me(77.5f, 8, -4); S.Grund = S.P.Z; KFokus = S.P + FVector(0, 0, 150); KGier = S.Gier = 0; Film = 0; } if (BotArt == TEXT("mauertraum")) { S.P = S.Vorher = Me(118, 128, 20); S.Grund = S.P.Z; KFokus = S.P + FVector(0, 0, 150); KGier = S.Gier = 90; Film = 0; } }
		}
		break;
	}
	case EAblauf::Erwachen:
	{
		Schwarz = 1 - FMath::SmoothStep(.2f, 2.4f, T); S.Rate = T < 2.6f ? 0 : 1; Welt->AscheGlimmen = 1 - FMath::SmoothStep(2.f, 6.f, T); const float a = FMath::SmoothStep(.4f, 6.2f, T); Film_(WR::Mauer + FMath::Lerp(FVector(250, -150, 118), FVector(120, -330, 190), a), S.P + FVector(10, 0, FMath::Lerp(62.f, 125.f, a)), 1 - FMath::SmoothStep(7.0f, 8.4f, T));
		if (T < 5 && FMath::FRand() < D * 14) Fx->Asche(S.P + FVector(0, 0, 90), 40, 2); if (T < 3.4f && FMath::FRand() < D * 7) Fx->Rauch(S.P - FVector(0, 0, 10), 170, 1); if (Bei(1.f)) Ton->Klang(TEXT("Erwachen"), .4f, .8f); if (Bei(4.6f)) { Fx->Asche(S.P + FVector(0, 0, 70), 55, 26); Fx->Staub(S.P, 6, 60, 30); }
		if (S.T >= AWRFigur::Clip(EAkt::M_Erwachen).Dauer - .05f) { SZ = ESp::Frei; Spiele(S, EAkt::Keine, 1, .35f); LaufTempo = 0; Gehe(EAblauf::Mauer); }
		break;
	}
	case EAblauf::Mauer:
	{
		if (BotArt == TEXT("mauerbild") || BotArt == TEXT("mauerturm") || BotArt == TEXT("mauerstadt")) { MauerBilder(); break; }
		if (Stand->MauerStand & M_GITTER) Welt->MauerGitter = FMath::Min(1.f, Welt->MauerGitter + D * .38f); Welt->AscheGlimmen = FMath::Max(0.f, Welt->AscheGlimmen - D);
		if (S.Akt != EAkt::M_Tuer && GwenFilm(D)) break; if (OsricFilm(D)) break;
		if (S.Akt == EAkt::M_Tuer && TuerNr) // Burgtor und Prachttuer: dieselbe Bewegung, die Fluegel des Turms sind breiter
		{
			const float t = S.T, Weg = AWRFigur::Clip(EAkt::M_Tuer).WegBei(t).X * Ritter->Mass; float& Auf = TuerNr == 1 ? Welt->TorBurg : Welt->TorTurm; const float Schub = FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(Weg / (TuerNr == 1 ? 140 : 205), 0.f, .95f))) / 86; Auf = FMath::Max(Auf, FMath::Min(1.f, Schub + .5f * FMath::SmoothStep(3.0f, 4.7f, t))); Ritter->bSchwertGurt = t > .45f && t < 4.1f; const FRotator Dr(0, S.Gier, 0); const bool bTurm = TuerNr == 2;
			Film_(S.P + Dr.RotateVector(FMath::Lerp(FVector(bTurm ? -420 : -205, bTurm ? 170 : 128, bTurm ? 120 : 172), FVector(-235, 40, 196), FMath::SmoothStep(1.2f, 4.f, t))), S.P + Dr.RotateVector(FVector(260, 0, FMath::Lerp(bTurm ? 290.f : 125.f, 178.f, FMath::SmoothStep(1.6f, 4.f, t)))), FMath::SmoothStep(0.f, .7f, t) * (1 - FMath::SmoothStep(4.3f, 5.f, t)));
			auto Zu = [&](float X) { return t >= X && t - D < X; }; if (Zu(1.5f)) { Ton->Klang(TEXT("Tor"), 1, bTurm ? .7f : .85f); Wackel(.12f); } if (t > 1.6f && t < 3.6f && FMath::FRand() < D * 12) Fx->Staub(TuerOrt + Dr.RotateVector(FVector(0, Zf(-160, 160), 10)), 1, 40, 22); if (Zu(3.1f)) { Ortsname = bTurm ? TEXT("DER ASTRALE GLOCKENTURM") : TEXT("DIE FREITREPPE"); OrtUhr = -.6f; }
			if (t >= AWRFigur::Clip(EAkt::M_Tuer).Dauer - .03f) { Ritter->bSchwertGurt = false; Auf = 1; Stand->MauerStand |= bTurm ? M_TURM : M_TOR; Speichere(); KGier = S.Gier; KNick = -3; SZ = ESp::Frei; Spiele(S, EAkt::Keine, 1, .3f); LaufTempo = 0; } break;
		}
		if (S.Akt == EAkt::M_Tuer)
		{
			// Beide Haende druecken gegen die Fluegel; ihr Winkel folgt dem Weg des Ritters, am Ende schwingen sie von selbst weiter
			const float t = S.T, Weg = AWRFigur::Clip(EAkt::M_Tuer).WegBei(t).X * Ritter->Mass; const float Schub = FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(Weg / 140, 0.f, .95f))) / 86; Welt->MauerTuer = FMath::Max(Welt->MauerTuer, FMath::Min(1.f, Schub + .32f * FMath::SmoothStep(3.0f, 4.6f, t))); Ritter->bSchwertGurt = t > .45f && t < 4.1f;
			Film_(S.P + FMath::Lerp(FVector(-205, 128, 172), FVector(-235, 40, 196), FMath::SmoothStep(1.f, 4.f, t)), S.P + FVector(260, FMath::Lerp(-40.f, 0.f, FMath::SmoothStep(1.f, 3.5f, t)), FMath::Lerp(125.f, 178.f, FMath::SmoothStep(1.6f, 4.f, t))), FMath::SmoothStep(0.f, .7f, t) * (1 - FMath::SmoothStep(4.3f, 5.f, t)));
			auto Zu = [&](float X) { return t >= X && t - D < X; }; if (Zu(1.5f)) { Ton->Klang(TEXT("Tor"), 1, .85f); Wackel(.12f); } if (t > 1.6f && t < 3.6f && FMath::FRand() < D * 12) Fx->Staub(Me(6.1f, Zf(-1.6f, 1.6f), .1f), 1, 40, 22); if (Zu(3.1f)) { Ortsname = TEXT("DIE HOHE MAUER"); OrtUhr = -.6f; }
			if (t >= AWRFigur::Clip(EAkt::M_Tuer).Dauer - .03f) { Ritter->bSchwertGurt = false; Welt->MauerTuer = 1; KGier = 0; KNick = -3; SZ = ESp::Frei; Spiele(S, EAkt::Keine, 1, .3f); LaufTempo = 0; } break;
		}
		Film = FMath::Max(0.f, Film - D * 1.2f); if (SZ == ESp::Rast) { if (S.T > 1.2f && !MenueOffen()) FeuerMenue(); break; }
		if (SZ != ESp::Frei) break; if (bArena) { ArenaRegeln(); break; } if (TurmRegeln()) return; const FVector L = (S.P - WR::Mauer) / 100; const bool bRuhig = Ruhig();
		if (!(Stand->MauerStand & M_KOEDER) && FVector::Dist(S.P, WR::KoederOrt) < 165) { Hinweis = Taste(TEXT("Aufheben")); if (E.bHandeln) { Stand->MauerStand |= M_KOEDER; Ton->Klang(TEXT("Ok"), .9f, .8f); Ton->Klang(TEXT("Rast"), .4f, 1.4f); FundZeigen(TEXT("Vogelkoeder"), 1); } return; }
		if (Stand->Rabe == 0 && !Volk->RabeUnterwegs() && FVector::Dist2D(S.P, WR::RabeWild) < 420) { if (!bRabeGesehen) { bRabeGesehen = true; Volk->Ruf(*Ton); Meldung = TEXT("Der Rabe mustert dich und rückt ein Stück zur Seite."); MeldungUhr = 0; } } else if (FVector::Dist2D(S.P, WR::RabeWild) > 1200) bRabeGesehen = false;
		for (int32 i = 0; i < Funde.Num(); ++i) if (Funde[i].bDa && FVector::Dist(Funde[i].P, S.P) < 175)
		{
			Hinweis = Taste(i < 2 ? TEXT("Große Scherben aufheben") : TEXT("Asche eines Gefallenen aufheben")); if (!E.bHandeln) return; Funde[i].bDa = false; Ton->Klang(TEXT("Ok"), .9f, .8f); Ton->Klang(TEXT("Rast"), .4f, 1.4f); Fx->Glut(Funde[i].P + FVector(0, 0, 60), 20, 26, 150);
			if (i < 2) { Stand->MauerStand |= M_SCHERBE1 << i; GibScherben(i ? 2 : 3); } else { Stand->MauerStand |= M_FUND; Stand->Aschenseelen += 500; Speichere(); Meldung = TEXT("500 Aschenseelen"); MeldungUhr = 0; } return;
		}
		if (Welt->MauerTuer < .1f) { if (L.X > 3.9f && FMath::Abs(L.Y) < 1.6f) { Hinweis = Taste(TEXT("Tür aufdrücken")); if (E.bHandeln) { TuerNr = 0; S.P.X = WR::Mauer.X + 600 - 58; S.P.Y = WR::Mauer.Y; S.Gier = 0; LaufTempo = 0; SZ = ESp::Film; Spiele(S, EAkt::M_Tuer, 1, .35f); } } return; }
		for (int32 i = 0; i < UE_ARRAY_COUNT(WR::MauerAltar); ++i) if (FVector::Dist(S.P, WR::MauerAltar[i]) < 235) { if (!bRuhig) { Hinweis = TEXT("Solange Feinde nahe sind, findest du keine Ruhe."); return; } Hinweis = Taste(TEXT("Am Leuchtfeuer rasten")); if (E.bHandeln) { MauerRast = i; Rasten(WR::MauerAltar[i]); GegnerNeu(); } return; }
		if (L.Size2D() < 3.7f && L.Z < 1.5f && bRuhig) { Hinweis = Taste(TEXT("Beten und zum Ringhort zurückkehren")); if (E.bHandeln && L.Size2D() > 2.4f) BetenBeginn(true); return; }
		if (!(Stand->MauerStand & M_GITTER) && FMath::Abs(L.Y - 19.46f) < 2.6f && FMath::Abs(L.X - 34) < 2.4f && L.Z > -6) { if (L.X < 34) Hinweis = TEXT("Dieses Gitter öffnet sich nur von der anderen Seite."); else { Hinweis = Taste(TEXT("Fallgitter hochziehen")); if (E.bHandeln) { Stand->MauerStand |= M_GITTER; Speichere(); Ton->Klang(TEXT("Kette1"), 1); Ton->Klang(TEXT("Tor"), .7f, 1.15f); Meldung = TEXT("Der Rückweg zur Plattform ist offen."); MeldungUhr = 0; } } return; }
		break;
	}
	default: break;
	}
}

// ---------------------------------------------------------------- Ziel
void AWRKampfmodus::SucheZiel(bool bWechsel)
{
	int32 N = -1; double Best = 1e9; const FVector Kopf = S.P + FVector(0, 0, 140);
	for (int32 i = 0; i < Gegner.Num(); ++i) { const FGegner& G = Gegner[i]; if (!G.Lebt() || !Sichtbar(G) || (G.Art == 6 && Gwen.Stufe < 2) || (G.Art == 7 && Osric.Stufe != 2 && Osric.Stufe != 5) || (bWechsel && i == ZielNr)) continue; const FVector d = G.K.P - S.P; const double l = d.Size(); if (l > (G.Art >= 6 ? 2600 : 1900) || FMath::Abs(d.Z) > (G.Art == 6 ? 1500 : 600)) continue; const float w = FMath::Abs(Diff(KGier, Winkel(d))); if (w > 70) continue; if (Welt->Sicht(Kopf, G.K.P + FVector(0, 0, 140), Ort) < .96f) continue; const double g = l * (1 + w / 40); if (g < Best) { Best = g; N = i; } }
	ZielNr = N; bZiel = N >= 0;
}

// ---------------------------------------------------------------- Gegner
void AWRKampfmodus::GegnerFrei(FGegner& G, float Warten) { G.Z = EGe::Hin; G.Nr = -1; Spiele(G.K, EAkt::Keine, 1, .25f); G.K.P.Z = G.K.Grund; G.Geduld = Warten; G.Tempo = 0; }
void AWRKampfmodus::GegnerSchritt(float H)
{
	int32 Greifen = 0; for (const FGegner& G : Gegner) if (G.Z == EGe::Angriff && G.Art != 3) ++Greifen; const bool bLebt = S.Leben > 0 && (Ablauf == EAblauf::Mauer);
	for (int32 i = 0; i < Gegner.Num(); ++i)
	{
		if (Gegner[i].Art == 6) { GwenSchritt(i, H); continue; } if (Gegner[i].Art == 7) { OsricSchritt(i, H); continue; } FGegner& G = Gegner[i]; FKoerper& X = G.K; X.Vorher = X.P; X.GierVorher = X.Gier; if (G.Z == EGe::Fort) continue; const FGArt& A = Arten[G.Art]; const bool bGross = G.Art >= 4; const FVector dS = S.P - X.P; const float d = dS.Size2D(), Zum = Winkel(dS), Wi = FMath::Abs(Diff(X.Gier, Zum)); const float Ma = Truppe[i]->Mass;
		if (d > 9000) continue; G.Uhr += H; G.Balken += H; G.Spur = FMath::Max(X.Leben, G.Spur - H * (bGross ? 500 : 160)); X.HaltungRuhe += H; if (X.HaltungRuhe > 5) X.Haltung = FMath::Min(X.HaltungMax, X.Haltung + 30 * H); X.Stoss *= FMath::Exp(-8 * H); const float Ta = X.T; if (X.Akt != EAkt::Keine) Vor(X, H, Ma); const float T = X.T, Ende = X.Akt == EAkt::Keine ? 0 : AWRFigur::Clip(X.Akt).Dauer; auto Bei = [&](float t) { return Ta < t && T >= t; };
		auto Sehe = [&] { return Welt->Sicht(X.P + FVector(0, 0, 150 * Ma), S.P + FVector(0, 0, 130), Ort) > .97f; };
		// Waechter bleiben in ihrem Bereich, die uebrigen folgen nicht endlos
		const FVector Ls = (S.P - WR::Mauer) / 100; const bool bRevier = G.Waechter < 0 || (G.Waechter == 0 ? Ls.X > 97 && Ls.X < 126 && Ls.Y > -48 && Ls.Y < -22 : Ls.X > 85.6f && Ls.Y > -77 && Ls.Y < -64);
		auto Lauf = [&](float Soll, const FVector& Hin, float Dreh) { G.Tempo = FMath::FInterpConstantTo(G.Tempo, Soll, H, 700); Drehe(X, Winkel(Hin), Dreh * H); X.P += Vorn(X.Gier) * G.Tempo * H; const EAkt C = FMath::Abs(G.Tempo) > 240 && !bGross ? A.LaufA : A.GehA; const double Alt = X.Gang; X.Gang += G.Tempo * H / (AWRFigur::Clip(C).Schritt * Ma); if (FMath::FloorToInt(Alt * 2 + .5) != FMath::FloorToInt(X.Gang * 2 + .5) && FMath::Abs(G.Tempo) > 40 && d < 2200) { if (bGross) Ton->Eins(TEXT("SchrittK"), 3, .4f, &X.P); else Ton->Eins(TEXT("Schritt"), 4, .22f, &X.P); } };
		switch (G.Z)
		{
		case EGe::Ruhe:
			G.Tempo = FMath::FInterpConstantTo(G.Tempo, 0, H, 600); if (FMath::Abs(Diff(X.Gier, G.HeimGier)) > 2) Drehe(X, G.HeimGier, 90 * H); if (!bLebt || !bRevier || G.Uhr < .2f) break; G.Uhr = 0;
			if ((d < A.Sicht && FMath::Abs(dS.Z) < 380 && (Wi < 62 || d < (SZ == ESp::Rolle || bRennt ? 520 : 330)) && Sehe())) { G.bWach = true; GegnerFrei(G, bGross ? 1.2f : Zf(.4f, 1.1f)); Ton->Eins(TEXT("Knurren"), 3, bGross ? .9f : .35f, &X.P); if (bGross) { BossNr = i; Ton->Musik(1, 1.5f); } for (FGegner& Q : Gegner) if (!Q.bWach && Q.Waechter < 0 && !bGross && FVector::Dist(Q.K.P, X.P) < 550) { Q.bWach = true; GegnerFrei(Q, Zf(.8f, 1.8f)); } }
			break;
		case EGe::Hin:
		{
			G.Geduld -= H; G.Blind = bLebt && bRevier && (G.Waechter >= 0 || (FMath::Abs(dS.Z) < 450 && d < A.Sicht * 1.6f && FVector::Dist2D(X.P, G.Heim) < (G.Art == 3 ? 700 : 2900))) ? 0 : G.Blind + H;
			if (G.Blind > (bLebt ? 2.5f : 1.f)) { G.Z = EGe::Heim; G.Uhr = 0; if (bGross) { BossNr = -1; Ton->Musik(3, 3); } break; }
			if (G.Art == 3) // Schuetze: haelt Abstand, zielt, schiesst
			{
				if (d < 340 && G.Geduld < .7f && G.Uhr < 3) Lauf(-120, dS, 300); else { G.Tempo = FMath::FInterpConstantTo(G.Tempo, 0, H, 600); Drehe(X, Zum, 160 * H); if (d > 700) G.Uhr = 0; }
				if (G.Geduld <= 0 && Wi < 14) { if (Sehe()) { G.Nr = 6; G.Z = EGe::Angriff; Spiele(X, EAkt::M_Bogen, 1, .25f); G.Tempo = 0; } else G.Geduld = .4f; } break;
			}
			const float Ab = Greifen >= 2 && !bGross ? FMath::Max(A.Ideal, 360.f) : A.Ideal; if (d > Ab + 40) Lauf(d > 520 || (bGross && d > 480) ? A.Lauf : A.Geh, dS, 220); else if (d < Ab * .62f && !bGross) Lauf(-95, dS, 220); else { G.Tempo = FMath::FInterpConstantTo(G.Tempo, 0, H, 700); Drehe(X, Zum, (bGross ? 130 : 190) * H); }
			if (G.Geduld > 0 || Wi > 45 || (Greifen >= 2 && !bGross)) break; float Su = 0, W[UE_ARRAY_COUNT(GAngriffe)]; for (int32 k = 0; k < UE_ARRAY_COUNT(GAngriffe); ++k) { const FGAngriff& Q = GAngriffe[k]; W[k] = Q.Art == G.Art && d >= Q.Nah && d <= Q.Fern ? Q.Gewicht * (k == G.Letzter ? .35f : 1) : 0; Su += W[k]; } if (Su <= 0) break; if (!Sehe()) { G.Geduld = .25f; break; }
			float r = FMath::FRand() * Su; for (int32 k = 0; k < UE_ARRAY_COUNT(GAngriffe); ++k) if (W[k] > 0 && (r -= W[k]) <= 0) { const FGAngriff& Q = GAngriffe[k]; G.Nr = G.Letzter = k; G.Z = EGe::Angriff; ++Greifen; Spiele(X, Q.A, 1, .2f); G.Tempo = 0; const float Weg = AWRFigur::Clip(Q.A).Weg.Last().X * Ma; if (Weg > 20) X.WegMal = FMath::Clamp((d - A.Ideal * .55f) / Weg, .3f, 1.5f); if (bGross && FMath::RandRange(0, 2) == 0) Ton->Eins(TEXT("Knurren"), 3, .6f, &X.P); break; }
			break;
		}
		case EGe::Heim:
		{
			const FVector h = G.Heim - X.P; if (bLebt && bRevier && G.Waechter < 0 && d < 900 && FMath::Abs(dS.Z) < 300 && G.Uhr > 1.5f && FVector::Dist2D(S.P, G.Heim) < 2400) { GegnerFrei(G, .5f); G.Blind = 0; break; } if (bGross && bLebt && bRevier) { GegnerFrei(G, .8f); G.Blind = 0; BossNr = i; Ton->Musik(1, 1.5f); break; }
			Lauf(bGross ? A.Geh : 190, h, 200); if (h.Size2D() < 40 || (G.Uhr > 14 && d > 2500)) { X.P = X.Vorher = G.Heim; X.Grund = G.Heim.Z; G.Z = EGe::Ruhe; G.bWach = false; G.Uhr = 0; X.Leben = G.Spur = X.LebenMax; } break;
		}
		case EGe::Angriff:
		{
			const FGAngriff& Q = GAngriffe[G.Nr]; const TArray<FVector2f>& F = AWRFigur::Clip(Q.A).Fenster; AWRFigur& Fi = *Truppe[i];
			if (G.Art == 3)
			{
				if (T < 2.1f) Drehe(X, Zum, 130 * H); Fi.bPfeilDa = T > .95f && T < 2.2f; Fi.bGespannt = Fi.bPfeilDa; if (Bei(1.1f)) Ton->Klang(TEXT("Kette2"), .10f, 1.9f, &X.P);
				if (Bei(2.2f)) { const FVector O = X.P + FVector(0, 0, 148) + Vorn(X.Gier) * 60, Vs = (S.P - S.Vorher) / H, Z0 = S.P + FVector(0, 0, 112); const float t = FVector::Dist(O, Z0) / 2700; FVector R = (Z0 + FVector(Vs.X, Vs.Y, 0) * t * .55f + FVector(0, 0, 130 * t * t) - O).GetSafeNormal(); R = (R + FMath::VRand() * .012f).GetSafeNormal(); FPfeil& P = Pfeile[PfeilNr]; PfeilNr = (PfeilNr + 1) % Pfeile.Num(); P.P = O; P.V = R * 2700; P.Alter = 0; P.bSteckt = false; Ton->Eins(TEXT("Schwung"), 3, .7f, &O); }
			}
			else
			{
				for (int32 k = 0; k < F.Num(); ++k) if (T < F[k].X - .16f && T > (k ? F[k - 1].Y + .1f : -1.f)) { Drehe(X, Zum, (bGross ? 125 : 150) * H); break; } for (int32 k = 0; k < F.Num(); ++k) if (Bei(F[k].X - .03f)) { if (bGross) Ton->Eins(TEXT("SchwungK"), 2, .8f, &X.P); else Ton->Eins(TEXT("Schwung"), 3, .5f, &X.P); }
				if ((Q.A == EAkt::M_HOben && Bei(1.38f)) || (Q.A == EAkt::K_Vernichtung && Bei(1.52f)) || (Q.A == EAkt::K_Dreifach && Bei(2.49f))) { const FVector O = X.P + Vorn(X.Gier) * 250; Ton->Klang(TEXT("Boden"), .85f, 1, &O); if (d < 1500) Wackel(.4f); Fx->Staub(O, 20, 160, 50); Fx->Funken(O, FVector(0, 0, 1), 18); }
			}
			if (T >= Ende - .04f) { Fi.bPfeilDa = Fi.bGespannt = false; GegnerFrei(G, Q.Ruhe * Zf(.7f, 1.35f)); } break;
		}
		case EGe::Treffer: if (T >= Ende - .05f) GegnerFrei(G, Zf(.25f, .8f)); break;
		case EGe::Bruch: if (T >= Ende - .05f) { X.Haltung = X.HaltungMax; GegnerFrei(G, .5f); } break;
		case EGe::Kritisch: if (T >= Ende - .05f) { X.Haltung = X.HaltungMax; GegnerFrei(G, .7f); } break;
		case EGe::Tod:
		{
			const float z = G.Uhr - (bGross ? 3.4f : 2.3f); if (z > 0) { if (z - H <= 0) Ton->Klang(TEXT("Zerfall"), bGross ? .7f : .3f, 1.1f, &X.P); Truppe[i]->Zerfall(FMath::Min(1.f, z / 1.5f)); if (FMath::FRand() < (bGross ? .5f : .28f)) Fx->Asche(Truppe[i]->Knochen(FMath::RandBool() ? TEXT("spine_05") : TEXT("pelvis")) + FMath::VRand() * 30, 14, 1); } if (z > 1.7f) G.Z = EGe::Fort; break;
		}
		default: break;
		}
		// Boden, Waende und gegenseitiger Abstand
		if (G.Lebt()) { FVector q = X.P - S.P; q.Z = 0; const double l = q.Size(), m = A.Rad + 32; if (l < m && l > 1 && FMath::Abs(X.P.Z - S.P.Z) < 150 && SZ != ESp::Kritisch) { X.P += q / l * (m - l) * (bGross ? .15 : .5); S.P -= q / l * (m - l) * (bGross ? .85 : .5); } for (int32 k = 0; k < i; ++k) if (Gegner[k].Lebt()) { FVector p = X.P - Gegner[k].K.P; p.Z = 0; const double e = p.Size(), n = A.Rad + Arten[Gegner[k].Art].Rad + 22; if (e < n && e > 1) { X.P += p / e * (n - e) * .5; Gegner[k].K.P -= p / e * (n - e) * .5; } } }
		FVector Q(X.P.X, X.P.Y, X.Grund); Q = Welt->Raus(Q, A.Rad, Ort); const float Soll = Welt->Bodenhoehe(Q, Ort), Neu = FMath::FInterpConstantTo(X.Grund, Soll, H, Soll > X.Grund ? 420 : 620); X.P = FVector(Q.X, Q.Y, X.P.Z + Neu - X.Grund); X.Grund = Neu;
	}
	if (BossNr >= 0) BossBalken = FMath::Min(1.f, BossBalken + H * 1.2f); else BossBalken = FMath::Max(0.f, BossBalken - H);
	if (bZiel && !ZielDa()) { const FVector Alt = ZielK().P; SucheZiel(true); if (bZiel && FVector::Dist(S.P, ZielK().P) > 1000) bZiel = false; } else if (bZiel && FVector::Dist(S.P, ZielK().P) > 2700) bZiel = false;
}

void AWRKampfmodus::TriffGegner(int32 i, float Sch, float Ha, const FVector& Pkt, bool bKrit)
{
	if (Gegner[i].Art == 6) { TriffGwen(i, Sch, Ha, Pkt, bKrit); return; } if (Gegner[i].Art == 7) { TriffOsric(i, Sch, Ha, Pkt, bKrit); return; }
	FGegner& G = Gegner[i]; FKoerper& X = G.K; if (!G.Lebt()) return; Sch *= Wert.SchadenMal; const bool bGross = G.Art >= 4; const FVector R = (S.P - X.P).GetSafeNormal2D(); G.Balken = 0; if (!G.bWach) { G.bWach = true; if (!bGross) Sch *= 1.6f; if (G.Z == EGe::Ruhe || G.Z == EGe::Heim) G.Z = EGe::Hin; if (bGross) { BossNr = i; Ton->Musik(1, 1.5f); } } // Ueberraschungstreffer
	if (G.Art == 1 && !bKrit && (G.Z == EGe::Hin || G.Z == EGe::Block) && FMath::Abs(Diff(X.Gier, Winkel(R))) < 65) // der Schild faengt den Hieb ab
	{
		X.HaltungRuhe = 0; X.Haltung -= Ha; X.Leben -= Sch * .1f; Ton->Eins(TEXT("Block"), 2, .8f, &Pkt); Fx->Funken(Pkt, R + FVector(0, 0, .3), 18); Halt(.04f); Wackel(.1f);
		if (X.Leben > 0) { if (X.Haltung <= 0) { X.Haltung = X.HaltungMax; G.Z = EGe::Treffer; Spiele(X, EAkt::R_Taumeln, 1, .06f); Ton->Klang(TEXT("Bruch"), .7f, 1.2f, &Pkt); } else { G.Z = EGe::Treffer; Spiele(X, EAkt::R_Blocktreffer, 1, .04f); } return; }
	}
	else
	{
		X.Leben -= Sch * TestMal; Wucht(i, Sch, Pkt, R, bKrit, X.Leben <= 0, X.Grund + 1);
		const FVector Ax = FVector::CrossProduct(FVector::UpVector, FRotator(0, -X.Gier + 90, 0).RotateVector(-R)); X.Stoss += Ax * FMath::Min(24.f, Sch * .12f);
	}
	if (X.Leben <= 0)
	{
		X.Leben = 0; G.Z = EGe::Tod; G.Uhr = 0; G.Nr = -1; X.P.Z = X.Grund; Spiele(X, bGross ? EAkt::K_Tod : EAkt::R_Tod, bGross ? 1.2f : 1.1f, .12f); Truppe[i]->bGespannt = Truppe[i]->bPfeilDa = false; Stand->Aschenseelen += Arten[G.Art].Seelen; ++TestGefallen; if (!TestOrdner.IsEmpty()) Protokoll(FString::Printf(TEXT("  GEGNER %d (Art %d) faellt"), i, G.Art));
		if (bGross) { const int32 w = G.Waechter; Stand->MauerStand |= w ? M_HALLE : M_WAECHTER; Funde[w].bDa = true; Funde[w].P = FVector(X.P.X, X.P.Y, X.Grund); BossNr = -1; Meldung = FString(WaechterName[w]) + TEXT(" ist gefallen."); MeldungUhr = 0; Ton->Klang(TEXT("Koenigstod"), .7f, 1.2f); Ton->Musik(3, 2); Speichere(); } return;
	}
	if (bKrit || G.Z == EGe::Kritisch || G.Z == EGe::Bruch) return; X.HaltungRuhe = 0; X.Haltung -= Ha;
	if (bGross) { if (X.Haltung <= 0) { X.Haltung = X.HaltungMax; G.Z = EGe::Bruch; G.Nr = -1; X.P.Z = X.Grund; Spiele(X, EAkt::K_Bruch, 1, .08f); Ton->Klang(TEXT("Bruch"), 1); Wackel(.5f); Halt(.08f); Fx->Funken(X.P + FVector(0, 0, 180), R, 50, true); } return; }
	const bool bHart = Ha > 60 || X.Haltung <= 0; if (X.Haltung <= 0) X.Haltung = X.HaltungMax; if (G.Z == EGe::Angriff && G.Nr >= 0 && G.Art != 3 && !bHart) { const TArray<FVector2f>& F = AWRFigur::Clip(X.Akt).Fenster; if (F.Num() && X.T > F[0].X - .14f && X.T < F[0].Y) return; } // im Schwung laesst er sich nicht mehr aufhalten
	G.Z = EGe::Treffer; G.Nr = -1; X.P.Z = X.Grund; Truppe[i]->bGespannt = Truppe[i]->bPfeilDa = false; Spiele(X, bHart ? EAkt::R_Taumeln : EAkt::R_Treffer, 1, .05f);
}
void AWRKampfmodus::GegnerPariert(int32 i, const FVector& R) // jede Parade oeffnet den Gegner fuer den kritischen Treffer
{
	bPariert = true; if (!Gegner.IsValidIndex(i)) { ++TestParadeArt[8]; return; } FGegner& G = Gegner[i]; ++TestParadeArt[G.Art]; if (G.Art == 6) { GwenBruch(G, R); return; } if (G.Art == 7) { OsricBruch(G, R); return; }
	FKoerper& X = G.K; const bool bGross = G.Art >= 4; X.Haltung = X.HaltungMax; G.Z = EGe::Bruch; G.Nr = -1; X.P.Z = X.Grund; X.bKlinge = false; Spiele(X, EAkt::K_Bruch, bGross ? 1 : 1.5f, .08f); Ton->Klang(TEXT("Bruch"), bGross ? 1 : .7f, bGross ? 1 : 1.2f);
}
int32 AWRKampfmodus::KritGegner() const { if (SZ != ESp::Frei || !Ritter->bWaffe) return -1; for (int32 i = 0; i < Gegner.Num(); ++i) { const FGegner& G = Gegner[i]; if (G.Z == EGe::Bruch && G.K.T > .1f && G.K.T < 4.25f && FVector::Dist2D(S.P, G.K.P) < 240 && FMath::Abs(Diff(S.Gier, Winkel(G.K.P - S.P))) < 80) return i; } return -1; }
void AWRKampfmodus::KritBeginn(int32 i)
{
	FGegner& G = Gegner[i]; KritNr = i; Wunsch = EWunsch::Nichts; SZ = ESp::Kritisch; G.Z = EGe::Kritisch; const FVector V = Vorn(G.K.Gier); S.P = G.K.P + V * 124 * Truppe[i]->Mass; S.P.Z = S.Grund; S.Gier = FRotator::NormalizeAxis(G.K.Gier + 180); Spiele(S, EAkt::R_Kritisch, 1, .12f); S.WegMal = .5f; Spiele(G.K, G.Art == 7 ? (Osric.Stufe >= 4 ? EAkt::O_SKrit : EAkt::O_Krit) : G.Art == 6 ? EAkt::G_Kritgetroffen : EAkt::K_Kritgetroffen, 1, .1f);
}

bool WRTrifft(const FVector& A0, const FVector& B0, const FVector& A1, const FVector& B1, const FVector& U, const FVector& O, float R, FVector& Wo)
{
	double Best = 1e9; for (int32 i = 0; i <= 4; ++i) { const float t = i / 4.f; FVector p, q; FMath::SegmentDistToSegmentSafe(FMath::Lerp(A0, A1, t), FMath::Lerp(B0, B1, t), U, O, p, q); const double d = FVector::Dist(p, q); if (d < Best) { Best = d; Wo = q + (p - q).GetSafeNormal() * R * .8f; } } return Best < R;
}
void AWRKampfmodus::KlingenMauer(float H)
{
	if (SZ == ESp::Leicht || SZ == ESp::Schwer)
	{
		FVector G, Sp; Ritter->Klinge(S.P, S.Gier, AWRFigur::Clip(S.Akt).WaffeBei(S.T), G, Sp); const TArray<FVector2f>& F = AWRFigur::Clip(S.Akt).Fenster; const bool bAn = F.Num() && S.T >= F[0].X && S.T <= F[0].Y; if (HiebSchnitt != S.Schnitt) { HiebSchnitt = S.Schnitt; HiebMaske = 0; }
		if (F.Num() && S.T > F[0].X - .06f && S.T < F[0].Y + .05f) Ritter->SpurPunkt(G, Sp, bAufgeladen ? .5f : .28f);
		if (S.bKlinge && !Sp.Equals(S.KlingeS, .5)) HiebR = (Sp - S.KlingeS).GetSafeNormal();
		if (bAn && S.bKlinge) for (int32 i = 0; i < Gegner.Num(); ++i)
		{
			FGegner& Q = Gegner[i]; if (!Q.Lebt() || !Sichtbar(Q) || (HiebMaske & (1u << i)) || FVector::DistSquared(Q.K.P, S.P) > 160000) continue; const float M = Truppe[i]->Mass; FVector Wo; if (!WRTrifft(S.KlingeG, S.KlingeS, G, Sp, Q.K.P + FVector(0, 0, 25 * M), Q.K.P + FVector(0, 0, (Q.Z == EGe::Bruch ? 105 : 155) * M), 34 * M + 10, Wo)) continue; if (Welt->Sicht(S.P + FVector(0, 0, 120), Q.K.P + FVector(0, 0, 120), Ort) < .9f) continue;
			HiebMaske |= 1u << i; S.Getroffen |= 1; if (SZ == ESp::Leicht) TriffGegner(i, 95, int32(Laden) == 2 ? 32 : 22, Wo, false); else TriffGegner(i, bAufgeladen ? 300 : 190, bAufgeladen ? 125 : 62, Wo, false);
		}
		S.KlingeG = G; S.KlingeS = Sp; S.bKlinge = true;
	}
	else S.bKlinge = false;
	for (int32 i = 0; i < Gegner.Num(); ++i)
	{
		if (Gegner[i].Art == 6) { GwenKlingen(H); if (Ablauf != EAblauf::Mauer) return; continue; } if (Gegner[i].Art == 7) { OsricKlingen(H); if (Ablauf != EAblauf::Mauer) return; continue; } FGegner& Q = Gegner[i]; FKoerper& X = Q.K; if (Q.Z != EGe::Angriff || Q.Art == 3 || Q.Nr < 0) { X.bKlinge = false; continue; } const FGAngriff& A = GAngriffe[Q.Nr]; FVector G, Sp; Truppe[i]->Klinge(X.P, X.Gier, AWRFigur::Clip(X.Akt).WaffeBei(X.T), G, Sp); const FVector Hand = G; G -= (Sp - G).GetSafeNormal() * (Q.Art == 2 || Q.Art == 4 ? 70 : 35); const TArray<FVector2f>& F = AWRFigur::Clip(X.Akt).Fenster;
		for (int32 k = 0; k < F.Num(); ++k)
		{
			if (X.T > F[k].X - .08f && X.T < F[k].Y + .06f) Truppe[i]->SpurPunkt(Hand, Sp, Q.Art >= 4 ? .28f : .2f); if (X.T < F[k].X || X.T > F[k].Y || !X.bKlinge || (X.Getroffen & (1 << k))) continue;
			const bool bTief = SZ == ESp::Rolle && S.T < .42f; FVector Wo; if (!WRTrifft(X.KlingeG, X.KlingeS, G, Sp, S.P + FVector(0, 0, 18), S.P + FVector(0, 0, bTief ? 120 : 158), 38, Wo)) continue; if (Welt->Sicht(X.P + FVector(0, 0, 120), S.P + FVector(0, 0, 120), Ort) < .9f) continue;
			ParierNr = i; const EErgebnis Er = TriffSpieler(A.Schaden[k], 0, A.Kraft, true, X.P, Wo, Q.Art < 4); ParierNr = -1; if (Er != EErgebnis::Verfehlt) { X.Getroffen |= 1 << k; FIntPoint& Z = TestAngriffe.FindOrAdd(20 + Q.Nr); ++Z.Y; } if (Ablauf != EAblauf::Mauer) return; if (Er == EErgebnis::Parade) break;
		}
		X.KlingeG = G; X.KlingeS = Sp; X.bKlinge = true;
	}
	for (FPfeil& P : Pfeile) if (P.Alter < 9)
	{
		P.Alter += H; if (P.bSteckt) { if (P.Alter > 6) P.Alter = 99; continue; } const FVector A = P.P; P.V.Z -= 260 * H; P.P += P.V * H; if (P.Alter > 2.5f) { P.Alter = 99; continue; }
		FVector a, b; FMath::SegmentDistToSegmentSafe(A, P.P, S.P + FVector(0, 0, 18), S.P + FVector(0, 0, SZ == ESp::Rolle && S.T < .42f ? 120 : 160), a, b); if (FVector::Dist(a, b) < 34) { const EErgebnis Er = TriffSpieler(105, 0, 22, true, S.P - P.V, b, true); if (Er != EErgebnis::Verfehlt) { P.Alter = 99; ++TestAngriffe.FindOrAdd(26).Y; if (Ablauf != EAblauf::Mauer) return; continue; } }
		if (P.Alter > .04f && Welt->Sicht(A, P.P + P.V.GetSafeNormal() * 30, Ort) < 1) { P.bSteckt = true; P.Alter = 0; Fx->Funken(P.P, -P.V.GetSafeNormal() + FVector(0, 0, .5), 5); Ton->Eins(TEXT("Block"), 2, .25f, &P.P); }
	}
}

// ---------------------------------------------------------------- Bild
void AWRKampfmodus::ZeichneMauer(float D, float A)
{
	ZeichneSeil(); Balkenliste.Reset(); const double Zeit = GetWorld()->GetTimeSeconds();
	for (int32 i = 0; i < Gegner.Num(); ++i)
	{
		FGegner& G = Gegner[i]; AWRFigur& F = *Truppe[i]; FKoerper& X = G.K; const bool bDa = Ort == WR::EOrt::Mauer && G.Z != EGe::Fort && Sichtbar(G) && FVector::DistSquared(X.P, KOrt) < FMath::Square(Ablauf == EAblauf::Reise ? 20000. : 9000.); if (F.IsHidden() == bDa) { F.SetActorHiddenInGame(!bDa); F.Koerper->SetComponentTickEnabled(bDa); } if (!bDa) continue;
		const FGArt& Ar = Arten[G.Art]; FWRHaltung& Ha = F.Haltung(); Ha.Unten.Reset(); Ha.Schnitt = X.Schnitt; Ha.Uebergang = FMath::Max(X.Uebergang, .001f); Ha.Stoss = X.Stoss; Ha.KopfGroesse = G.Art == 6 ? .25f : 1; /* ihr eigenes Gesicht ersetzt den Kopf der Puppe */ Ha.ObenGewicht = 0; auto Kreislauf = [&](EAkt C, double t, float g) { if (g > .01f) Ha.Unten.Add({ AWRFigur::Clip(C).Folge, t * AWRFigur::Clip(C).Laenge, g, true }); };
		if (X.Akt != EAkt::Keine) { const FWRClip& C = AWRFigur::Clip(X.Akt); Ha.Unten.Add({ C.Folge, C.FolgeZeit(X.T), 1, false }); }
		else if (G.Art == 6) // Schritte in jede Richtung, aus den zwei naechsten der acht gemischt
		{
			const float v = G.Tempo, g = FMath::Clamp(v / 100, 0.f, 1.f), l = FMath::Abs(Gwen.LaufWinkel) < 50 ? FMath::Clamp((v - 270) / 120, 0.f, 1.f) : 0, w = FMath::Fmod(Gwen.LaufWinkel / 45 + 16, 8.f); const int32 a = int32(w) % 8; const float f = w - FMath::FloorToFloat(w); Kreislauf(Ar.Ruhe, Zeit / AWRFigur::Clip(Ar.Ruhe).Laenge, 1 - g);
			Kreislauf(EAkt(int32(EAkt::G_Geh0) + a), FMath::Fmod(X.Gang, 1.), g * (1 - l) * (1 - f)); Kreislauf(EAkt(int32(EAkt::G_Geh0) + (a + 1) % 8), FMath::Fmod(X.Gang, 1.), g * (1 - l) * f); Kreislauf(Ar.LaufA, FMath::Fmod(X.Gang, 1.), g * l);
		}
		else if (G.Art == 7) // dasselbe fuer Osric, einmal als Tier, einmal mit dem Schwert
		{
			const bool bS = Osric.Stufe >= 4; const float v = G.Tempo, g = FMath::Clamp(v / 100, 0.f, 1.f), l = FMath::Abs(Osric.LaufWinkel) < 50 ? FMath::Clamp((v - 300) / 160, 0.f, 1.f) : 0, w = FMath::Fmod(Osric.LaufWinkel / 45 + 16, 8.f); const int32 a = int32(w) % 8, E0 = int32(bS ? EAkt::O_SGeh0 : EAkt::O_Geh0); const float f = w - FMath::FloorToFloat(w); const EAkt Ru = bS ? EAkt::O_SRuhe : EAkt::O_Ruhe;
			Kreislauf(Ru, Zeit / AWRFigur::Clip(Ru).Laenge, 1 - g); Kreislauf(EAkt(E0 + a), FMath::Fmod(X.Gang, 1.), g * (1 - l) * (1 - f)); Kreislauf(EAkt(E0 + (a + 1) % 8), FMath::Fmod(X.Gang, 1.), g * (1 - l) * f); Kreislauf(bS ? EAkt::O_SLauf : EAkt::O_Lauf, FMath::Fmod(X.Gang, 1.), g * l);
		}
		else { const float v = FMath::Abs(G.Tempo), g = FMath::Clamp(v / 90, 0.f, 1.f), l = Ar.LaufA == Ar.GehA ? 0 : FMath::Clamp((v - 170) / 100, 0.f, 1.f); Kreislauf(Ar.Ruhe, (Zeit + i * 1.7) / AWRFigur::Clip(Ar.Ruhe).Laenge, 1 - g); Kreislauf(Ar.GehA, FMath::Fmod(X.Gang, 1.), g * (1 - l)); Kreislauf(Ar.LaufA, FMath::Fmod(X.Gang, 1.), g * l); }
		if (G.Art == 7) OsricBild(D); F.Boden = X.Grund; F.Zeige(FMath::Lerp(X.Vorher, X.P, A) + Zittern(i), X.GierVorher + Diff(X.GierVorher, X.Gier) * A, D);
		if (G.Waechter < 0 && G.Z != EGe::Tod && (G.Balken < 5 || (bZiel && ZielNr == i))) Balkenliste.Add({ F.Knochen(TEXT("head")) + FVector(0, 0, 38), X.Leben / X.LebenMax, G.Spur / X.LebenMax, G.Balken < 4 ? 1.f : bZiel && ZielNr == i ? 1.f : 5 - G.Balken });
	}
	for (int32 i = 0; i < Pfeile.Num(); ++i) { const bool b = Pfeile[i].Alter < 9 && Ort == WR::EOrt::Mauer; PfeilNetz[i]->SetVisibility(b); if (b) PfeilNetz[i]->SetWorldLocationAndRotation(Pfeile[i].P, Pfeile[i].V.Rotation()); }
	for (int32 i = 0; i < Funde.Num(); ++i) { const bool b = Funde[i].bDa && Ort == WR::EOrt::Mauer; const FVector P = Funde[i].P + FVector(0, 0, 62 + 5 * FMath::Sin(Zeit * 1.6 + i)); FundNetz[i]->SetVisibility(b && i < 2); FundNetz[i]->SetWorldLocationAndRotation(P, FRotator(0, Zeit * 40, 0)); FundLicht[i]->SetIntensity(b ? 9 + 2 * FMath::Sin(Zeit * 2.3) : 0); FundLicht[i]->SetWorldLocation(P + FVector(0, 0, 25)); if (b && FMath::FRand() < D * 9 && FVector::Dist(P, KOrt) < 4000) Fx->Glut(P, 16, 1, 50); }
	if (Gegner.IsValidIndex(BossNr)) { BossName = BossNr == OsricNr ? OsricHeisst() : WaechterName[Gegner[BossNr].Waechter]; BossLeben = Gegner[BossNr].K.Leben / Gegner[BossNr].K.LebenMax; BossSpur = Gegner[BossNr].Spur / Gegner[BossNr].K.LebenMax; BossHaltung = Gegner[BossNr].Z == EGe::Bruch ? 1 : Gegner[BossNr].K.Haltung / Gegner[BossNr].K.HaltungMax; }
	else if (BossBalken > 0) BossLeben = BossSpur = 0;
	if (bZiel && Truppe.IsValidIndex(ZielNr)) ZielPunkt = Truppe[ZielNr]->Knochen(TEXT("spine_04")); else if (const int32 k = KritGegner(); k >= 0) ZielPunkt = Truppe[k]->Knochen(TEXT("spine_04"));
}

// ---------------------------------------------------------------- Selbsttest
/** Feste Blicke auf die Karte, um Aufbau und Licht zu pruefen */
void AWRKampfmodus::MauerBilder()
{
	static const float B[][6] = { { 9, 1, 2.1f, 90, 4, 8 }, { 14, 0, 2, 60, -40, 2 }, { 14, 0, 2.2f, 60, 30, 0 }, { 14, -8, 1.8f, 14, -60, -4 }, { 12.2f, -24, -1.6f, 15, -60, -3 }, { 15, -62, -2, 80, -40, 4 }, { 14, -66, -1.4f, 60, -71, -3 }, { -9, -71, -2, 20, -70, -3 }, { 24, -70, -2, 60, -70, -2.4f }, { 72, -68, -1.5f, 77, -40, -9 }, { 86, -71, -2, 107, -71, -2.6f }, { 77, -49, -7, 72, -26, -9 }, { 64, -23, -8, 90, -46, -8 }, { 90, -35, -8, 122, -35, -7 }, { 103, -28, -8, 122, -44, -8 }, { 77, -22, -8, 77, 0, -3 }, { 74, -5, -2, 80, 20, -3 }, { 72, 18, -2, 20, 19.4f, -3 }, { 38, 19.4f, -2.2f, 20, 19.4f, -2.6f }, { 20, 19.4f, -2, 60, -10, 6 }, { -14, 40, 26, 60, -30, -6 }, { 60, 90, 60, 60, -30, -10 }, { 3, 2.4f, 2, 0, 0, .8f }, { -3.5f, 0, 1.8f, 12, 0, 1.9f } };
	static const float C[][6] = { { 76, 6.4f, -2.2f, 83, 8, -2 }, { 88, 8, -2.2f, 118, 30, 12 }, { 113, 3, -2.2f, 118, 60, 26 }, { 118, 8, -2.2f, 118, 60, 22 }, { 118, 34, 5.8f, 118, 70, 22 }, { 115.6f, 53, 13.8f, 119, 80, 27 }, { 118, 73.5f, 21.8f, 118, 90, 28 }, { 121, 82, 21.6f, 116.5f, 90, 23.6f }, { 70, 40, 30, 118, 95, 45 }, { 30, 30, 10, 118, 100, 50 }, { 152, 60, 50, 118, 105, 45 }, { 14, 0, 2.2f, 118, 95, 45 },
		{ 118, 91.5f, 21.8f, 118, 130, 25 }, { 121.2f, 84.6f, 23.2f, 117.2f, 90, 20 }, { 116, 121, 21.3f, 118.2f, 126, 21.1f }, { 118.35f, 124.3f, 20.95f, 118, 125.6f, 21.12f }, { 108, 97, 24, 126, 126, 25 }, { 118, 127, 23, 118, 92, 31 }, { 118, 92.4f, 33, 118, 112, 21 }, { 111, 112, 28, 119, 91, 31.5f }, { 118, 118, 22, 118, 132, 24.9f }, { 118, 133.5f, 22.9f, 118, 141, 24.5f } };
	static const float St[][6] = { { 119.5f, 36, 8.5f, 150, 25, 3 }, { 116.5f, 36, 8.5f, 90, 60, 4 }, { 119.5f, 40, 11, 160, 60, 2 }, { 119.5f, 30, 7, 170, -10, 3 }, { 118, 60, 20, 200, 20, -4 }, { 118, 60, 20, 60, 110, -6 }, { 77, -5, 0, 140, -70, -4 }, { 14, 0, 2.2f, -40, 60, -4 }, { 130, 20, -6, 175, 5, -12 }, { 150, -20, -10, 185, -25, -14 }, { 200, 0, 0, 240, 20, -14 }, { 300, -60, 40, 520, 30, 50 } };
	/* St gehoert zu mauerstadt: die Stadt von der Freitreppe und aus der Naehe */ const bool bTurm = BotArt == TEXT("mauerturm"); if (bTurm && AblaufUhr > 1) Welt->TorTurm = Welt->TorBurg = 1; if (bTurm) { const int32 k = int32(AblaufUhr / 1.1f); Welt->UhrAuf = k >= 21 ? 1 : k == 20 ? .72f : 0; }
	const bool bStadt = BotArt == TEXT("mauerstadt"); const float (*Bl)[6] = bStadt ? St : bTurm ? C : B; const int32 i = int32(AblaufUhr / 1.1f), N = bStadt ? UE_ARRAY_COUNT(St) : bTurm ? UE_ARRAY_COUNT(C) : UE_ARRAY_COUNT(B); if (i >= N) { if (BotLauf < 100) { BotLauf = 100; FPlatformMisc::RequestExit(false); } return; } FilmOrt = Me(Bl[i][0], Bl[i][1], Bl[i][2]); FilmBlick = Me(Bl[i][3], Bl[i][4], Bl[i][5]); Film = 1; Schwarz = 0; if (BotLauf <= i && AblaufUhr - i * 1.1f > .85f) { BotLauf = i + 1; Foto(FString::Printf(TEXT("Blick%02d"), i)); }
}
FWREingabe AWRKampfmodus::MauerBot(float D)
{
	FWREingabe X; static float Warte = 0, Klemmt = 0; static FVector Letzt = FVector::ZeroVector; static int32 Weg = 0; Warte -= D; if (Ablauf != EAblauf::Mauer || SZ == ESp::Film || SZ == ESp::Tod) return X; const bool bTod = BotArt == TEXT("mauertod"), bNurPar = BotArt == TEXT("mauerparade"); static int32 PF = 0, PP = 0; if (bNurPar) { if (TestParade != PP) { PP = TestParade; PF = 60; } if (PF > 0 && --PF % 30 == 0) Foto(TEXT("Parade")); if (Warte < 0 && SZ == ESp::Frei) for (const FPfeil& Q : Pfeile) if (Q.Alter < 2 && !Q.bSteckt && FVector::Dist(Q.P, S.P + FVector(0, 0, 110)) < 620 && FVector::Dist(Q.P, S.P) > 300) { X.bParade = true; Warte = .8f; return X; } } if (!bTod && S.Leben < 450) S.Leben = S.LebenMax;
	auto Hin = [&](const FVector& Z) { const FVector d = Z - S.P; const float w = FMath::DegreesToRadians(FMath::FindDeltaAngleDegrees(KGier, Winkel(d))); X.Lauf = FVector2D(FMath::Sin(w), FMath::Cos(w)); X.Blick.X = Diff(KGier, Winkel(d)) * D * 2.4f; X.Blick.Y = (-7 - KNick) * D * 2; };
	static const float P[][3] = { { 3.3f, 1.6f, 0 }, { 5, 0, 1 }, { 12, 0, 0 }, { 12.6f, 3.6f, 1 }, { 14, -3, 0 }, { 14, -7, 0 }, { 14, -16.6f, 0 }, { 14, -62, 0 }, { 14, -68, 0 }, { 4, -71, 0 }, { -9, -70.8f, 1 }, { 6, -71, 0 }, { 24, -70.9f, 0 }, { 45.4f, -70.9f, 0 }, { 66, -70.9f, 0 }, { 77, -70.9f, 0 }, { 86, -70.9f, 0 }, { 97, -70.9f, 2 }, { 82, -70.9f, 0 }, { 77, -66, 0 }, { 77, -50, 0 }, { 79, -42, 0 }, { 88, -35.4f, 0 }, { 98, -35.4f, 0 }, { 109, -35.4f, 2 }, { 97, -35.4f, 0 }, { 90, -35.4f, 0 }, { 80, -28, 0 }, { 77, -20.6f, 0 }, { 77, -6, 0 }, { 76, 8, 0 }, { 79.8f, 8, 0 }, { 74, 19.4f, 0 }, { 48, 19.4f, 0 }, { 35.4f, 19.4f, 1 }, { 31, 19.4f, 0 }, { 14, 18, 0 }, { 14, 8, 0 }, { 12.6f, 3.6f, 1 } };
	const int32 N = UE_ARRAY_COUNT(P); if (SZ == ESp::Rast) { X.bWeg = S.T > 2 && Menue.Uhr > .6f; return X; }
	int32 g = -1; double Best = 760; for (int32 i = 0; i < Gegner.Num(); ++i) if (Gegner[i].Lebt() && Gegner[i].bWach && FMath::Abs(Gegner[i].K.P.Z - S.P.Z) < 160) { const double d = FVector::Dist2D(Gegner[i].K.P, S.P); if (d < Best) { Best = d; g = i; } }
	if (g < 0) for (int32 i = 0; i < Funde.Num(); ++i) if (Funde[i].bDa && FVector::Dist(Funde[i].P, S.P) < 1300 && Weg > 9) { if (FVector::Dist2D(Funde[i].P, S.P) > 140) Hin(Funde[i].P); else if (Warte < 0) { X.bHandeln = true; Warte = 1; } return X; }
	if (g >= 0)
	{
		const FGegner& G = Gegner[g]; if (bTod) { if (Best > 200) Hin(G.K.P); return X; } if (bZiel && ZielNr != g && Warte < 0) { ZielNr = g; } if (!bZiel) { ZielNr = g; bZiel = true; } if (G.Z == EGe::Bruch) { if (bNurPar && G.K.T < 1.2f) { X.Blick.X = 130 * D; return X; } if (KritGegner() >= 0 && Warte < 0) { X.bLeicht = true; Warte = .5f; } else if (Best > 170) Hin(G.K.P); return X; }
		float Bis = 9; for (const FGegner& Q : Gegner) if (Q.Z == EGe::Angriff && Q.Nr >= 0 && Q.Art != 3 && FVector::Dist(Q.K.P, S.P) < 520) { const TArray<FVector2f>& F = AWRFigur::Clip(Q.K.Akt).Fenster; for (const FVector2f& f : F) if (Q.K.T < f.X) { Bis = FMath::Min(Bis, f.X - Q.K.T); break; } }
		if (bNurPar && G.Art != 3) { if (Bis < .2f && Warte < 0) { X.bParade = true; Warte = .5f; } else if (Best > (G.Art >= 4 ? 215 : 175)) Hin(G.K.P); return X; } static float Halte = 0; Halte -= D; if (TestGefallen % 3 == 1 && Bis < .5f && Ausdauer > 30) Halte = .9f; if (Halte > 0) { X.bBlock = true; return X; } if (TestGefallen % 3 == 2 && TestParade < 6 && Bis < .22f && Bis > .1f && Warte < 0) { X.bParade = true; Warte = .8f; static int32 PN = 0; if (++PN < 4) Protokoll(FString::Printf(TEXT("  PARADE gedrueckt, Schild da %d, Prothese %d"), SchildDa(), Ritter->bProthese)); return X; } if (static ESp Vor = ESp::Frei; SZ != Vor) { Vor = SZ; if (SZ == ESp::Parade) Protokoll(TEXT("  PARADE laeuft")); }
		if (Bis < .17f && Ausdauer > 20 && Warte < 0) { X.Lauf = FVector2D(FMath::RandBool() ? 1 : -1, .1); X.bAusweich = true; Warte = .42f; return X; } if (Best > (G.Art >= 4 ? 215 : 175)) Hin(G.K.P); else if (Bis > .42f && Ausdauer > 30 && Warte < 0) { X.bLeicht = true; Warte = .24f; } return X;
	}
	bZiel = false; if (Weg >= N) return X; const FVector Z = Me(P[Weg][0], P[Weg][1]); const float d = FVector::Dist2D(Z, S.P);
	if (d < 65 || (P[Weg][2] == 1 && !Hinweis.IsEmpty() && Hinweis.StartsWith(TEXT("[")) && d < 200)) { if (P[Weg][2] == 1) { if (Warte < 0 && Hinweis.StartsWith(TEXT("["))) { X.bHandeln = true; Warte = 1.5f; Protokoll(FString::Printf(TEXT("WEG %d handelt: %s"), Weg, *Hinweis)); ++Weg; } else if (Warte < -4) { Protokoll(FString::Printf(TEXT("WEG %d kein Hinweis"), Weg)); ++Weg; } } else { Protokoll(FString::Printf(TEXT("WEG %d erreicht, Hoehe %.0f"), Weg, S.P.Z - WR::Mauer.Z)); ++Weg; } Klemmt = 0; if (Weg >= N) BotLauf = 99; return X; }
	Hin(Z); X.bSprint = d > 900 && Ausdauer > 40; Klemmt = FVector::Dist2D(Letzt, S.P) < 60 * D ? Klemmt + D : FMath::Max(0.f, Klemmt - D); Letzt = S.P; if (Klemmt > 2.5f) { Protokoll(FString::Printf(TEXT("WEG %d KLEMMT bei %.1f %.1f %.1f"), Weg, (S.P.X - WR::Mauer.X) / 100, (S.P.Y - WR::Mauer.Y) / 100, S.P.Z / 100)); S.P.X = Z.X; S.P.Y = Z.Y; ++Weg; Klemmt = 0; } return X;
}
