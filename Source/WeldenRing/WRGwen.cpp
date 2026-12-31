// Lady Gwen of the Astral Clock Tower: Auftritt, Kampf, unterdrueckte Praesenz, dazu Seilhaken und Sprungangriff des Ritters und der Lauf der Uhr. Teil von AWRKampfmodus.
#include "WRKampfmodus.h"
#include "WREffekte.h"
#include "WRMauerBits.h"
#include "WRSpielstand.h"
#include "WRTon.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"

static float Zf(float A, float B) { return FMath::FRandRange(A, B); }
static FVector Vorn(float G) { return FRotator(0, G, 0).Vector(); }
static float Winkel(const FVector& V) { return FMath::RadiansToDegrees(FMath::Atan2(V.Y, V.X)); }
static float Diff(float A, float B) { return FMath::FindDeltaAngleDegrees(A, B); }
static FVector Me(float X, float Y, float Z = 0) { return WR::Mauer + FVector(X, Y, Z) * 100; }

enum { GTrio, GReigen, GStich, GWirbel, GSprung, GRueck, GZahl };
struct FGwenHieb { EAkt A; float Nah, Fern, Gewicht, Ideal, Schaden[5], Kraft; uint8 Links; }; // Links: Fenster, in denen der Dolch der linken Hand trifft
static const FGwenHieb Hiebe[GZahl] = {
	{ EAkt::G_Trio, 0, 300, 1.1f, 150, { 80, 60, 105 }, 22, 2 }, { EAkt::G_Reigen, 0, 280, .75f, 150, { 65, 55, 65, 70, 125 }, 20, 2 }, { EAkt::G_Stich, 230, 620, 1.1f, 135, { 140 }, 34, 0 },
	{ EAkt::G_Wirbel, 0, 330, .8f, 160, { 85, 95 }, 26, 0 }, { EAkt::G_Sprung, 300, 720, .9f, 140, { 165 }, 42, 0 }, { EAkt::G_Rueck, 0, 190, .45f, 140, { 75 }, 18, 0 } };
static constexpr float GwenLeben = 3300, SprungSchaden = 550; // wie der kritische Treffer nach einer Parade
static constexpr float HakenWeite = 2700;

bool AWRKampfmodus::AufEmpore() const { return Ort == WR::EOrt::Mauer && (SZ != ESp::Haken || S.Akt == EAkt::R_Landung) && S.Grund > WR::Mauer.Z + 2950 && AWRWelt::ImTurm(S.P); }
bool AWRKampfmodus::Sichtbar(const FGegner& G) const { return G.Art != 6 || !Gwen.bWeg; }

void AWRKampfmodus::GwenNeu(FGegner& G)
{
	Gwen = FGwen(); Truppe[GwenNr]->ZeigeZwilling(true); Spiele(G.K, EAkt::G_Sitzen, 1, 0); LehreUhr = 99; Seil.bAn = false; const int32 B = Stand->MauerStand; Welt->TorBurg = B & M_TOR ? 1 : 0; Welt->TorTurm = B & M_TURM ? 1 : 0; Welt->UhrAuf = B & M_GWEN ? 1 : 0;
}

void AWRKampfmodus::GwenGreift(FGegner& G, int32 N)
{
	FKoerper& X = G.K; const float d = FVector::Dist2D(S.P, X.P), Ma = Truppe[GwenNr]->Mass; G.Nr = G.Letzter = N; G.Z = EGe::Angriff; Spiele(X, Hiebe[N].A, Gwen.Stufe == 5 ? 1.12f : 1, .13f); const float Weg = AWRFigur::Clip(Hiebe[N].A).Weg.Last().X * Ma; if (Weg > 30) X.WegMal = FMath::Clamp((d - Hiebe[N].Ideal) / Weg, .25f, N == GSprung ? 2.2f : 1.5f); Gwen.V = FVector2D::ZeroVector; ++TestAngriffe.FindOrAdd(60 + N).X;
}
void AWRKampfmodus::GwenRauch(const FVector& P, bool bDa) { Fx->Schatten(P + FVector(0, 0, 90), 55, 20); Fx->Asche(P + FVector(0, 0, 100), 45, 22); Fx->Blitz(P + FVector(0, 0, 110), FLinearColor(.35f, .62f, .70f), bDa ? 16 : 9, .22f); Ton->Klang(bDa ? TEXT("Schatten2") : TEXT("Schatten1"), .8f, 1, &P); }
/** Ein fester Fleck im Saal, frei von Sessel, Leuchtern und Waenden */
FVector AWRKampfmodus::GwenPlatz(FVector P) const { P.X = FMath::Clamp(P.X, WR::Mauer.X + 10800, WR::Mauer.X + 12800); P.Y = FMath::Clamp(P.Y, WR::Mauer.Y + 9300, WR::Mauer.Y + 12850); P.Z = WR::Mauer.Z + 2000; P = Welt->Raus(P, 40, Ort); P.Z = WR::Mauer.Z + 2000; return P; }
void AWRKampfmodus::GwenSchatten(FGegner& G, const FVector& Hin, int32 Danach) { G.Z = EGe::Schatten; G.Nr = -1; Gwen.Ziel = GwenPlatz(Hin); Gwen.Danach = Danach; Gwen.Uhr = 0; Gwen.V = FVector2D::ZeroVector; Spiele(G.K, EAkt::G_Schatten, 1, .07f); }

