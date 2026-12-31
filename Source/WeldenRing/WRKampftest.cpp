// Selbsttest: -WRKampf=Ordner -WRBot=sieg|tod|anzeige spielt ohne Eingaben, macht Bilder und schreibt ein Protokoll.
#include "WRKampfmodus.h"
#include "WRSpielstand.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformMemory.h"
#include "Misc/FileHelper.h"
#include "UnrealClient.h"
#include "Misc/App.h"

static float Winkel(const FVector& V) { return FMath::RadiansToDegrees(FMath::Atan2(V.Y, V.X)); }
void AWRKampfmodus::Protokoll(const FString& T) { FFileHelper::SaveStringToFile(FString::Printf(TEXT("%6.1f "), TestUhr) + T + LINE_TERMINATOR, *(TestOrdner / TEXT("protokoll.txt")), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM, &IFileManager::Get(), FILEWRITE_Append); }
void AWRKampfmodus::Foto(const FString& N) { static const bool bOhne = FParse::Param(FCommandLine::Get(), TEXT("WROhneBild")); if (!bOhne) FScreenshotRequest::RequestScreenshot(TestOrdner / FString::Printf(TEXT("%02d_%s.png"), FotoNr++, *N), true, false); }

void AWRKampfmodus::TestSchritt(float D)
{
	if (BotArt == TEXT("reich")) { Reichweiten(); BotArt = TEXT("sieg"); FPlatformMisc::RequestExit(false); return; }
	if (!bGeladen) return;
	if (BotArt == TEXT("anzeige")) // zeigt jeden Zustand der Anzeige einmal
	{
		const float Vorher = TestUhr; TestUhr += D; auto Bei = [&](float T) { return TestUhr >= T && Vorher < T; }; if (TestUhr > 8) { S.Leben = 620; SpurLeben = 760; Mana = 45; Ausdauer = 50; } if (TestUhr > 13) { S.Leben = SpurLeben = 180; Mana = 0; Ausdauer = 8; }
		if (Bei(10)) bTestZweihand = true; if (Bei(13)) { bTestZweihand = false; Ritter->SetzeHandAb(true); Flaschen = 0; }
		if (Bei(7.5f)) Foto(TEXT("voll")); if (Bei(9.5f)) Foto(TEXT("halb")); if (Bei(12)) Foto(TEXT("zweihand")); if (Bei(15)) Foto(TEXT("ohneHand")); if (Bei(17)) { Protokoll(TEXT("ENDE Anzeige")); FPlatformMisc::RequestExit(false); } return;
	}
	Ritter->PruefeGriff(); Koenig->PruefeGriff(); // hier, weil Knochen und Teile des letzten Bildes jetzt beide fertig sind
	if (BotArt == TEXT("rolle")) { FApp::SetBenchmarking(true); FApp::SetUseFixedTimeStep(true); FApp::SetFixedDeltaTime(1 / 60.); if (S.Leben < 400 && S.Leben > 0) S.Leben = S.LebenMax; if (TestNur >= 0 && Phase >= (TestNur >= 6 ? 2 : 1)) K.Leben = FMath::Max(K.Leben, K.LebenMax * (Phase == 1 ? .9f : .4f)); } // rechnet schneller als echt, niemand stirbt
	TestUhr += D; FotoUhr += D; const double J = FPlatformTime::Seconds(); if (TestBild > 0 && !bPause && FotoUhr > .35f) BildZeiten.Add(float(J - TestBild)); TestBild = J;
	static const TCHAR* AN[] = { TEXT("Einblenden"), TEXT("Gruft"), TEXT("Nebel"), TEXT("Auftritt"), TEXT("Kampf"), TEXT("Verloren"), TEXT("Sieg"), TEXT("Schlag"), TEXT("Hof"), TEXT("Flug"), TEXT("Hub"), TEXT("Beten"), TEXT("Reise"), TEXT("Erwachen"), TEXT("Mauer") }; static const TCHAR* KN[] = { TEXT("Schlaf"), TEXT("Erwacht"), TEXT("Frei"), TEXT("Anlauf"), TEXT("Angriff"), TEXT("Zurueck"), TEXT("Bruch"), TEXT("Kritisch"), TEXT("Phase"), TEXT("Tod"), TEXT("Fort") };
	auto Bilder = [this](const TCHAR* Wo) { if (BildZeiten.Num() < 20) return; TArray<float> Z = BildZeiten; Z.Sort(); float Su = 0; for (float z : Z) Su += z; const FPlatformMemoryStats Sp = FPlatformMemory::GetStats(); Protokoll(FString::Printf(TEXT("BILDRATE %s: Mittel %.0f, langsamstes Prozent %.0f, laengstes %.0f ms, Speicher %.0f MB"), Wo, Z.Num() / Su, 1 / Z[Z.Num() * 99 / 100], Z.Last() * 1000, Sp.UsedPhysical / 1048576.)); BildZeiten.Reset(); };
	if (Ablauf != TestAlt) { Bilder(AN[int32(TestAlt)]); Protokoll(FString::Printf(TEXT("ABLAUF %s | Leben %.0f Koenig %.0f Phase %d Versuch %d"), AN[int32(Ablauf)], S.Leben, K.Leben, Phase, Versuche)); TestAlt = Ablauf; }
	if (KZ != TestKo) { if (KZ == EKo::Bruch || KZ == EKo::Kritisch || KZ == EKo::Phase || KZ == EKo::Tod || KZ == EKo::Zurueck) Protokoll(FString::Printf(TEXT("KOENIG %s | Leben %.0f"), KN[int32(KZ)], K.Leben)); TestKo = KZ; }
	if (BotArt == TEXT("mauerbild")) return; if (BotArt.StartsWith(TEXT("mauer"))) { if (BotLauf == 99 || TestUhr > 420 || TestTode >= 2) { if (BotLauf < 100) { BotLauf = 100; Bilder(AN[int32(Ablauf)]); FString T = FString::Printf(TEXT("ENDE Mauer: gefallen %d, Treffer erhalten %d, Tode %d, Stand %d, Seelen %d, Scherben im Inventar %d | Treffer je Angriff:"), TestGefallen, TestTreffer, TestTode, Stand->MauerStand, Stand->Aschenseelen, Stand->Inv.Zahl(TEXT("GrosseScherbe"))); for (const auto& P : TestAngriffe) T += FString::Printf(TEXT(" %d:%d"), P.Key, P.Value.Y); Protokoll(T); FPlatformMisc::RequestExit(false); } return; } }
	const float Takt = Ablauf == EAblauf::Mauer ? 2.4f : Ablauf == EAblauf::Beten || Ablauf == EAblauf::Erwachen ? 1.f : Ablauf == EAblauf::Kampf ? (TestNur >= 0 && Phase == 2 ? .45f : 2.7f) : Ablauf == EAblauf::Gruft ? 2.f : bRegie ? .42f : 1.05f; if (FotoUhr > Takt && FotoNr < 150) { FotoUhr = 0; Foto(FString(AN[int32(Ablauf)]) + (Ablauf == EAblauf::Kampf ? TEXT("_") + FString(KN[int32(KZ)]) + (Angriff >= 0 ? FString::FromInt(Angriff) : FString()) : FString())); }
	const bool bEnde = (BotArt.StartsWith(TEXT("inventar")) && KrautUhr > 0 && KrautUhr < 43.5f) || (Ablauf == EAblauf::Hub && AblaufUhr > (BotArt == TEXT("hub") ? 62 : BotArt.StartsWith(TEXT("inventar")) ? 999 : 13) && (BotArt != TEXT("tod") || TestTode >= 2)) || TestUhr > (BotArt == TEXT("rolle") ? 150 : BotArt == TEXT("tod") ? 190 : TestNur >= 0 ? 75 : 260);
	if (bEnde && BotLauf < 100) { BotLauf = 100; Protokoll(FString::Printf(TEXT("GRIFF Abstand zur Hand hoechstens: Ritter %.1f cm, Koenig %.1f cm"), Ritter->GriffWeit, Koenig->GriffWeit)); Bilder(AN[int32(Ablauf)]); FString T = FString::Printf(TEXT("ENDE Tode %d, Treffer erhalten %d, geblockt %d, pariert %d, ausgewichen %d, Gegenschlaege nach Rolle %d/%d, besiegt %d | Angriffe (Zahl/Treffer):"), TestTode, TestTreffer, TestSchlag, TestParade, TestRolle, TestNachTreffer, TestNach, Stand->bKoenigBesiegt); for (const auto& P : TestAngriffe) T += FString::Printf(TEXT(" %d:%d/%d"), P.Key, P.Value.X, P.Value.Y); Protokoll(T); FPlatformMisc::RequestExit(false); }
}

