// Osric: Jaeger und alter Gefaehrte des Uhrmachers, von der Seuche zur Bestie gemacht. Erste Haelfte ein Tier mit dem Mondlichtschwert auf dem Ruecken, dann faellt ihm die Klinge vors Gesicht und er erinnert sich. Teil von AWRKampfmodus.
// Alle Namen und Saetze stehen gleich hier oben, damit sie leicht zu aendern sind.
#include "WRKampfmodus.h"
#include "WREffekte.h"
#include "WRMauerBits.h"
#include "WRTon.h"
#include "WRWelt.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Animation/AnimSequence.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"

static const TCHAR* BestieName = TEXT("Mondverlassene Bestie");
static const TCHAR* OsricName = TEXT("Osric, Klinge des bleichen Mondes");
/** 0 beim Erkennen, 1 beim Aufstehen, 2 im Tod, der Rest im Kampf. Ton: S_Osric1 bis S_Osric7 (stimme.py osric) */
static const TCHAR* OsricSaetze[] = { TEXT("Ich … hatte einen Namen."), TEXT("Halte dich nicht zurück, Jäger. Ich täte es auch nicht."), TEXT("Sag dem Alten … die Uhr geht nach."), TEXT("Dieser Griff. Den hat der Alte dir gezeigt."), TEXT("Die Seuche nahm mir alles. Nur den Mond nicht."), TEXT("Schneller. Das Tier in mir schläft nicht lange."), TEXT("Gut. So haben wir früher gejagt.") };

static float Zf(float A, float B) { return FMath::FRandRange(A, B); }
static FVector Vorn(float G) { return FRotator(0, G, 0).Vector(); }
static float Winkel(const FVector& V) { return FMath::RadiansToDegrees(FMath::Atan2(V.Y, V.X)); }
static float Diff(float A, float B) { return FMath::FindDeltaAngleDegrees(A, B); }
static const FLinearColor Mondfarbe(.25f, .92f, .88f);

enum { OPranken, OReisser, OBiss, OSprung, OKreisel, ORaserei, ODrei, OStich, OSpalt, OMond, OKreis, OZahl };
/** Weite und Breite: Reichweite und halber Winkel der Klauen; 0: es trifft die Klinge. Abstaende in cm */
struct FOsricHieb { EAkt A; float Nah, Fern, Gewicht, Ideal, Schaden[5], Kraft, Weite, Breite; };
static const FOsricHieb Hiebe[OZahl] = {
	{ EAkt::O_Pranken, 0, 330, 1.1f, 165, { 95, 95, 150 }, 30, 265, 62 }, { EAkt::O_Reisser, 240, 680, 1.1f, 165, { 145 }, 36, 260, 60 }, { EAkt::O_Biss, 120, 480, .9f, 150, { 165 }, 34, 225, 42 },
	{ EAkt::O_Sprung, 420, 1150, 1.2f, 120, { 190 }, 48, 290, 180 }, { EAkt::O_Kreisel, 0, 300, .8f, 160, { 100, 115 }, 30, 270, 58 }, { EAkt::O_Raserei, 0, 300, .6f, 150, { 62, 62, 62, 62, 90 }, 17, 250, 60 },
	{ EAkt::O_SDreiklang, 0, 400, 1.1f, 210, { 120, 125, 180 }, 36, 0, 0 }, { EAkt::O_SStich, 300, 820, 1, 200, { 185 }, 42, 0, 0 }, { EAkt::O_SSpalt, 340, 980, .9f, 200, { 235 }, 60, 0, 0 },
	{ EAkt::O_SMond, 420, 1700, .9f, 0, { 150 }, 34, 0, 0 }, { EAkt::O_SKreis, 0, 360, .8f, 200, { 125, 135 }, 34, 0, 0 } };
static constexpr float WellenTempo = 1250, WellenSchaden = 150;

const TCHAR* AWRKampfmodus::OsricHeisst() const { return Osric.Stufe >= 4 ? OsricName : BestieName; }
void AWRKampfmodus::OsricSagt(int32 N)
{
	Satz = OsricSaetze[N]; SatzUhr = 0; SatzDauer = FMath::Max(3.2f, Ton->Stimme(*FString::Printf(TEXT("Osric%d"), N + 1), 1.3f)); if (!TestOrdner.IsEmpty()) Protokoll(FString::Printf(TEXT("OSRIC sagt: %s"), *Satz));
}
void AWRKampfmodus::OsricNeu(FGegner& G)
{
	const int32 Mal = Osric.Mal; Osric = FOsric(); Osric.Mal = Mal; Spiele(G.K, EAkt::O_Kauern, 1, 0); Truppe[OsricNr]->SchwertLage = 1; for (FMondwelle& W : Mondwellen) W.Alter = 99;
	if (!MondNetz.Num()) for (int32 k = 0; k < 4; ++k)
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Welt); C->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Game/WR/Welt/Netze/SM_Osric_Welle.SM_Osric_Welle"))); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetCastShadow(false); C->SetupAttachment(Welt->GetRootComponent()); C->RegisterComponent(); C->SetVisibility(false); MondNetz.Add(C); Mondwellen.AddDefaulted();
		UPointLightComponent* L = NewObject<UPointLightComponent>(Welt); L->SetupAttachment(C); L->SetIntensityUnits(ELightUnits::Candelas); L->SetIntensity(0); L->SetLightColor(Mondfarbe); L->SetAttenuationRadius(700); L->SetCastShadows(false); L->RegisterComponent(); MondNetzLicht.Add(L);
	}
}
/** Vor den Ruecken der Bestie, am Rand der Arena. Nach dem Tod geht es hier weiter */
void AWRKampfmodus::OsricOrt()
{
	bArena = true; MauerOrt(WR::OsricOrt + FVector(-1150, 0, 0), 0, true); SZ = ESp::Auf; Spiele(S, EAkt::R_Aufstehen, .8f, 0); Ton->Musik(3, 2); Schwarz = 1; Film = 0; if (!Osric.Mal) { Ortsname = TEXT("DER VERGESSENE JAGDPLATZ"); OrtUhr = -1.5f; } Gehe(EAblauf::Mauer);
}
void AWRKampfmodus::OsricGreift(FGegner& G, int32 N)
{
	FKoerper& X = G.K; const float d = FVector::Dist2D(S.P, X.P), Ma = Truppe[OsricNr]->Mass; G.Nr = G.Letzter = N; G.Z = EGe::Angriff; Spiele(X, Hiebe[N].A, Osric.Stufe == 2 && X.Leben < X.LebenMax * .72f ? 1.08f : 1, .15f); const float Weg = AWRFigur::Clip(Hiebe[N].A).Weg.Last().X * Ma; if (Weg > 30) X.WegMal = FMath::Clamp((d - Hiebe[N].Ideal) / Weg, .15f, N == OSprung || N == OSpalt ? 2.f : 1.5f); Osric.V = FVector2D::ZeroVector; ++TestAngriffe.FindOrAdd(80 + N).X;
	if (N == OSprung || N == OReisser) Ton->Eins(TEXT("Knurren"), 3, .7f, &X.P);
}
void AWRKampfmodus::OsricGeht(FGegner& G, const FVector2D& Soll, float H)
{
	FKoerper& X = G.K; const bool bS = Osric.Stufe >= 4; const FVector2D d = Soll - Osric.V; const double l = d.Size(), m = 1300 * H; Osric.V = l > m ? Osric.V + d / l * m : Soll; X.P += FVector(Osric.V, 0) * H; G.Tempo = Osric.V.Size(); if (G.Tempo > 15) Osric.LaufWinkel = Diff(X.Gier, Winkel(FVector(Osric.V, 0)));
	const double Alt = X.Gang; X.Gang += G.Tempo * H / (AWRFigur::Clip(G.Tempo > 360 ? (bS ? EAkt::O_SLauf : EAkt::O_Lauf) : EAkt::O_Geh0).Schritt * Truppe[OsricNr]->Mass); if (G.Tempo > 40 && FMath::FloorToInt(Alt * 2 + .5) != FMath::FloorToInt(X.Gang * 2 + .5)) { Ton->Eins(TEXT("SchrittK"), 3, G.Tempo > 360 ? .55f : .32f, &X.P); if (G.Tempo > 360) Fx->Staub(X.P, 3, 30, 20); }
}
void AWRKampfmodus::OsricSteigt(FGegner& G) // nach dem Erkennen: er kniet schon auf der Klinge, der Ritter steht ihm gegenueber
{
	FKoerper& X = G.K; Osric.Stufe = 4; Osric.Uhr = Osric.Bild = 0; Truppe[OsricNr]->SchwertLage = 0; Spiele(X, EAkt::O_Aufstehen, .8f, 0); X.P.Z = X.Grund; FVector Q = X.P + Vorn(X.Gier) * 600; Q = Welt->Raus(FVector(Q.X, Q.Y, X.Grund), 40, Ort); S.P = S.Vorher = Q; S.Grund = S.P.Z = Welt->Bodenhoehe(Q, Ort); S.Gier = S.GierVorher = Winkel(X.P - S.P); Ton->Klang(TEXT("Klingen"), .8f, .8f); if (!TestOrdner.IsEmpty()) Protokoll(TEXT("OSRIC steht auf"));
}

