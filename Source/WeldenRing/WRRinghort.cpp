// Die Leute im Ringhort: Gespraeche, Laden, Schmiede, Aufleveln am Leuchtfeuer, Homeward-Medaillon und der Rabe des Haendlers.
#include "WRKampfmodus.h"
#include "WREffekte.h"
#include "WRFigur.h"
#include "WRSpielstand.h"
#include "WRTon.h"
#include "WRVolk.h"
#include "WRMauerBits.h"
#include "WRWelt.h"
#include "WRAnzeige.h"
#include "GameFramework/PlayerController.h"

namespace
{
	struct FWare { const TCHAR* Id; int32 Preis; }; const FWare Waren[] = { { TEXT("KleineScherbe"), 250 }, { TEXT("Aschenkraut"), 80 }, { TEXT("BlasseTraene"), 120 } };
	constexpr int32 HoechsteStufe = 3; const int32 SchmiedSeelen[HoechsteStufe] = { 200, 400, 700 }, SchmiedScherben[HoechsteStufe] = { 1, 2, 3 }; // je Stufe
	/** Aschenseelen fuer den Aufstieg von dieser Stufe auf die naechste */
	int32 StufenPreis(int32 Stufe) { const int32 n = FMath::Max(0, Stufe - 9); return 400 + 60 * n + 5 * n * n; }
	FVector Vorn(float G) { return FRotator(0, G, 0).Vector(); }
	float Richtung(const FVector& V) { return FMath::RadiansToDegrees(FMath::Atan2(V.Y, V.X)); }
}

// ---------------------------------------------------------------- Menues
void AWRKampfmodus::MenueZeiger(bool b)
{
	APlayerController* P = GetWorld()->GetFirstPlayerController(); if (!P || b == bMenueZeiger) return; bMenueZeiger = b;
	P->SetShowMouseCursor(b && !bController); if (b) P->SetInputMode(FInputModeGameAndUI().SetHideCursorDuringCapture(false)); else { P->SetInputMode(FInputModeGameOnly()); P->FlushPressedKeys(); LeerDruck = 0; }
}
void AWRKampfmodus::MenueAuf(EMenue A, const FString& Titel, const FString& Text, int32 Wahl)
{
	const float U = Menue.Art == A ? Menue.Uhr : 0; Menue.Art = A; Menue.Titel = Titel; Menue.Text = Text; Menue.Zeilen.Reset(); Menue.Wahl = Wahl; Menue.Uhr = U; Hinweis.Reset(); Wunsch = EWunsch::Nichts; MenueZeiger(A != EMenue::Rede);
}
void AWRKampfmodus::MenueZu() { Menue = FMenue(); Reden.Reset(); RedeEnde = nullptr; bRedeFilm = false; MenueZeiger(false); }

void AWRKampfmodus::Rede(const TCHAR* Wer, const FVector& O, TArray<FRede> Z, TFunction<void()> Ende)
{
	Reden = MoveTemp(Z); RedeEnde = Ende; RedeOrt = O; bRedeFilm = true; bZiel = false; S.Gier = Richtung(O - S.P); const FRede R = Reden[0]; Reden.RemoveAt(0); MenueAuf(EMenue::Rede, Wer, R.Text); if (R.Tu) R.Tu();
}

void AWRKampfmodus::MenueSchritt(float D, const FWREingabe& X)
{
	if (APlayerController* P = GetWorld()->GetFirstPlayerController(); P && bMenueZeiger) P->SetShowMouseCursor(!bController);
	Menue.Uhr += D; if (SZ == ESp::Tod || bRegie) { MenueZu(); return; } if (Menue.Uhr < .18f) return;
	if (Menue.Art == EMenue::Rede)
	{
		if (Menue.Uhr < .4f || !(X.bHandeln || X.bOk || X.bKlick || X.bWeg)) return; Ton->Klang(TEXT("Wahl"), .4f);
		if (Reden.Num()) { const FRede R = Reden[0]; Reden.RemoveAt(0); Menue.Text = R.Text; Menue.Uhr = .15f; if (R.Tu) R.Tu(); return; }
		const TFunction<void()> F = RedeEnde; if (F) F(); else MenueZu(); return;
	}
	const int32 N = Menue.Zeilen.Num(), Alt = Menue.Wahl; if (!N) { MenueZu(); return; } const bool bQuer = Menue.Art == EMenue::Frage;
	if (bQuer ? X.bLinks : X.bHoch) Menue.Wahl = (Menue.Wahl + N - 1) % N; if (bQuer ? X.bRechts : X.bRunter) Menue.Wahl = (Menue.Wahl + 1) % N;
	const int32 Maus = Anzeige && !bController && TestOrdner.IsEmpty() ? Anzeige->PunktUnterMaus() : -1; if (Maus >= 0 && Maus < N && (X.bMaus || X.bKlick)) Menue.Wahl = Maus; if (Menue.Wahl != Alt) Ton->Klang(TEXT("Wahl"), .5f);
	if (X.bWeg || X.bPause) { Ton->Klang(TEXT("Ok"), .4f); if (Menue.Art == EMenue::Stufen) FeuerMenue(); else if (Menue.Art == EMenue::Feuer) Aufstehen(); else if (bQuer) { const auto F = Menue.Zeilen.Last().Tu; F(0); } else MenueZu(); return; }
	if (Menue.Art == EMenue::Stufen) { StufenSchritt(X, Maus); return; }
	if (!Menue.Zeilen.IsValidIndex(Menue.Wahl)) return; const FZeile Z = Menue.Zeilen[Menue.Wahl]; const bool bOk = X.bOk || X.bHandeln || (X.bKlick && Maus == Menue.Wahl); if (!bOk || !Z.Tu) return;
	if (!Z.bGeht) { Ton->Klang(TEXT("Block1"), .25f, .7f); return; } if (Menue.Art != EMenue::Laden && Menue.Art != EMenue::Schmiede) Ton->Klang(TEXT("Ok"), .45f); Z.Tu(0);
}