void AWRKampfmodus::GwenSchritt(int32 i, float H)
{
	FGegner& G = Gegner[i]; FKoerper& X = G.K; X.Vorher = X.P; X.GierVorher = X.Gier; if (G.Z == EGe::Fort) return; const float Ma = Truppe[i]->Mass; const bool bLebt = S.Leben > 0 && Ablauf == EAblauf::Mauer; const FVector dS = S.P - X.P; const float d = dS.Size2D(), Zum = Winkel(dS), Wi = FMath::Abs(Diff(X.Gier, Zum));
	if (Gwen.Stufe == 0 && d > 7000) return; const FVector L = (S.P - WR::Mauer) / 100; G.Uhr += H; Gwen.Uhr += H; G.Balken += H; G.Spur = FMath::Max(X.Leben, G.Spur - H * 520); X.HaltungRuhe += H; if (X.HaltungRuhe > 4) X.Haltung = FMath::Min(X.HaltungMax, X.Haltung + 26 * H); X.Stoss *= FMath::Exp(-8 * H); Gwen.Taumel -= H; Gwen.Abkling -= H;
	const float Ta = X.T; if (X.Akt != EAkt::Keine) Vor(X, H, Ma); const float T = X.T, Ende = X.Akt == EAkt::Keine ? 0 : AWRFigur::Clip(X.Akt).Dauer; auto Bei = [&](float t) { return Ta < t && T >= t; }; const bool bZwei = Gwen.Stufe == 5;
	auto Frei = [&](float Warten) { G.Z = EGe::Hin; G.Nr = -1; Spiele(X, EAkt::Keine, 1, .18f); G.Geduld = Warten; };

	if (Gwen.Stufe == 0) // sie sitzt im Sessel, die Klinge quer ueber dem Schoss
	{
		if (X.Akt != EAkt::G_Sitzen) Spiele(X, EAkt::G_Sitzen, 1, 0); if (X.T > Ende) X.T -= Ende; X.P = WR::GwenSitz; X.Grund = X.P.Z;
		if (bLebt && AWRWelt::ImTurm(S.P) && L.Y > 95.5f && SZ == ESp::Frei) { Gwen.Stufe = 1; Gwen.Uhr = 0; Spiele(X, EAkt::G_Aufstehen, 1, .35f); SZ = ESp::Film; Spiele(S, EAkt::Keine, 1, .3f); LaufTempo = 0; bZiel = false; Wunsch = EWunsch::Nichts; Ton->Musik(3, 2); Ton->Klang(TEXT("Glocke"), .6f); Ton->Klang(TEXT("Fluestern"), .5f); if (!TestOrdner.IsEmpty()) Protokoll(TEXT("GWEN steht auf")); }
		return;
	}
	if (Gwen.Stufe == 1) // sehr langsam erhebt sie sich, zuletzt teilt sie die Klinge
	{
		if (Bei(2.5f)) Ton->Klang(TEXT("Fluestern"), .35f, .85f); if (Bei(5.2f)) Ton->Eins(TEXT("Schritt"), 4, .4f, &X.P); if (Bei(6.4f)) Ton->Eins(TEXT("Schritt"), 4, .5f, &X.P);
		if (Bei(8.2f)) { Truppe[i]->ZeigeZwilling(false); Ton->Klang(TEXT("Klingen"), .9f); Fx->Funken(Truppe[i]->Hand(false).GetLocation(), FVector(0, 0, 1), 26); }
		if (T >= Ende - .05f) { Gwen.Stufe = 2; BossNr = i; BossSpur = 1; G.bWach = true; Frei(1.1f); Ton->Musik(5, .8f); Gwen.Abkling = 6; } return;
	}
	if (Gwen.Stufe == 3) // Haelfte des Lebens: sie loest sich in Rauch auf; Bild und Ton fuehrt GwenFilm
	{
		if (Bei(2.7f)) { Gwen.bWeg = true; GwenRauch(X.P, false); Ton->Klang(TEXT("Fluestern"), .8f); } if (T >= Ende - .05f && X.Akt != EAkt::Keine) { Spiele(X, EAkt::Keine, 1, 0); X.P = X.Vorher = GwenPlatz(Me(118, 107, 20)); X.Grund = X.P.Z; } return;
	}
	if (Gwen.Stufe == 4 && G.Lebt()) // verborgen: nur von oben zu sehen, oder im Augenblick des Stichs
	{
		const bool bOben = AufEmpore() || SZ == ESp::Sprung, bWar = Gwen.bWeg; const FVector Mitte = Me(118, 103.5f, 20); if (G.Z == EGe::Hin || G.Z == EGe::Treffer) G.Z = EGe::Hin;
		if (G.Z == EGe::Hin)
		{
			Gwen.bWeg = !bOben; if (bOben) { Gwen.Schein -= H; if (Gwen.Schein <= 0) { Gwen.Schein = .55f; Fx->Blitz(X.P + FVector(0, 0, 150), FLinearColor(.45f, .75f, 1), 26, .9f); Fx->Schatten(X.P + FVector(0, 0, 70), 30, 2); } } // ihr Umriss glimmt von oben gesehen if (bOben && bWar) { Fx->Schatten(X.P + FVector(0, 0, 90), 50, 14); Fx->Blitz(X.P + FVector(0, 0, 110), FLinearColor(.45f, .75f, .85f), 30, .5f); Ton->Klang(TEXT("Schatten2"), .7f); if (!TestOrdner.IsEmpty()) Protokoll(TEXT("GWEN von oben sichtbar")); }
			if (X.Akt != EAkt::Keine) Spiele(X, EAkt::Keine, 1, .25f); if (SZ != ESp::Sprung) { if (FVector::Dist2D(X.P, Gwen.Ziel) < 60 || Gwen.Ziel.IsZero()) Gwen.Ziel = GwenPlatz(Mitte + FVector(Zf(-480, 480), Zf(-260, 360), 0)); const FVector h = Gwen.Ziel - X.P; Drehe(X, Winkel(h), 150 * H); GwenGeht(G, FVector2D(Vorn(X.Gier)) * 120, H, .35f); }
			else GwenGeht(G, FVector2D::ZeroVector, H, .35f);
			if (!bOben && bLebt && SZ != ESp::Haken) { Gwen.Naechst -= H; if (Gwen.Naechst <= .55f && Gwen.Naechst + H > .55f) Ton->Klang(TEXT("Fluestern"), .7f, 1.15f); if (Gwen.Naechst <= 0) { X.P = X.Vorher = GwenPlatz(S.P + Vorn(S.Gier + 180 + Zf(-75, 75)) * 430); X.Grund = X.P.Z; X.Gier = X.GierVorher = Winkel(S.P - X.P); GwenGreift(G, GStich); X.Rate = .82f; Gwen.bWeg = false; GwenRauch(X.P, true); Gwen.Naechst = Zf(5.5f, 8.5f); return; } }
			if (Gwen.Mahnung > 0 && (Gwen.Mahnung -= H) <= 0) { Meldung = TEXT("Von hier unten ist sie nicht zu sehen. Über dem Portal hängt ein Haken."); MeldungUhr = 0; Gwen.Mahnung = 16; }
		}
		if (Gwen.Schaden > 420) { Gwen.Stufe = 5; Gwen.bWeg = false; } // wer sie unten oft genug trifft, zerreisst den Schleier auch so
	}
	if (Gwen.Stufe == 2 && X.Leben <= X.LebenMax * .5f && G.Lebt() && G.Z != EGe::Bruch && G.Z != EGe::Kritisch && SZ != ESp::Kritisch && bLebt) { GwenVerbirgt(G); return; }
	if (bZwei && !Gwen.bZweites && X.Leben <= X.LebenMax * .22f && G.Lebt() && G.Z != EGe::Bruch && G.Z != EGe::Kritisch && SZ != ESp::Kritisch && bLebt) // noch einmal, diesmal ohne Erklaerung
	{
		Gwen.bZweites = true; Gwen.Stufe = 4; Gwen.Schaden = 0; Gwen.Naechst = 4; Gwen.Mahnung = 9; Gwen.Ziel = FVector::ZeroVector; GwenRauch(X.P, false); X.P = X.Vorher = GwenPlatz(Me(118, 108, 20)); Gwen.bWeg = true; Frei(1); if (bZiel && ZielNr == i) bZiel = false; Ton->Klang(TEXT("Fluestern"), .9f); if (!TestOrdner.IsEmpty()) Protokoll(TEXT("GWEN verbirgt sich noch einmal")); return;
	}
	if (Gwen.Stufe != 4 || G.Z != EGe::Hin) switch (G.Z)
	{
	case EGe::Hin:
	{
		if (!bLebt) { GwenGeht(G, FVector2D::ZeroVector, H); break; } G.Geduld -= H; Gwen.KreisUhr -= H; if (Gwen.KreisUhr <= 0) { Gwen.KreisUhr = Zf(1.1f, 2.4f); Gwen.Kreis = FMath::RandBool() ? 1 : -1; }
		Drehe(X, Zum, 460 * H); const FVector2D V(Vorn(Zum)), Q(-V.Y, V.X); const bool bOben = S.Grund > X.Grund + 500; const float r = Gwen.Kreis; FVector2D Soll;
		if (bOben) Soll = X.P.Y < WR::Mauer.Y + 11600 ? -V * 260 + Q * r * 90 : Q * r * 120; // von der Empore haelt sie sich fern, dort traefe sie der Sprung
		else Soll = d > 520 ? V * 470 + Q * r * 60 : d > 290 ? V * 190 + Q * r * 150 : d < 150 ? -V * 190 + Q * r * 120 : Q * r * 175; GwenGeht(G, Soll, H); if (bOben) break;
		// Schattenschritt: selten genug, um zu ueberraschen
		if (Gwen.Abkling <= 0 && ((SZ == ESp::Leicht || SZ == ESp::Schwer) && d < 290 ? FMath::FRand() < H * 5 : d > 760 ? FMath::FRand() < H * 2.5f : Gwen.Treffer >= 2 ? true : FMath::FRand() < H * .12f))
		{
			const bool bNah = d < 700 && FMath::FRand() < .62f; Gwen.Treffer = 0; Gwen.Abkling = bZwei ? Zf(4.5f, 7.5f) : Zf(7, 11); GwenSchatten(G, bNah ? S.P + Vorn(S.Gier + 180 + Zf(-55, 55)) * 215 : S.P + Vorn(Zum + 180 + Zf(-110, 110)) * Zf(400, 520), FMath::FRand() < .7f ? (bNah ? (FMath::RandBool() ? GTrio : GWirbel) : GStich) : -1); break;
		}
		if (G.Geduld > 0 || Wi > 40) break; float Su = 0, W[GZahl]; for (int32 k = 0; k < GZahl; ++k) { const FGwenHieb& A = Hiebe[k]; W[k] = d >= A.Nah && d <= A.Fern ? A.Gewicht * (k == G.Letzter ? .3f : 1) * (bZwei && k == GReigen ? 1.7f : 1) : 0; Su += W[k]; } if (Su <= 0) break;
		float w = FMath::FRand() * Su; for (int32 k = 0; k < GZahl; ++k) if (W[k] > 0 && (w -= W[k]) <= 0) { GwenGreift(G, k); break; } break;
	}
	case EGe::Angriff:
	{
		const TArray<FVector2f>& F = AWRFigur::Clip(X.Akt).Fenster; if (G.Nr == GWirbel) { for (const FVector2f& f : F) if (T >= f.X && T < f.Y) X.Gier = FRotator::NormalizeAxis(X.Gier + 360 * H * X.Rate / (f.Y - f.X)); if (T < F[0].X - .06f) Drehe(X, Zum, 420 * H); }
		else for (int32 k = 0; k < F.Num(); ++k) if (T < F[k].X - .07f && T > (k ? F[k - 1].Y + .02f : -1.f)) { Drehe(X, Zum, (k ? 300 : 430) * H); break; }
		for (int32 k = 0; k < F.Num(); ++k) if (Bei(F[k].X - .04f)) Ton->Eins(TEXT("Schwung"), 3, G.Nr == GStich || G.Nr == GSprung ? .9f : .65f, &X.P); if (G.Nr == GSprung && Bei(F[0].Y)) { Fx->Staub(X.P, 12, 90, 36); Ton->Klang(TEXT("Boden"), .4f, 1.5f, &X.P); if (d < 700) Wackel(.12f); }
		if (T >= Ende - .05f || (T > F.Last().Y + .28f && bZwei && G.Nr != GReigen))
		{
			if (Gwen.Stufe == 4) { Gwen.bWeg = true; GwenRauch(X.P, false); Frei(1); if (bZiel && ZielNr == i) bZiel = false; break; }
			if (bLebt && G.Nr == GRueck && d < 640) { GwenGreift(G, FMath::RandBool() ? GStich : GSprung); break; } if (bLebt && bZwei && FMath::FRand() < .38f && d < 330 && Gwen.Kette < 1) { ++Gwen.Kette; GwenGreift(G, FMath::RandBool() ? GWirbel : GTrio); break; } Gwen.Kette = 0; Frei(bZwei ? Zf(.35f, .85f) : Zf(.6f, 1.35f));
		}
		break;
	}
	case EGe::Schatten:
		if (!Gwen.bWeg && Gwen.Uhr < .3f && T >= .20f) { Gwen.bWeg = true; X.Rate = 0; Gwen.Uhr = 0; GwenRauch(X.P, false); }
		else if (Gwen.bWeg && Gwen.Uhr > .30f) { X.P = X.Vorher = Gwen.Ziel; X.Grund = X.P.Z; X.Gier = X.GierVorher = Winkel(S.P - X.P); Gwen.bWeg = false; Gwen.Uhr = 9; X.Rate = 1; X.T = .27f; GwenRauch(X.P, true); }
		else if (!Gwen.bWeg && T >= Ende - .03f) { if (Gwen.Danach >= 0 && bLebt) GwenGreift(G, Gwen.Danach == GStich && d < 230 ? int32(GTrio) : Gwen.Danach); else Frei(.35f); } break;
	case EGe::Treffer: if (T >= Ende - .04f) Frei(Zf(.05f, .4f)); break;
	case EGe::Bruch: if (T >= Ende - .05f) { X.Haltung = X.HaltungMax; Frei(.4f); } break;
	case EGe::Kritisch: if (T >= Ende - .05f) { X.Haltung = X.HaltungMax; if (Gwen.Stufe == 4) Gwen.Stufe = 5; Frei(.7f); Gwen.Abkling = FMath::Min(Gwen.Abkling, 1.f); } break;
	default: break;
	}
	if (G.Z == EGe::Tod) { const float z = G.Uhr - 6.4f; if (z > 0) { if (z - H <= 0) Ton->Klang(TEXT("Zerfall"), .7f, 1.1f, &X.P); Truppe[i]->Zerfall(FMath::Min(1.f, z / 2.2f)); if (FMath::FRand() < .5f) Fx->Asche(X.P + FMath::VRand() * 60 + FVector(0, 0, 40), 24, 1); } return; }
	// Boden, Waende, Abstand zum Ritter
	if (!Gwen.bWeg && SZ != ESp::Kritisch && SZ != ESp::Haken && SZ != ESp::Sprung) { FVector q = X.P - S.P; q.Z = 0; const double l = q.Size(); if (l < 66 && l > 1 && FMath::Abs(X.Grund - S.Grund) < 150) { X.P += q / l * (66 - l) * .5; S.P -= q / l * (66 - l) * .5; } }
	const float Hoch = X.P.Z - X.Grund; FVector Q(X.P.X, X.P.Y, X.Grund); Q = Welt->Raus(Q, 34, Ort); X.Grund = Welt->Bodenhoehe(Q, Ort); X.P = FVector(Q.X, Q.Y, X.Grund + Hoch);
}
/** Gehen in jede Richtung bei festem Blick; G.Tempo und Gwen.LaufWinkel speisen das Bild */
void AWRKampfmodus::GwenGeht(FGegner& G, const FVector2D& Soll, float H, float Laut)
{
	FKoerper& X = G.K; const FVector2D d = Soll - Gwen.V; const double l = d.Size(), m = 1500 * H; Gwen.V = l > m ? Gwen.V + d / l * m : Soll; X.P += FVector(Gwen.V, 0) * H; G.Tempo = Gwen.V.Size(); if (G.Tempo > 15) Gwen.LaufWinkel = Diff(X.Gier, Winkel(FVector(Gwen.V, 0)));
	const double Alt = X.Gang; X.Gang += G.Tempo * H / (AWRFigur::Clip(G.Tempo > 330 ? EAkt::G_Lauf : EAkt::G_Geh0).Schritt * Truppe[GwenNr]->Mass); if (G.Tempo > 40 && FMath::FloorToInt(Alt * 2 + .5) != FMath::FloorToInt(X.Gang * 2 + .5)) { Ton->Eins(TEXT("Schritt"), 4, Laut, &X.P); if (Gwen.Stufe == 4) Fx->Staub(X.P, 2, 14, 12); } // ihr Staub verraet sie ein wenig
}