void AWRKampfmodus::OsricSchritt(int32 i, float H)
{
	FGegner& G = Gegner[i]; FKoerper& X = G.K; X.Vorher = X.P; X.GierVorher = X.Gier; if (G.Z == EGe::Fort || !bArena) return; AWRFigur& Fi = *Truppe[i]; const float Ma = Fi.Mass; const bool bLebt = S.Leben > 0 && Ablauf == EAblauf::Mauer; const FVector dS = S.P - X.P; const float d = dS.Size2D(), Zum = Winkel(dS), Wi = FMath::Abs(Diff(X.Gier, Zum));
	G.Uhr += H; Osric.Uhr += H; G.Balken += H; G.Spur = FMath::Max(X.Leben, G.Spur - H * 520); X.HaltungRuhe += H; if (X.HaltungRuhe > 4) X.Haltung = FMath::Min(X.HaltungMax, X.Haltung + 24 * H); X.Stoss *= FMath::Exp(-8 * H); Osric.Taumel -= H;
	const float Ta = X.T; if (X.Akt != EAkt::Keine) Vor(X, H, Ma); const float T = X.T, Ende = X.Akt == EAkt::Keine ? 0 : AWRFigur::Clip(X.Akt).Dauer; auto Bei = [&](float t) { return Ta < t && T >= t; }; const bool bZwei = Osric.Stufe == 5;
	auto Frei = [&](float Warten) { G.Z = EGe::Hin; G.Nr = -1; Spiele(X, EAkt::Keine, 1, .22f); G.Geduld = Warten; };
	auto Bruellen = [&] { Ton->Klang(TEXT("Koenigstod"), .55f, 1.5f); Ton->Eins(TEXT("Knurren"), 3, 1); Wackel(.55f); Fx->Staub(X.P, 14, 160, 40); };
	// die Wellen aus Mondlicht ziehen ihre Bahn, egal was er gerade tut
	for (FMondwelle& W : Mondwellen) if (W.Alter < 1.7f)
	{
		W.Alter += H; const FVector A = W.P; W.P += W.V * H; if (FVector::Dist2D(W.P, WR::OsricOrt) > 1660) { Fx->Blitz(W.P, Mondfarbe, 40, .2f); W.Alter = 99; continue; } if (FMath::FRand() < H * 30) Fx->Asche(W.P, 90, 1); if (W.bTraf || !bLebt) continue;
		const FVector V = W.V.GetSafeNormal(), R = S.P - W.P; const double L = FVector::DotProduct(R, V), Q = FMath::Abs(FVector::DotProduct(R, FVector(-V.Y, V.X, 0))); if (L > 60 || L < -70 || Q > (W.bHoch ? 55 : 165)) continue;
		ParierNr = -1; const EErgebnis Er = TriffSpieler(WellenSchaden, 0, 34, true, S.P - W.V, S.P + FVector(0, 0, 105) - V * 30, true); if (Er == EErgebnis::Verfehlt) continue; W.bTraf = true; ++TestAngriffe.FindOrAdd(80 + OZahl).Y; Fx->Blitz(W.P, Mondfarbe, 90, .25f); W.Alter = 99; if (Ablauf != EAblauf::Mauer) return;
	}

	switch (Osric.Stufe)
	{
	case 0: // er frisst, mit dem Ruecken zum Ankommenden
		if (X.Akt != EAkt::O_Kauern) Spiele(X, EAkt::O_Kauern, 1, 0); if (X.T > Ende) X.T -= Ende; X.P = WR::OsricOrt + FVector(150, 0, 0); X.Grund = X.P.Z; if (FMath::FRand() < H * .35f) Ton->Eins(TEXT("Knurren"), 3, .35f, &X.P);
		if (bLebt && d < 980 && SZ == ESp::Frei) { Osric.Stufe = 1; Osric.Uhr = 0; Spiele(X, EAkt::O_Erwachen, 1, .4f, Osric.Mal ? 2.5f : 0); if (Osric.Mal) X.Gier = X.GierVorher = Zum; ++Osric.Mal; SZ = ESp::Film; Spiele(S, EAkt::Keine, 1, .3f); LaufTempo = 0; bZiel = false; Wunsch = EWunsch::Nichts; if (!TestOrdner.IsEmpty()) Protokoll(TEXT("OSRIC erwacht")); }
		return;
	case 1:
		if (Bei(.5f)) Ton->Eins(TEXT("Knurren"), 3, .7f); if (Bei(2.3f)) { X.Gier = X.GierVorher = Zum; ++X.Schnitt; X.Uebergang = 0; Ton->Eins(TEXT("SchrittK"), 3, .8f); } if (Bei(3.85f)) { Bruellen(); Ton->Musik(1, .4f); } if (T > 3.9f && T < 5.1f) Beben = FMath::Max(Beben, .22f);
		if (T >= Ende - .05f) { Osric.Stufe = 2; BossNr = i; BossSpur = 1; G.bWach = true; Frei(.5f); } return;
	case 3:
		if (X.Akt == EAkt::O_Sturz)
		{
			if (Bei(.12f)) Bruellen(); if (Bei(1.0f)) // der Riemen reisst
			{
				const FTransform F(FRotator(0, X.Gier - 90, 0), X.P + Vorn(X.Gier) * (AWRFigur::Clip(X.Akt).WegBei(Ende).X - AWRFigur::Clip(X.Akt).WegBei(T).X) * Ma, FVector(Ma)); FVector Ha = F.TransformPosition(AWRFigur::KnochenIm(EAkt::O_Erkennen, 4.9f, TEXT("hand_r"))), Ko = F.TransformPosition(AWRFigur::KnochenIm(EAkt::O_Erkennen, 1, TEXT("head"))) + Vorn(X.Gier) * 62; Ha.Z = Ko.Z = X.Grund + 7;
				Osric.Ab = Fi.Schwert->GetComponentTransform(); Osric.Bis = FTransform(FRotationMatrix::MakeFromXZ(Ko - Ha, FVector::UpVector).ToQuat(), Ha, FVector(Ma)); Fi.SchwertFrei = Osric.Ab; Fi.SchwertLage = 2; Ton->Klang(TEXT("Kette1"), .9f, .8f); Fx->Funken(Osric.Ab.GetLocation(), FVector(0, 0, 1), 14);
			}
			if (Bei(1.15f) || Bei(1.95f)) { Ton->Klang(TEXT("Boden"), 1, 1.1f); Wackel(.4f); Fx->Staub(X.P, 16, 110, 40); }
			if (T > 1 && T < 2.3f) { const float s = FMath::Clamp((T - 1) / 1.25f, 0.f, 1.f); const FVector Achse = FVector::CrossProduct(FVector::UpVector, Vorn(X.Gier)); Fi.SchwertFrei = FTransform(FQuat(Achse, FMath::DegreesToRadians(-360 * (1 - s))) * FQuat::Slerp(Osric.Ab.GetRotation(), Osric.Bis.GetRotation(), s), FMath::Lerp(Osric.Ab.GetLocation(), Osric.Bis.GetLocation(), s) + FVector(0, 0, 620 * s * (1 - s)), FVector(Ma)); }
			if (Bei(2.25f)) { Fi.SchwertFrei = Osric.Bis; const FVector P = Osric.Bis.TransformPosition(FVector(50, 0, 0)); Ton->Klang(TEXT("Klingen"), 1, .7f); Ton->Klang(TEXT("Bruch"), .5f, 1.4f); Fx->Funken(P, FVector(0, 0, 1), 40); Fx->Blitz(P + FVector(0, 0, 40), Mondfarbe, 120, .9f); Wackel(.3f); }
			if (T >= Ende - .03f) { Spiele(X, EAkt::O_Liegen, 1, .3f); }
		}
		else if (X.Akt == EAkt::O_Liegen) { if (T > 1.5f) Spiele(X, EAkt::O_Erkennen, 1, .4f); }
		else if (X.Akt == EAkt::O_Erkennen) { if (Bei(1.5f)) OsricSagt(0); if (Bei(.3f)) Ton->Klang(TEXT("Fluestern"), .6f, .8f); if (Bei(4.5f)) { Ton->Klang(TEXT("Klingen"), .5f, 1.1f); Fx->Blitz(Osric.Bis.GetLocation() + FVector(0, 0, 30), Mondfarbe, 60, .7f); } if (T >= Ende - .02f) OsricSteigt(G); }
		return;
	case 4:
		if (Bei(2.4f)) Ton->Eins(TEXT("SchrittK"), 3, .8f); if (T > .9f && Osric.Zeile == 3 && SatzUhr > SatzDauer - .4f) { Osric.Zeile = 4; OsricSagt(1); } if (Bei(3.3f)) { Ton->Klang(TEXT("Aufwerten"), .5f, .7f); Fx->Blitz(Fi.Schwert->GetComponentTransform().TransformPosition(FVector(70, 0, 0)), Mondfarbe, 160, 1.2f); Ton->Musik(2, .8f); }
		if (T >= Ende - .04f) { Osric.Stufe = 5; BossNr = i; G.bWach = true; Frei(1.2f); Osric.RedeIn = 11; } return;
	default: break;
	}
	if (Osric.Stufe == 2 && X.Leben <= X.LebenMax * .5f && G.Lebt() && G.Z != EGe::Bruch && G.Z != EGe::Kritisch && SZ != ESp::Kritisch && bLebt) // die halbe Kraft ist fort: er bricht zusammen
	{
		Osric.Stufe = 3; Osric.Uhr = Osric.Bild = 0; G.Z = EGe::Hin; G.Nr = -1; X.P.Z = X.Grund; X.Haltung = X.HaltungMax; if (FVector::Dist2D(X.P, WR::OsricOrt) > 620) X.Gier = X.GierVorher = Winkel(WR::OsricOrt - X.P); Spiele(X, EAkt::O_Sturz, 1, .15f); bZiel = false; SZ = ESp::Film; Spiele(S, EAkt::Keine, 1, .25f); S.P.Z = S.Grund; LaufTempo = 0; Wunsch = EWunsch::Nichts; Ton->Musik(3, 1); if (!TestOrdner.IsEmpty()) Protokoll(TEXT("OSRIC stuerzt")); return;
	}
	if (bZwei && G.Lebt() && bLebt && (Osric.RedeIn -= H) < 0 && Osric.Zeile < 8 && Satz.IsEmpty()) { Osric.RedeIn = Zf(15, 22); OsricSagt(Osric.Zeile++ - 1); }

	switch (G.Z)
	{
	case EGe::Hin:
	{
		if (!bLebt) { OsricGeht(G, FVector2D::ZeroVector, H); break; } G.Geduld -= H; Osric.KreisUhr -= H; if (Osric.KreisUhr <= 0) { Osric.KreisUhr = bZwei ? Zf(1.6f, 3.2f) : Zf(.9f, 2.f); Osric.Kreis = FMath::RandBool() ? 1 : -1; }
		if (!bZwei && !Osric.bBruellt && X.Leben < X.LebenMax * .74f) { Osric.bBruellt = true; G.Z = EGe::Schatten; Osric.V = FVector2D::ZeroVector; Spiele(X, EAkt::O_Bruell, 1, .2f); break; } // ab jetzt ist er schneller
		Drehe(X, Zum, (bZwei ? 300 : 380) * H); const FVector2D V(Vorn(Zum)), Q(-V.Y, V.X); const float r = Osric.Kreis;
		const FVector2D Soll = bZwei ? (d > 950 ? V * 540 : d > 420 ? V * 190 + Q * r * 90 : d < 190 ? -V * 150 + Q * r * 70 : Q * r * 130) : (d > 620 ? V * 620 : d > 360 ? V * 240 + Q * r * 150 : d < 180 ? -V * 170 + Q * r * 120 : Q * r * 190); OsricGeht(G, Soll, H);
		if (SZ == ESp::Trank && d > 280) G.Geduld = FMath::Min(G.Geduld, .15f); if (G.Geduld > 0 || Wi > 35) break;
		float Su = 0, W[OZahl]; for (int32 k = 0; k < OZahl; ++k) { const FOsricHieb& A = Hiebe[k]; W[k] = (k >= ODrei) == bZwei && d >= A.Nah && d <= A.Fern ? A.Gewicht * (k == G.Letzter ? .25f : 1) * (k == ORaserei && Osric.bBruellt ? 1.8f : 1) : 0; Su += W[k]; } if (Su <= 0) break;
		float w = FMath::FRand() * Su; for (int32 k = 0; k < OZahl; ++k) if (W[k] > 0 && (w -= W[k]) <= 0) { OsricGreift(G, k); break; } break;
	}
	case EGe::Schatten: // hier: das Bruellen zwischendurch
		if (Bei(.62f)) Bruellen(); if (T > .62f && T < 1.6f) Beben = FMath::Max(Beben, .2f); if (T >= Ende - .05f) { if (bLebt && d > 380) OsricGreift(G, OSprung); else Frei(.2f); } break;
	case EGe::Angriff:
	{
		const TArray<FVector2f>& F = AWRFigur::Clip(X.Akt).Fenster; const int32 N = G.Nr; if (N == OKreisel || N == OKreis) { for (const FVector2f& f : F) if (T >= f.X && T < f.Y) X.Gier = FRotator::NormalizeAxis(X.Gier + 360 * H * X.Rate / (f.Y - f.X)); if (T < F[0].X - .06f) Drehe(X, Zum, 330 * H); }
		else for (int32 k = 0; k < F.Num(); ++k) if (T < F[k].X - .09f && T > (k ? F[k - 1].Y + .02f : -1.f)) { Drehe(X, Zum, (k ? 230 : 330) * H); break; }
		for (int32 k = 0; k < F.Num(); ++k) if (Bei(F[k].X - .04f)) { Ton->Eins(TEXT("SchwungK"), 2, .9f, &X.P); if (!bZwei && (k == 0 || N != ORaserei)) Ton->Eins(TEXT("Knurren"), 3, .6f, &X.P); }
		if ((N == OSprung || N == OSpalt || (N == OPranken && T > 1.5f) || (N == ODrei && T > 2)) && Bei(F.Last().Y - .04f)) { const FVector P = X.P + Vorn(X.Gier) * (N == OSpalt || N == ODrei ? 190 : 70); Fx->Staub(P, 22, 130, 46); Ton->Klang(TEXT("Boden"), N == OSprung || N == OSpalt ? 1 : .6f, 1.1f, &X.P); if (d < 900) Wackel(N == OSprung || N == OSpalt ? .45f : .22f); if (N == OSpalt) { Fx->Blitz(P + FVector(0, 0, 50), Mondfarbe, 130, .5f); Fx->Funken(P, FVector(0, 0, 1), 30); } }
		const bool bMatt = X.Leben < X.LebenMax * .22f; if (N == OMond && Bei(1.33f)) OsricWelle(X, Zum, false); if (N == OSpalt && bMatt && Bei(1.34f)) OsricWelle(X, X.Gier, true); // zuletzt reisst auch der Sprunghieb eine Welle los
		if (T >= Ende - .05f) { if (bLebt && Osric.Kette < 1 && FMath::FRand() < (bZwei ? .22f : Osric.bBruellt ? .35f : .15f)) { ++Osric.Kette; const int32 Neu = bZwei ? (d > 420 ? int32(OStich) : int32(OKreis)) : d > 420 ? int32(OSprung) : d > 250 ? int32(OBiss) : int32(OKreisel); if (Neu != N) { OsricGreift(G, Neu); break; } } Osric.Kette = 0; Frei(bZwei ? Zf(.55f, 1.3f) : Zf(.35f, 1.1f)); }
		break;
	}
	case EGe::Treffer: if (T >= Ende - .04f) Frei(Zf(.05f, .35f)); break;
	case EGe::Bruch: if (T >= Ende - .05f) { X.Haltung = X.HaltungMax; Frei(.4f); } break;
	case EGe::Kritisch: if (T >= Ende - .05f) { X.Haltung = X.HaltungMax; Frei(.6f); } break;
	case EGe::Tod:
		if (Bei(.9f)) { Ton->Klang(TEXT("Klingen"), .7f, .7f); Wackel(.2f); } if (Bei(2.2f)) OsricSagt(2); if (Bei(7.2f)) { Ton->Klang(TEXT("Boden"), .6f, 1.1f, &X.P); Fx->Staub(X.P, 10, 90, 30); }
		if (const float z = G.Uhr - 10.2f; z > 0) { if (z - H <= 0) Ton->Klang(TEXT("Zerfall"), .8f, .9f, &X.P); Fi.Zerfall(FMath::Min(1.f, z / 3)); if (FMath::FRand() < .6f) Fx->Asche(X.P + FMath::VRand() * 90 + FVector(0, 0, 50), 34, 1); if (z > 3.2f) { G.Z = EGe::Fort; Osric.Stufe = 7; } } return;
	default: break;
	}
	if (SZ != ESp::Kritisch) { FVector q = X.P - S.P; q.Z = 0; const double l = q.Size(); if (l < 88 && l > 1) { X.P += q / l * (88 - l) * .3; S.P -= q / l * (88 - l) * .7; } }
	const float Hoch = X.P.Z - X.Grund; FVector Q(X.P.X, X.P.Y, X.Grund); Q = Welt->Raus(Q, 55, Ort); X.Grund = Welt->Bodenhoehe(Q, Ort); X.P = FVector(Q.X, Q.Y, X.Grund + Hoch);
}
void AWRKampfmodus::OsricWelle(const FKoerper& X, float Gier, bool bHoch)
{
	for (FMondwelle& W : Mondwellen) if (W.Alter > 1.7f) { W = FMondwelle(); W.Alter = 0; W.bHoch = bHoch; W.V = Vorn(Gier) * WellenTempo; W.P = X.P + Vorn(Gier) * 170; W.P.Z = X.Grund + 105; Ton->Klang(TEXT("Klingen"), .8f, .6f, &X.P); Ton->Klang(TEXT("Feuerwelle"), .5f, 1.5f, &X.P); Fx->Blitz(W.P, Mondfarbe, 130, .35f); ++TestAngriffe.FindOrAdd(80 + OZahl).X; break; }
}