bool AWRKampfmodus::Bezahle(int32 N) { if (Stand->Aschenseelen < N) return false; Stand->Aschenseelen -= N; return true; }
void AWRKampfmodus::FundZeigen(FName Id, int32 Zahl)
{
	const FWRDing* D = WRKatalog::Finde(Id); if (!D) return; Stand->Inv.Gib(Id, Zahl); FundBild = Id; FundName = D->Name; FundTyp = D->Art == EWRArt::Werkstoff ? TEXT("Material zum Schmieden von Waffen") : D->Typ; Fund = Zahl; FundUhr = 0;
	if (D->Art == EWRArt::Verbrauch && Stand->Inv.Wo(Id) == EWRPlatz::Zahl) { const EWRPlatz P = Stand->Inv.PlatzFuer(*D, true); if (P != EWRPlatz::Zahl && Stand->Inv.Auf(P).IsNone()) Stand->Inv.LegeAn(P, Id); } Speichere();
	if (!TestOrdner.IsEmpty()) Protokoll(FString::Printf(TEXT("FUND %s x%d"), *Id.ToString(), Zahl));
}

// ---------------------------------------------------------------- Wer steht in der Naehe
bool AWRKampfmodus::Ringhort()
{
	auto Taste = [this](const TCHAR* X) { return FString(bController ? TEXT("[Y] ") : TEXT("[E] ")) + X; };
	if (FVector::Dist2D(S.P, WR::Maiden) < 265) { Hinweis = Taste(TEXT("Mit der Maiden sprechen")); if (E.bHandeln) RedeMaiden(); return true; }
	if (FVector::Dist2D(S.P, WR::Haendler) < 270) { Hinweis = Taste(TEXT("Mit dem Händler sprechen")); if (E.bHandeln) RedeHaendler(); return true; }
	if (FVector::Dist2D(S.P, WR::Schmiede(395, 0)) < 235) { Hinweis = Taste(TEXT("Mit dem Schmied sprechen")); if (E.bHandeln) RedeSchmied(); return true; }
	return false;
}
void AWRKampfmodus::VolkSchritt(float D)
{
	SchmiedUhr = FMath::Max(0.f, SchmiedUhr - D); const bool bHub = Ort == WR::EOrt::Hub, bMauer = Ort == WR::EOrt::Mauer, bTraum = Ort == WR::EOrt::Traum;
	Volk->bSchmiedHoertZu = bHub && MenueOffen() && RedeOrt.Equals(WR::Schmiede(440, 0), 5) && SchmiedUhr <= 0; Volk->bKoederDa = !(Stand->MauerStand & 128);
	const FVector Schulter = Ritter->Knochen(TEXT("upperarm_l")) + FRotator(0, S.Gier, 0).RotateVector(FVector(-3, 1, 25)); const bool bUnruhig = SZ == ESp::Rolle || SZ == ESp::Haken || SZ == ESp::Sprung || SZ == ESp::Tod || SZ == ESp::Taumel || SZ == ESp::Kritisch || (SZ == ESp::Auf && S.T < 1.4f) || Ablauf == EAblauf::Medaillon || (Ritter->IsHidden() && RedeFilm <= 0);
	Volk->bTraum = bTraum; Volk->Schritt(D, bHub, bMauer, S.P + FVector(0, 0, 160), Schulter, S.Gier, bUnruhig, *Ton, *Fx);
	FeuerBild(D);
	// Beim Sprechen rueckt die Kamera an die Figur heran
	RedeFilm = FMath::FInterpConstantTo(RedeFilm, bRedeFilm && MenueOffen() ? 1 : 0, D, 2.2f); if (RedeFilm > 0 && ((bHub && Ablauf == EAblauf::Hub) || (bTraum && Ablauf == EAblauf::Traum)))
	{
		const FVector Hin = (RedeOrt - S.P).GetSafeNormal2D(), Quer(-Hin.Y, Hin.X, 0); const bool bSitzt = RedeOrt.Equals(WR::Haendler, 5), bStuhl = RedeOrt.Equals(WR::Uhrmacher, 5); const float d = FVector::Dist2D(RedeOrt, S.P); FilmOrt = S.P + Hin * FMath::Max(-10.f, d - 235) + Quer * 78 + FVector(0, 0, bSitzt ? 128 : bStuhl ? 138 : 160); FilmBlick = RedeOrt + Quer * -14 + FVector(0, 0, bSitzt ? 86 : bStuhl ? 108 : 143); Film = FMath::SmoothStep(0.f, 1.f, RedeFilm);
	}
}