void AWRKampfmodus::TriffGwen(int32 i, float Sch, float Ha, const FVector& Pkt, bool bKrit)
{
	FGegner& G = Gegner[i]; FKoerper& X = G.K; if (!G.Lebt() || Gwen.bWeg || Gwen.Stufe < 2 || Gwen.Stufe == 3) return; Sch *= Wert.SchadenMal * TestMal; const FVector R = (S.P - X.P).GetSafeNormal2D(); G.Balken = 0; X.HaltungRuhe = 0;
	X.Leben -= Sch; if (Gwen.Stufe == 2) X.Leben = FMath::Max(X.Leben, X.LebenMax * .40f); else if (Gwen.Stufe == 5 && !Gwen.bZweites) X.Leben = FMath::Max(X.Leben, X.LebenMax * .12f); else if (Gwen.Stufe == 4 && !bKrit) { Gwen.Schaden += Sch; X.Leben = FMath::Max(X.Leben, X.LebenMax * .05f); }
	const bool bTot = X.Leben <= 0; Wucht(i, Sch, Pkt, R, bKrit, bTot, X.Grund + 1); const FVector Ax = FVector::CrossProduct(FVector::UpVector, FRotator(0, -X.Gier + 90, 0).RotateVector(-R)); X.Stoss += Ax * FMath::Min(24.f, Sch * .12f);
	if (bTot)
	{
		X.Leben = 0; G.Z = EGe::Tod; G.Uhr = 0; G.Nr = -1; X.P.Z = X.Grund; Spiele(X, EAkt::G_Tod, 1, .16f); Stand->MauerStand |= M_GWEN | M_TOR | M_TURM; Stand->Aschenseelen += 6000; ++TestGefallen; BossNr = -1; bZiel = false; Gwen.Uhr = 0; Gwen.Stufe = 6; Halt(.2f); Wackel(.6f); Ton->Klang(TEXT("Koenigstod"), .6f, 1.35f); Ton->Musik(3, 2.5f); Speichere(); if (!TestOrdner.IsEmpty()) Protokoll(TEXT("GWEN faellt")); return;
	}
	if (bKrit || G.Z == EGe::Kritisch || G.Z == EGe::Bruch) return; X.Haltung -= Ha; ++Gwen.Treffer;
	if (X.Haltung <= 0) { GwenBruch(G, R); return; }
	if ((G.Z == EGe::Hin || (Ha > 60 && G.Z == EGe::Angriff)) && Gwen.Taumel <= 0 && Gwen.Stufe != 4) { G.Z = EGe::Treffer; G.Nr = -1; X.P.Z = X.Grund; Spiele(X, EAkt::G_Treffer, 1, .05f); Gwen.Taumel = 2.2f; }
}
void AWRKampfmodus::GwenBruch(FGegner& G, const FVector& R) { FKoerper& X = G.K; X.Haltung = X.HaltungMax; G.Z = EGe::Bruch; G.Nr = -1; X.P.Z = X.Grund; Spiele(X, EAkt::G_Bruch, 1, .08f); Ton->Klang(TEXT("Bruch"), 1); Wackel(.5f); Halt(.08f); Fx->Funken(X.P + FVector(0, 0, 130), R, 50, true); if (!TestOrdner.IsEmpty()) Protokoll(TEXT("GWEN taumelt")); }
/** Der Schild hat ihre Klinge weggeschlagen */
void AWRKampfmodus::GwenPariert(FGegner& G, const FVector& R) { FKoerper& X = G.K; X.HaltungRuhe = 0; X.Haltung -= 95; if (X.Haltung <= 0) { GwenBruch(G, R); return; } G.Z = EGe::Treffer; G.Nr = -1; X.P.Z = X.Grund; Spiele(X, EAkt::G_Treffer, .6f, .05f); Gwen.Taumel = 1.5f; }

