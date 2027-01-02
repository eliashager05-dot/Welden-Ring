// Selbsttest: -WRKampf=Ordner -WRBot=sieg|tod|anzeige spielt ohne Eingaben, macht Bilder und schreibt ein Protokoll.
#include "WRKampfmodus.h"
#include "WRSpielstand.h"
#include "WRTon.h"
#include "WRVolk.h"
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
	if (static float MusikUhr = 0; BotArt == TEXT("mauergwen") && (MusikUhr += D) > 5) { MusikUhr = 0; Protokoll(Ton->MusikStand()); }
	const float GriffAlt = Ritter->GriffWeit; Ritter->PruefeGriff(); Koenig->PruefeGriff(); if (Ritter->GriffWeit > 30 && GriffAlt <= 30) Protokoll(FString::Printf(TEXT("GRIFF WEIT %.1f cm, Akt %d, Zeit %.2f"), Ritter->GriffWeit, int32(S.Akt), S.T)); // hier, weil Knochen und Teile des letzten Bildes jetzt beide fertig sind
	if (BotArt == TEXT("rolle")) { FApp::SetBenchmarking(true); FApp::SetUseFixedTimeStep(true); FApp::SetFixedDeltaTime(1 / 60.); if (S.Leben < 400 && S.Leben > 0) S.Leben = S.LebenMax; if (TestNur >= 0 && Phase >= (TestNur >= 6 ? 2 : 1)) K.Leben = FMath::Max(K.Leben, K.LebenMax * (Phase == 1 ? .9f : .4f)); } // rechnet schneller als echt, niemand stirbt
	TestUhr += D; FotoUhr += D; const double J = FPlatformTime::Seconds(); if (TestBild > 0 && !bPause && FotoUhr > .35f) BildZeiten.Add(float(J - TestBild)); TestBild = J;
	static const TCHAR* AN[] = { TEXT("Einblenden"), TEXT("Gruft"), TEXT("Nebel"), TEXT("Auftritt"), TEXT("Kampf"), TEXT("Verloren"), TEXT("Sieg"), TEXT("Schlag"), TEXT("Hof"), TEXT("Flug"), TEXT("Hub"), TEXT("Beten"), TEXT("Reise"), TEXT("Erwachen"), TEXT("Mauer"), TEXT("Medaillon"), TEXT("Blendung"), TEXT("Traumwach"), TEXT("Traum") }; static const TCHAR* KN[] = { TEXT("Schlaf"), TEXT("Erwacht"), TEXT("Frei"), TEXT("Anlauf"), TEXT("Angriff"), TEXT("Zurueck"), TEXT("Bruch"), TEXT("Kritisch"), TEXT("Phase"), TEXT("Tod"), TEXT("Fort") };
	auto Bilder = [this](const TCHAR* Wo) { if (BildZeiten.Num() < 20) return; TArray<float> Z = BildZeiten; Z.Sort(); float Su = 0; for (float z : Z) Su += z; const FPlatformMemoryStats Sp = FPlatformMemory::GetStats(); Protokoll(FString::Printf(TEXT("BILDRATE %s: Mittel %.0f, langsamstes Prozent %.0f, laengstes %.0f ms, Speicher %.0f MB"), Wo, Z.Num() / Su, 1 / Z[Z.Num() * 99 / 100], Z.Last() * 1000, Sp.UsedPhysical / 1048576.)); BildZeiten.Reset(); };
	if (Ablauf != TestAlt) { Bilder(AN[int32(TestAlt)]); Protokoll(FString::Printf(TEXT("ABLAUF %s | Leben %.0f Koenig %.0f Phase %d Versuch %d"), AN[int32(Ablauf)], S.Leben, K.Leben, Phase, Versuche)); TestAlt = Ablauf; }
	if (KZ != TestKo) { if (KZ == EKo::Bruch || KZ == EKo::Kritisch || KZ == EKo::Phase || KZ == EKo::Tod || KZ == EKo::Zurueck) Protokoll(FString::Printf(TEXT("KOENIG %s | Leben %.0f"), KN[int32(KZ)], K.Leben)); TestKo = KZ; }
	if (BotArt == TEXT("mauerbild") || BotArt == TEXT("mauerturm") || BotArt == TEXT("mauerstadt")) return; if (BotArt.StartsWith(TEXT("mauer"))) { if (BotLauf == 99 || TestUhr > 420 || TestTode >= 2) { if (BotLauf < 100) { BotLauf = 100; Bilder(AN[int32(Ablauf)]); FString T = FString::Printf(TEXT("ENDE Mauer: gefallen %d, Treffer erhalten %d, geblockt %d, pariert %d, Tode %d, Stand %d, Seelen %d, Scherben im Inventar %d | Paraden Schwert %d Schild %d Pike %d Harn %d Oswin %d Gwen %d Osric %d Pfeil %d | Treffer je Angriff:"), TestGefallen, TestTreffer, TestSchlag, TestParade, TestTode, Stand->MauerStand, Stand->Aschenseelen, Stand->Inv.Zahl(TEXT("GrosseScherbe")), TestParadeArt[0], TestParadeArt[1], TestParadeArt[2], TestParadeArt[4], TestParadeArt[5], TestParadeArt[6], TestParadeArt[7], TestParadeArt[8]); for (const auto& P : TestAngriffe) T += FString::Printf(TEXT(" %d:%d"), P.Key, P.Value.Y); Protokoll(T); FPlatformMisc::RequestExit(false); } return; } }
	const float Takt = Ablauf == EAblauf::Mauer ? 2.4f : Ablauf == EAblauf::Beten || Ablauf == EAblauf::Erwachen ? 1.f : Ablauf == EAblauf::Kampf ? (TestNur >= 0 && Phase == 2 ? .45f : 2.7f) : Ablauf == EAblauf::Gruft ? 2.f : bRegie ? .42f : 1.05f; if (FotoUhr > Takt && FotoNr < 150 && BotArt != TEXT("ringhort") && BotArt != TEXT("steine") && BotArt != TEXT("haltung") && BotArt != TEXT("flasche")) { FotoUhr = 0; Foto(FString(AN[int32(Ablauf)]) + (Ablauf == EAblauf::Kampf ? TEXT("_") + FString(KN[int32(KZ)]) + (Angriff >= 0 ? FString::FromInt(Angriff) : FString()) : FString())); }
	const bool bEnde = (BotArt.StartsWith(TEXT("inventar")) && KrautUhr > 0 && KrautUhr < 43.5f) || (Ablauf == EAblauf::Hub && AblaufUhr > (BotArt == TEXT("hub") ? 62 : BotArt.StartsWith(TEXT("inventar")) || BotArt == TEXT("ringhort") || BotArt == TEXT("steine") || BotArt == TEXT("haltung") || BotArt == TEXT("flasche") ? 999 : 13) && (BotArt != TEXT("tod") || TestTode >= 2)) || TestUhr > (BotArt == TEXT("haltung") ? 90 : BotArt == TEXT("rolle") ? 150 : BotArt == TEXT("tod") ? 190 : TestNur >= 0 ? 75 : BotArt == TEXT("ringhort") || BotArt == TEXT("steine") ? 420 : 260) || ((BotArt == TEXT("ringhort") || BotArt == TEXT("steine")) && BotLauf == 99);
	if (bEnde && BotLauf < 100) { BotLauf = 100; Protokoll(FString::Printf(TEXT("GRIFF Abstand zur Hand hoechstens: Ritter %.1f cm, Koenig %.1f cm"), Ritter->GriffWeit, Koenig->GriffWeit)); Bilder(AN[int32(Ablauf)]); FString T = FString::Printf(TEXT("ENDE Tode %d, Treffer erhalten %d, geblockt %d, pariert %d, ausgewichen %d, Gegenschlaege nach Rolle %d/%d, besiegt %d | Angriffe (Zahl/Treffer):"), TestTode, TestTreffer, TestSchlag, TestParade, TestRolle, TestNachTreffer, TestNach, Stand->bKoenigBesiegt); for (const auto& P : TestAngriffe) T += FString::Printf(TEXT(" %d:%d/%d"), P.Key, P.Value.X, P.Value.Y); Protokoll(T); FPlatformMisc::RequestExit(false); }
}