FWREingabe AWRKampfmodus::Bot(float D)
{
	FWREingabe X; static float Warte = 0; Warte -= D; if (BotArt == TEXT("anzeige")) return X; // steht still
	if (BotArt.StartsWith(TEXT("inventar"))) { X.bTasche = AblaufUhr > 7 && AblaufUhr - D <= 7 && BotLauf == 0; return X; } // siehe BotInventar
	if (BotArt.StartsWith(TEXT("mauer")) && Ablauf != EAblauf::Hub) return MauerBot(D);
	if (BotArt == TEXT("titel")) { X.bPause = TestUhr >= 2 && TestUhr - D < 2; X.bHoch = TestUhr >= 3 && TestUhr - D < 3; X.bOk = TestUhr >= 4 && TestUhr - D < 4; return X; } // zurueck zum Titelbild
	if (BotArt == TEXT("pause") && TestUhr < 9.5f) // zuerst das Pausenmenue durchgehen
	{
		auto Bei = [&](float T) { return TestUhr >= T && TestUhr - D < T; }; X.bPause = Bei(1); X.bRunter = Bei(2) || Bei(6); X.bOk = Bei(2.4f) || Bei(6.4f); X.bRechts = Bei(3.6f); X.bLinks = Bei(4.6f); X.bWeg = Bei(5.4f) || Bei(8) || Bei(8.6f);
		for (const float T : { 1.8f, 3.4f, 4.4f, 7.6f }) if (Bei(T)) { Foto(TEXT("Pause")); Protokoll(FString::Printf(TEXT("PAUSE an=%d Seite %d Wahl %d Grafik %d"), bPause, PausenSeite, PausenWahl, Einst->Grafik)); } if (Bei(9)) Protokoll(FString::Printf(TEXT("PAUSE an=%d"), bPause)); return X;
	} auto Hin = [&](const FVector& Z) { const FVector d = Z - S.P; const float w = FMath::DegreesToRadians(FMath::FindDeltaAngleDegrees(KGier, Winkel(d))); X.Lauf = FVector2D(FMath::Sin(w), FMath::Cos(w)); }; const bool bTod = BotArt == TEXT("tod");
	switch (Ablauf)
	{
	case EAblauf::Gruft:
		if (SZ == ESp::Rast) { X.bHandeln = S.T > 2; break; } if (SZ != ESp::Frei) break;
		if (Stand->Rasten == 0 && Versuche == 0) { if (FVector::Dist2D(S.P, WR::Altar) > 170) Hin(WR::Altar); else if (Warte < 0) { X.bHandeln = true; Warte = 1; } break; }
		if (AblaufUhr > 6 && AblaufUhr < 6 + D * 1.5f) X.bLeicht = true; if (S.P.X < WR::GruftX - 300) { Hin(FVector(WR::GruftX - 200, FMath::Sin(S.P.X / 300) * 60, 0)); X.bSprint = S.P.X > 1800 && S.P.X < 3600; X.Blick.X = FMath::FindDeltaAngleDegrees(KGier, FMath::Sin(AblaufUhr * .9f) * 14) * D * 2; } else if (Warte < 0) { X.bHandeln = true; Warte = 1; } break;
	case EAblauf::Kampf:
	{
		if (BotArt == TEXT("rolle")) return RollBot(D);
		const float d = FVector::Dist2D(S.P, K.P); if (!bZiel && Warte < 0) { X.bZiel = true; Warte = .5f; } if (TestNur >= 0 && Phase == 2) { if (d < 750 && KZ != EKo::Angriff) { X.Lauf = FVector2D(.35, -1); X.bSprint = true; } break; } if (bTod) { if (d > 260) Hin(K.P); X.bBlock = Versuche == 2 && AblaufUhr < 14; break; }
		// Gefahr erkennen wie ein geuebter Spieler: kurz vor dem Schlag ausweichen, parieren oder blocken
		float Bis = 9; bool bPar = false; static const uint8 Par[10] = { 1, 0, 3, 1, 1, 0, 0, 0, 0, 7 }; if (KZ == EKo::Angriff && Angriff >= 0) { const TArray<FVector2f>& F = AWRFigur::Clip(K.Akt).Fenster; for (int32 i = 0; i < F.Num(); ++i) if (K.T < F[i].X) { Bis = (F[i].X - K.T) / K.Rate; bPar = (Par[Angriff] >> i) & 1; break; } }
		const bool bNah = d < 520; if (KZ == EKo::Bruch) { if (d > 215) Hin(K.P); else if (Kritbar() && Warte < 0) { X.bLeicht = true; Warte = .4f; } break; }
		if (Welle.bAn && FVector::Dist2D(Welle.P, S.P) < 330 && Warte < 0) { X.Lauf = FVector2D(1, .2); X.bAusweich = true; Warte = .5f; break; } if (Ring.bAn && FVector::Dist2D(S.P, Ring.P) - Ring.R < Ring.Tempo * .16f && FVector::Dist2D(S.P, Ring.P) > Ring.R && Warte < 0) { X.Lauf = FVector2D(0, 1); X.bAusweich = true; Warte = .5f; break; }
		if (Angriff == 8 && K.T < 3.1f) { if (d < 1000) { X.Lauf = FVector2D(.2, -1); X.bSprint = true; } break; }
		if (bPar && bNah && Bis < .17f && Bis > .05f && Ausdauer > 20 && Warte < 0 && TestParade % 3 != 2) { X.bParade = true; Warte = .45f; break; } if (Bis < .20f && bNah && Ausdauer > 26 && Warte < 0) { X.Lauf = FVector2D(-.9, .5); X.bAusweich = true; Warte = .45f; break; }
		if (S.Leben < 480 && Flaschen > 0 && Bis > 1.6f && SZ == ESp::Frei && (KZ != EKo::Angriff || K.T > .8f * AWRFigur::Clip(K.Akt).Dauer) && Warte < 0) { X.bTrank = true; Warte = 1.6f; break; }
		if (d > 235) Hin(K.P); if (Bis > .9f && d < 265 && Ausdauer > 45 && Warte < 0) { if (KZ == EKo::Zurueck && FMath::RandRange(0, 2) == 0) { X.bSchwer = true; Warte = .8f; } else { X.bLeicht = true; Warte = .22f; } } if (SZ == ESp::Schwer) X.bAngriffHalten = KZ == EKo::Zurueck && Laden < 1.55f;
		break;
	}
	case EAblauf::Schlag: X.bHandeln = TestTode >= 2 && AblaufUhr > 2; break; // die bekannte Szene ueberspringen
	case EAblauf::Hub:
	{
		if (SZ != ESp::Frei || AblaufUhr < 6.6f) break; if (BotArt.StartsWith(TEXT("mauer"))) { const FVector Z = WR::HubStein + (WR::Hub - WR::HubStein).GetSafeNormal() * 175; if (FVector::Dist2D(S.P, Z) > 40) Hin(Z); else if (Warte < 0) { X.bHandeln = true; Warte = 1; } break; } if (bTod) { if (FVector::Dist2D(S.P, WR::HubTor) > 400) Hin(WR::HubTor); else if (Warte < 0) { X.bHandeln = true; Warte = 1; } break; }
		// Rundgang: durch das Becken in die Nische, zurueck, die Treppe hinauf, ueber die Bruecke und auf die Empore
		static const FVector2D Weg[] = { { 0, 0 }, { 1000, 0 }, { 1850, 0 }, { 700, 0 }, { 200, 1500 }, { -360, 1700 }, { -440, 2120 }, { 250, 2130 }, { 1000, 1840 }, { 990, 1500 }, { 990, 0 }, { 990, -1560 }, { 1240, -1700 }, { 1900, -950 }, { 1985, 0 }, { 1900, 900 } }; const int32 N = UE_ARRAY_COUNT(Weg);
		if (BotLauf < N) { const FVector Z = WR::Hub + FVector(Weg[BotLauf], 0); if (FVector::Dist2D(S.P, Z) < 70) { Protokoll(FString::Printf(TEXT("HUB Punkt %d erreicht, Hoehe %.0f"), BotLauf, S.P.Z)); ++BotLauf; } else { Hin(Z); X.Blick.X = FMath::FindDeltaAngleDegrees(KGier, Winkel(Z - S.P)) * D * 2.2f; X.bBlock = BotLauf == 0; } } else if (AblaufUhr < 54) X.Blick = FVector2D(-55 * D, 0); // einmal um den Ritter herum, damit man den Stumpf sieht
		break;
	}
	default: break;
	}
	return X;
}

