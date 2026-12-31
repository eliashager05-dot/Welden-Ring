#include "WRZierrat.h"
#include "Engine/Texture2D.h"

namespace
{
	const FLinearColor Bronze(.43f, .305f, .150f), Nacht(.008f, .008f, .011f);

	float Stufe(float A, float B, float X) { return FMath::SmoothStep(A, B, X); }
	float Rausch(int32 X, int32 Y) { uint32 K = uint32(X) * 1597334677u ^ uint32(Y) * 3812015801u; K = (K ^ (K >> 15)) * 2246822519u; K ^= K >> 13; return float(K & 0xffffff) / 16777215.f; }
	float Weichrausch(FVector2f P)
	{
		const int32 X = FMath::FloorToInt(P.X), Y = FMath::FloorToInt(P.Y); FVector2f F(P.X - X, P.Y - Y); F = F * F * (FVector2f(3, 3) - F * 2);
		return FMath::Lerp(FMath::Lerp(Rausch(X, Y), Rausch(X + 1, Y), F.X), FMath::Lerp(Rausch(X, Y + 1), Rausch(X + 1, Y + 1), F.X), F.Y);
	}

	/** Ein Bildpunkt, auf den Schichten gelegt werden. Abstaende: innen negativ, in Masseinheiten. */
	struct FPunkt
	{
		FVector2f P; float Px; FLinearColor C = FLinearColor(0, 0, 0, 0); // C vormultipliziert
		void Lege(FLinearColor F, float A) { A = FMath::Clamp(A, 0.f, 1.f); C = FLinearColor(F.R * A + C.R * (1 - A), F.G * A + C.G * (1 - A), F.B * A + C.B * (1 - A), A + C.A * (1 - A)); }
		float Deckung(float D) const { return FMath::Clamp(.5f - D * Px, 0.f, 1.f); }
		/** Runder Metallsteg entlang der Linie D = 0. N zeigt dorthin, wo D waechst; das Licht kommt von oben links. */
		void Steg(float D, FVector2f N, float Halb, float A = 1, FLinearColor F = Bronze)
		{
			Lege(Nacht, Deckung(FMath::Abs(D) - Halb - 1.3f) * .92f * A);
			const float T = FMath::Clamp(D / Halb, -1.f, 1.f), L = FVector2f::DotProduct(N, FVector2f(-.55f, -.83f)) * T, Alt = .74f + .52f * Weichrausch(P * .16f) * Weichrausch(P * .55f + FVector2f(9, 4));
			const float Licht = (.50f + .62f * FMath::Max(L, 0.f) - .34f * FMath::Max(-L, 0.f) + .42f * FMath::Pow(1 - FMath::Abs(T), 3)) * Alt;
			Lege(F * (Licht * 1.25f), Deckung(FMath::Abs(D) - Halb) * A);
		}
		/** Kleine geschliffene Raute */
		void Niet(FVector2f M, float Rx, float Ry, FLinearColor F = Bronze)
		{
			const FVector2f Q = P - M; const float D = (FMath::Abs(Q.X) / Rx + FMath::Abs(Q.Y) / Ry - 1) * FMath::Min(Rx, Ry) * .75f; Lege(Nacht, Deckung(D - 1.5f) * .95f);
			const float Licht = (Q.Y < 0 ? 1.05f : .52f) * (Q.X < 0 ? 1.12f : .80f); Lege(F * Licht, Deckung(D));
		}
		/** Rinne eines Balkens samt Rahmen und Endstueck */
		void Leiste(float X, float Y, float B, float Dick, float Ansatz)
		{
			const FVector2f M(X + (B - Ansatz) / 2, Y + Dick / 2), Q = P - M, Halb((B + Ansatz) / 2, Dick / 2); const FVector2f U(FMath::Abs(Q.X) - Halb.X, FMath::Abs(Q.Y) - Halb.Y);
			const float D = FMath::Max(U.X, U.Y); if (D > 14) return;
			Lege(FLinearColor::Black, .42f * (1 - Stufe(0, 9, D)));
			if (D < 0) { const float V = (P.Y - Y) / Dick; Lege(FMath::Lerp(FLinearColor(.004f, .004f, .005f), FLinearColor(.030f, .027f, .025f), V), .86f * Deckung(D)); }
			const FVector2f N = U.X > U.Y ? FVector2f(FMath::Sign(Q.X), 0) : FVector2f(0, FMath::Sign(Q.Y)); Steg(D - 1.7f, N, 1.35f);
			Niet(FVector2f(X + B + 4.5f, Y + Dick / 2), 6.5f, Dick / 2 + 5.5f);
		}
	};

