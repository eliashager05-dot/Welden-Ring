// Verbindet das Inventar mit dem Kampf: Eingaben, Wirkung der Ausruestung, Verbrauch, Selbsttest.
#include "WRKampfmodus.h"
#include "WREffekte.h"
#include "WRInventarMenue.h"
#include "WRSpielstand.h"
#include "WRTon.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/GameViewportClient.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "Misc/CommandLine.h"

bool AWRKampfmodus::InventarOffen() const { return Inventar && Inventar->Offen(); }
float AWRKampfmodus::InventarSicht() const { return Inventar ? Inventar->Sichtbar() : 0; }
bool AWRKampfmodus::SchildDa() const { return !OhneHand() && Ritter && Ritter->bSchild; }
bool AWRKampfmodus::InventarErlaubt() const
{
	return bGeladen && !bPause && !MenueOffen() && Ablauf != EAblauf::Medaillon && !bRegie && SZ != ESp::Tod && SZ != ESp::Nebel && SZ != ESp::Film && SZ != ESp::Kritisch && Ablauf != EAblauf::Einblenden && Ablauf != EAblauf::Nebel && Ablauf != EAblauf::Auftritt && Ablauf != EAblauf::Verloren && Ablauf != EAblauf::Sieg;
}

void AWRKampfmodus::InventarBaue()
{
	if (FParse::Param(FCommandLine::Get(), TEXT("WRProbe")) && UWRSpielstand::bTest) // zum Ansehen: alles im Gepaeck, nur im Testlauf
	{
		FWRInventar& I = Stand->Inv; I.Bereite(true, true); Stand->Aschenseelen = 12480; Stand->bHandVerloren = BotArt != TEXT("inventarhand"); I.bProthese = true;
		for (const FWRDing& D : WRKatalog::Alle()) if (!I.Finde(D.Id)) I.Gib(D.Id, D.Hoechstens > 1 ? 7 : 1);
		I.LegeAn(EWRPlatz::Rechts2, TEXT("GrossschwertDesEidlosen")); I.LegeAn(EWRPlatz::Modul1, TEXT("Kettenhaken")); I.LegeAn(EWRPlatz::Modul2, TEXT("Glutspeier")); I.LegeAn(EWRPlatz::Talisman1, TEXT("BandDerWaechterin")); I.LegeAn(EWRPlatz::Talisman2, TEXT("Drachenzahn"));
	}
	if (UWRSpielstand::bTest && (BotArt.StartsWith(TEXT("mauer")) || FParse::Param(FCommandLine::Get(), TEXT("WRProbe")))) { Stand->bMaiden = Stand->Inv.bProthese = true; }
	if (BotArt == TEXT("gross")) { FWRInventar& I = Stand->Inv; I.Bereite(true, true); I.LegeAn(EWRPlatz::Rechts2, TEXT("GrossschwertDesEidlosen")); I.Rechts = 1; I.LegeAb(EWRPlatz::Kopf); } // Selbsttest: Kampf mit dem Grossschwert und ohne Helm
	Wert = Stand->Inv.Werte(); AusdauerMax = Wert.Ausdauer; ManaMax = Wert.Mana;
	FWRWirt W; TWeakObjectPtr<AWRKampfmodus> M(this);
	W.Inv = [M]() -> FWRInventar* { return M.IsValid() && M->Stand ? &M->Stand->Inv : nullptr; };
	W.Lage = [M] { FWRLage L; if (AWRKampfmodus* m = M.Get()) { L.Name = m->Stand->Name; L.Leben = m->S.Leben; L.Ausdauer = m->Ausdauer; L.Mana = m->Mana; L.Seelen = m->Stand->Aschenseelen; L.bHandAb = m->OhneHand(); L.bLinksFrei = !L.bHandAb; L.bController = m->bController; } return L; };
	W.Geaendert = [M] { if (M.IsValid()) { M->bInvGeaendert = true; M->AusruestungAnwenden(); } };
	W.Benutze = [M](FName Id) { return M.IsValid() && M->Benutze(Id); };
	W.Klang = [M](const TCHAR* N, float L) { if (M.IsValid() && M->Ton) M->Ton->Klang(N, L); };
	Inventar = SNew(SWRInventar).Wirt(W); if (UGameViewportClient* V = GetWorld()->GetGameViewport()) V->AddViewportWidgetContent(Inventar.ToSharedRef(), 20);
}

