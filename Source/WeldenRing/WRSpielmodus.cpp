#include "WRSpielmodus.h"
#include "WRLade.h"
#include "WRMenue.h"
#include "WRSpielstand.h"
#include "Components/AudioComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Texture2D.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/App.h"
#include "HAL/FileManager.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Sound/SoundWave.h"
#include "UnrealClient.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogWR, Log, All);
static constexpr float Ueberblendung = 6; // Sekunden, in denen das Stueck am Ende in seinen Anfang uebergeht

AWRSpielmodus::AWRSpielmodus()
{
	PrimaryActorTick.bCanEverTick = true;
	DefaultPawnClass = nullptr;
	static ConstructorHelpers::FObjectFinder<UTexture2D> B(TEXT("/Game/WR/Menue/T_BronStudios")), T(TEXT("/Game/WR/Menue/T_TitanGames"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> M(TEXT("/Game/WR/Menue/M_Menue"));
	static ConstructorHelpers::FObjectFinder<USoundWave> S(TEXT("/Game/WR/Menue/S_Menuemusik"));
	Bron = B.Object; Titan = T.Object; MenueMaterial = M.Object; Musik = S.Object;
}

void AWRSpielmodus::BeginPlay()
{
	Super::BeginPlay();
	UWRSpielstand::bTest = FParse::Value(FCommandLine::Get(), TEXT("WRTest="), TestOrdner);
	Einstellungen = UWREinstellungen::Lade();
	if (!TestOrdner.IsEmpty()) { FApp::SetUnfocusedVolumeMultiplier(1); Einstellungen->Musik = .03f; }
	if (!MenueMaterial) { UE_LOG(LogWR, Error, TEXT("M_Menue fehlt: Werkzeuge\\importieren.bat ausfuehren")); return; }
	Bild = UMaterialInstanceDynamic::Create(MenueMaterial, this);

	APlayerController* P = GetWorld()->GetFirstPlayerController();
	UGameViewportClient* V = GetWorld()->GetGameViewport();
	if (!P || !V) return;
	V->bDisableWorldRendering = true; // noch gibt es keine Spielwelt, das Menue deckt alles ab
	bOhneVorspann = UGameplayStatics::HasOption(OptionsString, TEXT("Menue"));
	Menue = SNew(SWRMenue).Modus(this);
	V->AddViewportWidgetContent(Menue.ToSharedRef(), 10);
	P->SetShowMouseCursor(true);
	P->SetInputMode(FInputModeUIOnly().SetWidgetToFocus(Menue));
}

void AWRSpielmodus::EndPlay(const EEndPlayReason::Type Grund)
{
	if (UGameViewportClient* V = GetWorld()->GetGameViewport(); V && Menue) { V->RemoveViewportWidgetContent(Menue.ToSharedRef()); V->bDisableWorldRendering = false; }
	Menue.Reset();
	Super::EndPlay(Grund);
}

void AWRSpielmodus::Stueck(float Einblenden)
{
	TonAlt = Ton;
	if (TonAlt) TonAlt->FadeOut(Ueberblendung, 0);
	Ton = UGameplayStatics::CreateSound2D(this, Musik, 1, 1, 0, nullptr, false, true);
	TonStart = FPlatformTime::Seconds();
	if (!Ton) return;
	Ton->bIsUISound = true;
	Ton->SetVolumeMultiplier(FMath::Max(Einstellungen->Musik, .0001f));
	if (!TestOrdner.IsEmpty()) Ton->OnAudioSingleEnvelopeValueNative.AddWeakLambda(this, [this](const UAudioComponent*, const USoundWave*, const float W) { Huellkurve = FMath::Max(Huellkurve, W); });
	Ton->FadeIn(Einblenden, 1);
}

void AWRSpielmodus::MusikAn() { if (bMusik || !Musik) return; bMusik = true; Ton = nullptr; Stueck(2.5f); }
void AWRSpielmodus::MusikAus(float Sekunden)
{
	bMusik = false;
	for (UAudioComponent* T : { Ton.Get(), TonAlt.Get() }) if (T) T->FadeOut(Sekunden, 0);
}
void AWRSpielmodus::SetzeMusik(float Wert)
{
	Einstellungen->Musik = Wert;
	for (UAudioComponent* T : { Ton.Get(), TonAlt.Get() }) if (T) T->SetVolumeMultiplier(FMath::Max(Wert, .0001f)); // nie ganz 0, sonst haelt Unreal das Stueck an
}

void AWRSpielmodus::Starte(const FString& Slot)
{
	if (!TestOrdner.IsEmpty() && !FParse::Param(FCommandLine::Get(), TEXT("WRWeiter"))) return; // der Menuetest bleibt im Menue
	StartSlot = Slot; StartUhr = Slot.IsEmpty() ? -1 : 0; // leer: Start abbrechen
}

void AWRSpielmodus::Tick(float D)
{
	Super::Tick(D);
	if (StartUhr >= 0 && (StartUhr += D) > 1.8f) { StartUhr = -1; FWRLadezeichen::Kartenwechsel(); UGameplayStatics::OpenLevel(this, TEXT("/Engine/Maps/Entry"), true, FString::Printf(TEXT("game=/Script/WeldenRing.WRKampfmodus?Slot=%s"), *StartSlot)); return; }
	if (bMusik && Musik && FPlatformTime::Seconds() - TonStart > Musik->Duration - Ueberblendung) Stueck(Ueberblendung);
	if (!TestOrdner.IsEmpty() && Menue) { TestUhr += FMath::Min(D, .1f); Testschritt(); } // dieselbe Uhr wie im Menue
}

/** -WRTest=Ordner: spielt eine feste Folge echter Tastendruecke ab, macht Bilder und beendet das Spiel. */
void AWRSpielmodus::Testschritt()
{
	struct FSchritt { float Zeit; const TCHAR* Was; const TCHAR* Wert; };
	static const FSchritt S[] = {
		{ 2.2f, TEXT("foto"), TEXT("01_bron") }, { 6.4f, TEXT("foto"), TEXT("02_titan") }, { 10.5f, TEXT("foto"), TEXT("03_nebel_kommt") },
		{ 14, TEXT("foto"), TEXT("04_menue") }, { 22, TEXT("foto"), TEXT("05_menue_spaeter") }, { 22.2f, TEXT("stueckende"), TEXT("") }, { 22.3f, TEXT("ton"), TEXT("") },
		{ 22.4f, TEXT("taste"), TEXT("Down") }, { 22.6f, TEXT("taste"), TEXT("Enter") }, { 23.6f, TEXT("foto"), TEXT("06_laden_leer") }, { 23.8f, TEXT("taste"), TEXT("Escape") },
		{ 24, TEXT("taste"), TEXT("Up") }, { 24.2f, TEXT("taste"), TEXT("Enter") }, { 24.6f, TEXT("text"), TEXT("Sir Schweißnaht") }, { 25.4f, TEXT("foto"), TEXT("07_neu") },
		{ 25.6f, TEXT("taste"), TEXT("Enter") }, { 28.6f, TEXT("foto"), TEXT("08_spiel") }, { 28.8f, TEXT("taste"), TEXT("Escape") },
		{ 31, TEXT("taste"), TEXT("Down") }, { 31.2f, TEXT("taste"), TEXT("Enter") }, { 32.2f, TEXT("foto"), TEXT("09_laden") }, { 32.4f, TEXT("taste"), TEXT("Delete") }, { 33, TEXT("foto"), TEXT("10_loeschen") },
		{ 33.2f, TEXT("taste"), TEXT("Up") }, { 33.4f, TEXT("taste"), TEXT("Enter") }, { 33.8f, TEXT("staende"), TEXT("0") }, { 34, TEXT("taste"), TEXT("Escape") },
		{ 34.2f, TEXT("taste"), TEXT("Gamepad_DPad_Down") }, { 34.4f, TEXT("taste"), TEXT("Gamepad_FaceButton_Bottom") }, { 34.6f, TEXT("taste"), TEXT("Right") }, { 35.4f, TEXT("foto"), TEXT("11_einstellungen") }, { 35.6f, TEXT("ton"), TEXT("") }, { 35.8f, TEXT("taste"), TEXT("Escape") },
		{ 36, TEXT("taste"), TEXT("Down") }, { 36.2f, TEXT("taste"), TEXT("Enter") }, { 37, TEXT("foto"), TEXT("12_beenden") }, { 37.2f, TEXT("taste"), TEXT("Up") }, { 37.4f, TEXT("taste"), TEXT("Enter") }, { 42, TEXT("haengt"), TEXT("") } };
	if (TestNr >= UE_ARRAY_COUNT(S) || TestUhr < S[TestNr].Zeit) return;
	const FSchritt& Z = S[TestNr++]; const FString Was = Z.Was; FSlateApplication& A = FSlateApplication::Get();
	if (Was == TEXT("foto")) FScreenshotRequest::RequestScreenshot(TestOrdner / Z.Wert + TEXT(".png"), true, false);
	else if (Was == TEXT("taste")) { const FKeyEvent E(FKey(Z.Wert), FModifierKeysState(), 0, false, 0, 0); A.ProcessKeyDownEvent(E); A.ProcessKeyUpEvent(E); }
	else if (Was == TEXT("text")) for (const TCHAR* C = Z.Wert; *C; ++C) A.ProcessKeyCharEvent(FCharacterEvent(*C, FModifierKeysState(), 0, false));
	else if (Was == TEXT("stueckende")) TonStart -= Musik->Duration; // Ueberblendung sofort ausloesen
	FString M = FString::Printf(TEXT("WRT %.1f %s %s | Seite %s | Staende %d | Musik an=%d spielt=%d blendet=%d Pegel=%.4f fps=%.0f"), Z.Zeit, Z.Was, Z.Wert, *Menue->Seitenname(), UWRSpielstand::Liste().Num(), bMusik, Ton && Ton->IsPlaying(), TonAlt && TonAlt->IsPlaying(), Huellkurve, 1 / FMath::Max(FApp::GetDeltaTime(), .0001));
	UE_LOG(LogWR, Display, TEXT("%s"), *M);
	FFileHelper::SaveStringToFile(M + LINE_TERMINATOR, *(TestOrdner / TEXT("protokoll.txt")), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM, &IFileManager::Get(), FILEWRITE_Append);
	Huellkurve = 0;
	if (Was == TEXT("haengt")) FPlatformMisc::RequestExit(true);
}