void AWRKampfmodus::TriffOsric(int32 i, float Sch, float Ha, const FVector& Pkt, bool bKrit)
{
	FGegner& G = Gegner[i]; FKoerper& X = G.K; if (!G.Lebt() || (Osric.Stufe != 2 && Osric.Stufe != 5)) return; Sch *= Wert.SchadenMal * TestMal; const FVector R = (S.P - X.P).GetSafeNormal2D(); G.Balken = 0; X.HaltungRuhe = 0;
	X.Leben -= Sch; if (Osric.Stufe == 2) X.Leben = FMath::Max(X.Leben, X.LebenMax * .48f); const bool bTot = X.Leben <= 0; Wucht(i, Sch, Pkt, R, bKrit, bTot, X.Grund + 1); const FVector Ax = FVector::CrossProduct(FVector::UpVector, FRotator(0, -X.Gier + 90, 0).RotateVector(-R)); X.Stoss += Ax * FMath::Min(20.f, Sch * .09f);
	if (bTot)
	{
		X.Leben = 0; G.Z = EGe::Tod; G.Uhr = 0; G.Nr = -1; X.P.Z = X.Grund; Spiele(X, EAkt::O_Tod, 1, .2f); ++TestGefallen; BossNr = -1; bZiel = false; Osric.Uhr = Osric.Bild = 0; Osric.Stufe = 6; for (FMondwelle& W : Mondwellen) W.Alter = 99; Satz.Reset(); Halt(.2f); Wackel(.6f); Ton->Musik(3, 2.5f); if (!TestOrdner.IsEmpty()) Protokoll(TEXT("OSRIC faellt")); return;
	}
	if (bKrit || G.Z == EGe::Kritisch || G.Z == EGe::Bruch) return; X.Haltung -= Ha; if (X.Haltung <= 0) { OsricBruch(G, R); return; }
	if ((G.Z == EGe::Hin || (Ha > 60 && G.Z == EGe::Angriff && AWRFigur::Clip(X.Akt).Fenster.Num() && X.T < AWRFigur::Clip(X.Akt).Fenster[0].X - .2f)) && Osric.Taumel <= 0) { G.Z = EGe::Treffer; G.Nr = -1; X.P.Z = X.Grund; Spiele(X, Osric.Stufe >= 4 ? EAkt::O_STreffer : EAkt::O_Treffer, 1, .05f); Osric.Taumel = 3.2f; }
}
void AWRKampfmodus::OsricBruch(FGegner& G, const FVector& R) { FKoerper& X = G.K; X.Haltung = X.HaltungMax; G.Z = EGe::Bruch; G.Nr = -1; X.P.Z = X.Grund; X.bKlinge = false; Spiele(X, Osric.Stufe >= 4 ? EAkt::O_SBruch : EAkt::O_Bruch, 1, .08f); Ton->Klang(TEXT("Bruch"), 1); Ton->Eins(TEXT("Knurren"), 3, .8f); Wackel(.5f); Halt(.08f); Fx->Funken(X.P + FVector(0, 0, 190), R, 50, true); if (!TestOrdner.IsEmpty()) Protokoll(TEXT("OSRIC taumelt")); }

