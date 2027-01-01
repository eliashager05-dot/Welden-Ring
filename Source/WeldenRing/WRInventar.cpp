#include "WRInventar.h"

namespace
{
	const int32 Start[7] = { 14, 12, 14, 12, 9, 9, 7 }; // Attribute eines neuen Ritters

	FWRDing Neu(const TCHAR* Id, const TCHAR* Name, EWRArt Art, const TCHAR* Typ, float Gewicht, const TCHAR* Text)
	{
		FWRDing D; D.Id = Id; D.Name = Name; D.Art = Art; D.Typ = Typ; D.Gewicht = Gewicht; D.Text = Text; if (Art == EWRArt::Verbrauch || Art == EWRArt::Werkstoff) D.Hoechstens = 99; return D;
	}
	TArray<FWRDing> Baue()
	{
		TArray<FWRDing> L;
		auto Vier = [](FWRVier& V, float A, float B, float C, float D) { V.W[0] = A; V.W[1] = B; V.W[2] = C; V.W[3] = D; };
		// ---- Waffen ----
		{
			FWRDing D = Neu(TEXT("Ritterschwert"), TEXT("Ritterschwert"), EWRArt::Waffe, TEXT("Gerades Schwert"), 5.5f, TEXT("Schlichte Klinge der Torwache. Wer sie empfing, schwor, das Tor nicht zu verlassen, solange der König lebt.\n\nDer König lebt noch immer."));
			Vier(D.Angriff, 84, 0, 0, 0); D.Kritisch = 100; Vier(D.Schutz, 45, 30, 30, 30); D.Standkraft = 30; D.Bedarf[0] = 10; D.Bedarf[1] = 10; D.Skala[0] = 'C'; D.Skala[1] = 'C'; D.Netz = TEXT("Schwert_frei"); L.Add(D);
		}
		{
			FWRDing D = Neu(TEXT("GrossschwertDesEidlosen"), TEXT("Großschwert des Eidlosen"), EWRArt::Waffe, TEXT("Großschwert, zweihändig"), 19, TEXT("Vladeks Klinge, von innen gerissen und nie erkaltet.\n\nDer Schmied weigerte sich, sie zu härten. Ein Schwur, sagte er, müsse brechen können. Man warf ihn in dieselbe Glut."));
			Vier(D.Angriff, 112, 0, 18, 0); D.Kritisch = 100; Vier(D.Schutz, 62, 35, 48, 32); D.Standkraft = 44; D.Bedarf[0] = 14; D.Bedarf[1] = 10; D.Skala[0] = 'B'; D.Skala[1] = 'D'; D.bZweihand = true; D.Netz = TEXT("Grossschwert_frei"); D.Aufwand = 1.45f; L.Add(D);
		}
		// ---- Schild ----
		{
			FWRDing D = Neu(TEXT("Ritterschild"), TEXT("Ritterschild"), EWRArt::Schild, TEXT("Mittlerer Schild"), 5, TEXT("Dreieckiger Eisenschild mit einem Ring, der sich nicht schließt.\n\nDie Lücke zeigt nach unten. Dort, hieß es, falle hinaus, was man nicht halten darf."));
			Vier(D.Angriff, 38, 0, 0, 0); D.Kritisch = 100; Vier(D.Schutz, 95, 50, 65, 45); D.Standkraft = 52; D.Bedarf[0] = 10; D.Skala[0] = 'D'; L.Add(D);
		}
		// ---- Ruestung ----
		auto Ruest = [&](const TCHAR* Id, const TCHAR* Name, const TCHAR* Typ, EWRPlatz P, float G, float A, float B, float C, float E, const TCHAR* T) { FWRDing D = Neu(Id, Name, EWRArt::Ruestung, Typ, G, T); D.Koerper = P; Vier(D.Schutz, A, B, C, E); L.Add(D); };
		Ruest(TEXT("Ritterhelm"), TEXT("Helm der Torwache"), TEXT("Kopfschutz"), EWRPlatz::Kopf, 4.2f, 5.0f, 3.2f, 3.6f, 2.4f, TEXT("Schmaler Sehschlitz, durchbohrtes Kinn, ein Busch aus gefärbtem Rosshaar.\n\nDie Wache trug Rot, damit der König im Nebel sah, wo seine Treuen fielen."));
		Ruest(TEXT("Ritterbrust"), TEXT("Harnisch der Torwache"), TEXT("Brustschutz"), EWRPlatz::Brust, 11.6f, 12.5f, 8.4f, 9.6f, 6.2f, TEXT("Getriebener Stahl über Leder, am Gürtel Platz für drei Flaschen.\n\nDie Risse über dem Herzen stammen nicht aus dem Kampf. Sie kamen in der Nacht, als der Eid brach."));
		Ruest(TEXT("Ritterhandschuhe"), TEXT("Handschuhe der Torwache"), TEXT("Handschutz"), EWRPlatz::Haende, 3.4f, 3.4f, 2.2f, 2.6f, 1.6f, TEXT("Fingerglieder aus Eisen, innen mit Leder gefüttert.\n\nEin Paar. Meist wird nur noch der rechte gebraucht."));
		Ruest(TEXT("Ritterbeine"), TEXT("Beinschienen der Torwache"), TEXT("Beinschutz"), EWRPlatz::Beine, 6.9f, 7.2f, 4.6f, 5.4f, 3.5f, TEXT("Schienen mit Kniebuckeln, an den Knien blank gerieben.\n\nNicht vom Marschieren. Vom Beten."));
		Ruest(TEXT("Stundenhaube"), TEXT("Stundenhaube"), TEXT("Kopfschutz"), EWRPlatz::Kopf, 1.2f, 2.4f, 4.4f, 3.0f, 4.0f, TEXT("Nachtblaue Kapuze mit silbernem Saum, am Hals von Leinen gehalten.\n\nWer sie aufsetzt, hört das eigene Blut. Im Garten war es lange das Einzige, was noch schlug."));
		Ruest(TEXT("Stundengewand"), TEXT("Stundengewand"), TEXT("Brustschutz"), EWRPlatz::Brust, 4.8f, 7.0f, 11.2f, 8.0f, 9.8f, TEXT("Gewickelte Robe, die Schärpe schließt eine kleine Sonnenuhr aus Silber.\n\nIhr Schatten wandert nicht. Der Uhrmacher sagt, sie gehe trotzdem zweimal am Tag richtig."));
		Ruest(TEXT("Stundenbinden"), TEXT("Stundenbinden"), TEXT("Handschutz"), EWRPlatz::Haende, 1.0f, 1.8f, 2.9f, 2.1f, 2.6f, TEXT("Leinenbinden, zwölfmal um den Arm gelegt, darüber eine silberne Stulpe.\n\nMan wickelt sie im Uhrzeigersinn. Keiner weiß mehr, was sonst geschieht."));
		Ruest(TEXT("Stundenstiefel"), TEXT("Stundenstiefel"), TEXT("Beinschutz"), EWRPlatz::Beine, 2.4f, 4.0f, 6.2f, 4.5f, 5.6f, TEXT("Weiche Stiefel mit gekreuzten Bändern.\n\nSie machen auf Stein kein Geräusch. Ihr voriger Träger wollte die Zeit nicht wecken."));
		// ---- Talismane ----
		auto Tal = [&](const TCHAR* Id, const TCHAR* Name, float G, const TCHAR* W, const TCHAR* T, TFunctionRef<void(FWRDing&)> F) { FWRDing D = Neu(Id, Name, EWRArt::Talisman, TEXT("Talisman"), G, T); D.Wirkung = W; F(D); L.Add(D); };
		Tal(TEXT("BandDerWaechterin"), TEXT("Band der Wächterin"), .6f, TEXT("Erhöht das maximale Leben um 6 %."), TEXT("Zwei Goldfäden, umeinander gedreht, darin ein Tropfen Rubin.\n\nSie band es jedem um, der die Halle verließ. Zurückgebracht hat es noch keiner."), [](FWRDing& D) { D.LebenMal = 1.06f; });
		Tal(TEXT("Drachenzahn"), TEXT("Milchzahn des Drachen"), .8f, TEXT("Erhöht die maximale Ausdauer um 15."), TEXT("Ein kleiner Zahn, in Gold gefasst, an einer Schnur aus Sehnen.\n\nDrachen verlieren nur einen in ihrem Leben. Sie vergessen nie, wem er gehört."), [](FWRDing& D) { D.AusdauerPlus = 15; });
		Tal(TEXT("SiegelDerAsche"), TEXT("Siegel der Asche"), .9f, TEXT("Erhöht den eigenen Schaden um 5 %."), TEXT("Sonnenscheibe, deren Mitte noch glimmt.\n\nWer sie ans Ohr hält, hört ein Feuer, das vor langer Zeit gelöscht wurde."), [](FWRDing& D) { D.SchadenMal = 1.05f; });
		Tal(TEXT("RingDesTraegers"), TEXT("Ring des Trägers"), 1.1f, TEXT("Erhöht die Traglast um 12."), TEXT("Schwerer Eisenring, mit neun Nägeln beschlagen.\n\nEiner für jeden Toten, den der Träger aus der Gruft hinaufschleppte. Für den zehnten war kein Platz."), [](FWRDing& D) { D.LastPlus = 12; });
		// ---- Verbrauch ----
		auto Ver = [&](const TCHAR* Id, const TCHAR* Name, const TCHAR* Typ, const TCHAR* W, const TCHAR* Da, const TCHAR* T) { FWRDing D = Neu(Id, Name, EWRArt::Verbrauch, Typ, 0, T); D.Wirkung = W; D.Dauer = Da; L.Add(D); };
		Ver(TEXT("Flasche"), TEXT("Glutflasche"), TEXT("Wiederauffüllbar"), TEXT("Stellt 450 Leben wieder her. Füllt sich an jedem Leuchtfeuer."), TEXT("Sofort"), TEXT("Bauchiges Glas in einem Käfig aus Golddraht.\n\nDie Glut darin nährt sich von dem, der trinkt. Sie gibt ihm Leben und nimmt ihm etwas, das er erst später vermisst."));
		Ver(TEXT("BlasseTraene"), TEXT("Blasse Träne"), TEXT("Trank"), TEXT("Stellt 60 Mana wieder her."), TEXT("Sofort"), TEXT("Kaltes Wasser aus dem Becken im Ringhort.\n\nEs spiegelt niemanden, der hineinsieht. Nur die Halle, wie sie einmal war."));
		Ver(TEXT("Aschenkraut"), TEXT("Aschenkraut"), TEXT("Kraut"), TEXT("Ausdauer erholt sich um 40 % schneller."), TEXT("45 Sekunden"), TEXT("Graues Farnkraut, das nur auf Brandstätten wächst.\n\nZerkaut schmeckt es nach Rauch. Die Wache nahm es vor langen Nächten und schwieg danach über ihre Träume."));
		Ver(TEXT("Seelensplitter"), TEXT("Seelensplitter"), TEXT("Seele"), TEXT("Zerbricht in 200 Aschenseelen."), TEXT("Sofort"), TEXT("Was von einem Namenlosen übrig blieb, zu blauem Kristall erstarrt.\n\nManchmal beschlägt er von innen."));
		auto Wichtig = [&](const TCHAR* Id, const TCHAR* Name, const TCHAR* W, const TCHAR* T) { FWRDing D = Neu(Id, Name, EWRArt::Verbrauch, TEXT("Wichtiger Gegenstand"), 0, T); D.Wirkung = W; D.Dauer = TEXT("Sofort"); D.Hoechstens = 1; D.bWichtig = true; L.Add(D); };
		Wichtig(TEXT("HomewardMedaillon"), TEXT("Homeward-Medaillon"), TEXT("Bringt dich zum Ringhort oder zum Leuchtfeuer deiner letzten Rast. Verbraucht sich nicht."), TEXT("Eine Münze ohne Prägung, warm wie eine Hand.\n\nDie Maiden trug sie für jemanden, der nicht zurückkam. Sie hat aufgehört, seinen Namen zu sagen."));
		Wichtig(TEXT("Vogelkoeder"), TEXT("Vogelköder"), TEXT("Lockt an, was Flügel hat und Hunger leidet."), TEXT("Getrocknete Beeren und ein Streifen Fleisch, mit Rosshaar zusammengebunden.\n\nJemand hat ihn sorgfältig neben die Asche gelegt. Er wusste wohl, dass hier einer aufwachen würde."));
		// ---- Werkstoffe ----
		{ FWRDing D = Neu(TEXT("KleineScherbe"), TEXT("Kleine Scherbe"), EWRArt::Werkstoff, TEXT("Schmiedestein"), 0, TEXT("Grauer Span, kaum größer als ein Fingernagel.\n\nHändler wiegen ihn nicht, sie lauschen ihm. Der echte klingt, wenn man die Hand schließt.")); D.Wirkung = TEXT("Verstärkt Waffen bis +3."); L.Add(D); }
		{ FWRDing D = Neu(TEXT("GrosseScherbe"), TEXT("Große Scherbe"), EWRArt::Werkstoff, TEXT("Schmiedestein"), 0, TEXT("Schwerer Splitter eines Steins, der vom Himmel fiel, bevor es Könige gab.\n\nDie Größten unter den Wächtern der Mauer trugen ihn unter der Haut.")); D.Wirkung = TEXT("Verstärkt gewöhnliche Waffen."); L.Add(D); }
		// ---- Schluesselgegenstaende ----
		{ FWRDing D = Neu(TEXT("Krone"), TEXT("Vladeks zerbrochene Krone"), EWRArt::Schluessel, TEXT("Schlüsselgegenstand"), 0, TEXT("Eiserne Zacken, einige abgebrochen. Sie passt auf kein Haupt mehr.\n\nEr hat sie nie zurückverlangt. Vielleicht wartet er, dass jemand sie aufsetzt.")); L.Add(D); }
		// ---- Module der Armprothese ----
		auto Mod = [&](const TCHAR* Id, const TCHAR* Name, const TCHAR* Typ, float G, int32 K, const TCHAR* W, const TCHAR* T) { FWRDing D = Neu(Id, Name, EWRArt::Modul, Typ, G, T); D.Wirkung = W; D.ManaKosten = K; L.Add(D); };
		Mod(TEXT("Dornenbolzen"), TEXT("Dornenbolzen"), TEXT("Prothesenmodul, Fernkampf"), 2.2f, 8, TEXT("Verschießt einen Bolzen aus der Trommel. Trifft Ziele, die das Schwert nicht erreicht."), TEXT("Sieben Bolzen in einer Trommel aus Messing und Eisen.\n\nGebaut für jemanden, der nur eine Hand hatte und trotzdem auf Raben schießen wollte."));
		Mod(TEXT("Glutspeier"), TEXT("Glutspeier"), TEXT("Prothesenmodul, Feuer"), 3.4f, 14, TEXT("Stößt eine kurze Flamme aus. Setzt trockenes Fleisch und Holz in Brand."), TEXT("Kohlenkessel mit einem Trichter, der einmal zu einem Horn gehörte.\n\nAls es noch blies, riefen sie damit zum Gebet."));
		Mod(TEXT("Kettenhaken"), TEXT("Seilhaken"), TEXT("Prothesenmodul, Zug"), 2.8f, 0, TEXT("Schleudert ein Seil an Haken in der Höhe und schwingt dich hinauf. Von oben siehst du, was seine Präsenz unterdrückt."), TEXT("Vier Krallen am Ende eines aufgerollten Seils, verborgen im Unterarm der Prothese.\n\nEr lag die ganze Zeit darin. Er wartete nur auf jemanden, der nach oben blickt."));
		Mod(TEXT("Bruchschild"), TEXT("Bruchschild"), TEXT("Prothesenmodul, Schutz"), 4.f, 12, TEXT("Fächert sieben Platten auf und fängt einen Schlag ab."), TEXT("Klingen zerbrochener Schwerter, zu einem Fächer genietet.\n\nJede trug einmal einen Namen. Zusammen halten sie, was allein keine hielt."));
		return L;
	}
	float Note(TCHAR C) { switch (C) { case 'S': return 1.2f; case 'A': return .9f; case 'B': return .7f; case 'C': return .5f; case 'D': return .3f; case 'E': return .15f; default: return 0; } }
	bool Zwischen(EWRPlatz P, EWRPlatz A, EWRPlatz B) { return P >= A && P <= B; }
}