/** Selbsttest -WRBot=ringhort: die ganze Aufgabe einmal durch. Die langen Wege auf der Mauer ueberspringt er. */
FWREingabe AWRKampfmodus::RingBot(float D)
{
	FWREingabe X; static int32 P = 0, n = 0; static float Uhr = 0, Druck = 0; Uhr += D; Druck -= D; if (Ablauf == EAblauf::Mauer) S.Leben = S.LebenMax; if (P != BotLauf && BotLauf < 99) BotLauf = P;
	auto Weiter = [&](const TCHAR* Was) { Protokoll(FString::Printf(TEXT("SCHRITT %d %s nach %.1f s, Ort %.0f %.0f %.0f"), P, Was, Uhr, S.P.X, S.P.Y, S.P.Z)); ++P; n = 0; Uhr = 0; Druck = .5f; };
	auto Hin = [&](const FVector& Z, float Nah = 60) { const FVector d = Z - S.P; if (d.Size2D() < Nah) return true; const float w = FMath::DegreesToRadians(FMath::FindDeltaAngleDegrees(KGier, Winkel(d))); X.Lauf = FVector2D(FMath::Sin(w), FMath::Cos(w)); X.Blick.X = FMath::FindDeltaAngleDegrees(KGier, Winkel(d)) * D * 3; return false; };
	auto Wege = [&](std::initializer_list<FVector> L) { if (n >= int32(L.size())) return true; if (Hin(*(L.begin() + n))) ++n; if (Uhr > 40) { Protokoll(TEXT("FEHLER Weg klemmt")); BotLauf = 99; } return n >= int32(L.size()); };
	auto Setze = [&](const FVector& O, const FVector& Blick) { S.P = S.Vorher = O; S.Grund = Welt->Bodenhoehe(O, Ort); S.P.Z = S.Vorher.Z = S.Grund; S.Gier = S.GierVorher = KGier = Winkel(Blick - O); KNick = 2; KFokus = S.P + FVector(0, 0, 150); };
	auto Durch = [&](const TCHAR* Bild) { if (MenueOffen() && (Menue.Art == EMenue::Rede || Menue.Art == EMenue::Frage)) { if (Druck < 0 && Menue.Uhr > 1.2f) { Foto(Bild); X.bHandeln = true; Druck = 1.3f; } return false; } return Uhr > 1; };
	const FVector An = (WR::Hub - WR::Maiden).GetSafeNormal2D(), Hv = WR::Haendler + FRotator(0, WR::HaendlerGier, 0).Vector() * 205; const bool bFrei = SZ == ESp::Frei && !MenueOffen(); (void)An;
	auto Sprich = [&](const FVector& O) { X.Blick.X = FMath::FindDeltaAngleDegrees(KGier, Winkel(O - S.P)) * D * 4; if (Druck < 0 && bFrei) { X.bHandeln = true; Druck = 1; } return MenueOffen(); };
	static FKey Taste = EKeys::Invalid;
	switch (P)
	{
	case 0: if (Ablauf == EAblauf::Hub && AblaufUhr > 6.8f && SZ == ESp::Frei) { Foto(TEXT("Hub")); Weiter(TEXT("Hub")); } break;
	case 1: if (Hin(WR::Maiden + FVector(-120, -130, 0), 45) && Sprich(WR::Maiden)) Weiter(TEXT("bei der Maiden")); break;
	case 2: if (Durch(TEXT("Maiden"))) { Foto(TEXT("MaidenDanach")); Weiter(TEXT("Maiden fertig")); } break;
	case 3: if (Wege({ WR::Hub + FVector(-1330, -350, 0), WR::Hub + FVector(-1330, -900, 0), Hv }) && Sprich(WR::Haendler)) Weiter(TEXT("beim Haendler")); break;
	case 4: if (Durch(TEXT("Haendler"))) { Foto(TEXT("HaendlerDanach")); Weiter(TEXT("Haendler fertig")); } break;
	case 5: if (Wege({ WR::Hub + FVector(-1330, -900, 0), WR::Hub + FVector(-1360, 60, 0), WR::Hub + FVector(-1290, 900, 0), WR::Schmiede(-480, 0), WR::Schmiede(-120, 0) })) { Foto(TEXT("SchmiedeTuer")); Weiter(TEXT("vor der Schmiede")); } break;
	case 6: if (Wege({ WR::Schmiede(120, -20), WR::Schmiede(225, 60) })) { X.Blick.X = FMath::FindDeltaAngleDegrees(KGier, Winkel(WR::Schmiede(500, -20) - S.P)) * D * 4; if (Druck < 0 && Uhr < 14) { Foto(TEXT("SchmiedeInnen")); Druck = 1.1f; } if (Uhr > 14) Weiter(TEXT("in der Schmiede")); } break;
	case 7: if (Wege({ WR::Schmiede(130, 0), WR::Schmiede(-300, 0), WR::Hub + FVector(-1290, 760, 0), WR::HubAltar + FVector(110, 80, 0) }) && Druck < 0 && bFrei) { Stand->Aschenseelen = FMath::Max(Stand->Aschenseelen, 9000); X.bHandeln = true; Druck = 1; } if (SZ == ESp::Rast) Weiter(TEXT("rastet")); break;
	case 8: if (Taste.IsValid() && Druck < .4f) { GetWorld()->GetFirstPlayerController()->InputKey(FInputKeyEventArgs::CreateSimulated(Taste, IE_Released, 0.f)); Taste = EKeys::Invalid; } if (MenueOffen()) X = Lies(D);
		if (n == 0 && (!MenueOffen() || Uhr < 2.6f)) { Druck = .1f; break; } if (Druck < 0 && MenueOffen()) // o Ok, r runter, h hoch, > und < planen, f Enter oder X, z zurueck, S Stand ins Protokoll
		{
			static const FString T = TEXT("oSfS>>S<Srr>fSrrrr>>fSz<z"); Foto(TEXT("Leuchtfeuer")); const TCHAR t = n < T.Len() ? T[n] : 0; ++n; Druck = .5f; const bool bPad = n > 13; // echte Tasten, erst Tastatur, dann Controller
			Taste = t == 'o' ? (bPad ? EKeys::Gamepad_FaceButton_Bottom : EKeys::Enter) : t == 'r' ? (bPad ? EKeys::Gamepad_DPad_Down : EKeys::S) : t == '>' ? (bPad ? EKeys::Gamepad_DPad_Right : EKeys::D) : t == '<' ? (bPad ? EKeys::Gamepad_DPad_Left : EKeys::A) : t == 'f' ? (bPad ? EKeys::Gamepad_FaceButton_Left : EKeys::Enter) : t == 'z' ? (bPad ? EKeys::Gamepad_FaceButton_Right : EKeys::Escape) : EKeys::Invalid;
			if (Taste.IsValid()) GetWorld()->GetFirstPlayerController()->InputKey(FInputKeyEventArgs::CreateSimulated(Taste, IE_Pressed, 1.f));
			if (t == 'S') Protokoll(FString::Printf(TEXT("  PLAN +%d fuer %d Seelen, Stufe %d auf %d, Zeile %d, Hinweis: %s"), Aufstieg.Neu, Aufstieg.Preis, Aufstieg.Jetzt.Stufe, Aufstieg.Dann.Stufe, Menue.Wahl, *Menue.Text));
		} if (bFrei && Uhr > 5) { Foto(TEXT("LeuchtfeuerDanach")); Weiter(TEXT("aufgelevelt")); } break;
	case 9: { const FVector Z = WR::HubStein + (WR::Hub - WR::HubStein).GetSafeNormal() * 175; if (Ablauf != EAblauf::Hub) { Weiter(TEXT("betet")); break; } if (bFrei && Wege({ WR::Hub + FVector(-1330, 300, 0), Z }) && Druck < 0) { X.bHandeln = true; Druck = 1; } break; }
	case 10: if (Ablauf == EAblauf::Mauer && bFrei && AblaufUhr < D * 1.5f) { KGier = -45; KNick = -30; } if (Ablauf == EAblauf::Mauer && AblaufUhr < .6f) break; if (Ablauf == EAblauf::Mauer && n == 0 && Druck < 0) { Foto(TEXT("KoederWeit")); Druck = .3f; ++n; break; } if (Ablauf == EAblauf::Mauer && bFrei && Hin(WR::KoederOrt + FVector(-115, 70, 0), 45)) { X.Blick.X = FMath::FindDeltaAngleDegrees(KGier, Winkel(WR::KoederOrt - S.P)) * D * 4; X.Blick.Y = (-24 - KNick) * D * 3; if (Uhr > 1 && Druck < 0) { Foto(TEXT("Koeder")); if (++n > 2) X.bHandeln = true; Druck = 1.2f; } } if (Stand->Inv.Zahl(TEXT("Vogelkoeder"))) Weiter(TEXT("Koeder genommen")); break;
	case 11: if (Uhr > 1.2f && n == 0) { Foto(TEXT("KoederFund")); ++n; Benutze(TEXT("Vogelkoeder")); } if (Uhr > 4) { Protokoll(FString::Printf(TEXT("KOEDER fern vom Raben: noch %d, Rabe %d"), Stand->Inv.Zahl(TEXT("Vogelkoeder")), Stand->Rabe)); Welt->MauerTuer = 1; for (FGegner& G : Gegner) if (FVector::Dist(G.K.P, WR::RabeWild) < 3000) G.Z = EGe::Fort; Setze(FVector(WR::RabeWild.X + 330, WR::RabeWild.Y - 60, WR::Mauer.Z - 400), WR::RabeWild); KNick = 14; Weiter(TEXT("zum Raben gesetzt")); } break;
	case 12: if (n < 3 && Uhr > 1 + n * 1.1f) { Foto(TEXT("RabeWild")); ++n; } if (n == 3 && Uhr > 5) { ++n; Protokoll(FString::Printf(TEXT("RABE benutzt=%d"), Benutze(TEXT("Vogelkoeder")))); } if (n >= 4 && n < 10 && Uhr > 5.8f + (n - 4) * .7f) { Foto(TEXT("RabeKommt")); ++n; } if (Uhr > 11 && Stand->Rabe == 1) Weiter(TEXT("Rabe da")); break;
	case 13: if (n == 0) { X.Lauf = FVector2D(0, 1); X.bAusweich = true; ++n; } else if (n < 5 && Uhr > n * .45f) { Foto(TEXT("RabeRolle")); ++n; } if (Uhr > 3.5f) { Foto(TEXT("RabeSchulter")); Setze(WR::MauerAltar[0] + FVector(120, -110, 0), WR::MauerAltar[0]); GegnerNeu(); Weiter(TEXT("zum Leuchtfeuer gesetzt")); } break;
	case 14: if (SZ == ESp::Rast) { if (MenueOffen() && Druck < 0) { Foto(TEXT("MauerFeuer")); X.bWeg = true; Druck = 1; ++n; } } else if (n == 0 && Uhr > 1.5f && Druck < 0 && bFrei) { Foto(TEXT("MauerFeuer")); X.bHandeln = true; Druck = 1; } else if (n && bFrei) Weiter(TEXT("auf der Mauer gerastet")); break;
	case 15: case 19: if (!MenueOffen() && bFrei && Druck < 0 && n == 0) { Benutze(TEXT("HomewardMedaillon")); Druck = 1; ++n; } if (MenueOffen() && Druck < 0) { Foto(TEXT("Medaillon")); X.bOk = true; Druck = 1; } if (Ablauf == EAblauf::Medaillon && AblaufUhr > 1.4f) { Foto(TEXT("Medaillon")); Weiter(TEXT("Medaillon")); } break;
	case 16: if (Ablauf == EAblauf::Hub && (bFrei || MenueOffen()) && AblaufUhr > 6.8f && Wege({ WR::Hub + FVector(-1330, -350, 0), WR::Hub + FVector(-1330, -900, 0), Hv }) && Sprich(WR::Haendler)) Weiter(TEXT("mit Raben beim Haendler")); break;
	case 17: if (Durch(TEXT("HaendlerRabe")) && MenueOffen()) { if (Druck < 0) { Foto(TEXT("Laden")); if (++n <= 4) X.bOk = true; else X.bWeg = true; Druck = .9f; } } else if (bFrei && Uhr > 6) { Foto(TEXT("HaendlerRabe")); Weiter(TEXT("eingekauft")); } break;
	case 18:
		if (!MenueOffen() && !(Stand->Inv.StufeVon(TEXT("Ritterschwert")) > 0)) { if ((bFrei || MenueOffen()) && Wege({ WR::Hub + FVector(-1330, -900, 0), WR::Hub + FVector(-1360, 60, 0), WR::Hub + FVector(-1290, 900, 0), WR::Schmiede(-480, 0), WR::Schmiede(120, -20), WR::Schmiede(225, 60) }) && Sprich(WR::Schmiede(440, 0))) Uhr = 0; break; }
		if (MenueOffen()) { if (Menue.Art == EMenue::Rede) Durch(TEXT("Schmied")); else if (Druck < 0) { static int32 k = 0; Foto(TEXT("SchmiedLaden")); if (++k <= 3) X.bOk = true; else X.bWeg = true; Druck = 1.5f; } } else if (bFrei) Weiter(TEXT("geschmiedet")); break;
	case 20: if (Ablauf == EAblauf::Mauer && bFrei && AblaufUhr > 4) { Foto(TEXT("AmLetztenFeuer")); Protokoll(FString::Printf(TEXT("ANKUNFT %.0f cm vom Leuchtfeuer, Rabe %d, Haendler %d, Stufe %d, Seelen %d"), FVector::Dist2D(S.P, WR::MauerAltar[0]), Stand->Rabe, Stand->Haendler, Wert.Stufe, Stand->Aschenseelen)); Weiter(TEXT("fertig")); BotLauf = 99; } break;
	default: break;
	}
	if (Uhr > 60 && BotLauf < 99) { Protokoll(FString::Printf(TEXT("FEHLER Schritt %d haengt"), P)); Foto(TEXT("Haengt")); BotLauf = 99; } return X;
}