void AWRKampfmodus::OsricKlingen(float H)
{
	FGegner& G = Gegner[OsricNr]; FKoerper& X = G.K; AWRFigur& Fi = *Truppe[OsricNr]; if (G.Z != EGe::Angriff || G.Nr < 0) { X.bKlinge = false; return; }
	const FOsricHieb& A = Hiebe[G.Nr]; const TArray<FVector2f>& F = AWRFigur::Clip(X.Akt).Fenster; const bool bKlaue = A.Weite > 0; FVector Gr, Sp; Fi.Klinge(X.P, X.Gier, AWRFigur::Clip(X.Akt).WaffeBei(X.T), Gr, Sp); const FVector Griff = Gr; Gr -= (Sp - Gr).GetSafeNormal() * 45;
	for (int32 k = 0; k < F.Num(); ++k)
	{
		if (X.T > F[k].X - .08f && X.T < F[k].Y + .06f)
		{
			if (!bKlaue) Fi.SpurPunkt(Griff, Sp, .42f); else if (G.Nr != OBiss) { const bool bL = (G.Nr == OPranken && k == 1) || (G.Nr == ORaserei && k % 2); const FVector q = Fi.Knochen(bL ? TEXT("middle_01_l") : TEXT("middle_01_r")), a = Fi.Knochen(bL ? TEXT("lowerarm_l") : TEXT("lowerarm_r")); Fi.SpurPunkt(q, q + (q - a).GetSafeNormal() * 42, .34f); }
		}
		if (X.T < F[k].X || X.T > F[k].Y || (X.Getroffen & (1 << k)) || FMath::Abs(S.P.Z - X.P.Z) > 260) continue; const bool bTief = SZ == ESp::Rolle && S.T < .42f; FVector Wo; const FVector R = S.P - X.P;
		if (bKlaue) { if (R.Size2D() > A.Weite || FMath::Abs(Diff(X.Gier, Winkel(R))) > A.Breite) continue; Wo = S.P + FVector(0, 0, 120) - R.GetSafeNormal2D() * 30; } else if (!X.bKlinge || !WRTrifft(X.KlingeG, X.KlingeS, Gr, Sp, S.P + FVector(0, 0, 18), S.P + FVector(0, 0, bTief ? 120 : 158), 40, Wo)) continue;
		ParierNr = OsricNr; const EErgebnis Er = TriffSpieler(A.Schaden[k], 0, A.Kraft, true, X.P, Wo, G.Nr == ORaserei); ParierNr = -1; if (Er != EErgebnis::Verfehlt) { X.Getroffen |= 1 << k; ++TestAngriffe.FindOrAdd(80 + int32(&A - Hiebe)).Y; } if (Er == EErgebnis::Parade || Ablauf != EAblauf::Mauer) return;
	}
	X.KlingeG = Gr; X.KlingeS = Sp; X.bKlinge = true;
}