const TArray<FWRDing>& WRKatalog::Alle() { static const TArray<FWRDing> L = Baue(); return L; }
const FWRDing* WRKatalog::Finde(FName Id) { return Id.IsNone() ? nullptr : Alle().FindByPredicate([Id](const FWRDing& D) { return D.Id == Id; }); }
bool WRKatalog::Passt(EWRPlatz P, const FWRDing& D)
{
	switch (D.Art)
	{
	case EWRArt::Waffe: return Zwischen(P, EWRPlatz::Rechts1, EWRPlatz::Rechts2) || (!D.bZweihand && Zwischen(P, EWRPlatz::Links1, EWRPlatz::Links2));
	case EWRArt::Schild: return Zwischen(P, EWRPlatz::Links1, EWRPlatz::Links2);
	case EWRArt::Ruestung: return P == D.Koerper;
	case EWRArt::Talisman: return Zwischen(P, EWRPlatz::Talisman1, EWRPlatz::Talisman4);
	case EWRArt::Verbrauch: return Zwischen(P, EWRPlatz::Schnell1, EWRPlatz::Schnell5);
	case EWRArt::Zauber: return Zwischen(P, EWRPlatz::Zauber1, EWRPlatz::Zauber2);
	case EWRArt::Modul: return Zwischen(P, EWRPlatz::Modul1, EWRPlatz::Modul3);
	default: return false;
	}
}
const TCHAR* WRKatalog::PlatzName(EWRPlatz P)
{
	static const TCHAR* N[] = { TEXT("Rechte Hand 1"), TEXT("Rechte Hand 2"), TEXT("Linke Hand 1"), TEXT("Linke Hand 2"), TEXT("Prothesenmodul 1"), TEXT("Prothesenmodul 2"), TEXT("Prothesenmodul 3"), TEXT("Kopf"), TEXT("Brust"), TEXT("Hände"), TEXT("Beine"), TEXT("Talisman 1"), TEXT("Talisman 2"), TEXT("Talisman 3"), TEXT("Talisman 4"), TEXT("Schnellgegenstand 1"), TEXT("Schnellgegenstand 2"), TEXT("Schnellgegenstand 3"), TEXT("Schnellgegenstand 4"), TEXT("Schnellgegenstand 5"), TEXT("Zauber 1"), TEXT("Zauber 2"), TEXT("") };
	static_assert(UE_ARRAY_COUNT(N) == int32(EWRPlatz::Zahl) + 1); return N[int32(P)];
}
const TCHAR* WRKatalog::ArtName(EWRArt A)
{
	static const TCHAR* N[] = { TEXT("Waffen"), TEXT("Rüstung"), TEXT("Schilde"), TEXT("Talismane"), TEXT("Verbrauch"), TEXT("Werkstoffe"), TEXT("Schlüsselgegenstände"), TEXT("Zauber"), TEXT("Prothesenmodule"), TEXT("") };
	static_assert(UE_ARRAY_COUNT(N) == int32(EWRArt::Zahl) + 1); return N[int32(A)];
}
const TCHAR* WRKatalog::AttributName(EWRAttribut A)
{
	static const TCHAR* N[] = { TEXT("Lebenskraft"), TEXT("Ausdauer"), TEXT("Stärke"), TEXT("Geschick"), TEXT("Intelligenz"), TEXT("Glaube"), TEXT("Arkan"), TEXT("") }; return N[int32(A)];
}