	UTexture2D* Male(FSlateBrush& Pinsel, float B, float Dick, float Px, TFunctionRef<void(FPunkt&)> Tu)
	{
		const int32 W = FMath::Max(1, FMath::RoundToInt(B * Px)), Z = FMath::Max(1, FMath::RoundToInt(Dick * Px)); TArray<FColor> Farben; Farben.SetNumUninitialized(W * Z);
		for (int32 y = 0; y < Z; ++y) for (int32 x = 0; x < W; ++x)
		{
			FPunkt P; P.P = FVector2f((x + .5f) * B / W, (y + .5f) * Dick / Z); P.Px = Px; Tu(P);
			const float A = P.C.A; FLinearColor F = A > .0005f ? FLinearColor(P.C.R / A, P.C.G / A, P.C.B / A, A) : FLinearColor(0, 0, 0, 0); Farben[y * W + x] = F.GetClamped().ToFColor(true);
		}
		UTexture2D* T = UTexture2D::CreateTransient(W, Z, PF_B8G8R8A8); if (!T) return nullptr;
		T->SRGB = true; T->Filter = TF_Bilinear; T->AddressX = T->AddressY = TA_Clamp; T->NeverStream = true; T->LODGroup = TEXTUREGROUP_UI;
		FTexture2DMipMap& Mip = T->GetPlatformData()->Mips[0]; FMemory::Memcpy(Mip.BulkData.Lock(LOCK_READ_WRITE), Farben.GetData(), Farben.Num() * sizeof(FColor)); Mip.BulkData.Unlock(); T->UpdateResource();
		Pinsel.SetResourceObject(T); Pinsel.ImageSize = FVector2D(W, Z); Pinsel.DrawAs = ESlateBrushDrawType::Image; return T;
	}

	/** Wappen: ein geschweisster Ring, dessen Naht glimmt, davor ein Schwert mit der Spitze nach unten */
	void Wappen(FPunkt& P, FVector2f M)
	{
		const FVector2f Q = P.P - M; const float R = Q.Size(); if (R > 52) return; const FVector2f N = R > .01f ? Q / R : FVector2f(0, 1);
		P.Lege(FLinearColor::Black, .5f * (1 - Stufe(38, 50, R))); P.Lege(FMath::Lerp(FLinearColor(.040f, .036f, .034f), Nacht, Stufe(4, 34, R)), P.Deckung(R - 38) * .97f);
		P.Steg(R - 36, N, 3.4f); P.Steg(R - 23, N, 2.3f, 1, FLinearColor(.30f, .31f, .34f));
		// Naht oben rechts durch beide Ringe
		const FVector2f Na(.62f, -.785f); const float Laengs = FVector2f::DotProduct(Q, Na), Quer = Q.X * Na.Y - Q.Y * Na.X + 1.5f * FMath::Sin(Laengs * .9f) + .8f * FMath::Sin(Laengs * 2.3f);
		if (Laengs > 18 && Laengs < 41) { const float G = FMath::Min(Stufe(18, 22, Laengs), 1 - Stufe(37, 41, Laengs)); P.Lege(FLinearColor(.75f, .16f, .02f), G * .75f * FMath::Exp(-Quer * Quer / 14)); P.Lege(FLinearColor(1, .62f, .22f), G * P.Deckung(FMath::Abs(Quer) - 1.1f)); }
		// Schwert
		const FLinearColor Eisen(.56f, .58f, .62f); const float Breit = FMath::Lerp(3.3f, 2.3f, FMath::Clamp((Q.Y + 12) / 34, 0.f, 1.f)), Spitz = Q.Y > 22 ? Breit * (1 - (Q.Y - 22) / 9) : Breit, Klinge = FMath::Max3(FMath::Abs(Q.X) - Spitz, -12 - Q.Y, Q.Y - 31);
		P.Lege(Nacht, P.Deckung(Klinge - 1.8f)); P.Lege(Eisen * (Q.X < 0 ? 1.05f : .46f), P.Deckung(Klinge));
		const float Heft = FMath::Max(FMath::Abs(Q.X) - 1.7f, FMath::Abs(Q.Y + 19) - 7); P.Lege(Nacht, P.Deckung(Heft - 1.4f)); P.Lege(FLinearColor(.16f, .075f, .035f), P.Deckung(Heft));
		const float Pk = FMath::Max(FMath::Abs(Q.X) - 11, FMath::Abs(Q.Y + 12 - Q.X * Q.X * .018f) - 1.7f); P.Lege(Nacht, P.Deckung(Pk - 1.4f)); P.Lege(Bronze * 1.45f, P.Deckung(Pk)); P.Niet(M + FVector2f(0, -28), 4, 4);
	}