/** Selbsttest -WRBot=steine: jeder Ringstein vor und nach der Maiden, dann von jedem Stein eine Reise zu einem anderen Leuchtfeuer. */
FWREingabe AWRKampfmodus::SteinBot(float D)
{
	FWREingabe X; static int32 P = 0, i = 0; static float Uhr = 0, Druck = 0; Uhr += D; Druck -= D; const bool bFrei = SZ == ESp::Frei && !MenueOffen(), bHubDa = Ablauf == EAblauf::Hub && AblaufUhr > 6.8f && bFrei;
	static const int32 Nach[5] = { 2, 3, 4, 1, 5 }; auto Weiter = [&] { ++P; Uhr = 0; Druck = .6f; }; auto Fehler = [&](const FString& T) { Protokoll(TEXT("FEHLER ") + T); Foto(TEXT("Fehler")); BotLauf = 99; };
	auto Setze = [&](int32 n) { const FVector O = WR::Ringsteine[n].Ort(330); S.P = S.Vorher = O; S.Grund = Welt->Bodenhoehe(O, Ort); S.P.Z = S.Vorher.Z = S.Grund; S.Gier = S.GierVorher = KGier = Winkel(WR::Ringsteine[n].Ort() - O); KNick = -12; KFokus = S.P + FVector(0, 0, 150); };
	auto Zeilen = [&] { FString T; for (const FZeile& Z : Menue.Zeilen) T += TEXT(" | ") + Z.Text; return T; }; if (BotLauf == 99) return X; if (Uhr > 60) { Fehler(FString::Printf(TEXT("Schritt %d haengt, Stein %d"), P, i)); return X; }
	switch (P)
	{
	case 0: if (bHubDa) { Setze(i); Weiter(); } break; // vor der Maiden
	case 1: if (Uhr > .5f) { Protokoll(FString::Printf(TEXT("KALT Stein %d, Hoehe %.0f: %s"), i, S.P.Z, *Hinweis)); if (++i < 5) { Setze(i); Uhr = 0; } else { i = 0; Stand->bMaiden = true; Stand->Inv.bProthese = true; Stand->Feuer = 0; Setze(0); Weiter(); } } break;
	case 2: if (Druck < 0 && bFrei) { X.bHandeln = true; Druck = 1; } if (MenueOffen() && Menue.Uhr > .8f) { Protokoll(TEXT("LEER") + Zeilen()); Foto(TEXT("Leer")); MenueZu(); S.P = S.Vorher = WR::HubAltar + FVector(110, 80, 0); S.Gier = S.GierVorher = Winkel(WR::HubAltar - S.P); Weiter(); } break;
	case 3: if (Druck < 0 && bFrei) { X.bHandeln = true; Druck = 1; } if (SZ == ESp::Rast && MenueOffen() && Menue.Uhr > .6f) { Protokoll(FString::Printf(TEXT("GERASTET Feuer %d"), Stand->Feuer)); X.bWeg = true; Weiter(); } break;
	case 4: if (bFrei)
		{
			if (const UWRSpielstand* G = UWRSpielstand::Lade(Slot)) Protokoll(FString::Printf(TEXT("DATEI Feuer %d"), G->Feuer)); else Protokoll(TEXT("DATEI ohne Slot"));
			if (!Slot.IsEmpty()) { Stand->Feuer = 0; Stand->LetztesFeuer = 3; Speichere(); if (const UWRSpielstand* G = UWRSpielstand::Lade(Slot)) Protokoll(FString::Printf(TEXT("ALTER STAND letzte Rast 3 ergibt Feuer %d"), G->Feuer)); } Stand->Feuer = 2 + 4 + 8 + 16 + 32; Setze(0); Weiter();
		} break;
	case 5: if (Druck < 0 && bFrei) { if (Uhr < 1.6f) Foto(TEXT("Stein")); X.bHandeln = true; Druck = 1; } if (MenueOffen() && Menue.Uhr > .8f) { Protokoll(FString::Printf(TEXT("STEIN %d"), i) + Zeilen()); Foto(TEXT("Menue")); Weiter(); } break;
	case 6: { const int32 Soll = Nach[i] - 1 + (i == WR::SteinVladek ? 1 : 0); if (!MenueOffen()) { Weiter(); break; } if (Druck < 0) { if (Menue.Wahl != Soll) X.bRunter = true; else X.bOk = true; Druck = .4f; } break; }
	case 7: if (Ablauf == EAblauf::Medaillon && AblaufUhr > 1.3f && Druck < 0) { Foto(TEXT("Reise")); Druck = 9; }
		if (const WR::EOrt Da = Nach[i] == 1 ? WR::EOrt::Hub : Nach[i] == 5 ? WR::EOrt::Gruft : WR::EOrt::Mauer; Ort == Da && bFrei && Ablauf != EAblauf::Medaillon && AblaufUhr > (Nach[i] == 1 ? 6.8f : 2.5f))
		{
			const FVector O = Nach[i] == 1 ? WR::HubAltar : Nach[i] == 5 ? WR::Altar : WR::MauerAltar[Nach[i] - 2]; const float d = FVector::Dist(S.P, O); Protokoll(FString::Printf(TEXT("ANKUNFT Stein %d, Ziel %d, %.0f cm vom Feuer, Hinweis %s"), i, Nach[i], d, *Hinweis)); Foto(TEXT("Ankunft")); if (d > 260) { Fehler(TEXT("zu weit vom Feuer")); break; } Weiter();
		} break;
	case 8: if (Uhr < .8f) break; if (++i >= 5) { i = 0; HubBeginn(); P = 9; Uhr = 0; break; } HubBeginn(); P = 10; Uhr = 0; break;
	case 9: if (bHubDa) { Setze(WR::SteinVladek); P = 11; Uhr = 0; Druck = .6f; } break;
	case 10: if (bHubDa) { Setze(i); P = 5; Uhr = 0; Druck = .6f; } break;
	case 11: if (Druck < 0 && bFrei) { X.bHandeln = true; Druck = 1; } if (MenueOffen() && Menue.Uhr > .8f) { X.bOk = true; Weiter(); } break;
	case 12: if (Ort == WR::EOrt::Gruft && bFrei && AblaufUhr > 1) { Protokoll(FString::Printf(TEXT("ERINNERUNG %.0f cm vor dem Nebeltor"), FVector::Dist2D(S.P, WR::VorTor))); BotLauf = 99; } break;
	default: break;
	}
	return X;
}