/** Am Leuchtfeuer: Ritter und Feuer stehen in der rechten Bildhaelfte, links liegt das Menue */
void AWRKampfmodus::FeuerBild(float D)
{
	const bool bAn = SZ == ESp::Rast && (Menue.Art == EMenue::Feuer || Menue.Art == EMenue::Stufen); FeuerFilm = FMath::FInterpConstantTo(FeuerFilm, bAn ? 1 : 0, D, bAn ? 1.3f : 2.2f); if (FeuerFilm <= 0 || (Ablauf != EAblauf::Hub && Ablauf != EAblauf::Mauer)) return;
	if (bAn) FeuerOrt = S.P + Vorn(S.Gier) * 85; const FVector Vor = Vorn(S.Gier), Mitte = FeuerOrt + FVector(0, 0, 78); FVector Best = Mitte; float Weit = 0;
	for (const float g : { 118.f, -118.f, 70.f, -70.f }) { const FVector Z = Mitte + Vorn(S.Gier + g) * 480 + FVector(0, 0, 42); const float w = Welt->Sicht(Mitte + FVector(0, 0, 40), Z, Ort); if (w > Weit + .12f) { Weit = w; Best = FMath::Lerp(Mitte + FVector(0, 0, 40), Z, w * .95f); } }
	const FVector Hin = (Mitte - Best).GetSafeNormal2D(), Quer(-Hin.Y, Hin.X, 0); FilmOrt = Best; FilmBlick = Mitte - Quer * FVector::Dist2D(Mitte, Best) * .23f; Film = FMath::SmoothStep(0.f, 1.f, FeuerFilm);
}

// ---------------------------------------------------------------- Maiden
void AWRKampfmodus::RedeMaiden()
{
	const TCHAR* W = TEXT("DIE MAIDEN"); if (Stand->bMaiden)
	{
		static const TCHAR* T[] = { TEXT("Eisen friert nicht. Vergiss nur nicht, dass du es tust."), TEXT("Der Händler am Pfeiler dort hinten redet leise. Er hat etwas verloren, das für ihn gesprochen hat."), TEXT("Hinter der Wand schlägt einer Eisen. Er war schon hier, als ich kam."), TEXT("Rauch trägt dich hinaus. Das Medaillon trägt dich heim. Verwechsle die beiden nicht.") };
		Rede(W, WR::Maiden, { { T[RuheReden++ % UE_ARRAY_COUNT(T)], nullptr } }); return;
	}
	auto Arm = [this] { Stand->Inv.bProthese = true; Ritter->SetzeProthese(true); AusruestungAnwenden(); const FVector H = Ritter->Knochen(TEXT("lowerarm_l")); Ton->Klang(TEXT("Aufwerten"), .8f); Ton->Klang(TEXT("Kette1"), .5f, 1.2f); Fx->Glut(H, 16, 34, 110); Fx->Blitz(H, FLinearColor(1, .58f, .22f), 50, .7f); Speichere(); if (!TestOrdner.IsEmpty()) Protokoll(TEXT("MAIDEN Prothese")); };
	auto Med = [this] { Ton->Klang(TEXT("Rast"), .5f, 1.3f); Stand->bMaiden = true; FundZeigen(TEXT("HomewardMedaillon"), 1); if (!TestOrdner.IsEmpty()) Protokoll(TEXT("MAIDEN Medaillon")); };
	TArray<FRede> Z; if (Stand->Inv.bProthese) Z.Add({ TEXT("Du trägst das Eisen schon. Gut. Dann fehlt dir nur noch der Weg zurück."), nullptr });
	else
	{
		Z.Add({ TEXT("Du atmest. Der Drache lässt selten etwas fallen, das noch atmet."), nullptr }); Z.Add({ TEXT("Deine linke Hand liegt noch in der Kathedrale. Halt still."), nullptr });
		Z.Add({ TEXT("So. Eisen, Draht und ein wenig Wille. Er gehorcht dir, sobald du aufhörst, um die alte Hand zu trauern."), Arm });
	}
	Z.Add({ TEXT("Nimm auch das hier, ein Homeward-Medaillon. Halte es fest, und es bringt dich hierher. Oder an das Leuchtfeuer, an dem du zuletzt gerastet hast."), Med }); Z.Add({ TEXT("Der Stein dort drüben führt auf die Hohe Mauer. Er wird dir jetzt antworten."), nullptr }); Rede(W, WR::Maiden, MoveTemp(Z));
}