// ---------------------------------------------------------------- Besitz
void FWRInventar::Bereite(bool bKrone, bool bGross)
{
	const bool bNeu = Plaetze.Num() == 0; Plaetze.SetNum(int32(EWRPlatz::Zahl)); while (Attribute.Num() < 7) Attribute.Add(Start[Attribute.Num()]);
	if (bNeu)
	{
		for (const TCHAR* N : { TEXT("Ritterschwert"), TEXT("Ritterschild"), TEXT("Ritterhelm"), TEXT("Ritterbrust"), TEXT("Ritterhandschuhe"), TEXT("Ritterbeine"), TEXT("BandDerWaechterin") }) Gib(N);
		Gib(TEXT("Flasche"), 3); Gib(TEXT("Aschenkraut"), 3); Gib(TEXT("Seelensplitter"), 2);
		LegeAn(EWRPlatz::Rechts1, TEXT("Ritterschwert")); LegeAn(EWRPlatz::Links1, TEXT("Ritterschild")); LegeAn(EWRPlatz::Kopf, TEXT("Ritterhelm")); LegeAn(EWRPlatz::Brust, TEXT("Ritterbrust")); LegeAn(EWRPlatz::Haende, TEXT("Ritterhandschuhe")); LegeAn(EWRPlatz::Beine, TEXT("Ritterbeine")); LegeAn(EWRPlatz::Schnell1, TEXT("Flasche")); LegeAn(EWRPlatz::Schnell2, TEXT("Aschenkraut"));
	}
	if (bKrone && !Finde(TEXT("Krone"))) Gib(TEXT("Krone")); if (bGross && !Finde(TEXT("GrossschwertDesEidlosen"))) Gib(TEXT("GrossschwertDesEidlosen"));
}
const FWRPosten* FWRInventar::Finde(FName Id) const { return Posten.FindByPredicate([Id](const FWRPosten& P) { return P.Id == Id; }); }
int32 FWRInventar::Zahl(FName Id) const { const FWRPosten* P = Finde(Id); return P ? P->Zahl : 0; }
void FWRInventar::Gib(FName Id, int32 N)
{
	const FWRDing* D = WRKatalog::Finde(Id); if (!ensureMsgf(D, TEXT("Unbekannter Gegenstand %s"), *Id.ToString()) || N <= 0) return;
	if (FWRPosten* P = const_cast<FWRPosten*>(Finde(Id))) { P->Zahl = FMath::Min(P->Zahl + N, D->Hoechstens); P->Nr = Naechste++; return; }
	FWRPosten P; P.Id = Id; P.Zahl = FMath::Min(N, D->Hoechstens); P.Nr = Naechste++; Posten.Add(P);
}
bool FWRInventar::Nimm(FName Id, int32 N)
{
	FWRPosten* P = const_cast<FWRPosten*>(Finde(Id)); if (!P || P->Zahl < N) return false;
	if ((P->Zahl -= N) <= 0) { const EWRPlatz W = Wo(Id); if (W != EWRPlatz::Zahl) LegeAb(W); Posten.RemoveAll([Id](const FWRPosten& X) { return X.Id == Id; }); } return true;
}
void FWRInventar::Setze(FName Id, int32 N) { if (FWRPosten* P = const_cast<FWRPosten*>(Finde(Id))) P->Zahl = N; }