/** Klingen beider Haende gegen den Ritter */
void AWRKampfmodus::GwenKlingen(float H)
{
	FGegner& G = Gegner[GwenNr]; FKoerper& X = G.K; AWRFigur& Fi = *Truppe[GwenNr]; if (G.Z != EGe::Angriff || G.Nr < 0 || Gwen.bWeg) { X.bKlinge = false; return; }
	const FGwenHieb& A = Hiebe[G.Nr]; const TArray<FVector2f>& F = AWRFigur::Clip(X.Akt).Fenster; FVector Gr, Sp; Fi.Klinge(X.P, X.Gier, AWRFigur::Clip(X.Akt).WaffeBei(X.T), Gr, Sp); const FVector Griff = Gr; Gr -= (Sp - Gr).GetSafeNormal() * 45;
	for (int32 k = 0; k < F.Num(); ++k)
	{
		const bool bL = A.Links >> k & 1; if (X.T > F[k].X - .07f && X.T < F[k].Y + .05f) { if (bL) { const FTransform Ha = Fi.Hand(true); const FVector q = Ha.TransformPosition(FVector(8, 0, 0)); Fi.SpurPunkt(q, q + (q - X.P - FVector(0, 0, 110)).GetSafeNormal() * 52, .22f); } else Fi.SpurPunkt(Griff, Sp, .30f); }
		if (X.T < F[k].X || X.T > F[k].Y || (X.Getroffen & (1 << k)) || FMath::Abs(S.P.Z - X.P.Z) > 260) continue; const bool bTief = SZ == ESp::Rolle && S.T < .42f; FVector Wo; const FVector R = S.P - X.P;
		if (bL) { if (R.Size2D() > 185 || FMath::Abs(Diff(X.Gier, Winkel(R))) > 62) continue; Wo = S.P + FVector(0, 0, 115) - R.GetSafeNormal2D() * 30; } else if (!X.bKlinge || !WRTrifft(X.KlingeG, X.KlingeS, Gr, Sp, S.P + FVector(0, 0, 18), S.P + FVector(0, 0, bTief ? 120 : 158), 38, Wo)) continue;
		if (Welt->Sicht(X.P + FVector(0, 0, 120), S.P + FVector(0, 0, 120), Ort) < .9f) continue; ParierNr = GwenNr; const EErgebnis Er = TriffSpieler(A.Schaden[k], 0, A.Kraft, true, X.P, Wo, true); ParierNr = -1; if (Er != EErgebnis::Verfehlt) { X.Getroffen |= 1 << k; ++TestAngriffe.FindOrAdd(60 + int32(&A - Hiebe)).Y; } if (Er == EErgebnis::Parade || Ablauf != EAblauf::Mauer) return;
	}
	X.KlingeG = Gr; X.KlingeS = Sp; X.bKlinge = true;
}