/** Verteidigt sich nur mit der Rolle, mit menschlich ungenauem Zeitpunkt und wechselnder Richtung, und schlaegt nach dem letzten Schlag sofort zurueck. */
FWREingabe AWRKampfmodus::RollBot(float D)
{
	FWREingabe X; static float Warte = 0, Vorlauf = .14f; static int32 Richtung = 0, Gerollt = -1, LetzterGang = -1; static bool bGegen = false; Warte -= D;
	const float d = FVector::Dist2D(S.P, K.P); if (!bZiel) { if (Warte < 0) { X.bZiel = true; Warte = .5f; } return X; }
	auto Rolle = [&] { static const FVector2D R[4] = { { -1, 0 }, { 1, 0 }, { 0, -1 }, { -.7, .7 } }; X.Lauf = R[Richtung++ % 4]; X.bAusweich = true; };
	if (Welle.bAn && FVector::Dist2D(Welle.P, S.P) < 300 && Warte < 0) { Rolle(); Warte = .5f; return X; }
	if (Ring.bAn && FVector::Dist2D(S.P, Ring.P) > Ring.R && FVector::Dist2D(S.P, Ring.P) - Ring.R < Ring.Tempo * .16f && Warte < 0) { Rolle(); Warte = .5f; return X; }
	if (KZ == EKo::Angriff && Angriff >= 0)
	{
		if (K.Schnitt != LetzterGang) { LetzterGang = K.Schnitt; Gerollt = -1; }
		const TArray<FVector2f>& F = AWRFigur::Clip(K.Akt).Fenster; int32 i = 0; while (i < F.Num() && (K.T >= F[i].X || Gerollt >= i)) ++i;
		if (i < F.Num()) { float Bis = 0; for (float t = K.T; t < F[i].X && Bis < 1; Bis += 1 / 120.f) t += KoenigRate(t) / 120; if (Bis <= Vorlauf && d < 700) { Rolle(); Gerollt = i; Vorlauf = FMath::FRandRange(.08f, .20f); bGegen = i == F.Num() - 1; } else if (d > 300 && Bis > .5f) X.Lauf = FVector2D(0, 1); return X; }
		if (bGegen && Gerollt == F.Num() - 1 && K.T > F.Last().Y - .1f) { X.bLeicht = true; bGegen = false; }
		return X;
	}
	if (d > 230) X.Lauf = FVector2D(0, 1); else if (TestNur >= 6 && Phase == 1 && Warte < 0) { X.bLeicht = true; Warte = .3f; } return X;
}