void AWRKampfmodus::AusruestungAnwenden(bool bVoll)
{
	if (!Stand || !Ritter) return; FWRInventar& I = Stand->Inv;
	// Mit der Hand geht auch der Schild ins Gepaeck. In der Erinnerung an die Kathedrale hat er beide wieder.
	if (OhneHand()) { I.LegeAb(EWRPlatz::Links1); I.LegeAb(EWRPlatz::Links2); }
	else if (!Ritter->bHandAb) { if (Stand->bHandVerloren && I.Auf(EWRPlatz::Links1).IsNone() && bVoll) I.LegeAn(EWRPlatz::Links1, TEXT("Ritterschild")); }
	else if (!Stand->bSchildZurueck) { Stand->bSchildZurueck = true; if (I.Auf(EWRPlatz::Links1).IsNone() && I.Auf(EWRPlatz::Links2).IsNone()) I.LegeAn(EWRPlatz::Links1, TEXT("Ritterschild")); } // einmal beim ersten Mal mit dem Eisen, danach entscheidet der Spieler
	if (I.Auf(I.RechterPlatz()).IsNone()) I.WechsleWaffe(); if (I.Auf(I.SchnellPlatz()).IsNone()) I.WechsleSchnell();
	Wert = I.Werte(); AusdauerMax = Wert.Ausdauer; ManaMax = Wert.Mana; S.LebenMax = Wert.Leben;
	if (bVoll) { S.Leben = SpurLeben = S.LebenMax; Ausdauer = AusdauerMax; Mana = ManaMax; } else { S.Leben = FMath::Min(S.Leben, S.LebenMax); Ausdauer = FMath::Min(Ausdauer, AusdauerMax); Mana = FMath::Min(Mana, ManaMax); }
	const FWRDing* W = I.Ding(I.RechterPlatz()); const FWRDing* L = I.Ding(EWRPlatz::Links1) ? I.Ding(EWRPlatz::Links1) : I.Ding(EWRPlatz::Links2); uint8 Ohne = 0, Stunde = 0; for (int32 i = 0; i < 4; ++i) { const FName R = I.Auf(EWRPlatz(int32(EWRPlatz::Kopf) + i)); if (R.IsNone()) Ohne |= 1 << i; else if (R.ToString().StartsWith(TEXT("Stunden"))) Stunde |= 1 << i; }
	Ritter->Trage(W ? (W->Netz ? W->Netz : TEXT("Schwert_frei")) : nullptr, L && L->Art == EWRArt::Schild && !(W && W->bZweihand), Ohne, Stunde);
	const int32 Neu = W && W->bZweihand ? 2 : Ritter->bSchild ? 0 : 1; if (Neu != Tragart) { Tragart = Neu; if (SZ == ESp::Frei) { ++S.Schnitt; S.Uebergang = .25f; } } // weich in die neue Haltung
}

bool AWRKampfmodus::Benutze(FName Id)
{
	if (SZ != ESp::Frei || (Id == TEXT("Flasche") ? Flaschen : Stand->Inv.Zahl(Id)) <= 0) return false; Nimmt = Id; Wunsch = EWunsch::Trank; WunschAlter = 0; return true;
}
void AWRKampfmodus::Wirke(FName Id)
{
	if (Id == TEXT("Flasche")) { --Flaschen; HeilRest = 450; return; } if (Id == TEXT("HomewardMedaillon") || (Id == TEXT("Vogelkoeder") && !KoederWirkt())) return; if (!Stand->Inv.Nimm(Id)) return;
	if (Id == TEXT("BlasseTraene")) Mana = FMath::Min(ManaMax, Mana + 60); else if (Id == TEXT("Aschenkraut")) { KrautUhr = 45; Meldung = TEXT("Dein Atem wird ruhig."); MeldungUhr = 0; } else if (Id == TEXT("Seelensplitter")) { Stand->Aschenseelen += 200; Meldung = TEXT("200 Aschenseelen kehren zu dir."); MeldungUhr = 0; }
	AusruestungAnwenden(); Speichere();
}
void AWRKampfmodus::Wechsle(bool bWaffe)
{
	FWRInventar& I = Stand->Inv; if (bWaffe ? !I.WechsleWaffe() : !I.WechsleSchnell()) return; AusruestungAnwenden(); Ton->Klang(bWaffe ? TEXT("Schwung1") : TEXT("Wahl"), .4f);
}

