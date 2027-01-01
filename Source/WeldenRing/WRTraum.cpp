// Der Garten der stehenden Stunde: das Gebiet hinter der grossen Uhr. Erst die Welt, dann der Weg durch die Uhr, das Erwachen und die beiden Bewohner.
// Alle Angaben in Metern, gemessen ab WR::Traum. Was wo steht, schreibt Werkzeuge/bau/traum.py nach WRTraumplan.inc.
#include "WRWelt.h"
#include "WREffekte.h"
#include "WRFigur.h"
#include "WRKampfmodus.h"
#include "WRMauerBits.h"
#include "WRSpielstand.h"
#include "WRTon.h"
#include "WRVolk.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "PipelineStateCache.h"
#include "WRTraumplan.inc"

using namespace WR;
namespace TR
{
	constexpr float C = 1550, R0 = 900, R1 = 320, Hoch = 272, TX0 = 1310, TX1 = 3500, TY = 1100, GX0 = -1000, GX1 = 3750, GY = 2000, HX0 = 1750, HX1 = 3100, HY = 450;
	static const float Sin = FMath::Sin(FMath::DegreesToRadians(42.f)), Cos = FMath::Cos(FMath::DegreesToRadians(42.f));
	static const FVector Mondlicht = FVector(.87, .27, .41).GetSafeNormal(); // dort steht er am Himmel, hinter dem Haus
	static FVector Me(float X, float Y, float Z = 0) { return Traum + FVector(X, Y, Z) * 100; }
	/** Abstand vom Mittelpunkt des Treppenfaechers und Abstand zur naeheren Seitenkante (innen positiv) */
	static void Faecher(const FVector2D& L, float& r, float& e) { const double dx = C - L.X, dy = FMath::Abs(L.Y); r = FMath::Sqrt(dx * dx + dy * dy); e = dx * Sin - dy * Cos; }
	static float Stufe(float r) { return Hoch * FMath::Clamp((R0 - r) / (R0 - R1), 0.f, 1.f); }
}

