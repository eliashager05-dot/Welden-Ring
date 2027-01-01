#include "WRSpielstand.h"
#include "HAL/FileManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/Paths.h"

bool UWRSpielstand::bTest = false;
static FString Praefix() { return UWRSpielstand::bTest ? TEXT("Test_") : TEXT("Spielstand_"); }

FString UWRSpielstand::Neu(const FString& Name)
{
	UWRSpielstand* S = Cast<UWRSpielstand>(UGameplayStatics::CreateSaveGameObject(StaticClass()));
	S->Name = Name; S->Inv.Bereite(false, false); S->Erstellt = S->Zuletzt = FDateTime::Now();
	const FString Slot = Praefix() + FGuid::NewGuid().ToString();
	return UGameplayStatics::SaveGameToSlot(S, Slot, 0) ? Slot : FString();
}

UWRSpielstand* UWRSpielstand::Lade(const FString& Slot)
{
	UWRSpielstand* S = Cast<UWRSpielstand>(UGameplayStatics::LoadGameFromSlot(Slot, 0));
	if (S && S->LetztesFeuer > 0) S->Feuer |= 1 << S->LetztesFeuer; // aeltere Spielstaende kennen nur die letzte Rast
	if (S) { S->Inv.Bereite(S->bKrone, S->bGrossschwert); S->Zuletzt = FDateTime::Now(); UGameplayStatics::SaveGameToSlot(S, Slot, 0); }
	return S;
}

TArray<UWRSpielstand::FZeile> UWRSpielstand::Liste()
{
	TArray<FString> Dateien; TArray<FZeile> L;
	IFileManager::Get().FindFiles(Dateien, *(FPaths::ProjectSavedDir() / TEXT("SaveGames") / Praefix() + TEXT("*.sav")), true, false);
	for (const FString& D : Dateien)
	{
		const FString Slot = FPaths::GetBaseFilename(D);
		if (const UWRSpielstand* S = Cast<UWRSpielstand>(UGameplayStatics::LoadGameFromSlot(Slot, 0))) L.Add({ Slot, S->Name, S->Zuletzt });
	}
	L.Sort([](const FZeile& A, const FZeile& B) { return A.Zuletzt > B.Zuletzt; });
	return L;
}

void UWRSpielstand::Loesche(const FString& Slot) { UGameplayStatics::DeleteGameInSlot(Slot, 0); }

UWREinstellungen* UWREinstellungen::Lade()
{
	UWREinstellungen* E = UWRSpielstand::bTest ? nullptr : Cast<UWREinstellungen>(UGameplayStatics::LoadGameFromSlot(TEXT("Einstellungen"), 0));
	return E ? E : Cast<UWREinstellungen>(UGameplayStatics::CreateSaveGameObject(StaticClass()));
}
void UWREinstellungen::Speichere() { if (!UWRSpielstand::bTest) UGameplayStatics::SaveGameToSlot(this, TEXT("Einstellungen"), 0); }