// ---------------------------------------------------------------- Zwischenbilder und Regeln des Turms
void AWRKampfmodus::GwenVerbirgt(FGegner& G)
{
	Gwen.Stufe = 3; Gwen.Uhr = 0; G.Z = EGe::Hin; G.Nr = -1; G.K.P.Z = G.K.Grund; Spiele(G.K, EAkt::G_Phase, 1, .2f); G.K.Haltung = G.K.HaltungMax; if (bZiel && ZielNr == GwenNr) bZiel = false; SZ = ESp::Film; Spiele(S, EAkt::Keine, 1, .25f); S.P.Z = S.Grund; LaufTempo = 0; Wunsch = EWunsch::Nichts; Ton->Musik(3, 1.5f); if (!TestOrdner.IsEmpty()) Protokoll(TEXT("GWEN unterdrueckt ihre Praesenz"));
}
void AWRKampfmodus::GibHaken()
{
	if (Stand->MauerStand & M_HAKEN) return; Stand->MauerStand |= M_HAKEN; if (!Stand->Inv.bProthese) { Stand->Inv.bProthese = true; Ritter->SetzeProthese(true); } FundZeigen(TEXT("Kettenhaken"), 1);
	for (int32 k = 0; k < 3; ++k) if (const EWRPlatz P = EWRPlatz(int32(EWRPlatz::Modul1) + k); Stand->Inv.Auf(P).IsNone()) { Stand->Inv.LegeAn(P, TEXT("Kettenhaken")); break; } AusruestungAnwenden(); Speichere();
}
/** Laeuft in MauerAblauf vor allem anderen. true, solange ein Zwischenbild laeuft */
bool AWRKampfmodus::GwenFilm(float D)
{
	if (!Gegner.IsValidIndex(GwenNr)) return false; FGegner& G = Gegner[GwenNr]; const FKoerper& X = G.K; auto Film_ = [this](const FVector& O, const FVector& B, float W) { FilmOrt = O; FilmBlick = B; Film = W; }; const float U = Gwen.Uhr; auto Bei = [&](float t) { return U >= t && Gwen.Bild < t; }; const bool bWeiter = E.bHandeln || E.bOk || E.bHaken;
	Ritter->bSchildWeg = false; const auto Ss = [](float a, float b, float x) { return FMath::SmoothStep(a, b, x); }; bool bFilm = false;
	if (Gwen.Stufe >= 1 && Gwen.Stufe <= 5) Welt->TorTurm = FMath::Max(0.f, Welt->TorTurm - D * .45f); // die Fluegel fallen hinter ihm zu
	else if (Stand->MauerStand & M_TURM) Welt->TorTurm = FMath::Min(1.f, Welt->TorTurm + D * .4f);
	if (Gwen.Stufe == 1)
	{
		bFilm = true; const float t = X.T; const FVector P = X.P; if (t < 3.4f) { const float a = Ss(0, 3.4f, t); Film_(P + FMath::Lerp(FVector(-150, -900, 190), FVector(-60, -470, 135), a), P + FVector(0, 30, 105), Ss(0, 1.1f, t)); } // langsam auf den Sessel zu, dahinter die Uhr
		else if (t < 7.1f) { const float a = Ss(3.4f, 7.1f, t); Film_(P + FMath::Lerp(FVector(170, -260, 62), FVector(120, -330, 48), a), P + FVector(0, 0, FMath::Lerp(92.f, 142.f, a)), 1); }
		else { const float a = Ss(7.1f, 9.4f, t); Film_(P + FMath::Lerp(FVector(-150, -270, 150), FVector(-110, -420, 165), a), P + FVector(0, 0, 158), 1 - Ss(9.2f, 9.6f, t) * .15f); }
		if (t > 1.5f && t < 8.6f) { Hinweis = FString(bController ? TEXT("[Y] ") : TEXT("[E] ")) + TEXT("Überspringen"); if (bWeiter) { Gegner[GwenNr].K.T = 8.75f; Truppe[GwenNr]->ZeigeZwilling(false); } } if (t > 7.4f && Ortsname != TEXT("LADY GWEN")) { Ortsname = TEXT("LADY GWEN"); OrtUhr = -.2f; } KGier = Winkel(P - S.P); KNick = -8; S.Gier = FMath::FixedTurn(S.Gier, KGier, 120 * D);
	}
	else if (Gwen.Stufe == 2 && SZ == ESp::Film) { SZ = ESp::Frei; Spiele(S, EAkt::Keine, 1, .2f); ZielNr = GwenNr; bZiel = true; }
	else if (Gwen.Stufe == 3)
	{
		bFilm = true; const FVector P = Gwen.Buehne; if (Gwen.Bild <= 0) Gwen.Buehne = X.P; const FVector Q = Gwen.Buehne, V = (S.P - Q).GetSafeNormal2D(), Se(-V.Y, V.X, 0);
		if (U < 3.5f) { const float s = FVector::DotProduct(Me(118, 110, 20) - Q, Se) > 0 ? 1 : -1; Film_(Q + V * 150 + Se * s * 290 + FVector(0, 0, 150), Q + FVector(0, 0, 112), Ss(0, .6f, U)); } // sie loest sich auf
		else if (U < 7.1f) // in der Prothese springt eine Klappe auf
		{
			const FVector Ar = (Ritter->Knochen(TEXT("lowerarm_l")) + Ritter->Knochen(TEXT("hand_l"))) / 2, Vo = Vorn(S.Gier), Li = -Vorn(S.Gier + 90); Ritter->bSchildWeg = true; Film_(Ar + Vo * 62 + Li * FMath::Lerp(105.f, 82.f, Ss(3.5f, 7.f, U)) + FVector(0, 0, 34), Ar - FVector(0, 0, 17), 1); if (Bei(3.55f)) Fx->Blitz(Ar + Vo * 80 + Li * 90 + FVector(0, 0, 60), FLinearColor(1, .80f, .55f), 14, 3.6f);
			if (Bei(3.9f)) { Ton->Klang(TEXT("Kette1"), .7f, 1.3f); Fx->Funken(Ar, Vo, 18, true); } if (Bei(4.6f)) { GibHaken(); Ton->Klang(TEXT("Aufwerten"), .7f); Ton->Klang(TEXT("HakenGreift"), .5f, 1.3f); Fx->Glut(Ar, 14, 26, 90); Meldung = TEXT("In der Prothese springt eine Klappe auf. Darin liegt ein aufgerolltes Seil."); MeldungUhr = 0; }
		}
		else // der Haken ueber dem Portal
		{
			const FVector H = Welt->Anker[0]; const float a = Ss(7.1f, 9.6f, U); Film_(FMath::Lerp(Me(118, 116, 23), Me(120.5f, 104, 29.5f), a), H + FVector(0, 0, FMath::Lerp(-450.f, -150.f, a)), 1 - Ss(11.6f, 12.4f, U)); if (Bei(7.3f)) { LehreTitel = TEXT("UNTERDRÜCKTE PRÄSENZ"); LehreText = TEXT("Sie ist nicht unsichtbar. Sie täuscht nur den Blick, der ihr gegenübersteht.\nVon oben fällt der Schleier."); LehreUhr = 0; FundUhr = MeldungUhr = 99; Ton->Klang(TEXT("Glocke"), .5f, 1.2f); } if (Bei(9.4f)) { Fx->Funken(H, FVector(0, 0, -1), 20, true); Ton->Klang(TEXT("HakenGreift"), .4f, 1.1f); }
		}
		if (U > 1 && U < 11.5f) { Hinweis = FString(bController ? TEXT("[Y] ") : TEXT("[E] ")) + TEXT("Weiter"); if (bWeiter) Gwen.Uhr = U < 3.5f ? (X.T < 2.7f ? U : 3.5f) : U < 7.1f ? 7.1f : 11.6f; if (Gwen.Uhr >= 7.1f) GibHaken(); }
		if (U >= 12.4f) { Gwen.Stufe = 4; Gwen.Naechst = 6.5f; Gwen.Mahnung = 15; Gwen.Ziel = FVector::ZeroVector; Gwen.bWeg = true; SZ = ESp::Frei; Spiele(S, EAkt::Keine, 1, .2f); KGier = Winkel(Welt->Anker[0] - S.P); KNick = 6; Ton->Musik(5, 2); bFilm = false; }
	}
	else if (Gwen.Stufe == 6) // Sieg: sie zerfaellt, dann laeuft die Uhr und gibt den Weg frei
	{
		const FVector P = X.P; if (U < 1.2f) Zeitlupe = .4f; else Zeitlupe = 1; if (Bei(2.2f)) { Ortsname = TEXT("DIE LETZTE STUNDE SCHLÄGT"); OrtUhr = -.4f; }
		if (U > 1.4f && SZ == ESp::Frei) { SZ = ESp::Film; Spiele(S, EAkt::Keine, 1, .3f); LaufTempo = 0; } if (U > 1.4f && U < 9) { bFilm = true; const float a = Ss(1.4f, 9, U), W = Winkel(P - S.P), k = Diff(W, Winkel(Me(118, 110, 20) - P)) > 0 ? 1 : -1; if (Bei(1.45f)) Fx->Blitz(P + Vorn(W + 40 * k) * 260 + FVector(0, 0, 240), FLinearColor(.85f, .92f, 1), 30, 8); Film_(P + Vorn(W + 62 * k) * FMath::Lerp(330.f, 430.f, a) + FVector(0, 0, FMath::Lerp(110.f, 190.f, a)), P + FVector(0, 0, 55), Ss(1.4f, 2.4f, U)); }
		else if (U >= 9 && U < 19.6f)
		{
			bFilm = true; const float a = Ss(9, 19, U); Film_(FMath::Lerp(Me(114.5f, 113, 22.2f), Me(118, 118.5f, 23.6f), a), Me(118, 132, 24.7f), 1 - Ss(18.8f, 19.6f, U)); if (Bei(9.05f)) Ton->Klang(TEXT("Glocke"), 1); if (Bei(9.6f)) Ton->Klang(TEXT("Uhrwerk"), 1); if (Bei(13.2f)) Ton->Klang(TEXT("Glocke"), .6f, .8f);
			const float Vor_ = Welt->UhrAuf; Welt->UhrAuf = FMath::Clamp((U - 9.6f) / 9.2f, 0.f, 1.f); if (U > 9.8f) Beben = FMath::Max(Beben, .16f); if (Vor_ < .5f && Welt->UhrAuf >= .5f) Fx->Staub(Me(118, 131, 22), 30, 400, 60); if (FMath::FRand() < D * 14) Fx->Staub(Me(Zf(112, 124), 131, Zf(21, 30)), 1, 60, 24); if (Vor_ < 1 && Welt->UhrAuf >= 1) { Wackel(.6f); Ton->Klang(TEXT("Tor"), .8f, .7f); if (!TestOrdner.IsEmpty()) Protokoll(TEXT("UHR offen")); }
		}
		else if (U >= 19.6f && SZ == ESp::Film) { Welt->UhrAuf = 1; SZ = ESp::Frei; Spiele(S, EAkt::Keine, 1, .2f); KGier = Winkel(Me(118, 132) - S.P); KNick = -4; Meldung = TEXT("Hinter der Uhr öffnet sich ein Weg."); MeldungUhr = 0; Gwen.Stufe = 7; Speichere(); }
	}
	Gwen.Bild = FMath::Max(Gwen.Uhr, .0001f); if (Gwen.Stufe != 3 && Gwen.Stufe != 6) Gwen.Bild = 0; LehreUhr += D; return bFilm;
}