/** Misst, bei welchem Abstand jeder Schlag des Koenigs einen stehenden Spieler trifft: kleinster Abstand Klinge zu Koerperachse in cm, dazu Hoehe der Spitze. */
void AWRKampfmodus::Reichweiten()
{
	static const EAkt A[] = { EAkt::K_Hieb, EAkt::K_Vernichtung, EAkt::K_Dreifach, EAkt::K_Stoss, EAkt::K_Sturm, EAkt::K_Hinrichtung }; static const TCHAR* N[] = { TEXT("Hieb"), TEXT("Vernichtung"), TEXT("Dreifach"), TEXT("Stoss"), TEXT("Sturm"), TEXT("Hinrichtung") };
	for (int32 a = 0; a < 6; ++a) { const FWRClip& C = AWRFigur::Clip(A[a]); for (int32 f = 0; f < C.Fenster.Num(); ++f)
	{
		FString T = FString::Printf(TEXT("%s %d Weg %.0f:"), N[a], f, C.WegBei(C.Fenster[f].X).X * Koenig->Mass);
		for (float t = C.Fenster[f].X; t <= C.Fenster[f].Y + .001f; t += (C.Fenster[f].Y - C.Fenster[f].X) / 5) { FVector G, Sp; Koenig->Klinge(FVector::ZeroVector, 0, C.WaffeBei(t), G, Sp); T += FString::Printf(TEXT(" [%.0f %.0f %.0f > %.0f %.0f %.0f]"), G.X, G.Y, G.Z, Sp.X, Sp.Y, Sp.Z); }
		T += TEXT(" | Abstand:"); for (int32 d = 100; d <= 450; d += 50) { double B = 1e9; for (float t = C.Fenster[f].X; t <= C.Fenster[f].Y; t += .005f) { FVector G, Sp, p, q; Koenig->Klinge(FVector::ZeroVector, 0, C.WaffeBei(t), G, Sp); FMath::SegmentDistToSegmentSafe(G, Sp, FVector(d, 0, 18), FVector(d, 0, 158), p, q); B = FMath::Min(B, FVector::Dist(p, q)); } T += FString::Printf(TEXT(" %d=%.0f"), d, B); }
		Protokoll(T);
	} }
}