// ---------------------------------------------------------------- Haendler und Rabe
void AWRKampfmodus::RedeHaendler()
{
	const TCHAR* W = TEXT("DER HÄNDLER"); const bool bRabe = Stand->Rabe == 1;
	auto Heim = [this] { Stand->Rabe = 2; Stand->Haendler = 2; Volk->RabeFliegt(ERabe::Stange); Volk->Ruf(*Ton); Speichere(); if (!TestOrdner.IsEmpty()) Protokoll(TEXT("HAENDLER Rabe zurueck")); };
	if (Stand->Haendler == 2) { static const TCHAR* T[] = { TEXT("Er war heute schon zweimal fort. Sieh dir an, was er mitgebracht hat."), TEXT("Die Kollegen lassen grüßen. Die Preise sind trotzdem meine."), TEXT("Such dir etwas aus. Anfassen kostet nichts.") }; Rede(W, WR::Haendler, { { T[RuheReden++ % UE_ARRAY_COUNT(T)], nullptr } }, [this] { LadenAuf(); }); return; }
	if (bRabe)
	{
		TArray<FRede> Z; if (Stand->Haendler == 0) Z.Add({ TEXT("Fremder, ich habe nichts zu verkaufen. Seit mein Rabe fort ist, hört mich keiner mehr dr… Warte. Dreh dich um."), nullptr }); else Z.Add({ TEXT("Halt. Beweg dich nicht. Auf deiner Schulter."), nullptr });
		Z.Add({ TEXT("Da bist du ja, du undankbares Stück Nacht. Komm her."), Heim }); Z.Add({ TEXT("Du ahnst nicht, was du mir da zurückbringst. Er spricht mit den anderen Händlern, und sie sprechen durch ihn mit mir."), nullptr }); Z.Add({ TEXT("Ein erstes Bündel hat er schon am Bein. Kleine Scherben, Kraut, ein paar Tränen. Der Schmied nebenan wird sich freuen."), nullptr }); Rede(W, WR::Haendler, MoveTemp(Z), [this] { LadenAuf(); }); return;
	}
	if (Stand->Haendler == 1) { static const TCHAR* T[] = { TEXT("Noch nichts? Er ist scheu geworden da oben. Mit leeren Händen kommt ihm keiner nahe."), TEXT("Er sitzt gern dort, wo die Toten in den Ästen hängen. Schlechte Angewohnheit."), TEXT("Horch einfach. Er konnte noch nie den Schnabel halten.") }; Rede(W, WR::Haendler, { { T[RuheReden++ % UE_ARRAY_COUNT(T)], nullptr } }); return; }
	auto Frage = [this]
	{
		MenueAuf(EMenue::Frage, TEXT("DER HÄNDLER"), TEXT("Er flog zur Hohen Mauer und kam nicht zurück. Würdest du nach ihm suchen?")); FZeile Ja, Nein; Ja.Text = TEXT("Ich halte die Augen offen."); Nein.Text = TEXT("Such ihn selbst.");
		Ja.Tu = [this](int32) { Stand->Haendler = 1; Speichere(); if (!TestOrdner.IsEmpty()) Protokoll(TEXT("HAENDLER Auftrag angenommen")); Rede(TEXT("DER HÄNDLER"), WR::Haendler, { { TEXT("Mehr verlange ich nicht. Er ist schwarz, laut und beleidigt. Du wirst ihn hören, bevor du ihn siehst."), nullptr } }); };
		Nein.Tu = [this](int32) { Stand->Haendler = 3; Speichere(); Rede(TEXT("DER HÄNDLER"), WR::Haendler, { { TEXT("Mit diesen Knien? Nun gut. Ich sitze hier, falls du es dir anders überlegst."), nullptr } }); }; Menue.Zeilen = { Ja, Nein };
	};
	if (Stand->Haendler == 3) Rede(W, WR::Haendler, { { TEXT("Du schon wieder. Mein Rabe ist noch immer fort, und mein Teppich noch immer leer."), nullptr } }, Frage);
	else Rede(W, WR::Haendler, { { TEXT("Spar dir den Blick, Ritter. Ich bin Händler, aber ich habe nichts zu verkaufen."), nullptr }, { TEXT("Was ich brauche, kommt von meinen Kollegen, weit verstreut. Mein Rabe trug unsere Worte hin und her. Ohne ihn erfährt keiner, dass ich noch lebe."), nullptr } }, Frage);
}
void AWRKampfmodus::LadenAuf(int32 Wahl)
{
	MenueAuf(EMenue::Laden, TEXT("DER HÄNDLER"), TEXT("Was der Rabe gebracht hat."), Wahl); int32 i = 0;
	for (const FWare& V : Waren) if (const FWRDing* D = WRKatalog::Finde(V.Id))
	{
		FZeile Z; Z.Text = D->Name; Z.Bild = V.Id; Z.Wert = FString::Printf(TEXT("%d Seelen"), V.Preis); Z.bGeht = Stand->Aschenseelen >= V.Preis && Stand->Inv.Zahl(V.Id) < D->Hoechstens; Z.Info = FString::Printf(TEXT("%s Im Gepäck: %d."), D->Wirkung, Stand->Inv.Zahl(V.Id)); const int32 Nr = i++;
		Z.Tu = [this, V, Nr](int32) { if (!Bezahle(V.Preis)) return; Stand->Inv.Gib(V.Id); Ton->Klang(TEXT("Handel"), .8f); Speichere(); if (!TestOrdner.IsEmpty()) Protokoll(FString::Printf(TEXT("GEKAUFT %s, Seelen %d"), V.Id, Stand->Aschenseelen)); LadenAuf(Nr); }; Menue.Zeilen.Add(Z);
	}
	FZeile Z; Z.Text = TEXT("Gehen"); Z.Tu = [this](int32) { MenueZu(); }; Menue.Zeilen.Add(Z);
}
/** Der Koeder wirkt nur in der Naehe des Raben und wird nur dann verbraucht */
bool AWRKampfmodus::KoederWirkt()
{
	if (Ort != WR::EOrt::Mauer || Stand->Rabe != 0 || FVector::Dist2D(S.P, WR::RabeWild) > 520 || FMath::Abs(S.P.Z - WR::RabeWild.Z) > 500) { Meldung = TEXT("Nichts rührt sich. Hier hat keiner Hunger."); MeldungUhr = 0; return false; }
	Stand->Rabe = 1; Volk->RabeFliegt(ERabe::Schulter); Volk->Ruf(*Ton); Meldung = TEXT("Der Rabe frisst dir aus der Hand und bleibt auf deiner Schulter sitzen."); MeldungUhr = 0; if (!TestOrdner.IsEmpty()) Protokoll(TEXT("RABE auf der Schulter")); return true;
}