/** Haken, Empore, Portal und Gang. true, wenn ein Hinweis steht oder etwas ausgeloest wurde */
bool AWRKampfmodus::TurmRegeln()
{
	if (SZ != ESp::Frei) return false; const FVector L = (S.P - WR::Mauer) / 100; const FString Ha = bController ? TEXT("[A] ") : TEXT("[C] "), Tu = bController ? TEXT("[Y] ") : TEXT("[E] ");
	if (AufEmpore())
	{
		const FGegner& G = Gegner[GwenNr]; const bool bZiel_ = G.Lebt() && !Gwen.bWeg && (Gwen.Stufe == 4 || Gwen.Stufe == 5) && FVector::Dist2D(G.K.P, S.P) < 1900 && G.K.P.Y > S.P.Y + 200; Hinweis = (bZiel_ ? FString(bController ? TEXT("[RB]") : TEXT("[Linke Maustaste]")) + TEXT(" Sprungangriff     ") : FString()) + Ha + TEXT("Abseilen");
		if (E.bLeicht || E.bSchwer) { E.bLeicht = E.bSchwer = false; if (bZiel_ && Ritter->bWaffe) SprungBeginn(); } else if (E.bHaken || E.bAusweich) { E.bAusweich = false; HakenBeginn(0, true); } return true;
	}
	if (Stand->MauerStand & M_HAKEN && AWRWelt::ImTurm(S.P)) for (int32 i = 0; i < Welt->Anker.Num(); ++i)
	{
		const FVector A = Welt->Anker[i]; if (FVector::Dist(A, S.P) > HakenWeite || Welt->Sicht(S.P + FVector(0, 0, 150), A + FVector(0, 170, -20), Ort) < .95f) continue; if (E.bHaken) { HakenBeginn(i, false); return true; } if (Gwen.Stufe == 4 || FVector::Dist2D(A, S.P) < 800) Hinweis = Ha + TEXT("Seilhaken werfen");
	}
	auto Tuer = [&](int32 N, const FVector& P, float Gier) { S.P.X = P.X - Vorn(Gier).X * 58; S.P.Y = P.Y - Vorn(Gier).Y * 58; S.Gier = Gier; LaufTempo = 0; TuerNr = N; TuerOrt = P; SZ = ESp::Film; Spiele(S, EAkt::M_Tuer, 1, .35f); };
	if (Welt->TorBurg < .1f && L.X > 79.3f && L.X < 82 && FMath::Abs(L.Y - 8) < 2 && L.Z > -6 && L.Z < 0) { Hinweis = Tu + TEXT("Das Burgtor aufdrücken"); if (E.bHandeln) Tuer(1, Me(82, 8, -4), 0); return true; }
	if (Welt->TorTurm < .1f && L.Y > 86.6f && L.Y < 89.6f && FMath::Abs(L.X - 118) < 2.4f && L.Z > 18) { Hinweis = Tu + TEXT("Die Tür des Glockenturms öffnen"); if (E.bHandeln) Tuer(2, Me(118, 89.6f, 20), 90); return true; }
	if (Welt->UhrAuf >= 1 && L.Y > 137.5f && L.Z > 18) { Hinweis = TEXT("Hinter dem Sternenlicht liegt das nächste Gebiet. Es ist noch nicht gebaut."); return true; }
	return !Hinweis.IsEmpty() && E.bHaken;
}