	void Kreuz_(FPunkt& P)
	{
		using namespace WRMass; const FVector2f Q = P.P - FVector2f(KreuzBild / 2, KreuzBild / 2); constexpr float W = .70710678f; const FVector2f AU(W, W), AV(W, -W); const float U = FVector2f::DotProduct(Q, AU), V = FVector2f::DotProduct(Q, AV), G = KreuzR * W;
		auto Tafel = [&](FVector2f M, float Halb, float Steg)
		{
			const FVector2f q = Q - M; const float u = FVector2f::DotProduct(q, AU), v = FVector2f::DotProduct(q, AV), D = FMath::Max(FMath::Abs(u), FMath::Abs(v)) - Halb; if (D > 20) return;
			P.Lege(FLinearColor::Black, .50f * (1 - Stufe(-2, 14, D)));
			if (D < 0) { const float Mitte = FMath::Exp(-q.SizeSquared() / (Halb * Halb * .55f)), K = .8f + .4f * Weichrausch(P.P * .21f) * Weichrausch(P.P * .8f); P.Lege(FMath::Lerp(FLinearColor(.006f, .006f, .008f), FLinearColor(.034f, .031f, .030f), Mitte) * K, .84f * P.Deckung(D)); }
			P.Steg(D + Steg, FMath::Abs(u) > FMath::Abs(v) ? AU * FMath::Sign(u) : AV * FMath::Sign(v), Steg);
		};
		Tafel(FVector2f(TasteX, TasteY), TasteR * W, 1.4f);
		// vier Felder
		const float Aussen = FMath::Max(FMath::Abs(U), FMath::Abs(V)) - G;
		if (Aussen < 20) P.Lege(FLinearColor::Black, .55f * (1 - Stufe(-2, 16, Aussen)));
		if (Aussen < 0)
		{
			const FVector2f q(FMath::Abs(U) - G / 2, FMath::Abs(V) - G / 2); const float Mitte = FMath::Exp(-q.SizeSquared() / 1250), K = .75f + .5f * Weichrausch(P.P * .13f) * Weichrausch(P.P * .7f), Rand = G / 2 - FMath::Max(FMath::Abs(q.X), FMath::Abs(q.Y));
			P.Lege(FMath::Lerp(FLinearColor(.005f, .005f, .007f), FLinearColor(.042f, .039f, .038f), Mitte) * K, .84f * P.Deckung(Aussen));
			P.Lege(Bronze * .7f, .42f * P.Deckung(FMath::Abs(Rand - 8.5f) - .5f)); // feine Ritzlinie innen
			// Der Quersteg wird zu den Ecken hin duenner
			const float Lang = FMath::Max(FMath::Abs(U), FMath::Abs(V)) / G; const bool bU = FMath::Abs(U) < FMath::Abs(V); P.Steg(bU ? U : V, bU ? AU : AV, FMath::Lerp(1.9f, 1.3f, Lang));
		}
		if (Aussen < 8) P.Steg(Aussen + 2, FMath::Abs(U) > FMath::Abs(V) ? AU * FMath::Sign(U) : AV * FMath::Sign(V), 2);
		const FVector2f M(KreuzBild / 2, KreuzBild / 2); for (const FVector2f& R : { FVector2f(0, -1), FVector2f(1, 0), FVector2f(0, 1), FVector2f(-1, 0) }) P.Niet(M + R * (KreuzR - 2), R.X != 0 ? 11 : 6, R.X != 0 ? 6 : 11);
		for (const FVector2f& R : { FVector2f(-.5f, -.5f), FVector2f(.5f, -.5f), FVector2f(.5f, .5f), FVector2f(-.5f, .5f) }) P.Niet(M + R * KreuzR, 5, 5);
		// Mitte: kleiner Ring mit Glut
		const float R = Q.Size(); if (R < 20) { P.Lege(Nacht, P.Deckung(R - 12)); P.Steg(R - 9.5f, R > .01f ? Q / R : FVector2f(0, 1), 2.4f); P.Lege(FLinearColor(.62f, .13f, .02f), .9f * FMath::Exp(-R * R / 12)); P.Lege(FLinearColor(1, .56f, .20f), P.Deckung(R - 1.7f)); }
	}
}

