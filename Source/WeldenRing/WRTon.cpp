#include "WRTon.h"
#include "Components/AudioComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundWave.h"

AWRTon::AWRTon() { PrimaryActorTick.bCanEverTick = false; RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Wurzel")); }
USoundWave* AWRTon::Hole(const TCHAR* N)
{
	if (const TObjectPtr<USoundWave>* W = Alle.Find(N)) return *W;
	USoundWave* W = LoadObject<USoundWave>(nullptr, *FString::Printf(TEXT("/Game/WR/Welt/Ton/S_%s.S_%s"), N, N)); if (!W) UE_LOG(LogTemp, Error, TEXT("WR Klang fehlt: %s"), N);
	Alle.Add(N, W); return W;
}
void AWRTon::Baue()
{
	for (const TCHAR* N : { TEXT("Schritt1"), TEXT("Schritt2"), TEXT("Schritt3"), TEXT("Schritt4"), TEXT("SchrittK1"), TEXT("SchrittK2"), TEXT("SchrittK3"), TEXT("Schwung1"), TEXT("Schwung2"), TEXT("Schwung3"), TEXT("SchwungK1"), TEXT("SchwungK2"), TEXT("Treffer1"), TEXT("Treffer2"), TEXT("Treffer3"), TEXT("Block1"), TEXT("Block2"), TEXT("Parade"), TEXT("Bruch"), TEXT("Kritisch"), TEXT("Hieb1"), TEXT("Hieb2"), TEXT("Hieb3"), TEXT("Hieb4"), TEXT("Wucht1"), TEXT("Wucht2"), TEXT("Wucht3"), TEXT("HiebTief"), TEXT("Rolle"), TEXT("Trank"), TEXT("Boden"), TEXT("Explosion"), TEXT("Feuerwelle"), TEXT("Erwachen"), TEXT("Knurren1"), TEXT("Knurren2"), TEXT("Knurren3"), TEXT("Koenigstod"), TEXT("Erloschen"), TEXT("Nebel"), TEXT("Tor"), TEXT("Rast"), TEXT("Wahl"), TEXT("Ok"), TEXT("Funken"), TEXT("Zerfall"), TEXT("Sieg"), TEXT("Amboss1"), TEXT("Amboss2"), TEXT("Amboss3"), TEXT("Amboss4"), TEXT("AmbossLeicht1"), TEXT("AmbossLeicht2"), TEXT("Zischen1"), TEXT("Zischen2"), TEXT("Balg"), TEXT("Kraehen1"), TEXT("Kraehen2"), TEXT("Kraehen3"), TEXT("Fluegel"), TEXT("Aufwerten"), TEXT("Handel"), TEXT("Dash"), TEXT("Schatten1"), TEXT("Schatten2"), TEXT("Fluestern"), TEXT("Klingen"), TEXT("SeilWurf"), TEXT("HakenGreift"), TEXT("Seilflug"), TEXT("Uhrwerk"), TEXT("Glocke") }) Hole(N);
	for (const TCHAR* N : { TEXT("L_Wind"), TEXT("L_Feuer"), TEXT("L_Dunkelfeuer") }) Schleife(N, false);
}
AWRTon::FSchleife& AWRTon::Schleife(const TCHAR* N, bool bM)
{
	if (FSchleife* S = Schleifen.Find(N)) return *S;
	USoundWave* W = Hole(N); if (W) W->bLooping = true;
	UAudioComponent* C = W ? UGameplayStatics::CreateSound2D(this, W, 1, 1, 0, nullptr, false, false) : nullptr; if (C) { C->bIsUISound = true; C->SetVolumeMultiplier(.0001f); C->Play(); }
	return Schleifen.Add(N, { C, 0, 0, 1, bM });
}
void AWRTon::Klang(const TCHAR* N, float L, float H, const FVector* O)
{
	USoundWave* W = Hole(N); if (!W) return;
	if (O) { const float d = FVector::Dist(*O, Kamera); L *= FMath::Clamp(520.f / FMath::Max(d, 320.f), 0.f, 1.2f) * (d > 6000 ? 0 : 1); }
	if (L * KlangLaut > .004f) UGameplayStatics::PlaySound2D(this, W, L * KlangLaut, H * FMath::FRandRange(.95f, 1.05f));
}
void AWRTon::Eins(const TCHAR* N, int32 Z, float L, const FVector* O) { Klang(*FString::Printf(TEXT("%s%d"), N, FMath::RandRange(1, Z)), L, 1, O); }
void AWRTon::Musik(int32 S, float D, bool bWeiter)
{
	if (S == Jetzt) return; Jetzt = S; if (S == 5 && !bWeiter) GwenLief = 0; static const TCHAR* N[] = { TEXT("L_Gruft"), TEXT("L_Musik1"), TEXT("L_Musik2"), nullptr, nullptr, TEXT("L_Gwen") }; // 3 Stille, 4 Sieg, 5 Lady Gwen
	for (int32 i = 0; i < UE_ARRAY_COUNT(N); ++i)
	{
		if (!N[i]) continue; if (i != S && !Schleifen.Contains(N[i])) continue;
		FSchleife& L = Schleife(N[i], true); const bool bAn = i == S; if (bAn && L.Ist < .02f && L.C) { USoundWave* W = Hole(N[i]); L.C->Stop(); L.C->Play(i == 5 && W ? FMath::Fmod(GwenLief, FMath::Max(W->Duration, 1.f)) : 0); } L.Soll = bAn ? (i ? .85f : .6f) : 0; L.Tempo = 1 / FMath::Max(D, .05f);
	}
	if (S == 4) if (USoundWave* W = Hole(TEXT("Sieg"))) UGameplayStatics::PlaySound2D(this, W, MusikLaut);
}
FString AWRTon::MusikStand() const { const FSchleife* G = Schleifen.Find(TEXT("L_Gwen")); return FString::Printf(TEXT("MUSIK Stueck %d, Gwen spielt %d, Pegel %.2f, Stelle %.1f s"), Jetzt, G && G->C && G->C->IsPlaying(), G ? G->Ist : 0.f, GwenLief); }
float AWRTon::Stimme(const TCHAR* N, float L)
{
	USoundWave* W = Hole(N); if (!W) return 0; StimmeAus(.05f);
	Sprecher = UGameplayStatics::SpawnSound2D(this, W, FMath::Max(.0001f, L * KlangLaut)); return SprechRest = W->Duration;
}
void AWRTon::StimmeAus(float D) { if (Sprecher && Sprecher->IsPlaying()) Sprecher->FadeOut(D, 0); Sprecher = nullptr; SprechRest = 0; }
void AWRTon::StimmePause(bool b) { if (Sprecher) Sprecher->SetPaused(b); }
void AWRTon::Stopp(float D) { StimmeAus(D); for (auto& P : Schleifen) if (P.Value.C) P.Value.C->FadeOut(D, 0); }
void AWRTon::Schritt(float D, const FVector& Ohr, const FVector& R, const TArray<FVector>& Feuer)
{
	SprechRest = FMath::Max(0.f, SprechRest - D); Zurueck = FMath::FInterpTo(Zurueck, SprechRest > .4f ? .45f : 1.f, D, 5);
	Kamera = Ohr; Uhr += D; if (Jetzt == 5) GwenLief += D; float F = 0; for (const FVector& O : Feuer) F = FMath::Max(F, 1 - float(FVector::Dist(O, Ohr)) / 900);
	Schleife(TEXT("L_Feuer"), false).Soll = FMath::Max(F, 0.f) * .55f; Schleife(TEXT("L_Wind"), false).Soll = .42f * Wind; Schleife(TEXT("L_Dunkelfeuer"), false).Soll = Dunkelfeuer * .6f;
	for (auto& P : Schleifen) { FSchleife& S = P.Value; S.Ist = FMath::FInterpConstantTo(S.Ist, S.Soll, D, S.Tempo); if (S.C) S.C->SetVolumeMultiplier(FMath::Max(.0001f, S.Ist * (S.bMusik ? MusikLaut * Zurueck : KlangLaut))); }
	if ((Tropfen -= D) < 0) { Tropfen = FMath::FRandRange(1.5f, 6.f); Eins(TEXT("Tropfen"), 3, FMath::FRandRange(.08f, .3f)); }
	if ((Donner -= D) < 0) { Donner = FMath::FRandRange(18.f, 45.f); Eins(TEXT("Donner"), 2, FMath::FRandRange(.25f, .5f)); }
	if ((Kette -= D) < 0) { Kette = FMath::FRandRange(8.f, 22.f); Eins(TEXT("Kette"), 2, FMath::FRandRange(.08f, .2f)); }
}