// ---------------------------------------------------------------- Seilhaken und Sprungangriff
void AWRKampfmodus::HakenBeginn(int32 i, bool bHinab)
{
	const FVector A = Welt->Anker[i]; Wunsch = EWunsch::Nichts; LaufTempo = 0; Seil.Ort = A; Seil.bAn = true; Seil.Lang = 0; Seil.bHinab = bHinab; Seil.Uhr = 0; Seil.Von = S.P; bRennt = bBlock = false; SZ = ESp::Haken;
	if (bHinab) { Seil.Bis = FVector(FMath::Clamp(S.P.X, A.X - 150, A.X + 150), A.Y + 420, WR::Mauer.Z + 2000); Seil.Dauer = 1.05f; Seil.Lang = 1; S.Gier = 90; Spiele(S, EAkt::R_Seilflug, 1, .12f); Ton->Klang(TEXT("Seilflug"), .6f, 1.1f); }
	else { Seil.Bis = FVector(A.X, A.Y - 170, WR::Mauer.Z + 3100); Seil.Dauer = FMath::Clamp(FVector::Dist(S.P, Seil.Bis) / 1450, .75f, 1.5f); Spiele(S, EAkt::R_Hakenwurf, 1, .08f); }
	if (!TestOrdner.IsEmpty()) Protokoll(bHinab ? TEXT("HAKEN hinab") : TEXT("HAKEN geworfen"));
}
void AWRKampfmodus::HakenSchritt(float H)
{
	const float T = S.T;
	if (S.Akt == EAkt::R_Hakenwurf)
	{
		Drehe(S, Winkel(Seil.Ort - S.P), 900 * H); if (T >= .24f && T - H < .24f) Ton->Klang(TEXT("SeilWurf"), .85f); Seil.Lang = FMath::Clamp((T - .25f) / .15f, 0.f, 1.f); if (T >= .40f && T - H < .40f) { Ton->Klang(TEXT("HakenGreift"), .9f); Fx->Funken(Seil.Ort, FVector(0, 0, -1), 16, true); Wackel(.08f); }
		if (T >= AWRFigur::Clip(S.Akt).Dauer - .02f) { Seil.Von = S.P; Seil.Uhr = 0; Spiele(S, EAkt::R_Seilflug, 1, .10f); Ton->Klang(TEXT("Seilflug"), .8f); Fx->Staub(S.P, 10, 60, 34); } return;
	}
	if (S.Akt == EAkt::R_Seilflug)
	{
		if (S.T > 1) S.T -= 1; Seil.Uhr += H; const float x = FMath::Clamp(Seil.Uhr / Seil.Dauer, 0.f, 1.f), u = Seil.bHinab ? x * x * (1.6f - .6f * x) : x * x * (3 - 2 * x) * .55f + x * .45f; // Schwung wie am Pendel: erst flach heran, dann hinauf
		const FVector A = Seil.Von, B = Seil.Bis, C = Seil.bHinab ? FVector(FMath::Lerp(A, B, .75f).X, FMath::Lerp(A, B, .75f).Y, A.Z + 30) : FVector(FMath::Lerp(A, B, .78f).X, FMath::Lerp(A, B, .78f).Y, B.Z + 230), E_ = B + FVector(0, 0, 0); S.P = FMath::Square(1 - u) * A + 2 * u * (1 - u) * C + u * u * E_; S.Grund = S.P.Z; if (!Seil.bHinab) { Drehe(S, Winkel(B - A), 700 * H); KNick = FMath::FInterpTo(KNick, x < .45f ? 14.f : -24.f, H, 3.5f); if (x > .35f) KGier += Diff(KGier, 90) * FMath::Min(1.f, H * 5); }
		if (x >= 1) { S.P = B; S.Grund = B.Z; Seil.bAn = false; Spiele(S, EAkt::R_Landung, 1, .08f); Ton->Eins(TEXT("Schritt"), 4, .8f); Ton->Klang(TEXT("Boden"), .3f, 1.7f); Fx->Staub(S.P, 10, 60, 30); Wackel(.1f); if (!Seil.bHinab) { KGier = 90; KNick = -34; if (Gwen.Stufe == 4 && Gegner[GwenNr].Lebt()) { ZielNr = GwenNr; bZiel = true; Gwen.bWeg = false; Fx->Blitz(Gegner[GwenNr].K.P + FVector(0, 0, 110), FLinearColor(.45f, .75f, .85f), 30, .6f); Ton->Klang(TEXT("Schatten2"), .7f); if (!TestOrdner.IsEmpty()) Protokoll(TEXT("GWEN von oben sichtbar")); } } } return;
	}
	if (!Seil.bHinab) Drehe(S, 90, 500 * H); if (T >= AWRFigur::Clip(EAkt::R_Landung).Dauer - .06f || (T > .32f && LaufWelt.Size() > .3f)) { SZ = ESp::Frei; Spiele(S, EAkt::Keine, 1, .2f); LaufTempo = 0; }
}
void AWRKampfmodus::SprungBeginn()
{
	const FKoerper& X = Gegner[GwenNr].K; Wunsch = EWunsch::Nichts; SZ = ESp::Sprung; Seil.Von = S.P; Seil.Uhr = 0; Seil.bTraf = false; LaufTempo = 0; S.Gier = Winkel(X.P - S.P); Spiele(S, EAkt::R_Sprunghieb, 1, .08f); Seil.Bis = X.P + (S.P - X.P).GetSafeNormal2D() * 118; Seil.Bis.Z = X.Grund; ZielNr = GwenNr; bZiel = true; Ton->Klang(TEXT("Dash"), .6f, .8f); if (!TestOrdner.IsEmpty()) Protokoll(TEXT("SPRUNGANGRIFF"));
}
void AWRKampfmodus::SprungSchritt(float H)
{
	constexpr float Ab = .34f, An = .80f; const float T = S.T; FGegner& G = Gegner[GwenNr]; FKoerper& X = G.K;
	if (T >= Ab && T < An)
	{
		const float Flug = FMath::Clamp(FVector::Dist(Seil.Von, Seil.Bis) / 1900, .55f, .95f); S.Rate = (An - Ab) / Flug; const float x = (T - Ab) / (An - Ab); Drehe(S, Winkel(X.P - S.P), 500 * H); if (Gwen.Stufe != 5) { Seil.Bis = X.P + (Seil.Von - X.P).GetSafeNormal2D() * 118; Seil.Bis.Z = X.Grund; }
		S.P = FMath::Lerp(Seil.Von, Seil.Bis, x); S.P.Z = FMath::Lerp(Seil.Von.Z, Seil.Bis.Z, x * x) + 420 * x * (1 - x); S.Grund = S.P.Z; FVector A, B; Ritter->Klinge(S.P, S.Gier, AWRFigur::Clip(S.Akt).WaffeBei(T), A, B); if (x > .5f) Ritter->SpurPunkt(A, B, .55f);
	}
	else if (T >= An)
	{
		if (!Seil.bTraf)
		{
			Seil.bTraf = true; S.Rate = 1; S.P = Seil.Bis; S.Grund = S.P.Z; const FVector Wo = X.P + FVector(0, 0, 135); HiebR = FVector(0, 0, -1); Fx->Staub(S.P, 22, 120, 46); Ton->Klang(TEXT("Boden"), .7f, 1.2f); Wackel(.5f);
			if (G.Lebt() && !Gwen.bWeg && FVector::Dist2D(S.P, X.P) < 240) { const bool bVoll = Gwen.Stufe == 4; if (bVoll) { G.Z = EGe::Kritisch; Spiele(X, EAkt::G_Kritgetroffen, 1, .07f); X.Gier = Winkel(S.P - X.P); X.P.Z = X.Grund; Gwen.V = FVector2D::ZeroVector; } if (!TestOrdner.IsEmpty()) Protokoll(FString::Printf(TEXT("SPRUNGANGRIFF trifft, %s, Leben vorher %.0f"), bVoll ? TEXT("kritisch") : TEXT("einfach"), X.Leben)); TriffGegner(GwenNr, bVoll ? SprungSchaden : 260, bVoll ? 0 : 90, Wo, bVoll); }
		}
		S.P.Z = S.Grund; if (T > 1.15f && Wunsch == EWunsch::Ausweich) { SZ = ESp::Frei; return; } if (T >= AWRFigur::Clip(S.Akt).Dauer - .05f || (T > 1.3f && LaufWelt.Size() > .3f)) { SZ = ESp::Frei; Spiele(S, EAkt::Keine, 1, .22f); LaufTempo = 0; }
	}
}
/** Seil und Haken zwischen Prothese und Ankerpunkt */
void AWRKampfmodus::ZeichneSeil()
{
	if (!SeilNetz.Num()) { auto Neu = [this](const TCHAR* N, const TCHAR* M) { UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Welt); C->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, N)); C->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, M)); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetupAttachment(Welt->GetRootComponent()); C->RegisterComponent(); C->SetVisibility(false); SeilNetz.Add(C); }; for (int32 i = 0; i < 10; ++i) Neu(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"), TEXT("/Game/WR/Welt/Mat/MI_W_Leder.MI_W_Leder")); for (int32 i = 0; i < 4; ++i) Neu(TEXT("/Engine/BasicShapes/Cone.Cone"), TEXT("/Game/WR/Welt/Mat/MI_T_Eisen.MI_T_Eisen")); }
	const bool b = Seil.bAn && Seil.Lang > 0 && SZ == ESp::Haken; if (b != SeilNetz[0]->IsVisible()) for (UStaticMeshComponent* C : SeilNetz) C->SetVisibility(b); if (!b) return;
	const FVector A = Ritter->Knochen(TEXT("hand_l")), B = FMath::Lerp(A, Seil.Ort, Seil.Lang), R = (B - A).GetSafeNormal(); const float Weit = FVector::Dist(A, B), Durch = S.Akt == EAkt::R_Hakenwurf ? 34 * (1 - Seil.Lang * .6f) : 3; auto P = [&](float t) { return FMath::Lerp(A, B, t) - FVector(0, 0, Durch * 4 * t * (1 - t)) + FVector(1, 0, 0) * (S.Akt == EAkt::R_Hakenwurf ? 14 * FMath::Sin(t * 16) * (1 - Seil.Lang) : 0); };
	for (int32 i = 0; i < 10; ++i) { const FVector a = P(i / 10.f), c = P((i + 1) / 10.f); SeilNetz[i]->SetWorldTransform(FTransform(FRotationMatrix::MakeFromZ(c - a).ToQuat(), (a + c) * .5, FVector(.022, .022, FMath::Max(Weit / 1000, FVector::Dist(a, c) / 100 + .01)))); }
	const FQuat Q = FRotationMatrix::MakeFromZ(R).ToQuat(); for (int32 i = 0; i < 4; ++i) { const FVector n = Q.RotateVector(FRotator(0, i * 90, 0).Vector()); SeilNetz[10 + i]->SetWorldTransform(FTransform(FRotationMatrix::MakeFromZ(n * .8 - R * .7).ToQuat(), B + n * 7 - R * 3, FVector(.035, .035, .16))); }
}