// ---------------------------------------------------------------- Schmied
void AWRKampfmodus::RedeSchmied()
{
	const TCHAR* W = TEXT("DER SCHMIED"); const FVector O = WR::Schmiede(440, 0); TArray<FRede> Z;
	if (!Stand->bSchmied) { Z.Add({ TEXT("Moment. Kaltes Eisen verzeiht, heißes nicht."), nullptr }); Z.Add({ TEXT("Kleine Scherben und ein paar Seelen, dann schlage ich dir jede Klinge bis auf drei Stufen nach oben. Für mehr reicht dieses Feuer nicht."), [this] { Stand->bSchmied = true; Speichere(); } }); }
	else { static const TCHAR* T[] = { TEXT("Leg sie auf den Amboss. Und tritt aus dem Funkenflug."), TEXT("Diese Kerbe war letztes Mal noch nicht da."), TEXT("Zeig her. Was hat sie getötet?") }; Z.Add({ T[RuheReden++ % UE_ARRAY_COUNT(T)], nullptr }); }
	Rede(W, O, MoveTemp(Z), [this] { Schmiede(); });
}
void AWRKampfmodus::Schmiede(int32 Wahl)
{
	const FName Stein = TEXT("KleineScherbe"); FWRInventar& I = Stand->Inv; MenueAuf(EMenue::Schmiede, TEXT("DER SCHMIED"), FString::Printf(TEXT("Kleine Scherben im Gepäck: %d"), I.Zahl(Stein)), Wahl); int32 Nr = 0;
	for (const FWRDing& D : WRKatalog::Alle()) if (D.Art == EWRArt::Waffe && I.Finde(D.Id))
	{
		const int32 St = I.StufeVon(D.Id); FZeile Z; Z.Text = FString(D.Name) + (St ? FString::Printf(TEXT(" +%d"), St) : FString()); Z.Bild = D.Id; const int32 n = Nr++; const FName Id = D.Id;
		if (St >= HoechsteStufe) { Z.Wert = TEXT("ausgereizt"); Z.bGeht = false; Z.Info = TEXT("Mehr gibt dieses Feuer nicht her."); }
		else
		{
			const int32 P = SchmiedSeelen[St], Steine = SchmiedScherben[St]; Z.bGeht = Stand->Aschenseelen >= P && I.Zahl(Stein) >= Steine; Z.Wert = FString::Printf(TEXT("%d × Scherbe, %d Seelen"), Steine, P); Z.Info = FString::Printf(TEXT("Auf +%d. Angriff %.0f auf %.0f."), St + 1, I.Angriff(D, St), I.Angriff(D, St + 1)); if (I.Zahl(Stein) < Steine) Z.Info += TEXT(" Dafür fehlen dir Kleine Scherben."); else if (Stand->Aschenseelen < P) Z.Info += TEXT(" Dafür fehlen dir Aschenseelen.");
			Z.Tu = [this, Id, P, Steine, n, Stein](int32) { if (Stand->Inv.Zahl(Stein) < Steine || !Bezahle(P)) return; Stand->Inv.Nimm(Stein, Steine); Stand->Inv.Verbessere(Id); AusruestungAnwenden(); Speichere(); const FVector A = WR::Schmiede(360, 0, 95); Ton->Klang(TEXT("Aufwerten"), .9f); Fx->Funken(A, FVector(0, 0, 1), 34, true, .98f); Fx->Glut(A, 24, 26, 160); SchmiedUhr = 3.2f; Volk->Haemmere(); if (!TestOrdner.IsEmpty()) Protokoll(FString::Printf(TEXT("GESCHMIEDET %s +%d, Seelen %d, Schaden %.3f"), *Id.ToString(), Stand->Inv.StufeVon(Id), Stand->Aschenseelen, Wert.SchadenMal)); Schmiede(n); };
		}
		Menue.Zeilen.Add(Z);
	}
	FZeile Z; Z.Text = TEXT("Gehen"); Z.Tu = [this](int32) { MenueZu(); }; Menue.Zeilen.Add(Z);
}