// ---------------------------------------------------------------- Ausruestung
EWRPlatz FWRInventar::Wo(FName Id) const { const int32 i = Id.IsNone() ? INDEX_NONE : Plaetze.IndexOfByKey(Id); return i == INDEX_NONE ? EWRPlatz::Zahl : EWRPlatz(i); }
bool FWRInventar::LegeAn(EWRPlatz P, FName Id)
{
	const FWRDing* D = WRKatalog::Finde(Id); if (!D || !Finde(Id) || !WRKatalog::Passt(P, *D) || !Plaetze.IsValidIndex(int32(P))) return false;
	// Jedes Stueck gibt es nur einmal: liegt es schon woanders, tauschen die Plaetze, sofern das passt
	const EWRPlatz Alt = Wo(Id); if (Alt == P) return true; const FName Dort = Auf(P);
	if (Alt != EWRPlatz::Zahl) { const FWRDing* A = WRKatalog::Finde(Dort); Plaetze[int32(Alt)] = A && WRKatalog::Passt(Alt, *A) ? Dort : FName(); }
	Plaetze[int32(P)] = Id; return true;
}
void FWRInventar::LegeAb(EWRPlatz P) { if (Plaetze.IsValidIndex(int32(P))) Plaetze[int32(P)] = NAME_None; }
EWRPlatz FWRInventar::PlatzFuer(const FWRDing& D, bool bLinksFrei) const
{
	EWRPlatz Erster = EWRPlatz::Zahl;
	for (int32 i = 0; i < int32(EWRPlatz::Zahl); ++i)
	{
		const EWRPlatz P = EWRPlatz(i); if (!WRKatalog::Passt(P, D)) continue; if (Zwischen(P, EWRPlatz::Modul1, EWRPlatz::Modul3) && !ModuleOffen()) continue; if (Zwischen(P, EWRPlatz::Links1, EWRPlatz::Links2) && !bLinksFrei) continue;
		if (Auf(P).IsNone()) return P; if (Erster == EWRPlatz::Zahl) Erster = P;
	}
	return Erster;
}
bool FWRInventar::WechsleWaffe() { if (Auf(Rechts ? EWRPlatz::Rechts1 : EWRPlatz::Rechts2).IsNone()) return false; Rechts = 1 - Rechts; return true; }
bool FWRInventar::WechsleSchnell()
{
	for (int32 i = 1; i < 5; ++i) { const int32 N = (FMath::Clamp(Schnell, 0, 4) + i) % 5; if (!Auf(EWRPlatz(int32(EWRPlatz::Schnell1) + N)).IsNone()) { Schnell = N; return true; } } return false;
}