FWREingabe AWRKampfmodus::Bot(float D)
{
	FWREingabe X; static float Warte = 0; Warte -= D; if (BotArt == TEXT("anzeige")) return X; // steht still
	if (BotArt.StartsWith(TEXT("inventar"))) { X.bTasche = AblaufUhr > 7 && AblaufUhr - D <= 7 && BotLauf == 0; return X; } // siehe BotInventar
	if (BotArt == TEXT("flasche")) // trinkt dreimal, von vorn und von beiden Seiten aufgenommen
	{
		static int32 n = -1, Bild = 0; static bool bSteht = false; if (Ablauf != EAblauf::Hub || TestTode) return X; static const float Blick[] = { 180, 125, -125 }; if (n >= 0 && n < 3) { KGier = S.Gier + Blick[n]; KNick = -4; }
		if (SZ == ESp::Trank) { static const float Bei[] = { .35f, .55f, .80f, 1.0f }; if (Bild < 4 && S.T >= Bei[Bild]) Foto(FString::Printf(TEXT("Trank%d_%d"), n, Bild++)); return X; }
		if (SZ != ESp::Frei || Warte > 0) return X; if (bSteht) { bSteht = false; X.bTrank = true; Warte = .5f; return X; } if (++n >= 3) { if (n == 3) { Protokoll(FString::Printf(TEXT("ENDE Flasche, Leben %.0f, Flaschen %d"), S.Leben, Flaschen)); FPlatformMisc::RequestExit(false); } return X; }
		S.P = S.Vorher = WR::Hub + FVector(-1330, 0, 0); S.P.Z = S.Vorher.Z = S.Grund = Welt->Bodenhoehe(S.P, Ort); S.Gier = S.GierVorher = 0; KFokus = S.P + FVector(0, 0, 150); S.Leben = SpurLeben = 200; Bild = 0; bSteht = true; Warte = 1.2f; return X;
	}
	if (BotArt == TEXT("haltung")) // laeuft in allen Haltungen und Geschwindigkeiten vor der Kamera vorbei
	{
		static int32 n = -1; static float Uhr = 9; static bool bFoto = false; if (Ablauf != EAblauf::Hub || SZ != ESp::Frei || TestTode) return X; Uhr += D; constexpr float Je = 1.7f;
		if (Uhr > Je)
		{
			Uhr = 0; bFoto = false; if (++n >= 27) { if (n == 27) { Protokoll(FString::Printf(TEXT("ENDE Haltung, Ausdauer %.0f von %.0f"), Ausdauer, AusdauerMax)); FPlatformMisc::RequestExit(false); } return X; }
			if (n % 9 == 0) { FWRInventar& I = Stand->Inv; if (n == 0) { I.Bereite(true, true); I.bProthese = true; Ritter->SetzeProthese(true); } I.Rechts = 0; I.LegeAn(EWRPlatz::Rechts1, n == 18 ? TEXT("GrossschwertDesEidlosen") : TEXT("Ritterschwert")); if (n) I.LegeAb(EWRPlatz::Links1); else I.LegeAn(EWRPlatz::Links1, TEXT("Ritterschild")); AusruestungAnwenden(true); }
			S.P = S.Vorher = WR::Hub + FVector(-1330, n % 3 == 0 ? 750 : -750, 0); S.P.Z = S.Vorher.Z = S.Grund = Welt->Bodenhoehe(S.P, Ort); S.Gier = S.GierVorher = n % 3 == 0 ? -90 : 90; KFokus = S.P + FVector(0, 0, 150);
		}
		if (n < 0 || n >= 27) return X; KGier = n % 3 == 0 ? 180 : n % 3 == 1 ? -90 : 90; KNick = -4; X.Lauf = n % 3 == 0 ? FVector2D(1, 0) : n % 3 == 1 ? FVector2D(0, -1) : FVector2D(0, 1); const int32 v = n / 3 % 3; if (v == 0) X.Lauf *= .4; X.bSprint = v == 2;
		if (!bFoto && Uhr > 1.05f + .11f * (n % 3)) { bFoto = true; static const TCHAR* HN[] = { TEXT("Schild"), TEXT("Einhaender"), TEXT("Zweihaender") }; static const TCHAR* VN[] = { TEXT("Gehen"), TEXT("Laufen"), TEXT("Rennen") }; Foto(FString(HN[n / 9]) + VN[v]); if (v == 2) Protokoll(FString::Printf(TEXT("RENNT %s: Rennen %d, Tempo %.0f, Weg %.0f cm in %.2f s, Ausdauer %.0f"), HN[n / 9], bRennt, LaufTempo, FVector::Dist2D(S.P, WR::Hub + FVector(-1330, n % 3 == 0 ? 750 : -750, 0)), Uhr, Ausdauer)); } return X;
	}
	if (BotArt == TEXT("ringhort")) return RingBot(D); if (BotArt == TEXT("steine")) return SteinBot(D);
	if (BotArt == TEXT("mauertraum") && Ablauf != EAblauf::Hub) return TraumBot(D);
	if (BotArt == TEXT("mauergwen") && Ablauf == EAblauf::Traum) { if (BotLauf < 100) { BotLauf = 100; Protokoll(TEXT("ENDE Gwen besiegt und durch die Uhr gegangen")); FPlatformMisc::RequestExit(false); } return X; }
	if (BotArt == TEXT("mauergwen") && Ablauf != EAblauf::Hub) return GwenBot(D); if (BotArt.StartsWith(TEXT("mauerosric")) && Ablauf != EAblauf::Hub) return OsricBot(D);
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
		if (SZ == ESp::Rast) { X.bWeg = S.T > 2 && Menue.Uhr > .6f; break; } if (SZ != ESp::Frei) break;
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