// ---------------------------------------------------------------- Welt
void AWRWelt::BaueTraum()
{
	for (const FTraumTeil& T : TraumTeile) S(TraumNetz[T.N], TR::Me(T.X, T.Y, T.Z), T.W, FVector(T.SX, T.SY, T.SZ));
	int32 i = 0; for (const auto& L : TraumLichter) { Licht(TR::Me(L[0], L[1], L[2]), FLinearColor(L[3], L[4], L[5]), L[6], L[7] * 100, i == 0 || i == 1 || i == 4, 14); ++i; }
	for (const auto& F : TraumFlammen) Flamme(TR::Me(F[0], F[1], F[2]), 8.5f, true);
	for (const auto& K : TraumKreise) TKreise.Add({ FVector2D(K[0], K[1]) * 100, K[2] * 100, K[3] * 100 }); for (const auto& K : TraumKaesten) TKasten.Add({ FVector2D(K[0], K[1]) * 100, FVector2D(K[2], K[3]) * 100, K[4] * 100 });
	TKreise.Add({ FVector2D(Puppe - Traum), 42, 190 }); TKreise.Add({ FVector2D(Uhrmacher - Traum), 72, 420 }); TKreise.Add({ FVector2D(640, -620), 30, 200 }); TKreise.Add({ FVector2D(800, -640), 62, 90 }); Feuer.Add(TR::Me(29.1f, 0, 4));
	HimmelTraum = UMaterialInstanceDynamic::Create(LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/WR/Welt/Mat/M_HimmelTraum.M_HimmelTraum")), this); HimmelTraum->SetVectorParameterValue(TEXT("Mond"), FLinearColor(TR::Mondlicht.X, TR::Mondlicht.Y, TR::Mondlicht.Z, 0));
}
void AWRWelt::SetzeTraum(bool b)
{
	if (bTraum == b) return; if (b) SetzeMauer(false); bTraum = b; for (UDirectionalLightComponent* F : Fuell) { F->SetVisibility(b); F->SetLightColor(b ? FLinearColor(.50f, .72f, .86f) : FLinearColor(.80f, .80f, .72f)); }
	Himmel->SetWorldLocation(b ? Traum + FVector(1500, 0, 0) : FVector(6000, 0, 0)); Himmel->SetMaterial(0, b ? HimmelTraum : HimmelMat); Mond->SetDynamicShadowDistanceMovableLight(b ? 9000 : 12000); Himmelslicht->SetWorldLocation(b ? Traum + FVector(0, 0, 600) : FVector::ZeroVector);
	Dunst->SetWorldLocation(b ? Traum + FVector(0, 0, -260) : FVector::ZeroVector); Dunst->SetFogHeightFalloff(b ? .12f : .25f); Dunst->SetSecondFogHeightFalloff(b ? .9f : 2.2f); Dunst->SetSecondFogHeightOffset(b ? 0 : -20); Dunst->SetDirectionalInscatteringColor(b ? FLinearColor(.10f, .20f, .21f) : FLinearColor::Black); Dunst->SetDirectionalInscatteringExponent(b ? 6 : 4); Dunst->SetFogMaxOpacity(b ? .9f : 1); Dunst->SetDirectionalInscatteringStartDistance(b ? 1500 : 10000);
	Himmelslicht->SetLowerHemisphereColor(b ? FLinearColor(.020f, .030f, .040f) : FLinearColor(.004f, .005f, .008f));
}
void AWRWelt::TraumLuft()
{
	HimmelTraum->SetScalarParameterValue(TEXT("Hell"), 1); Himmelslicht->SetIntensity(2); Mond->SetWorldRotation((-TR::Mondlicht).Rotation()); Mond->SetIntensity(3.4f); Mond->SetLightColor(FLinearColor(.56f, .86f, .95f)); Mond->SetVolumetricScatteringIntensity(1.6f);
	Fuell[0]->SetIntensity(.55f); Fuell[1]->SetIntensity(.55f); Dunst->SetFogDensity(.012f); Dunst->SetSecondFogDensity(.05f); Dunst->SetFogInscatteringColor(FLinearColor(.030f, .052f, .068f));
}
float AWRWelt::BodenTraum(const FVector& P) const
{
	const FVector2D L(P.X - Traum.X, P.Y - Traum.Y); const float Z = P.Z - Traum.Z; float r, e; TR::Faecher(L, r, e);
	if (L.X < TR::TX0 + 20 && e > 0 && r < TR::R0) { const float h = TR::Stufe(r); if (h < 40 || Z > h * .5f) return Traum.Z + h; }
	return Traum.Z + (Z > 160 ? TR::Hoch + (L.X > TR::HX0 && L.X < TR::HX1 && FMath::Abs(L.Y) < TR::HY ? 3 : 0) : 0);
}
FVector AWRWelt::RausTraum(FVector P, float R, bool* bT) const
{
	using namespace TR; const FVector A = P; FVector2D L(P.X - Traum.X, P.Y - Traum.Y); const float Z = P.Z - Traum.Z;
	for (int32 k = 0; k < 3; ++k)
	{
		for (const FKreis& K : TKreise) { if (Z > K.H - 10) continue; const FVector2D d = L - K.M; const double l = d.Size(), m = K.R + R; if (l < m) L = K.M + (l > .1 ? d / l : FVector2D(-1, 0)) * m; }
		for (const FKasten& K : TKasten)
		{
			if (Z > K.H - 10) continue; const FVector2D N(FMath::Clamp(L.X, K.Von.X, K.Bis.X), FMath::Clamp(L.Y, K.Von.Y, K.Bis.Y)), d = L - N; const double l = d.Size();
			if (l > .01) { if (l < R) L = N + d / l * R; } else { const double a[4] = { L.X - K.Von.X, K.Bis.X - L.X, L.Y - K.Von.Y, K.Bis.Y - L.Y }; int32 m = 0; for (int32 i = 1; i < 4; ++i) if (a[i] < a[m]) m = i; if (m == 0) L.X = K.Von.X - R; else if (m == 1) L.X = K.Bis.X + R; else if (m == 2) L.Y = K.Von.Y - R; else L.Y = K.Bis.Y + R; }
		}
		// Treppe: wer auf ihr steht, bleibt zwischen den Wangen; wer unten daneben geht, kommt seitlich nicht hinein
		float r, e; Faecher(L, r, e); const float h = Stufe(r); const FVector2D Aus(Sin, (L.Y < 0 ? -1 : 1) * Cos); // zeigt ueber die Kante hinaus
		const bool bOben = Z > 160, bFeld = L.X < TX0 && r < R0 && h > 35;
		if (bFeld && Z > h * .5f) { if (e < R) L -= Aus * (R - e); } else if (bFeld && !bOben && e > -R) L += Aus * (e + R);
		if (bOben) { Faecher(L, r, e); if (L.X < TX0 + R && e < R + 30 && r < R1 + 40) { if (e < R) L.X = TX0 + R; } else if (L.X < TX0 + R && e < 0) L.X = TX0 + R; L.X = FMath::Min(L.X, TX1 - R); L.Y = FMath::Clamp(L.Y, -TY + R, TY - R); }
		else
		{
			if (L.X > TX0 - R && L.X < TX1 + R && FMath::Abs(L.Y) < TY + R) { const double a = L.X - (TX0 - R), b = TX1 + R - L.X, c = TY + R - FMath::Abs(L.Y); if (a <= b && a <= c) L.X = TX0 - R; else if (b <= c) L.X = TX1 + R; else L.Y = (L.Y < 0 ? -1 : 1) * (TY + R); }
			L.X = FMath::Clamp(L.X, GX0 + R, GX1 - R); L.Y = FMath::Clamp(L.Y, -GY + R, GY - R);
		}
	}
	P.X = Traum.X + L.X; P.Y = Traum.Y + L.Y; if (bT) *bT = FVector::DistSquared2D(A, P) > .01; return P;
}
float AWRWelt::SichtTraum(const FVector& A, const FVector& B) const
{
	using namespace TR; const FVector a = A - Traum, d = B - A; const int32 N = FMath::Clamp(int32(d.Size() / 12), 8, 160);
	for (int32 i = 1; i <= N; ++i)
	{
		const FVector Q = a + d * (double(i) / N); const FVector2D q(Q); bool bZu = Q.Z < 16 || ((Q.X < GX0 + 25 || Q.X > GX1 - 25 || FMath::Abs(Q.Y) > GY - 25) && Q.Z < 420);
		const bool bHaus = Q.X > HX0 && Q.X < HX1 && FMath::Abs(Q.Y) < HY; if (!bZu) bZu = (Q.X > TX0 - 12 && Q.X < TX1 + 12 && FMath::Abs(Q.Y) < TY + 12 && Q.Z < Hoch + 16) || (bHaus && Q.Z > Hoch + 490) || (Q.X > HX0 - 12 && Q.X < HX0 + 90 && FMath::Abs(Q.Y) < HY && Q.Z > Hoch + 265) || (Q.X > HX0 + 20 && Q.X < HX0 + 185 && FMath::Abs(Q.Y) > 84 && FMath::Abs(Q.Y) < 150 && Q.Z < Hoch + 320); // zuletzt: die offenen Tuerfluegel
		if (!bZu && Q.X < TX0) { float r, e; Faecher(q, r, e); if (e > -12 && r < R0 && Q.Z < Stufe(r) + 16) bZu = true; }
		if (!bZu) for (const FKasten& K : TKasten) if (Q.Z < K.H && q.X > K.Von.X - 12 && q.X < K.Bis.X + 12 && q.Y > K.Von.Y - 12 && q.Y < K.Bis.Y + 12) { bZu = true; break; }
		if (!bZu) for (const FKreis& K : TKreise) if (K.H > 220 && K.R > 24 && Q.Z < K.H && FVector2D::DistSquared(q, K.M) < FMath::Square(K.R + 12)) { bZu = true; break; }
		if (bZu) return FMath::Max(.04f, (i - 1.3f) / N);
	}
	return 1;
}

// ---------------------------------------------------------------- Ablauf
static FVector Vorn(float G) { return FRotator(0, G, 0).Vector(); }
static const TCHAR* Gewand[4] = { TEXT("Stundenhaube"), TEXT("Stundengewand"), TEXT("Stundenbinden"), TEXT("Stundenstiefel") };

void AWRKampfmodus::BlendungBeginn()
{
	bZiel = bRennt = bBlock = false; Wunsch = EWunsch::Nichts; LaufTempo = 0; S.Gier = 90; SZ = ESp::Film; Ritter->bSchildWeg = true; AusruestungAnwenden(); Spiele(S, EAkt::R_Blendung, 1, .35f); Ton->Klang(TEXT("Nebel"), .9f, .8f); Ton->Musik(3, 2.5f); Gehe(EAblauf::Blendung); if (!TestOrdner.IsEmpty()) Protokoll(TEXT("UHR Blendung beginnt"));
}
/** Vor die Treppe des Hauses. Beim allerersten Mal nimmt ihm die Uhr alles, was er am Leib traegt. */
void AWRKampfmodus::TraumOrt()
{
	Ort = EOrt::Traum; Welt->bHub = false; Welt->SetzeTraum(true); Ritter->bSchwertGurt = false; Ritter->Zuruecksetzen(); Ritter->SetzeHandAb(true); Ritter->SetzeProthese(Stand->Inv.bProthese); FWRInventar& I = Stand->Inv;
	if (!(Stand->MauerStand & M_TRAUM))
	{
		Stand->MauerStand |= M_TRAUM; for (int32 i = 0; i < 4; ++i) I.LegeAb(EWRPlatz(int32(EWRPlatz::Kopf) + i));
		for (const TCHAR* N : { TEXT("Ritterhelm"), TEXT("Ritterbrust"), TEXT("Ritterhandschuhe"), TEXT("Ritterbeine") }) if (I.Zahl(N) > 0) { I.Nimm(N, I.Zahl(N)); Stand->AlteRuestung.AddUnique(N); } Speichere(); if (!TestOrdner.IsEmpty()) Protokoll(FString::Printf(TEXT("TRAUM ohne Ruestung, %d Teile gemerkt"), Stand->AlteRuestung.Num()));
	}
	AusruestungAnwenden(true); S.P = S.Vorher = Traum; S.Grund = Welt->Bodenhoehe(S.P, Ort); S.P.Z = S.Vorher.Z = S.Grund; S.Gier = S.GierVorher = 0; S.V = FVector::ZeroVector; S.Leben = SpurLeben = S.LebenMax; S.Haltung = 100; Ausdauer = AusdauerMax; Mana = ManaMax; Flaschen = 3; KrautUhr = 0; Nimmt = NAME_None; HeilRest = Stopp = Beben = LaufTempo = 0; Zeitlupe = 1; Wunsch = EWunsch::Nichts;
	KFokus = S.P + FVector(0, 0, 120); KGier = 0; KNick = -2; KWeite = 400; BossBalken = 0; BossNr = ZielNr = -1; bZiel = false; Balkenliste.Reset(); Fx->Leere(); Fx->AscheDichte = .12f; Fx->GlutDichte = 0; Welt->Nach->Settings.ColorSaturation = FVector4(.97, .97, .97, 1); Ton->Dunkelfeuer = 0;
}
void AWRKampfmodus::TraumAblauf(float D)
{
	auto Film_ = [this](const FVector& O, const FVector& B, float W) { FilmOrt = O; FilmBlick = B; Film = W; }; const float T = AblaufUhr; auto Bei = [&](float X) { return T - D < X && T >= X; }; auto Ss = [](float a, float b, float x) { return FMath::SmoothStep(a, b, x); }; const FString Tu = bController ? TEXT("[Y] ") : TEXT("[E] ");
	switch (Ablauf)
	{
	case EAblauf::Blendung: // das Licht hinter der Uhr wird zu hell, er hebt den Arm vor das Gesicht, dann ist alles weiss
	{
		const FVector Kopf = S.P + FVector(0, 0, 150); Film_(Kopf + Vorn(90) * FMath::Lerp(235.f, 165.f, Ss(0, 3.2f, T)) + Vorn(0) * FMath::Lerp(95.f, 55.f, Ss(0, 3.2f, T)) + FVector(0, 0, 4), Kopf - FVector(0, 0, FMath::Lerp(28.f, 8.f, Ss(0, 2.4f, T))), Ss(0, .7f, T));
		if (Bei(.5f)) Ton->Klang(TEXT("Erwachen"), .5f, 1.5f); Schwarz = 0; Weissblende_ = .30f * Ss(.3f, 1.5f, T) + .70f * Ss(1.7f, 3.1f, T); if (T > 3.5f) { ReiseSchritt = 0; ReiseZiel = TraumZiel; bHeimreise = false; Weissblende_ = 1; Gehe(EAblauf::Reise); } break;
	}
	case EAblauf::Reise: // Ladebild; jeder Blick wird einmal gezeichnet
	{
		Schwarz = 1; Film = 1; RauchDecke = 0; Weissblende_ = 1 - Ss(.15f, 1.1f, T); if (T < .25f) break; if (ReiseSchritt == 0) { ReiseSchritt = 1; ReiseUhr = LadeRuhe = 0; TraumOrt(); SZ = ESp::Film; Spiele(S, EAkt::R_Traum, 0, 0); }
		static const float B[][6] = { { -6, 2, 2, 14, 0, 4 }, { 2, -2, 2, 8, -6, 1 }, { 13.6f, 0, 4.6f, 30, 0, 4 }, { 28, 1, 4.6f, 18, -1, 4.2f }, { 10, 8, 2, 34, 18, 2 }, { 33, -15, 2, 70, -6, 2 }, { 20, 14, 2, 4, -4, 1 }, { 2, 0, 1.6f, -8, 6, 1 } }; ReiseUhr += D; const int32 i = int32(ReiseUhr / .3f) % UE_ARRAY_COUNT(B); FilmOrt = TR::Me(B[i][0], B[i][1], B[i][2]); FilmBlick = TR::Me(B[i][3], B[i][4], B[i][5]);
		LadeRuhe = PipelineStateCache::NumActivePrecacheRequests() == 0 ? LadeRuhe + D : 0; if (!((ReiseUhr > 3.4f && LadeRuhe > .4f) || ReiseUhr > 20)) break;
		if (!TestOrdner.IsEmpty()) Protokoll(FString::Printf(TEXT("TRAUM geladen nach %.1f s"), T)); ReiseZiel = 0; TraumOrt(); SZ = ESp::Film; Ritter->Boden = S.Grund; Spiele(S, EAkt::R_Traum, 1, 0); Ton->Musik(0, 6); Weissblende_ = 0; Gehe(EAblauf::Traumwach); break;
	}
	case EAblauf::Traumwach: // langsam: die Lider fallen zweimal wieder zu, dann richtet er sich auf
	{
		const float Dauer = AWRFigur::Clip(EAkt::R_Traum).Dauer; Schwarz = 1 - .55f * Ss(.6f, 1.6f, T) * (1 - Ss(1.9f, 2.5f, T)) - .8f * Ss(2.8f, 3.7f, T) * (1 - Ss(4.1f, 4.6f, T)) - Ss(4.8f, 6.f, T); Schwarz = FMath::Clamp(Schwarz, 0.f, 1.f);
		const float a = Ss(3.f, 10.5f, T); Film_(TR::Me(FMath::Lerp(1.5f, -3.1f, a), FMath::Lerp(1.25f, 1.15f, a), FMath::Lerp(.42f, 2.0f, a)), S.P + FVector(FMath::Lerp(0.f, 260.f, a), 0, FMath::Lerp(28.f, 165.f, a)), 1 - Ss(Dauer - 1.1f, Dauer + .5f, T)); if (Bei(1.f)) Ton->Klang(TEXT("Erwachen"), .3f, .7f);
		if (Bei(8.2f)) { Ortsname = TEXT("GARTEN DER STEHENDEN STUNDE"); OrtUhr = 0; } if (S.T >= Dauer - .05f && SZ == ESp::Film) { SZ = ESp::Frei; Ritter->bSchildWeg = false; AusruestungAnwenden(); Spiele(S, EAkt::Keine, 1, .4f); LaufTempo = 0; Gehe(EAblauf::Traum); if (!TestOrdner.IsEmpty()) Protokoll(TEXT("TRAUM erwacht")); } break;
	}
	case EAblauf::Traum:
	{
		if (!(RedeFilm > 0)) Film = FMath::Max(0.f, Film - D * .9f); if (SZ != ESp::Frei) break; const FVector L = (S.P - Traum) / 100;
		if (FVector::Dist2D(S.P, Puppe) < 250 && L.Z < 1.6) { Hinweis = Tu + TEXT("Mit der Puppe sprechen"); if (E.bHandeln) RedePuppe(); }
		else if (FVector::Dist2D(S.P, Uhrmacher) < 290 && L.Z > 1.6) { Hinweis = Tu + TEXT("Mit dem alten Uhrmacher sprechen"); if (E.bHandeln) RedeUhrmacher(); }
		else if (L.X > 33.4 && FMath::Abs(L.Y + 15.5) < 2.6) Hinweis = TEXT("Das Tor ist verschlossen. Seine Uhr hat noch nicht geschlagen.");
		break;
	}
	default: break;
	}
}

void AWRKampfmodus::RedePuppe()
{
	const TCHAR* W = TEXT("DIE UHRWERKPUPPE"); if (!TestOrdner.IsEmpty()) Protokoll(TEXT("TRAUM Puppe spricht")); const bool bHat = (Stand->MauerStand & M_GEWAND) != 0;
	if (RuheReden++ == 0 || !(Stand->MauerStand & M_PUPPE))
	{
		TArray<FRede> Z; Z.Add({ TEXT("Oh. Jemand ist durch das Glas gefallen. Bist du aufgezogen, oder läufst du von selbst?"), nullptr }); Z.Add({ TEXT("Hier steht die Stunde still. Deshalb welkt nichts. Deshalb kommt auch niemand weiter."), [this] { Stand->MauerStand |= M_PUPPE; Speichere(); } });
		if (!bHat) Z.Add({ TEXT("Du frierst. Das habe ich bei anderen gesehen. Im Haus sitzt der Uhrmacher, er hat noch etwas zum Anziehen."), nullptr }); Rede(W, Puppe, MoveTemp(Z)); return;
	}
	static const TCHAR* Nackt[] = { TEXT("Die Treppe hinauf. Er sitzt mit dem Gesicht zur Tür, damit er nichts verpasst. Es kommt nur nie etwas."), TEXT("Man hat mir Hände gegeben, damit ich Zeiger stelle. Jetzt halte ich sie still.") };
	static const TCHAR* An[] = { TEXT("Es steht dir. Vor dir trug es jemand, der pünktlich war."), TEXT("Hinter dem Tor blühen die Sterne am Boden. Ich gieße sie nicht. Sie bestehen darauf."), TEXT("Wenn du zwölf Schläge hörst, lauf nicht weg. Zähl mit."), TEXT("Man hat mir Hände gegeben, damit ich Zeiger stelle. Jetzt halte ich sie still.") };
	Rede(W, Puppe, { { bHat ? An[RuheReden % UE_ARRAY_COUNT(An)] : Nackt[RuheReden % UE_ARRAY_COUNT(Nackt)], nullptr } });
}
void AWRKampfmodus::RedeUhrmacher()
{
	const TCHAR* W = TEXT("DER UHRMACHER"); if (Stand->MauerStand & M_GEWAND)
	{
		static const TCHAR* T[] = { TEXT("Setz dich nicht. Hier sitzt schon einer."), TEXT("Das Tor hinter dem Haus? Das öffnet sich, wenn die große Uhr wieder geht. Frag mich nicht, wann. Ausgerechnet das."), TEXT("Dein Medaillon ist wieder warm. Es bringt dich fort, und die Uhr im Turm bringt dich zurück.") }; Rede(W, Uhrmacher, { { T[RuheReden++ % UE_ARRAY_COUNT(T)], nullptr } }); return;
	}
	auto Gib = [this]
	{
		FWRInventar& I = Stand->Inv; for (int32 i = 0; i < 4; ++i) { if (I.Zahl(Gewand[i]) == 0 && i != 1) I.Gib(Gewand[i]); } Stand->MauerStand |= M_GEWAND; FundZeigen(Gewand[1], 1); for (int32 i = 0; i < 4; ++i) I.LegeAn(EWRPlatz(int32(EWRPlatz::Kopf) + i), Gewand[i]);
		AusruestungAnwenden(); Speichere(); Ton->Klang(TEXT("Handel"), .7f, .8f); if (!TestOrdner.IsEmpty()) Protokoll(FString::Printf(TEXT("TRAUM Gewand erhalten, Schutz %d Teile"), (!I.Auf(EWRPlatz::Kopf).IsNone()) + (!I.Auf(EWRPlatz::Brust).IsNone()) + (!I.Auf(EWRPlatz::Haende).IsNone()) + (!I.Auf(EWRPlatz::Beine).IsNone())));
	};
	Rede(W, Uhrmacher, { { TEXT("Komm herein, und mach die Tür … nein, lass sie. Sie schließt seit Jahren nicht mehr."), nullptr }, { TEXT("Dein Eisen ist auf der anderen Seite geblieben. Die Uhr lässt nur durch, was keine Zeit mitbringt."), nullptr },
		{ TEXT("Nimm das hier. Ein Stundengewand. Es gehörte einem, der den Zeigern nachging, bis sie stehen blieben."), Gib }, { TEXT("Na also. Jetzt siehst du aus, als hättest du einen Grund, hier zu sein."), nullptr } });
}

// ---------------------------------------------------------------- Testspieler: durch die Uhr, zur Puppe, zum Uhrmacher, zum verschlossenen Tor
FWREingabe AWRKampfmodus::TraumBot(float D)
{
	FWREingabe X; static float Bild = 0, Warte = 0, Klemmt = 0; static int32 Weg = 0; static FVector Letzt = FVector::ZeroVector; Bild -= D; Warte -= D; auto Knips = [&](const TCHAR* N, float Je) { if (Bild <= 0) { Foto(N); Bild = Je; } };
	auto Hin = [&](const FVector& Z) { const FVector d = Z - S.P; const float G = d.Rotation().Yaw, w = FMath::DegreesToRadians(FMath::FindDeltaAngleDegrees(KGier, G)); X.Lauf = FVector2D(FMath::Sin(w), FMath::Cos(w)); X.Blick.X = FMath::FindDeltaAngleDegrees(KGier, G) * D * 2.4f; X.Blick.Y = (-5 - KNick) * D * 2; };
	if (Ablauf == EAblauf::Blendung) { Knips(TEXT("Blendung"), .35f); return X; } if (Ablauf == EAblauf::Traumwach) { Knips(TEXT("Erwachen"), .9f); return X; } if (Ablauf == EAblauf::Reise) { if (ReiseZiel == TraumZiel) Knips(TEXT("Laden"), 1.2f); return X; }
	if (Ablauf == EAblauf::Mauer) { Hin(WR::Mauer + FVector(11800, 13840, 2000)); return X; } if (Ablauf != EAblauf::Traum) return X;
	if (MenueOffen()) { Knips(TEXT("Rede"), 1.1f); if (Menue.Uhr > 1.6f && Warte < 0) { X.bHandeln = true; Warte = .6f; } return X; }
	// x, y, Aufgabe: 1 ansprechen, 2 Hinweis lesen, 3 dagegenlaufen, 4 umsehen, 5 Schluss
	static const float P[][3] = { { 2, 0, 4 }, { 5.6f, -4.2f, 1 }, { 5.6f, -4.2f, 1 }, { 6, 1, 0 }, { 9.5f, 9.5f, 3 }, { 5, 3, 0 }, { 6.2f, 0, 0 }, { 14, 0, 4 }, { 20, 0, 4 }, { 24, -1, 1 }, { 21, 0, 4 }, { 14.6f, 0, 0 }, { 14.6f, 9.6f, 3 }, { 14.6f, 0, 0 }, { 5, 0, 0 }, { 5, -13.5f, 0 }, { 34, -15.5f, 2 }, { 41, -15.5f, 3 }, { 36, -15.5f, 5 } };
	if (Weg >= UE_ARRAY_COUNT(P)) return X; const FVector Z = TR::Me(P[Weg][0], P[Weg][1]); const int32 Was = int32(P[Weg][2]); const float d = FVector::Dist2D(Z, S.P); Klemmt = FVector::Dist2D(Letzt, S.P) < 50 * D ? Klemmt + D : 0; Letzt = S.P; Knips(TEXT("Garten"), 1.5f);
	const bool bDa = d < 45 || (Was == 3 && Klemmt > 1.2f) || (Was == 1 && Hinweis.StartsWith(TEXT("["))); static float Steht = 0;
	if (bDa)
	{
		Steht += D; if (Steht < .5f) return X; if (Was == 4 && Steht < 4) { X.Blick.X = 95 * D; return X; }
		if (Was == 1 || Was == 2) { Foto(TEXT("Hinweis")); Protokoll(Hinweis); X.bHandeln = Was == 1; Warte = .6f; } Protokoll(FString::Printf(TEXT("GARTEN Punkt %d bei %s, Hoehe %.0f"), Weg, *((S.P - Traum) / 100).ToString(), S.Grund)); Steht = Klemmt = 0; ++Weg;
		if (Was == 5) { Foto(TEXT("Ende")); Protokoll(FString::Printf(TEXT("TRAUM ENDE, Kopf %s, Brust %s, Stand %d"), *Stand->Inv.Auf(EWRPlatz::Kopf).ToString(), *Stand->Inv.Auf(EWRPlatz::Brust).ToString(), Stand->MauerStand)); BotLauf = 99; } return X;
	}
	Steht = 0; if (Klemmt > 4) { Protokoll(FString::Printf(TEXT("GARTEN KLEMMT bei %s vor Punkt %d"), *((S.P - Traum) / 100).ToString(), Weg)); Foto(TEXT("Klemmt")); S.P.X = Z.X; S.P.Y = Z.Y; Klemmt = 0; } Hin(Z); X.bSprint = d > 900; return X;
}