// ---------------------------------------------------------------- Leuchtfeuer
void AWRKampfmodus::Aufstehen() { MenueZu(); if (SZ == ESp::Rast) { SZ = ESp::Auf; Spiele(S, EAkt::R_Aufstehen, 1.4f, .2f); } }
void AWRKampfmodus::FeuerMenue(int32 Wahl)
{
	MenueAuf(EMenue::Feuer, TEXT("Leuchtfeuer"), FString(), Wahl); for (int32& P : StufenPlan) P = 0; const int32 St = Stand->Inv.Werte().Stufe; FZeile A, B;
	A.Text = TEXT("Aufleveln"); A.Info = FString::Printf(TEXT("Stufe %d. Die nächste kostet %d Seelen."), St, StufenPreis(St)); A.Tu = [this](int32) { Stufen(); }; B.Text = TEXT("Aufstehen"); B.Info = TEXT("Leben und Flaschen sind erneuert."); B.Tu = [this](int32) { Aufstehen(); }; Menue.Zeilen = { A, B };
}
/** Links und rechts legen fest, auf welche Stufe jedes Attribut soll. Erst Enter oder X bezahlt, und zwar von jeder Zeile aus. */
void AWRKampfmodus::Stufen(int32 Wahl)
{
	FAufstieg& A = Aufstieg; A = FAufstieg(); FWRInventar Mit = Stand->Inv; for (int32 i = 0; i < 7; ++i) { Mit.Attribute[i] += StufenPlan[i]; A.Neu += StufenPlan[i]; } A.Jetzt = Stand->Inv.Werte(); A.Dann = Mit.Werte();
	for (int32 i = 0; i < A.Neu; ++i) A.Preis += StufenPreis(A.Jetzt.Stufe + i); A.Naechst = StufenPreis(A.Jetzt.Stufe + A.Neu); A.bReicht = Stand->Aschenseelen >= A.Preis + A.Naechst; MenueAuf(EMenue::Stufen, TEXT("Aufleveln"), FString(), Wahl);
	static const TCHAR* Wozu[7] = { TEXT("Mehr Leben."), TEXT("Mehr Ausdauer und Traglast."), TEXT("Schwere Waffen treffen härter."), TEXT("Leichte Klingen treffen härter."), TEXT("Mehr Mana."), TEXT("Stärkt Wunder. Noch spricht keines zu dir."), TEXT("Stärkt Verborgenes. Noch zeigt es sich nicht.") };
	for (int32 i = 0; i < 7; ++i) { FZeile Z; Z.Text = WRKatalog::AttributName(EWRAttribut(i)); Z.bGeht = A.bReicht || StufenPlan[i] > 0; Z.Info = Wozu[i]; Menue.Zeilen.Add(Z); }
	FZeile B; B.Text = TEXT("Bestätigen"); B.bGeht = A.Neu > 0; B.Info = A.Neu ? FString::Printf(TEXT("%d Seelen für %d %s."), A.Preis, A.Neu, A.Neu == 1 ? TEXT("Stufe") : TEXT("Stufen")) : FString(TEXT("Wähle zuerst, was du steigern willst.")); Menue.Zeilen.Add(B);
}
void AWRKampfmodus::Plane(int32 i, int32 R)
{
	if (i < 0 || i > 6) return; if (R > 0 ? !Aufstieg.bReicht : StufenPlan[i] <= 0) { Ton->Klang(TEXT("Block1"), .22f, .7f); if (R > 0) Menue.Text = TEXT("Dafür fehlen dir Seelen."); return; }
	StufenPlan[i] += R > 0 ? 1 : -1; Ton->Klang(TEXT("Wahl"), .6f, R > 0 ? 1.15f : .9f); Stufen(i);
}
void AWRKampfmodus::StufenFest()
{
	const int32 Neu = Aufstieg.Neu; if (!Neu || !Bezahle(Aufstieg.Preis)) { Ton->Klang(TEXT("Block1"), .25f, .7f); Menue.Text = Aufstieg.bReicht ? TEXT("Wähle zuerst mit links und rechts, was du steigern willst.") : TEXT("Dafür fehlen dir Seelen."); return; }
	for (int32 i = 0; i < 7; ++i) { Stand->Inv.Attribute[i] += StufenPlan[i]; StufenPlan[i] = 0; } AusruestungAnwenden(true); Speichere(); Ton->Klang(TEXT("Aufwerten"), .7f, .8f); Fx->Glut(S.P + FVector(0, 0, 90), 40, 50, 170); Fx->Blitz(S.P + FVector(0, 0, 130), FLinearColor(1, .6f, .24f), 60, .9f);
	if (!TestOrdner.IsEmpty()) Protokoll(FString::Printf(TEXT("STUFE %d, Leben %.0f, Seelen %d"), Wert.Stufe, S.LebenMax, Stand->Aschenseelen)); const int32 Zeile = FMath::Min(Menue.Wahl, 6); Stufen(Zeile); Menue.Text = FString::Printf(TEXT("Du bist jetzt Stufe %d."), Wert.Stufe);
}
/** Flaechen fuer die Maus: 0 bis 6 Attribute, 7 Bestaetigen, danach je Attribut ein Pfeil zurueck und einer vor */
void AWRKampfmodus::StufenSchritt(const FWREingabe& X, int32 Maus)
{
	if (Maus >= 8 && Maus < 22 && (X.bMaus || X.bKlick)) Menue.Wahl = (Maus - 8) / 2; const int32 W = Menue.Wahl;
	if (X.bKlick && Maus >= 8) { Plane((Maus - 8) / 2, Maus % 2 ? 1 : -1); return; } if (X.bLinks || X.bRechts || X.Rad) { Plane(W, X.bRechts || X.Rad > 0 ? 1 : -1); return; }
	if (X.bOk || X.bFest || (X.bKlick && Maus == 7)) StufenFest();
}