/** Maul, Adern, Augen, Klinge und Wellen; laeuft einmal je Bild */
void AWRKampfmodus::OsricBild(float D)
{
	const FGegner& G = Gegner[OsricNr]; const FKoerper& X = G.K; AWRFigur& Fi = *Truppe[OsricNr]; const double Zeit = GetWorld()->GetTimeSeconds(); const float t = X.T; auto In = [t](float a, float b) { return t >= a && t <= b; };
	float M = .10f + .05f * FMath::Sin(Zeit * 2.6), Schnell = 9; switch (X.Akt) { case EAkt::O_Erwachen: if (In(3.7f, 5.15f)) { M = 1; Schnell = 14; } break; case EAkt::O_Bruell: if (In(.5f, 1.65f)) { M = 1; Schnell = 14; } break; case EAkt::O_Biss: M = In(.22f, .56f) ? 1 : 0; Schnell = 26; break; case EAkt::O_Kauern: M = .25f + .25f * FMath::Sin(Zeit * 5); break; case EAkt::O_Sturz: M = In(.05f, .6f) ? .9f : .2f; break; case EAkt::O_Pranken: case EAkt::O_Raserei: case EAkt::O_Kreisel: case EAkt::O_Reisser: case EAkt::O_Sprung: M = .55f; break; default: break; }
	if (Osric.Stufe >= 3 && !Satz.IsEmpty() && SatzUhr < SatzDauer - .5f) { M = .12f + .5f * FMath::Square(FMath::Sin(Zeit * 7.3)) * (.6f + .4f * FMath::Sin(Zeit * 2.9)); Schnell = 18; } Osric.Maul = FMath::FInterpTo(Osric.Maul, M, D, Schnell); Fi.Kiefer(Osric.Maul * 34);
	const bool bWeiss = (Osric.Stufe == 3 && X.Akt == EAkt::O_Erkennen && t > .9f) || Osric.Stufe >= 4; Osric.Auge = FMath::FInterpConstantTo(Osric.Auge, bWeiss ? 1.f : 0.f, D, .7f); const float Sch = G.Z == EGe::Angriff && Osric.Stufe == 5 ? 1.5f : 1, Licht = Osric.Stufe < 3 ? .35f : Osric.Stufe == 3 ? .9f : Sch; Osric.Klinge = FMath::FInterpTo(Osric.Klinge, Licht, D, 5);
	Fi.Mondlicht(Osric.Klinge, FMath::Lerp(1.5f + .5f * FMath::Sin(Zeit * 3.1), .45f, Osric.Auge) * (G.Z == EGe::Tod ? FMath::Max(0.f, 1 - G.Uhr / 8) : 1.f), Osric.Auge);
	for (int32 i = 0; i < MondNetz.Num(); ++i) { const FMondwelle& W = Mondwellen[i]; const bool b = W.Alter < 1.7f && Ort == WR::EOrt::Mauer; MondNetz[i]->SetVisibility(b); MondNetzLicht[i]->SetIntensity(b ? 45 : 0); if (b) MondNetz[i]->SetWorldTransform(FTransform(W.V.Rotation().Quaternion() * FRotator(0, 0, W.bHoch ? 90 : 8).Quaternion(), W.P, FVector(FMath::Min(1.f, .45f + W.Alter * 3)))); }
}