// ---------------------------------------------------------------- Werte
bool FWRInventar::Erfuellt(const FWRDing& D) const { for (int32 i = 0; i < 5; ++i) if (Attribut(EWRAttribut(i + 2)) < D.Bedarf[i]) return false; return true; }
FWRVier FWRInventar::Grund(const FWRDing& D, int32 Stufe) const { FWRVier V = D.Angriff; for (float& W : V.W) W *= 1 + .04f * Stufe; return V; }
FWRVier FWRInventar::Zuschlag(const FWRDing& D, int32 Stufe) const
{
	float M = 0; for (int32 i = 0; i < 5; ++i) M += Note(D.Skala[i]) * Attribut(EWRAttribut(i + 2)) / 100.f; if (!Erfuellt(D)) M = -.4f; // zu schwach fuer die Waffe
	FWRVier V = Grund(D, Stufe); for (float& W : V.W) W *= M; return V;
}
float FWRInventar::Angriff(const FWRDing& D, int32 Stufe) const { const FWRVier G = Grund(D, Stufe), Z = Zuschlag(D, Stufe); float S = 0; for (int32 i = 0; i < 4; ++i) S += FMath::RoundToFloat(G.W[i]) + FMath::RoundToFloat(Z.W[i]); return S; }
FWRWerte FWRInventar::Werte() const
{
	FWRWerte W; int32 Sum = 0; for (int32 i = 0; i < 7; ++i) { W.Attribute[i] = Attribut(EWRAttribut(i)); Sum += W.Attribute[i]; } W.Stufe = FMath::Max(1, Sum - 68);
	// Ein neuer Ritter in voller Ruestung kommt genau auf 1000 Leben, 120 Ausdauer, 100 Mana und Schaden 1
	W.Leben = 1000 + (W.Attribute[0] - Start[0]) * 40; W.Ausdauer = 120 + (W.Attribute[1] - Start[1]) * 3; W.Mana = 100 + (W.Attribute[4] - Start[4]) * 6; W.LastMax = 60 + (W.Attribute[1] - Start[1]) * 1.5f;
	float Talis = 1; for (const FName& N : Plaetze) if (const FWRDing* D = WRKatalog::Finde(N))
	{
		W.Last += D->Gewicht; W.Leben *= D->LebenMal; W.Ausdauer += D->AusdauerPlus; W.Mana += D->ManaPlus; W.LastMax += D->LastPlus; Talis *= D->SchadenMal; if (D->Art == EWRArt::Ruestung) for (int32 i = 0; i < 4; ++i) W.Abwehr.W[i] += D->Schutz.W[i];
	}
	W.Leben = FMath::RoundToFloat(W.Leben);
	static const FWRVier Voll = [] { FWRVier V; for (const FWRDing& D : WRKatalog::Alle()) if (D.Id.ToString().StartsWith(TEXT("Ritter")) && D.Art == EWRArt::Ruestung) for (int32 i = 0; i < 4; ++i) V.W[i] += D.Schutz.W[i]; return V; }();
	for (int32 i = 0; i < 4; ++i) W.Erlitten.W[i] = (100 - FMath::Min(W.Abwehr.W[i], 80.f)) / (100 - Voll.W[i]);
	for (int32 i = 0; i < 2; ++i) if (const FWRDing* D = Ding(i ? EWRPlatz::Rechts2 : EWRPlatz::Rechts1)) W.Angriff[i] = Angriff(*D, StufeVon(D->Id));
	const FWRDing* D = Ding(RechterPlatz()); W.SchadenMal = (D ? W.Angriff[Rechts ? 1 : 0] : 20.f) / 95.f * Talis; W.KostenMal = D ? D->Aufwand : .7f; return W;
}
FWRWerte FWRInventar::WerteMit(EWRPlatz P, FName Id) const { FWRInventar K = *this; if (Id.IsNone()) K.LegeAb(P); else K.LegeAn(P, Id); return K.Werte(); }