void AWRKampfmodus::InventarSchritt(float D)
{
	if (!Inventar) return; const bool bVorher = Inventar->Offen();
	if (bVorher && !InventarErlaubt()) Inventar->Schliesse();
	if (!bVorher && E.bTasche && InventarErlaubt()) { Stand->Inv.Setze(TEXT("Flasche"), Flaschen); Inventar->Oeffne(); }
	else if (!bVorher && InventarErlaubt() && SZ == ESp::Frei) { if (E.bWaffe) Wechsle(true); if (E.bSchnell) Wechsle(false); }
	Inventar->Schritt(D, !bVorher || !Inventar->Offen() ? FWRInventarEingabe() : TestOrdner.IsEmpty() ? LiesInventar(D) : BotInventar(D));
	const bool bOffen = Inventar->Offen(); if (bOffen || bVorher) { E = FWREingabe(); LeerDruck = 0; } // die Welt laeuft weiter, der Ritter steht
	APlayerController* P = GetWorld()->GetFirstPlayerController(); if (!P) return;
	if (bOffen != bVorher)
	{
		if (bOffen) P->SetInputMode(FInputModeGameAndUI().SetHideCursorDuringCapture(false)); else { P->SetInputMode(FInputModeGameOnly()); P->FlushPressedKeys(); LeerDruck = 0; if (bInvGeaendert) { bInvGeaendert = false; Speichere(); } }
	}
	if (const bool bZ = bOffen && !bController; bZ != bInvZeiger) { bInvZeiger = bZ; P->SetShowMouseCursor(bZ); }
}

FWRInventarEingabe AWRKampfmodus::LiesInventar(float D)
{
	FWRInventarEingabe X; APlayerController* P = GetWorld()->GetFirstPlayerController(); if (!P) return X;
	auto An = [P](const FKey& K_) { return P->IsInputKeyDown(K_); }; auto Neu = [P](const FKey& K_) { return P->WasInputKeyJustPressed(K_); };
	const float Lx = P->GetInputAnalogKeyState(EKeys::Gamepad_LeftX), Ly = P->GetInputAnalogKeyState(EKeys::Gamepad_LeftY), Ry = P->GetInputAnalogKeyState(EKeys::Gamepad_RightY); const bool bQuer = FMath::Abs(Lx) > FMath::Abs(Ly);
	// Gedrueckt halten wiederholt: erst nach einer kurzen Pause, dann zuegig
	const int32 R = An(EKeys::Up) || An(EKeys::W) || An(EKeys::Gamepad_DPad_Up) || (!bQuer && Ly > .55f) ? 1 : An(EKeys::Down) || An(EKeys::S) || An(EKeys::Gamepad_DPad_Down) || (!bQuer && Ly < -.55f) ? 2 : An(EKeys::Left) || An(EKeys::A) || An(EKeys::Gamepad_DPad_Left) || (bQuer && Lx < -.55f) ? 3 : An(EKeys::Right) || An(EKeys::D) || An(EKeys::Gamepad_DPad_Right) || (bQuer && Lx > .55f) ? 4 : 0;
	bool bLos = false; if (R != InvRichtung) { InvRichtung = R; InvHalten = .36f; bLos = R != 0; } else if (R && (InvHalten -= D) <= 0) { InvHalten += .10f; bLos = true; }
	if (bLos) { X.bHoch = R == 1; X.bRunter = R == 2; X.bLinks = R == 3; X.bRechts = R == 4; }
	X.bOk = Neu(EKeys::Enter) || Neu(EKeys::Gamepad_FaceButton_Bottom); X.bZurueck = Neu(EKeys::Escape) || Neu(EKeys::BackSpace) || Neu(EKeys::RightMouseButton) || Neu(EKeys::Gamepad_FaceButton_Right); X.bZu = Neu(EKeys::I) || Neu(EKeys::Gamepad_Special_Left) || Neu(EKeys::Gamepad_Special_Right);
	X.bAblegen = Neu(EKeys::X) || Neu(EKeys::Gamepad_FaceButton_Left); X.bBetrachten = Neu(EKeys::F) || Neu(EKeys::Gamepad_FaceButton_Top); X.bSortieren = Neu(EKeys::R) || Neu(EKeys::Gamepad_LeftThumbstick); X.bFiltern = Neu(EKeys::T) || Neu(EKeys::Gamepad_RightThumbstick); X.bWegwerfen = Neu(EKeys::Delete);
	const bool bShift = An(EKeys::LeftShift) || An(EKeys::RightShift); X.Seite = (Neu(EKeys::Tab) ? (bShift ? -1 : 1) : 0) + (Neu(EKeys::Gamepad_RightTrigger) ? 1 : 0) - (Neu(EKeys::Gamepad_LeftTrigger) ? 1 : 0); X.Reiter = (Neu(EKeys::E) || Neu(EKeys::Gamepad_RightShoulder) ? 1 : 0) - (Neu(EKeys::Q) || Neu(EKeys::Gamepad_LeftShoulder) ? 1 : 0);
	X.Rollen = (Neu(EKeys::MouseScrollUp) ? 1 : 0) - (Neu(EKeys::MouseScrollDown) ? 1 : 0) + (FMath::Abs(Ry) > .2f ? Ry * 9 * D : 0); X.bKlick = Neu(EKeys::LeftMouseButton);
	static FVector2D Alt = FVector2D::ZeroVector; const FVector2D Maus = FSlateApplication::Get().GetCursorPos(); X.bMausBewegt = (Maus - Alt).SizeSquared() > 2; Alt = Maus; const bool bPad = P->IsInputKeyDown(EKeys::Gamepad_FaceButton_Bottom) || FMath::Abs(Lx) + FMath::Abs(Ly) > .5f || An(EKeys::Gamepad_DPad_Up) || An(EKeys::Gamepad_DPad_Down) || An(EKeys::Gamepad_DPad_Left) || An(EKeys::Gamepad_DPad_Right) || X.Reiter && !An(EKeys::E) && !An(EKeys::Q); if (bPad) bController = true; else if (X.bMausBewegt || X.bKlick || (R && !bPad)) bController = false;
	return X;
}