/** Zwischenbilder. true, solange eines laeuft */
bool AWRKampfmodus::OsricFilm(float D)
{
	if (!bArena || !Gegner.IsValidIndex(OsricNr)) return false; FGegner& G = Gegner[OsricNr]; FKoerper& X = G.K; AWRFigur& Fi = *Truppe[OsricNr]; if (!Satz.IsEmpty() && (SatzUhr += D) > SatzDauer) Satz.Reset();
	auto Film_ = [this](const FVector& O, const FVector& B, float W) { FilmOrt = O; FilmBlick = B; Film = W; }; const auto Ss = [](float a, float b, float x) { return FMath::SmoothStep(a, b, x); }; const bool bWeiter = E.bHandeln || E.bOk; const float t = X.T, U = Osric.Uhr; const FVector V = Vorn(X.Gier), Q(-V.Y, V.X, 0), P(X.P.X, X.P.Y, X.Grund); bool bFilm = false; auto Stell = [&](const FVector& W) { FVector w = Welt->Raus(W, 40, Ort); S.P = S.Vorher = w; S.Grund = S.P.Z = S.Vorher.Z = Welt->Bodenhoehe(w, Ort); S.Gier = S.GierVorher = Winkel(X.P - S.P); }; /* der Ritter tritt aus dem Bild, hinter die Kamera */ auto Hin = [&](const TCHAR* Te) { Hinweis = FString(bController ? TEXT("[Y] ") : TEXT("[E] ")) + Te; };
	if (Osric.Stufe == 1)
	{
		bFilm = true; const FVector Z = (S.P - X.P).GetSafeNormal2D(), Se(-Z.Y, Z.X, 0); if (t < 2.3f) { const float a = Ss(0, 2.3f, t); Film_(P + Z * FMath::Lerp(700.f, 520.f, a) + Se * 170 + FVector(0, 0, FMath::Lerp(190.f, 140.f, a)), P + FVector(0, 0, 105), Ss(0, .7f, t)); }
		else { const float a = Ss(2.3f, 3.8f, t), b = Ss(5.0f, 6.15f, t); Film_(P + Z * FMath::Lerp(430.f, 340.f, a) - Se * FMath::Lerp(190.f, 120.f, a) + FVector(0, 0, FMath::Lerp(70.f, 120.f, a)), P + FVector(0, 0, FMath::Lerp(150.f, 205.f, a)), 1 - b); }
		if (t > 3.9f && OrtUhr > 9) { Ortsname = FString(BestieName).ToUpper(); OrtUhr = -.2f; } if (t > .6f && t < 3.5f) { Hin(TEXT("Überspringen")); if (bWeiter) { X.T = 3.7f; X.Gier = Winkel(S.P - X.P); } } KGier = Winkel(X.P - S.P); KNick = -6; S.Gier = FMath::FixedTurn(S.Gier, KGier, 200 * D);
	}
	else if ((Osric.Stufe == 2 || Osric.Stufe == 5) && SZ == ESp::Film) { SZ = ESp::Frei; Spiele(S, EAkt::Keine, 1, .2f); ZielNr = OsricNr; bZiel = true; }
	else if (Osric.Stufe == 3)
	{
		bFilm = true; const FVector Ko = Fi.Knochen(TEXT("head")), Ha = Osric.Bis.GetLocation(); S.Gier = FMath::FixedTurn(S.Gier, Winkel(X.P - S.P), 200 * D); const float s = FVector::DotProduct(WR::OsricOrt - X.P, Q) > 0 ? 1 : -1;
		if (X.Akt == EAkt::O_Sturz && t >= 1.3f && Osric.Bild <= 0) { Osric.Bild = 1; Stell(P + V * 780 - Q * 260); } if (X.Akt == EAkt::O_Sturz && t < 1.3f) Film_(P + V * 250 + Q * s * 400 + FVector(0, 0, 150), P + FVector(0, 0, 130), Ss(0, .4f, t));
		else if (X.Akt != EAkt::O_Erkennen) { const float a = X.Akt == EAkt::O_Sturz ? Ss(1.3f, 2.9f, t) : 1; Film_(Ha * .35f + Ko * .65f + V * FMath::Lerp(330.f, 250.f, a) - Q * 95 + FVector(0, 0, 62), FMath::Lerp(P + V * 120 + FVector(0, 0, 80), Ko, a), 1); } // dicht ueber dem Boden, die Klinge faellt dazwischen
		else if (t < 3.4f) { const float a = Ss(0, 3.4f, t); Film_(Ko + V * FMath::Lerp(215.f, 165.f, a) - Q * FMath::Lerp(75.f, 45.f, a) + FVector(0, 0, FMath::Lerp(38.f, 22.f, a)), Ko + FVector(0, 0, 4), 1); }
		else { const float a = Ss(3.4f, 5.2f, t); Film_(Ha + V * 130 - Q * FMath::Lerp(120.f, 90.f, a) + FVector(0, 0, 105), FMath::Lerp(Ha, Ko, .3f), 1); }
		Schwarz = X.Akt == EAkt::O_Erkennen ? Ss(4.85f, 5.15f, t) : 0; if (U > .8f) { Hin(TEXT("Weiter")); if (bWeiter) { Satz.Reset(); Ton->StimmeAus(); Osric.Auge = 1; OsricSteigt(G); } }
	}
	else if (Osric.Stufe == 4)
	{
		bFilm = true; Schwarz = 1 - Ss(.05f, .7f, t); const float a = Ss(0, 2.8f, t), b = Ss(2.8f, 4.2f, t); Film_(P + V * FMath::Lerp(FMath::Lerp(390.f, 340.f, a), 500.f, b) + Q * FMath::Lerp(FMath::Lerp(-170.f, -110.f, a), -60.f, b) + FVector(0, 0, FMath::Lerp(FMath::Lerp(60.f, 90.f, a), 120.f, b)), FMath::Lerp(Fi.Knochen(TEXT("head")) * .6 + (P + V * 40 + FVector(0, 0, 90)) * .4, P + FVector(0, 0, 200), b), 1 - Ss(4.8f, 5.35f, t));
		if (t > 3.3f && OrtUhr > 9) { Ortsname = FString(OsricName).ToUpper(); OrtUhr = -.2f; } KGier = Winkel(X.P - S.P); KNick = -6; if (t > .8f && t < 4.4f) { Hin(TEXT("Weiter")); if (bWeiter) { X.T = 4.7f; Ton->Musik(2, .8f); } }
	}
	else if (Osric.Stufe == 6)
	{
		Zeitlupe = U < 1.1f ? .4f : 1; if (U > 1.3f && SZ == ESp::Frei) { SZ = ESp::Film; Spiele(S, EAkt::Keine, 1, .3f); LaufTempo = 0; } if (U >= 2.25f && Osric.Bild < 2.25f) Stell(P + V * 480 + Q * 190); Osric.Bild = U;
		if (U > 1.3f && U < 10.4f) { bFilm = true; const float a = Ss(1.3f, 7.5f, U); Film_(P + V * FMath::Lerp(430.f, 330.f, a) - Q * FMath::Lerp(230.f, 170.f, a) + FVector(0, 0, FMath::Lerp(130.f, 85.f, a)), Fi.Knochen(TEXT("head")) * .6 + (P + V * 40 + FVector(0, 0, 80)) * .4, Ss(1.3f, 2.2f, U) * (1 - Ss(9.6f, 10.4f, U))); }
		else if (U >= 10.4f && SZ == ESp::Film) { SZ = ESp::Frei; Spiele(S, EAkt::Keine, 1, .2f); KGier = Winkel(X.P - S.P); Meldung = TEXT("Osric hat seinen Namen zurück."); MeldungUhr = 0; }
	}
	return bFilm;
}
/** Der Stein am Rand der Arena bringt zurueck in den Ringhort */
void AWRKampfmodus::ArenaRegeln()
{
	if (FVector::Dist2D(S.P, WR::OsricOrt + FVector(-1420, 330, 0)) > 230) return; if (!Ruhig()) return;
	Hinweis = FString(bController ? TEXT("[Y] ") : TEXT("[E] ")) + TEXT("Zum Ringhort zurückkehren"); if (E.bHandeln) { MedZiel = 0; SZ = ESp::Film; Spiele(S, EAkt::R_Rast, 1, .3f); Gehe(EAblauf::Medaillon); }
}