void FWRZierrat::Fuer(float Px)
{
	Px = FMath::Clamp(Px, .3f, 4.f); if (FMath::Abs(Px - Stand) < .002f) return; Stand = Px; using namespace WRMass;
	Halter[0].Reset(Male(Werte, WerteB, WerteH, Px, [](FPunkt& P)
	{
		P.Leiste(Leben.X, Leben.Y, LebenB, Leben.H, 24); P.Leiste(Mana.X, Mana.Y, ManaB, Mana.H, 24); P.Leiste(Ausdauer.X, Ausdauer.Y, AusdauerB, Ausdauer.H, 24); Wappen(P, FVector2f(54, 59));
	}));
	Halter[1].Reset(Male(Kreuz, KreuzBild, KreuzBild, Px, Kreuz_));
	// Zeichen in leeren Feldern: ein eingeritzter vierstrahliger Stern im Ring
	Halter[2].Reset(Male(Leer, 60, 60, Px, [](FPunkt& P)
	{
		const FVector2f Q = P.P - FVector2f(30, 30), A(FMath::Abs(Q.X), FMath::Abs(Q.Y)); const float Stern = (FMath::Sqrt(A.X) + FMath::Sqrt(A.Y) - FMath::Sqrt(24.f)) * 2.2f, R = Q.Size();
		P.Lege(FLinearColor::White, P.Deckung(FMath::Abs(R - 13) - .7f) * .8f); P.Lege(FLinearColor::White, P.Deckung(Stern)); 
	}));
	// Fuellung der Balken: gewoelbt, oben ein Glanz, unten dunkel. Die Farbe kommt beim Zeichnen dazu.
	Halter[3].Reset(Male(Fuellung, 4, 32, 1, [](FPunkt& P)
	{
		const float V = P.P.Y / 32; const float G = .34f + .50f * FMath::Exp(-FMath::Square((V - .26f) / .20f)) + .16f * FMath::Exp(-FMath::Square((V - .90f) / .10f)) - .12f * Stufe(.5f, .8f, V); P.Lege(FLinearColor(G, G, G), 1);
	}));
	Halter[4].Reset(Male(Koenig, KoenigB + 2 * KoenigRand, KoenigH + 2 * KoenigRand, Px, [](FPunkt& P)
	{
		P.Leiste(KoenigRand, KoenigRand, KoenigB, KoenigH, 0); P.Niet(FVector2f(KoenigRand - 4.5f, KoenigRand + KoenigH / 2), 6.5f, KoenigH / 2 + 5.5f);
		for (const float Y : { KoenigRand - 2.f, KoenigRand + KoenigH + 2 }) P.Niet(FVector2f(KoenigRand + KoenigB / 2, Y), 8, 4); // Haelfte: dort beginnt die zweite Phase
	}));
}