// ---------------------------------------------------------------- Homeward-Medaillon
bool AWRKampfmodus::Ruhig() const { if (Ort == WR::EOrt::Mauer) for (const FGegner& G : Gegner) if (G.Lebt() && G.bWach && FVector::Dist(G.K.P, S.P) < 1500) return false; return true; }
void AWRKampfmodus::Medaillon()
{
	auto Sag = [this](const TCHAR* T) { Meldung = T; MeldungUhr = 0; }; if (Ablauf != EAblauf::Hub && Ablauf != EAblauf::Mauer && (Ablauf != EAblauf::Traum || !(Stand->MauerStand & M_GEWAND))) { Sag(TEXT("Das Medaillon bleibt kalt.")); return; } if (!Ruhig()) { Sag(TEXT("Solange Feinde nahe sind, bleibt das Medaillon stumm.")); return; }
	static const TCHAR* Name[5] = { TEXT(""), TEXT("Ringhort"), TEXT("Hohe Mauer, Aussichtsplattform"), TEXT("Hohe Mauer, unterer Wehrgang"), TEXT("Vor dem Astralen Glockenturm") }; const int32 L = FMath::Clamp(Stand->LetztesFeuer, 0, 4); MenueAuf(EMenue::Medaillon, TEXT("HOMEWARD-MEDAILLON"), TEXT("Es wird warm in deiner Hand. Wohin soll es dich tragen?")); FZeile A, B, C;
	A.Text = TEXT("Zum Ringhort"); A.bGeht = Ort != WR::EOrt::Hub; A.Info = A.bGeht ? TEXT("Zurück in die Halle.") : TEXT("Dort bist du schon."); A.Tu = [this](int32) { MedZiel = 0; MenueZu(); SZ = ESp::Film; Spiele(S, EAkt::R_Rast, 1, .3f); Gehe(EAblauf::Medaillon); };
	B.Text = TEXT("Zum letzten Leuchtfeuer"); B.Wert = L ? Name[L] : TEXT("keines"); B.bGeht = L > 0; B.Info = L ? TEXT("Dorthin, wo du zuletzt gerastet hast. Besiegte Feinde stehen wieder auf.") : TEXT("Du hast noch an keinem Leuchtfeuer gerastet."); if (L == 1) B.Info = TEXT("Dorthin, wo du zuletzt gerastet hast."); B.Tu = [this, L](int32) { MedZiel = L; MenueZu(); SZ = ESp::Film; Spiele(S, EAkt::R_Rast, 1, .3f); Gehe(EAblauf::Medaillon); }; C.Text = TEXT("Hierbleiben"); C.Tu = [this](int32) { MenueZu(); }; Menue.Zeilen = { A, B, C }; if (!A.bGeht) Menue.Wahl = L ? 1 : 2;
}
// ---------------------------------------------------------------- Ringsteine: Reise zu jedem entzuendeten Leuchtfeuer
int32 AWRKampfmodus::RingsteinNah() const
{
	for (int32 i = 0; i < UE_ARRAY_COUNT(WR::Ringsteine); ++i) { const WR::FRingstein& Q = WR::Ringsteine[i]; if (FVector::Dist2D(S.P, Q.Ort()) < Q.Radius() + 185 && FMath::Abs(S.P.Z - Q.z) < 150) return i; } return -1;
}
void AWRKampfmodus::Erinnerung() { MenueZu(); Ton->Klang(TEXT("Nebel"), .9f); NeuerVersuch(true); Versuche = FMath::Max(Versuche, 1); }
void AWRKampfmodus::RingsteinMenue(int32 Nr)
{
	static const struct { const TCHAR *Name, *Wo, *Info; } Ziele[] = { { TEXT("Halle des Ringhorts"), TEXT("Ringhort"), TEXT("An das Feuer in dieser Halle.") }, { TEXT("Aussichtsplattform"), TEXT("Hohe Mauer"), TEXT("Besiegte Feinde stehen wieder auf.") }, { TEXT("Unterer Wehrgang"), TEXT("Hohe Mauer"), TEXT("Besiegte Feinde stehen wieder auf.") }, { TEXT("Vor dem Astralen Glockenturm"), TEXT("Hohe Mauer"), TEXT("Besiegte Feinde stehen wieder auf.") }, { TEXT("Gruft der Vergessenen"), TEXT("Erinnerung"), TEXT("Dort hast du noch beide Hände, und hinter dem Nebel wartet Vladek.") } };
	MenueAuf(EMenue::Medaillon, TEXT("RINGSTEIN"), Stand->Feuer ? TEXT("Der Stein kennt jedes Feuer, an dem du gerastet hast.") : TEXT("Der Stein sucht ein Feuer, das dich kennt. Raste zuerst an einem Leuchtfeuer.")); S.Gier = Richtung(WR::Ringsteine[Nr].Ort() - S.P);
	if (Nr == WR::SteinVladek) { FZeile Z; Z.Text = TEXT("Erneut vor Vladek treten"); Z.Wert = TEXT("Erinnerung"); Z.Info = TEXT("Der Kampf in der Kathedrale, noch mit beiden Händen."); Z.Tu = [this](int32) { Erinnerung(); }; Menue.Zeilen.Add(Z); }
	for (int32 i = 0; i < UE_ARRAY_COUNT(Ziele); ++i) if (Stand->Feuer & (1 << (i + 1))) { FZeile Z; Z.Text = Ziele[i].Name; Z.Wert = Ziele[i].Wo; Z.Info = Ziele[i].Info; Z.Tu = [this, i](int32) { MedZiel = i + 1; MenueZu(); SZ = ESp::Film; Spiele(S, EAkt::R_Rast, 1, .3f); Gehe(EAblauf::Medaillon); }; Menue.Zeilen.Add(Z); }
	{ FZeile Z; Z.Text = TEXT("Kampfprobe: die mondverlassene Bestie"); Z.Wert = TEXT("Testarena"); Z.Info = TEXT("Vorläufiger Ort, um den neuen Boss auszuprobieren."); Z.Tu = [this](int32) { MedZiel = ArenaZiel; MenueZu(); SZ = ESp::Film; Spiele(S, EAkt::R_Rast, 1, .3f); Gehe(EAblauf::Medaillon); }; Menue.Zeilen.Add(Z); }
	FZeile Z; Z.Text = TEXT("Hierbleiben"); Z.Tu = [this](int32) { MenueZu(); }; Menue.Zeilen.Add(Z);
}
/** Er kniet, Glut steigt auf, das Bild versinkt; danach uebernimmt das Ladebild der Reise */
void AWRKampfmodus::MedaillonSchritt(float D)
{
	const float T = AblaufUhr; auto Bei = [&](float X) { return T - D < X && T >= X; }; if (Bei(.1f) || T <= D) { bZiel = false; Ton->Klang(TEXT("Rast"), .8f, .8f); } if (Bei(1.3f)) { Ton->Klang(TEXT("Nebel"), .7f, .9f); Fx->Blitz(S.P + FVector(0, 0, 90), FLinearColor(1, .62f, .26f), 90, 1.2f); }
	if (FMath::FRand() < D * 60) Fx->Glut(S.P + FVector(0, 0, 40), FMath::Lerp(30.f, 95.f, FMath::Min(T / 2.4f, 1.f)), 2, 190); FilmOrt = S.P + Vorn(S.Gier + 128 + T * 9) * 330 + FVector(0, 0, 135); FilmBlick = S.P + FVector(0, 0, 82); { const FVector Brust = S.P + FVector(0, 0, 135); FilmOrt = FMath::Lerp(Brust, FilmOrt, Welt->Sicht(Brust, FilmOrt, Ort) * .94f); } Film = FMath::SmoothStep(0.f, .9f, T); Schwarz = FMath::SmoothStep(1.7f, 2.6f, T); if (T < 2.7f) return;
	if (!TestOrdner.IsEmpty()) Protokoll(FString::Printf(TEXT("MEDAILLON Ziel %d"), MedZiel)); Film = 0; if (MedZiel == 1 && Ort == WR::EOrt::Hub) { HubBeginn(true); return; }
	if (MedZiel == 5) { NeuerVersuch(false); Versuche = FMath::Max(Versuche, 1); S.P = S.Vorher = WR::Altar + FVector(-70, 160, 0); S.Gier = S.GierVorher = KGier = Richtung(WR::Altar - S.P); KFokus = S.P + FVector(0, 0, 148); return; } // die Gruft gibt es nur noch als Erinnerung
	if (MedZiel == ArenaZiel && Ort == WR::EOrt::Mauer) { OsricOrt(); return; } if (MedZiel >= 2 && Ort == WR::EOrt::Mauer) { bArena = false; MauerRast = MedZiel - 2; MauerWieder(); return; } ReiseSchritt = 0; ReiseZiel = MedZiel; bHeimreise = MedZiel < 2; Ton->Musik(3, 2); Gehe(EAblauf::Reise);
}