// ---------------------------------------------------------------- Figur
/** Lage eines Knochens im Figurenraum zu einer Zeit, ohne Wurzelweg */
FVector AWRFigur::KnochenIm(EAkt A, float T, FName N)
{
	const FWRClip& C = Clip(A); if (!C.Folge) return FVector::ZeroVector; const FReferenceSkeleton& R = C.Folge->GetSkeleton()->GetReferenceSkeleton(); FTransform E = FTransform::Identity; const FAnimExtractContext X(FMath::Min(C.FolgeZeit(T), double(C.Laenge)), false);
	for (int32 i = R.FindBoneIndex(N); i > 0; i = R.GetParentIndex(i)) { FTransform B; C.Folge->GetBoneTransform(B, FSkeletonPoseBoneIndex(i), X, false); E = E * B; } return E.GetTranslation();
}
void AWRFigur::BaueOsric()
{
	Mass = 1.55f; Koerper->SetSkeletalMesh(LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/WR/Welt/SKM_Osric.SKM_Osric"))); Koerper->SetRelativeScale3D(FVector(Mass)); Koerper->SetAnimInstanceClass(UWRAnim::StaticClass()); Koerper->InitAnim(true); Koerper->SetForcedLOD(1); if (!Koerper->GetSkeletalMeshAsset()) { UE_LOG(LogTemp, Error, TEXT("WR Netz fehlt: SKM_Osric")); return; }
	auto Teil = [&](const TCHAR* N, const TCHAR* Knochen) -> UStaticMeshComponent*
	{
		UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/WR/Welt/Netze/SM_%s.SM_%s"), N, N)); if (!M) { UE_LOG(LogTemp, Error, TEXT("WR Netz fehlt: %s"), N); return nullptr; }
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this); C->SetStaticMesh(M); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetupAttachment(Koerper, Knochen); C->RegisterComponent(); Teile.Add(C); return C;
	};
	UStaticMeshComponent* Kopf = Teil(TEXT("Osric_Kopf"), TEXT("head")); Unterkiefer = Teil(TEXT("Osric_Kiefer"), TEXT("head")); Schwert = Teil(TEXT("Osric_Schwert"), TEXT("hand_r")); if (Schwert && Schwert->GetStaticMesh()) KlingeBis = Schwert->GetStaticMesh()->GetBoundingBox().Max.X; KlingeVon = 20;
	auto Eigen = [](UPrimitiveComponent* C, const TCHAR* Platz, TArray<TObjectPtr<UMaterialInstanceDynamic>>& L) { if (!C) return; const TArray<FName> N = C->GetMaterialSlotNames(); for (int32 i = 0; i < N.Num(); ++i) if (N[i].ToString().StartsWith(Platz)) L.Add(C->CreateDynamicMaterialInstance(i)); };
	Eigen(Koerper, TEXT("Glut"), AderMat); Eigen(Kopf, TEXT("Glut"), AderMat); Eigen(Unterkiefer, TEXT("Glut"), AderMat); Eigen(Kopf, TEXT("Auge"), AugenMat); Eigen(Schwert, TEXT("Mond"), MondMat); Eigen(Schwert, TEXT("Gravur"), GravurMat);
	const FReferenceSkeleton& R = Koerper->GetSkeletalMeshAsset()->GetRefSkeleton(); auto Bind = [&R](const TCHAR* N) { FTransform B = FTransform::Identity; for (int32 i = R.FindBoneIndex(N); i >= 0; i = R.GetParentIndex(i)) B = B * R.GetRefBonePose()[i]; return B; }; KopfBind = Bind(TEXT("head"));
	SchwertRuecken = FTransform(FRotationMatrix::MakeFromXZ(FVector(-.530, 0, -.848), FVector(0, -1, 0)).ToQuat(), FVector(3, -25.5, 142)) * Bind(TEXT("spine_05")).Inverse();
	Licht = NewObject<UPointLightComponent>(this); Licht->SetupAttachment(Schwert); Licht->SetRelativeLocation(FVector(62, 0, 14)); Licht->SetIntensityUnits(ELightUnits::Candelas); Licht->SetIntensity(0); Licht->SetLightColor(Mondfarbe); Licht->SetAttenuationRadius(950); Licht->SetSourceRadius(20); Licht->SetCastShadows(false); Licht->RegisterComponent();
	UMaterialInstanceDynamic* Sp = UMaterialInstanceDynamic::Create(LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/WR/Welt/Mat/M_Spur.M_Spur")), this); Spur->SetMaterial(0, Sp); Koerper->RegisterOnBoneTransformsFinalizedDelegate(FOnBoneTransformsFinalizedMultiCast::FDelegate::CreateUObject(this, &AWRFigur::NachPose)); SchwertLage = 1; Mondlicht(.35f, 1.5f, 0);
}
/** Oeffnet das Maul um so viele Grad */
void AWRFigur::Kiefer(float Grad)
{
	if (!Unterkiefer) return; const FVector G(0, 1, 164.5); Unterkiefer->SetRelativeTransform(KopfBind * FTransform(-G) * FTransform(FQuat(FVector(1, 0, 0), FMath::DegreesToRadians(-Grad))) * FTransform(G) * KopfBind.Inverse());
}
/** Leuchten von Klinge und Krankheitsadern; Auge 0 rostrot, 1 mondbleich */
void AWRFigur::Mondlicht(float Klinge_, float Ader, float Auge)
{
	for (UMaterialInstanceDynamic* M : MondMat) if (M) M->SetScalarParameterValue(TEXT("Glut"), 1.2f * Klinge_); for (UMaterialInstanceDynamic* M : GravurMat) if (M) M->SetScalarParameterValue(TEXT("Glut"), 3.2f * Klinge_); for (UMaterialInstanceDynamic* M : AderMat) if (M) M->SetScalarParameterValue(TEXT("Glut"), Ader);
	for (UMaterialInstanceDynamic* M : AugenMat) if (M) { M->SetScalarParameterValue(TEXT("Glut"), FMath::Lerp(3.2f, 2.4f, Auge)); M->SetVectorParameterValue(TEXT("Glutfarbe"), FMath::Lerp(FLinearColor(1, .16f, .03f), FLinearColor(.55f, .95f, .88f), Auge)); M->SetVectorParameterValue(TEXT("Ton"), FMath::Lerp(FLinearColor(.5f, .10f, .03f), FLinearColor(.40f, .55f, .52f), Auge)); }
	if (Licht) Licht->SetIntensity(Schwert && Schwert->IsVisible() ? 9 * Klinge_ : 0); if (UMaterialInstanceDynamic* M = Cast<UMaterialInstanceDynamic>(Spur->GetMaterial(0))) { const bool b = SchwertLage == 0; M->SetVectorParameterValue(TEXT("Farbe"), b ? FLinearColor(.25f, 1.5f, 1.45f) : FLinearColor(.50f, .56f, .68f)); M->SetScalarParameterValue(TEXT("Dichte"), b ? .22f : .10f); }
}

// ---------------------------------------------------------------- Testarena, bis der richtige Ort feststeht
void AWRWelt::BaueArena()
{
	using namespace WR; FRandomStream Z(77); auto T = [this](const TCHAR* N, float X, float Y, float H = 0, float G = 0, const FVector& Gr = FVector::OneVector) { S(N, WR::OsricOrt + FVector(X, Y, H) * 100, G, Gr); }; const FVector O = WR::OsricOrt - WR::Mauer; const float R0 = 17;
	MBoden.Add({ FVector2D(O), FVector2D(1560, 0), float(O.Z), float(O.Z), 2 }); for (int32 i = 0; i < 2; ++i) T(TEXT("Mauer_Plattform"), 0, 0, -.06f - 12 * i, i * 40, FVector(2.38f, 2.38f, 1));
	for (float X = -18; X < 18; X += 4) for (float Y = -18; Y < 18; Y += 4) if (FVector2D(X + 2, Y + 2).Size() < 15.2f) { const bool d = Z.FRand() < .5f; T(Z.FRand() < .6f ? TEXT("Mauer_Boden_A") : TEXT("Mauer_Boden_B"), d ? X + 4 : X, Y + 2, 0, d ? 180 : 0); }
	constexpr int32 N = 26; for (int32 i = 0; i < N; ++i) { const float w = 360.f * i / N, a = FMath::DegreesToRadians(w); const FVector2D n(FMath::Cos(a), FMath::Sin(a)), d(-n.Y, n.X), A = n * R0 - d * 2.06f; const float q = Z.FRand(); T(q < .45f ? TEXT("Mauer_Zinne_Bruch") : q < .7f ? TEXT("Mauer_Zinne") : TEXT("Mauer_Bruestung"), A.X, A.Y, 0, w + 90, FVector(1.03f, 1, 1)); }
	auto Steht = [&](float X, float Y, float r) { MKreise.Add({ FVector2D(O) + FVector2D(X, Y) * 100, r * 100, float(O.Z) }); };
	auto Ring = [&](const TCHAR* Ne, float Grad, float r, float Gr, float Rad, float Dreh = 0) { const float a = FMath::DegreesToRadians(Grad); T(Ne, FMath::Cos(a) * r, FMath::Sin(a) * r, 0, Grad + Dreh, FVector(Gr)); if (Rad > 0) Steht(FMath::Cos(a) * r, FMath::Sin(a) * r, Rad); };
	Ring(TEXT("Mauer_Leichenbaum"), 24, 14.6f, 1.5f, .8f, 60); Ring(TEXT("Mauer_Leichenbaum"), -31, 14.9f, 1.25f, .7f); Ring(TEXT("Mauer_Leichenbaum"), 128, 14.8f, 1.1f, .6f); Ring(TEXT("Mauer_Leichenbaum"), -118, 14.6f, 1.35f, .7f, 150);
	static const float Gr[][2] = { { 52, 14.2f }, { 64, 14.6f }, { 77, 14.1f }, { 90, 14.7f }, { 104, 14.2f }, { -52, 14.5f }, { -66, 14.1f }, { -80, 14.6f }, { -95, 14.3f }, { 4, 14.8f }, { -10, 14.5f } }; static const TCHAR* Gn[3] = { TEXT("Traum_Grab_A"), TEXT("Traum_Grab_B"), TEXT("Traum_Grab_C") }; for (int32 i = 0; i < UE_ARRAY_COUNT(Gr); ++i) Ring(Gn[i % 3], Gr[i][0], Gr[i][1], 1, .45f, 90 + Z.FRandRange(-9, 9));
	for (int32 i = 0; i < 46; ++i) { const float w = Z.FRandRange(0, 360), r = 15.9f * FMath::Sqrt(Z.FRandRange(.55f, 1.f)); Ring(i % 5 == 0 ? TEXT("Mauer_Strauch") : TEXT("Grasbueschel"), w, r, Z.FRandRange(.7f, 1.2f), 0, Z.FRandRange(0, 360)); }
	T(TEXT("Gerippe"), 2.7f, .5f, 0, 110); T(TEXT("Knochenhaufen"), 3.1f, -1.0f, 0, 20, FVector(.8f)); for (int32 i = 0; i < 5; ++i) { const float w = Z.FRandRange(0, 360), r = Z.FRandRange(8, 13); Ring(i % 2 ? TEXT("Bruchschwert") : TEXT("Knochenhaufen"), w, r, .8f, 0); }
	T(TEXT("Mauer_Teleportstein"), -14.2f, 3.3f, 0, 77); Steht(-14.2f, 3.3f, .7f); Licht(WR::OsricOrt + FVector(-1300, 300, 130), FLinearColor(.62f, .85f, .30f), 9, 700, false, 40);
	for (int32 s = -1; s <= 1; s += 2) { const FVector P = WR::OsricOrt + FVector(-1360, s * 640, 0); S(TEXT("Feuerschale"), P); Flamme(P + FVector(0, 0, 168), 115, false); Fackeln.Add({ Licht(P + FVector(0, 0, 240), FLinearColor(1, .46f, .16f), 60, 1300, s > 0, 14), 60, Z.FRand() * 40, false, P }); Feuer.Add(P + FVector(0, 0, 170)); Steht(-13.6f, s * 6.4f, .5f); }
}
/** Mondnacht statt des fahlen Tages der Hohen Mauer */
void AWRWelt::SetzeArena(bool b)
{
	if (bArena == b) return; bArena = b; if (!b) { if (bMauer) { SetzeMauer(false); SetzeMauer(true); } return; }
	for (UDirectionalLightComponent* F : Fuell) F->SetLightColor(FLinearColor(.50f, .72f, .86f)); Himmel->SetWorldLocation(WR::OsricOrt + FVector(1500, 0, 0)); Himmel->SetMaterial(0, HimmelTraum); Mond->SetDynamicShadowDistanceMovableLight(9000); Himmelslicht->SetWorldLocation(WR::OsricOrt + FVector(0, 0, 600)); if (Nebelmeer) Nebelmeer->SetVisibility(false);
	Dunst->SetWorldLocation(WR::OsricOrt + FVector(0, 0, -260)); Dunst->SetFogHeightFalloff(.12f); Dunst->SetSecondFogHeightFalloff(.9f); Dunst->SetStartDistance(0); Dunst->SetDirectionalInscatteringColor(FLinearColor(.10f, .20f, .21f)); Dunst->SetDirectionalInscatteringExponent(6); Dunst->SetFogMaxOpacity(.97f); Dunst->SetDirectionalInscatteringStartDistance(1500); Himmelslicht->SetLowerHemisphereColor(FLinearColor(.020f, .030f, .040f));
}
void AWRWelt::ArenaLuft()
{
	HimmelTraum->SetScalarParameterValue(TEXT("Hell"), 1); Himmelslicht->SetIntensity(2.2f); Mond->SetWorldRotation((-FVector(.87, .27, .41).GetSafeNormal()).Rotation()); Mond->SetIntensity(3.6f); Mond->SetLightColor(FLinearColor(.56f, .80f, .95f)); Mond->SetVolumetricScatteringIntensity(1.6f); Fuell[0]->SetIntensity(1.f); Fuell[1]->SetIntensity(.9f); Dunst->SetFogDensity(.016f); Dunst->SetSecondFogDensity(.06f); Dunst->SetFogInscatteringColor(FLinearColor(.030f, .050f, .068f));
}

// ---------------------------------------------------------------- Selbsttest: kaempft sich durch beide Haelften und haelt alle Bilder fest
FWREingabe AWRKampfmodus::OsricBot(float D)
{
	FWREingabe X; static float Warte = 0, Bild = 0, Nach = 0; static int32 Alt = -1, Par = 0; Warte -= D; Bild -= D; if (Ablauf != EAblauf::Mauer || SZ == ESp::Tod || !Gegner.IsValidIndex(OsricNr)) return X;
	if (BotArt == TEXT("mauerosrictod")) // in Phase 2 sterben, Neustart pruefen, dann ueber die Mauer heim in den Ringhort
	{
		static int32 P = 0; static float U = 0; U += D; if (P == 0 && Osric.Stufe == 5) P = 1; if (P == 1 && Osric.Stufe == 0 && SZ == ESp::Frei) { P = 2; U = 0; Protokoll(FString::Printf(TEXT("NEUSTART Osric Leben %.0f, Ritter %.0f, Lage %d, %s"), Gegner[OsricNr].K.Leben, S.Leben, Truppe[OsricNr]->SchwertLage, *BossName)); Foto(TEXT("Neustart")); }
		if (P == 2 && U > 1) { P = 3; U = 0; MedZiel = 3; SZ = ESp::Film; Gehe(EAblauf::Medaillon); return X; } if (P == 3 && SZ == ESp::Frei && U > 4) { P = 4; U = 0; Protokoll(FString::Printf(TEXT("MAUER Arena %d, Boss %s"), bArena || Welt->bArena, *BossName)); Foto(TEXT("Zurueck")); }
		if (P == 4 && U > 1) { P = 5; MedZiel = 1; SZ = ESp::Film; Gehe(EAblauf::Medaillon); } if (P > 0) return X;
	}
	if (S.Leben < 450) S.Leben = S.LebenMax; const FGegner& G = Gegner[OsricNr];
	if (Osric.Stufe != Alt) { Alt = Osric.Stufe; Bild = 0; Protokoll(FString::Printf(TEXT("OSRIC Stufe %d, Leben %.0f, Uhr %.1f, Parade %d"), Alt, G.K.Leben, TestUhr, TestParade)); } auto Knips = [&](const TCHAR* N, float Je) { if (Bild <= 0) { Foto(N); Bild = Je; } };
	auto Hin = [&](const FVector& Z) { const FVector d = Z - S.P; const float w = FMath::DegreesToRadians(FMath::FindDeltaAngleDegrees(KGier, Winkel(d))); X.Lauf = FVector2D(FMath::Sin(w), FMath::Cos(w)); X.Blick.X = Diff(KGier, Winkel(d)) * D * 2.4f; X.Blick.Y = (-7 - KNick) * D * 2; };
	if (Osric.Stufe == 7) { Nach += D; Knips(TEXT("Danach"), 2); if (Nach > 3) BotLauf = 99; return X; } if (SZ == ESp::Film || Osric.Stufe == 6) { static const TCHAR* N[] = { TEXT("Film"), TEXT("Erwachen"), TEXT("Film"), TEXT("Sturz"), TEXT("Aufstehen"), TEXT("Film"), TEXT("Tod") }; Knips(N[FMath::Clamp(Osric.Stufe, 0, 6)], Osric.Stufe == 3 ? .42f : .7f); return X; }
	const float d = FVector::Dist2D(S.P, G.K.P); if (Osric.Stufe == 0) { Knips(TEXT("Ankunft"), 1); if (SZ == ESp::Frei) Hin(G.K.P); return X; }
	bool bWelle = false; for (const FMondwelle& W : Mondwellen) bWelle |= W.Alter < 1.7f; if (G.Z == EGe::Angriff || bWelle) Knips(Osric.Stufe == 2 ? TEXT("Bestie") : bWelle ? TEXT("Welle") : TEXT("Klinge"), .45f); else Knips(TEXT("Kampf"), 1.6f);
	if (!bZiel && Warte < 0) { X.bZiel = true; Warte = .4f; } if (G.Z == EGe::Bruch) { if (KritGegner() >= 0 && Warte < 0) { X.bLeicht = true; Warte = .5f; } else if (d > 200) Hin(G.K.P); return X; }
	float Bis = 9; if (G.Z == EGe::Angriff) for (const FVector2f& f : AWRFigur::Clip(G.K.Akt).Fenster) if (G.K.T < f.X) { Bis = (f.X - G.K.T) / G.K.Rate; break; } for (const FMondwelle& W : Mondwellen) if (W.Alter < 1.7f && FVector::Dist2D(W.P, S.P) < 380) Bis = FMath::Min(Bis, float(FVector::Dist2D(W.P, S.P)) / WellenTempo);
	if (Bis < .2f && Bis > .1f && d < 420 && Ausdauer > 20 && Par < 9 && FMath::RandRange(0, 2) == 0 && Warte < 0) { X.bParade = true; ++Par; Warte = .6f; return X; } if (Bis < .16f && Ausdauer > 14 && Warte < 0) { const float w = Zf(0, 2 * PI); X.Lauf = FVector2D(FMath::Cos(w), FMath::Sin(w)); X.bAusweich = true; Warte = .45f; return X; }
	if (d > 215) Hin(G.K.P); else if (Bis > .4f && Ausdauer > 30 && Warte < 0) { X.bLeicht = true; Warte = .24f; } return X;
}