/** Selbsttest -WRBot=inventar: geht alle Seiten durch, legt an und ab, vergleicht und fotografiert. */
FWRInventarEingabe AWRKampfmodus::BotInventar(float D)
{
	FWRInventarEingabe X; static float Uhr = 0; static int32 N = 0; Uhr += D; if (Uhr < .8f) return X; Uhr = 0;
	// Je Schritt ein Buchstabe: h r l e Richtungen (hoch, runter, links, rechts), o Ok, z zurueck, s Seite, k Reiter, a ablegen, b betrachten, n ordnen, f filtern, w wegwerfen, c Controllerhinweise, P Bild. Zuletzt isst er ein Aschenkraut
	static const FString Plan = TEXT("P" "eP" "oP" "z" "hrrP" "oPrPoP" "rP" "oPz" "eeeP" "rP" "l" "sP" "rP" "bPz" "kP" "rP" "aPoP" "kkP" "kP" "rP" "nnnP" "nnn" "kP" "bPwwPz" "kP" "kkP" "rPoP" "fPff" "cP" "sP" "rrrP" "s" "P" "skkkkkrrP" "o");
	if (N >= Plan.Len()) return X; const TCHAR c = Plan[N++];
	switch (c)
	{
	case 'h': X.bHoch = true; break; case 'r': X.bRunter = true; break; case 'l': X.bLinks = true; break; case 'e': X.bRechts = true; break; case 'o': X.bOk = true; break; case 'z': X.bZurueck = true; break; case 's': X.Seite = 1; break; case 'k': X.Reiter = 1; break;
	case 'a': X.bAblegen = true; break; case 'b': X.bBetrachten = true; break; case 'n': X.bSortieren = true; break; case 'f': X.bFiltern = true; break; case 'w': X.bWegwerfen = true; break; case 'c': bController = !bController; break;
	case 'P': Foto(TEXT("Inventar")); Protokoll(FString::Printf(TEXT("INVENTAR %02d %s | Leben %.0f/%.0f Ausdauer %.0f Last %.1f/%.1f Schaden %.2f Kosten %.2f Waffe %d Schild %d"), FotoNr - 1, *Inventar->Zustand(), S.Leben, S.LebenMax, AusdauerMax, Wert.Last, Wert.LastMax, Wert.SchadenMal, Wert.KostenMal, Ritter->bWaffe, SchildDa())); break;
	default: break;
	}
	return X;
}