// ---------------------------------------------------------------- Testspieler: Burgtor, Treppe, Turm, der ganze Kampf mit Haken und Sprung, zuletzt durch die Uhr
FWREingabe AWRKampfmodus::GwenBot(float D)
{
	FWREingabe X; static float Warte = 0, Bild = 0, Klemmt = 0, Oben = 0; static int32 Weg = 0, Alt = -1; static bool bEinmalUnten = false; static FVector Letzt = FVector::ZeroVector; Warte -= D; Bild -= D; if (Ablauf != EAblauf::Mauer || SZ == ESp::Tod) return X; if (S.Leben < 420) S.Leben = S.LebenMax;
	const FGegner& G = Gegner[GwenNr]; if (Gwen.Stufe != Alt) { Alt = Gwen.Stufe; Protokoll(FString::Printf(TEXT("GWEN Stufe %d, Leben %.0f, Uhr %.1f, Parade %d"), Alt, G.K.Leben, TestUhr, TestParade)); }
	auto Knips = [&](const TCHAR* N, float Je) { if (Bild <= 0) { Foto(N); Bild = Je; } }; auto Hin = [&](const FVector& Z) { const FVector d = Z - S.P; const float w = FMath::DegreesToRadians(FMath::FindDeltaAngleDegrees(KGier, Winkel(d))); X.Lauf = FVector2D(FMath::Sin(w), FMath::Cos(w)); X.Blick.X = Diff(KGier, Winkel(d)) * D * 2.4f; X.Blick.Y = (-7 - KNick) * D * 2; };
	static float Db = 0; Db -= D; if (SZ == ESp::Rolle && S.T < .4f && Db <= 0) { Foto(TEXT("Dash")); Db = .1f; } if (SZ == ESp::Haken || SZ == ESp::Sprung) { Knips(SZ == ESp::Haken ? TEXT("Haken") : TEXT("Sprung"), .16f); return X; } if (SZ == ESp::Film) { Knips(S.Akt == EAkt::M_Tuer ? TEXT("Tuer") : Gwen.Stufe == 1 ? TEXT("Aufstehen") : Gwen.Stufe == 3 ? TEXT("Verbirgt") : TEXT("Sieg"), .9f); return X; }
	static const FVector2D P[] = { { 80.6, 8 }, { 100, 8 }, { 118, 8 }, { 118, 34 }, { 118, 54 }, { 118, 74 }, { 118, 88 }, { 118, 96.5 } };
	if (Gwen.Stufe == 0)
	{
		if (Hinweis.StartsWith(TEXT("[")) && Hinweis.Contains(TEXT("ffnen")) || Hinweis.Contains(TEXT("aufdr"))) { if (Warte < 0) { Foto(TEXT("Hinweis")); Protokoll(Hinweis); X.bHandeln = true; Warte = 2; } return X; } if (Weg >= UE_ARRAY_COUNT(P)) Weg = UE_ARRAY_COUNT(P) - 1; const FVector Z = Me(P[Weg].X, P[Weg].Y); if (FVector::Dist2D(Z, S.P) < 70) { Protokoll(FString::Printf(TEXT("TURM Punkt %d, Hoehe %.0f"), Weg, S.P.Z - WR::Mauer.Z)); ++Weg; return X; }
		Hin(Z); X.bSprint = Weg > 0 && Weg < 6; if (Weg == 4 && Warte < 0) { X.bAusweich = true; Warte = .9f; } Knips(TEXT("Weg"), 1.6f); Klemmt = FVector::Dist2D(Letzt, S.P) < 60 * D ? Klemmt + D : 0; Letzt = S.P; if (Klemmt > 3) { Protokoll(FString::Printf(TEXT("TURM KLEMMT bei %s"), *((S.P - WR::Mauer) / 100).ToString())); Foto(TEXT("Klemmt")); S.P.X = Z.X; S.P.Y = Z.Y; Klemmt = 0; } return X;
	}
	if (Gwen.Stufe == 7) { const FVector Z = Me(118, FMath::Abs(S.P.X - WR::Mauer.X - 11800) > 120 && S.P.Y < WR::Mauer.Y + 12750 ? 121 : 138.4f); if (S.P.Y > WR::Mauer.Y + 13780) { Foto(TEXT("Gang")); Protokoll(FString::Printf(TEXT("GANG erreicht, %s"), *Hinweis)); BotLauf = 99; } else Hin(Z); Knips(TEXT("Uhr"), 1); Klemmt += D; if (Klemmt > 25) { Protokoll(FString::Printf(TEXT("GANG KLEMMT bei %s"), *((S.P - WR::Mauer) / 100).ToString())); BotLauf = 99; } return X; }
	if (AufEmpore()) { Oben += D; Knips(TEXT("Oben"), .7f); if (Oben > 2.4f && Warte < 0) { if (Gwen.Stufe == 4) X.bLeicht = true; else X.bHaken = true; Warte = 1; } return X; } Oben = 0;
	const float d = FVector::Dist2D(S.P, G.K.P); Knips(Gwen.Stufe == 4 ? TEXT("Verborgen") : TEXT("Kampf"), 1.3f);
	if (Gwen.Stufe == 4) { static float U = 0; U += D; if (!bEinmalUnten && U < 9) { X.Blick.X = 40 * D; return X; } bEinmalUnten = true; if (FVector::Dist2D(S.P, Welt->Anker[0]) > 1300) Hin(Me(118, 104)); else if (Warte < 0) { X.bHaken = true; Warte = 1; } return X; }
	if (!bZiel && Warte < 0 && !Gwen.bWeg) { X.bZiel = true; Warte = .4f; } if (G.Z == EGe::Bruch) { if (KritGegner() >= 0 && Warte < 0) { X.bLeicht = true; Warte = .5f; } else if (d > 170) Hin(G.K.P); return X; }
	float Bis = 9; if (G.Z == EGe::Angriff) for (const FVector2f& f : AWRFigur::Clip(G.K.Akt).Fenster) if (G.K.T < f.X) { Bis = (f.X - G.K.T) / G.K.Rate; break; }
	if (Bis < .2f && Bis > .1f && d < 330 && Ausdauer > 20 && TestParade < 5 && FMath::RandRange(0, 2) == 0 && Warte < 0) { X.bParade = true; Warte = .6f; return X; } if (Bis < .16f && d < 420 && Ausdauer > 14 && Warte < 0) { const float w = Zf(0, 2 * PI); X.Lauf = FVector2D(FMath::Cos(w), FMath::Sin(w)); X.bAusweich = true; Warte = .45f; return X; }
	if (d > 200) Hin(G.K.P); else if (Bis > .4f && Ausdauer > 30 && Warte < 0) { X.bLeicht = true; Warte = .24f; } return X;
}
