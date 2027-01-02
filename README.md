# Welden Ring

Souls-like in Unreal Engine 5.9. Fertig sind Vorspann (Bron Studios, Titan Games), Hauptmenü und das erste spielbare Stück: die Gruft der Vergessenen, das Nebeltor und der Kampf gegen Vladek, den Eidlosen König. Ein neuer oder geladener Spielstand führt direkt hinein.

**Starten:** Doppelklick auf `Welden Ring starten.bat`.

## Steuerung

| Aktion | Tastatur und Maus | Controller |
|---|---|---|
| Laufen, umsehen | WASD, Maus | Sticks |
| Leichter Angriff, bis zu drei in Folge | Linke Maustaste | RB |
| Schwerer Angriff, halten lädt auf | Umschalt + linke Maustaste | RT |
| Blocken | Rechte Maustaste halten | LB |
| Parieren (öffnet jeden Gegner für einen kritischen Treffer) | F | LT |
| Dash in jede Richtung (360 Grad mit dem Stick), im Stand nach hinten | Leertaste | B |
| Seilhaken der Prothese werfen, sobald er gefunden ist | C | A |
| Rennen, kostet keine Ausdauer | Leertaste halten | B halten |
| Schnellgegenstand benutzen, zum Beispiel die Flasche | R | X |
| Waffe wechseln, Schnellgegenstand wechseln | Pfeil rechts, Pfeil runter | Steuerkreuz rechts, runter |
| Inventar | Tab oder I | Ansicht |
| Handeln | E | Y |
| König ins Auge fassen | Q oder mittlere Maustaste | Rechten Stick drücken |
| Pause und Einstellungen | Esc | Start |

Kniet der König nach gebrochener Haltung, löst ein leichter Angriff von vorn den kritischen Treffer aus.

## Aufbau

| Ort | Inhalt |
|---|---|
| `Quellen/` | Originalbilder und Musik. Nach einem Austausch `Werkzeuge\importieren.bat` ausführen |
| `Source/WeldenRing/WRMenue.cpp` | Vorspann, Menüseiten, Bedienung. Zeiten der Logos und Farben stehen ganz oben |
| `Source/WeldenRing/WRSpielmodus.cpp` | Musik mit Überblendung vom Ende in den Anfang, Testlauf |
| `Source/WeldenRing/WRSpielstand.*` | Spielstände und Einstellungen |
| `Source/WeldenRing/WRKampfmodus.*` | Spielablauf, Spieler, König, Treffer, Kamera. Alle Kampfwerte stehen oben in der cpp |
| `Source/WeldenRing/WRWelt.*` | Gruft, Kathedrale, Vorderhof, Ringhort (Hub), Licht, Nebel, feste Hindernisse |
| `Source/WeldenRing/WRMauer.cpp` | die Hohe Mauer: Aufbau der Karte, begehbare Flächen, Hindernisse, Licht |
| `Source/WeldenRing/WRGegner.cpp` | Reise über den Stein, Gegner, Pfeile, Minibosse, Scherben. Alle Werte stehen oben |
| `Source/WeldenRing/WRTurm.cpp` | Freitreppe, Astraler Glockenturm, Halle und die Uhr, die sich nach dem Sieg öffnet |
| `Source/WeldenRing/WRTraum.cpp` | Garten der stehenden Stunde: Welt, Weg durch die Uhr, Erwachen, Puppe und Uhrmacher (`WRTraumplan.inc` schreibt `traum.py`) |
| `Source/WeldenRing/WRGwen.cpp` | Lady Gwen (Werte oben unter `Hiebe`, `GwenLeben`, `SprungSchaden`), unterdrückte Präsenz, Seilhaken, Sprungangriff |
| `Source/WeldenRing/WROsric.cpp` | Osric: Namen, Sätze und Kampfwerte stehen oben, dazu Schwertfall, Mondwellen und die Testarena |
| `Source/WeldenRing/WRDrache.*` | Sunfyre, der Drache: Flügel, Hals, Schwanz und Krallen bewegt das Programm |
| `Source/WeldenRing/WRFigur.*`, `WRAnim.*` | Ritter und König mit Rüstung und Klinge, der König mit Umhang |
| `Source/WeldenRing/WRVolk.*` | Maiden, Händler, Schmied und Rabe: Bewegung und Klang |
| `Source/WeldenRing/WRRinghort.cpp` | Gespräche, Laden, Schmiede, Aufleveln, Homeward-Medaillon. Preise stehen oben |
| `Source/WeldenRing/WREffekte.*`, `WRTon.*` | Teilchen, Lichtblitze, Klänge, Musik |
| `Source/WeldenRing/WRAnzeige.*` | Leben, Mana, Ausdauer, Ausrüstungskreuz, Hinweise, Tod, Sieg, Pause |
| `Source/WeldenRing/WRLade.*` | Ladezeichen unten rechts in allen Ladebildern: die Schlange jagt ihren Schwanz. Größe und Tempo stehen oben, die Bilder rendert `Werkzeuge/bau/ladezeichen.py` aus Logo-Entwurf 04 |
| `Source/WeldenRing/WRZierrat.*` | malt die Rahmen der Anzeige in Bildschirmauflösung, Maße und Lage stehen in `WRMass` |
| `Source/WeldenRing/WRAusruestung.h` | was in den vier Feldern liegt: rechts Hauptwaffe, links Nebenwaffe (bei Zweihändern die Hauptwaffe verblasst), unten Verbrauch, oben Zauber |
| `Source/WeldenRing/WRKampftest.cpp` | Selbsttest, der das Spiel allein durchspielt |
| `Werkzeuge/bau/` | erzeugt Netze, Rüstungen, Bilder, Bewegungen und Töne; `einbau.py` bringt sie nach Unreal |
| `Werkzeuge/importieren.py` | Import und das Menübild `M_Menue` mit Schriftzug, Glut und Nebel |
| `Spiel/` | fertige Windows-Fassung |

## Nach dem Klonen

1. Git LFS installieren und einmal `git lfs install` ausführen, dann klonen oder `git lfs pull` (rund 0,5 GB). Ohne LFS sind die Inhalte nur kleine Textdateien und Unreal meldet Fehler.
2. Unreal Engine 5.9 und Visual Studio mit C++ werden gebraucht. Liegt Unreal woanders, vorher `WR_UE` auf den Ordner `UE_5.9` setzen.
3. `Werkzeuge/bauen.bat` ausführen, danach `WeldenRing.uproject` öffnen oder mit `Werkzeuge/verpacken.bat` die spielbare Fassung nach `Spiel/` bauen. `Spiel/` liegt nicht im Repo.

## Werkzeuge

- `bauen.bat` übersetzt den C++-Teil.
- `test.ps1` spielt alles ohne Fenster durch und legt Bilder unter `D:\WeldenRing_Cache\test` ab.
- `verpacken.bat` baut die Windows-Fassung nach `Spiel`.

## Bewegungen und Gelenke

`Werkzeuge/bau/anim.py R|K` rechnet alle Bewegungen, `gelenke.py R|K` misst jedes Gelenk gegen die Bereiche eines Menschen (Quellen stehen oben in der Datei). Armlöser, Beine und Wirbelsäule weichen aus, bevor ein Gelenk über seinen Bereich müsste. Die Lage des Griffs steht in der Knochenspur `weapon_r` (der Knochen fehlt im Körpernetz, `WRAnim.cpp` blendet ihn deshalb selbst), damit der Griff schräg in der Faust liegen kann. Ins Spiel: `WR_TEIL=anim sh ue.sh einbau.py`.

## Ausweichen und Kombos

Die Werte stehen in `WRKampfmodus.cpp` unter „Ausweichen und Nachsetzen“: Unverwundbarkeit, Weg und Dauer des Dashs (`RolleAb`, `RolleBis`, `DashWeg`, `DashZeit`), ab wann nachgelegt oder zugeschlagen werden darf, der Schritt zum anvisierten König beim leichten Angriff (nach einem Dash weiter als sonst) und `KomboAbstand`, der Mindestabstand zwischen zwei Schlägen in Dreifach und Hinrichtung. `KoenigRate` verlangsamt dafür nur das Ausholen, nicht den Schlag.

`Werkzeuge/rolltest.ps1 -Exe <Spiel>/WeldenRing.exe` prüft das ohne Fenster und schneller als in Echtzeit: Ein Testspieler rollt nur und schlägt nach dem letzten Schlag zurück. Im Protokoll steht, wie viele Schläge trafen und ob der Gegenschlag ankam.

## Schwerthaltung und Treffer

Der Ritter läuft je nach Ausrüstung anders (`AWRKampfmodus::Trage`): mit Schild (`R_*`), mit Einhänder ohne Schild und Klinge schräg nach unten (`E_*`) oder mit dem Zweihänder über der Schulter (`Z_*`, auch eigene Hiebe). `anim.py L` rechnet die beiden letzten, `abstand.py R|L` meldet, wo sich Arme, Klinge und Körper berühren.

Jeder Treffer des Ritters läuft durch `AWRKampfmodus::Wucht`: kurzer Stillstand, helles Bild, Ruck der Kamera, Klang, Blut und Vibration, alles nach Schwere des Hiebs. „Trefferblitz“ und „Kamerawackeln“ lassen sich in den Einstellungen abschwächen. `ton.py hiebe` berechnet die Klänge.

## Nach dem Kampf: Vorderhof, Drache, Ringhort

Ob Sieg oder Niederlage, danach läuft dieselbe Zwischenszene (`AWRKampfmodus::RegieSchritt`, alle Zeiten stehen in `namespace RG`): Vladek schlägt dem Ritter die linke Hand ab und schleudert ihn durch das Tor in den Vorderhof. Als er zum letzten Hieb ausholt, packt der goldene Drache Sunfyre den Ritter an beiden Unterarmen und trägt ihn in den Ringhort. Die Beine des Drachen greifen dabei per Rechnung nach den Armen (`AWRDrache::GreifZiel`, `Greifen`), der Ritter hängt an `Drache->Griff()`. Nach einem Sieg steht Vladek wieder auf, weil ihn der gebrochene Eid nicht sterben lässt. Der Spielstand merkt sich das (`bHandVerloren`) und beginnt fortan im Ringhort. Am Schrein links vor dem Startpunkt lässt sich der Kampf in der Erinnerung wiederholen, dort noch mit beiden Händen. Wer die Szene schon kennt, überspringt sie mit E.

`Werkzeuge/bau/ringhort.py` baut Halle, Hofmauer und Hand, `drache.py` den Drachen samt Knochen. Ins Spiel: `WR_TEIL=hub,netze,drache sh ue.sh einbau.py`. Die Maße der Halle stehen in `ringhort.py` und gleich noch einmal in `namespace RH` in `WRWelt.cpp`.

## Leute im Ringhort, Leuchtfeuer und der Rabe

Beim ersten Gespräch gibt die Maiden dem Ritter die Armprothese und das Homeward-Medaillon. Vorher antwortet der Reisestein nicht. Das Medaillon liegt im Schnellzugriff, verbraucht sich nicht und trägt ihn in den Ringhort oder zum Leuchtfeuer der letzten Rast (`Stand->LetztesFeuer`), aber nur in Ringhort und Hoher Mauer und nur, solange kein Gegner in der Nähe wach ist.

Leuchtfeuer sind die Rastpunkte: ein Lagerfeuer mit einem Schwert darin. Dort füllen sich Leben und Flaschen, und mit Aschenseelen steigt der Ritter auf (`StufenPreis`).

Beim Aufleveln wählt man mit hoch und runter ein Attribut und legt mit links und rechts (Steuerkreuz, Stick, A und D, Mausrad oder Pfeile) die Zielstufe fest. Enter oder X bestätigt von jeder Zeile aus, erst dann werden Seelen bezahlt (`Stufen`, `StufenSchritt`, `StufenFest` in `WRRinghort.cpp`). `Werkzeuge/bau/menue_bilder.py` berechnet die Zeichen.

Der Händler hat anfangs nichts zu verkaufen und bittet darum, nach seinem Raben zu suchen. Der Vogelköder liegt neben der Asche, in der der Ritter auf der Hohen Mauer erwacht. Der Rabe sitzt auf dem Leichenbaum im toten Ende hinter dem ersten Wehrgang (`WR::RabeWild`) und verrät sich nur durch sein Krächzen. Der Köder wirkt nur in seiner Nähe; danach sitzt er auf der Schulter, bis der Ritter mit dem Händler spricht. Dann öffnet der Laden (`Waren`). Der Schmied in der Kammer hinter der Hallenwand hebt Waffen mit Kleinen Scherben bis +3. Den Stand halten `Haendler` und `Rabe` im Spielstand fest.

`Werkzeuge/bau/ringvolk.py` baut Figuren, Rabe, Leuchtfeuer und Köder, `schmiede.py` die Kammer mit Esse und Amboss, `ton.py schmiede` die Klänge. Ins Spiel: `WR_TEIL=ringvolk,netze WR_NUR=… sh ue.sh einbau.py`.

**Ringsteine.** An den fünf großen Ringsteinen der Halle (`WR::Ringsteine`, einer davon auf der Empore) öffnet sich nach dem Gespräch mit der Maiden eine Auswahl aller Leuchtfeuer, an denen der Ritter schon gerastet hat (`RingsteinMenue` in `WRRinghort.cpp`, Bits in `Stand->Feuer`). Der Stein links vor dem Startpunkt bietet zusätzlich die Erinnerung an Vladek an, auch die Gruft ist nur als Erinnerung zu erreichen. Ein neues Leuchtfeuer braucht ein Bit in `Rasten`, eine Zeile in `Ziele` und die Ankunft in `MedaillonSchritt`. Spielstände von früher kennen nur die letzte Rast. Test: `-WRBot=steine`.

## Die Hohe Mauer (erste Karte)

Am Reisestein im Ringhort kniet der Ritter nieder und betet, Rauch steigt auf, nach dem Ladebild erwacht er im Aschebecken eines runden Raums. Hinter der Tür liegt die Aussichtsplattform mit dem Blick auf die Burg. Von dort führt der Weg links über die Wehrgänge und zwei Ecktürme hinunter in den Hof und über die rechte Mauer zurück; ein Fallgitter öffnet dort die Abkürzung. Zwei Minibosse stehen abseits, einer auf der Terrasse hinter dem Hof, einer in der Halle. Sie lassen Große Scherben fallen (`AWRKampfmodus::GibScherben`) und kehren nicht zurück. Alle anderen Gegner stehen nach jeder Rast am Leuchtfeuer und jedem Tod wieder da. Das Tor zur Burg bleibt vorerst zu.

`WRMauer.cpp` rechnet in Metern ab `WR::Mauer`, +x zeigt zur Burg, +y nach rechts. `Weg`, `Rampe` und `Rund` legen fest, wo man gehen kann, `Dicht` und `Turm`, was der Kamera im Weg steht. Gegner und ihre Plätze stehen in `WRGegner.cpp` unter `Plaetze`, der Fortschritt im Spielstand unter `MauerStand`.

`Werkzeuge/bau/mauer.py` baut Karte und Burg, `feinde.py` die Ausrüstung der Gegner und die Armprothese, `anim.py M` ihre Bewegungen. Ins Spiel: `WR_TEIL=mauer,netze,anim sh ue.sh einbau.py`. Prüfen: `-WRBot=mauer` läuft die Karte ab und kämpft, `-WRBot=mauertod` prüft Tod und Wiederkehr, `-WRBot=mauerbild` macht feste Ansichten.

**Stadt hinter der Mauer.** `stadt.py` enthält die Bauteile: Steinverband, Werksteinfenster, Gesimse, Konsolen, Einzelziegel, Balkone, Banner, Außentreppen, Türme. `mauer.py` setzt daraus je drei Ausführungen der beiden Häuser, Fernturm, Ringmauer, Burg und Dom zusammen. Grundrisse, Umrisse und Lage sind dieselben wie vorher; welche Ausführung steht, hängt in `WRMauer.cpp` nur an der Nummer des Hauses. Die Farbtöne stehen in `einbau.py` bei `STADT_` (Material `M_Stadt`), die Helligkeit regelt `Hell` in den `MI_Stadt*`. Treppe und Geländer behalten `MI_Mauer`. Ins Spiel: `python texturen.py quader schindel`, `blender -b -P mauer.py`, dann `WR_TEIL=bilder,stadt,netze sh ue.sh einbau.py`. Prüfen: `-WRBot=mauerstadt` nimmt zwölf feste Blicke auf.

**Hügel und Nebelmeer.** Die Höhen der Häuser kommen aus `Huegel` in `WRMauer.cpp`; nahe am begehbaren Teil bleibt es flach, damit der Blick frei ist. Unter jedem Haus steht ein gemauerter Unterbau (`Mauer_Haus_Sockel_A/B`), dessen Fuß im Nebel verschwindet. Der Nebel ist eine einzige Fläche mit `M_Nebelmeer` (`WR_TEIL=nebel`): Die Dichte wächst mit der Tiefe darunter, deshalb gibt es an den Wänden keine Kante. Farbe, Dichte und Woge sind Parameter.

**Glockenturm und Lady Gwen.** `turm.py` baut Treppe, Turm und Uhr, `gwen.py` ihre Kleidung und Klingen, `anim.py G L` die Bewegungen, `ton.py gwen` ihre Klänge. Ihre Kampfmusik ist `Quellen/Lady_Gwen.wav` von Elias; `ton.py gwenlied` macht daraus die Schleife `S_L_Gwen`. Ins Spiel: `WR_TEIL=bilder,turm,netze,anim,ton sh ue.sh einbau.py`. Prüfen: `-WRBot=mauerturm` zeigt feste Ansichten, `-WRBot=mauergwen` geht vom Burgtor die Treppe hinauf und spielt den ganzen Kampf bis durch die Uhr.

## Osric und die Testarena

Eine Bestie, die einmal Jäger und Gefährte des alten Uhrmachers war. In Phase 1 kämpft sie mit Pranken und Zähnen und trägt das Mondlichtschwert auf dem Rücken. Bei halbem Leben stürzt sie, das Schwert fällt ihr vor das Gesicht, sie erkennt es und erinnert sich. In Phase 2 bleibt sie Bestie, spricht aber und führt die Klinge. Alle Angriffe lassen sich parieren.

Der endgültige Ort steht noch nicht fest. Bis dahin führt jeder Ringstein über „Kampfprobe: die mondverlassene Bestie“ in eine Testarena. Dort gibt es keine Belohnung, der Kampf lässt sich beliebig wiederholen, der Stein am Rand führt zurück.

Modelle: `osric.py` (Körper, Kopf, Kiefer, Schwert, Mondwelle), Bewegungen `anim.py O`, Vorschau `osric_schau.py`, Stimme `stimme_roh.ps1` und `stimme.py osric`. Ins Spiel: `WR_TEIL=osric,netze,anim,ton` und `WR_TEIL=osricleib` mit `WR_ZUSATZ="-EnablePlugins=GeometryScripting"`. Test: `-WRBot=mauerosric` spielt den ganzen Kampf, `-WRBot=mauerosrictod` stirbt in Phase 2, prüft den Neustart und reist über die Mauer heim.

## Garten der stehenden Stunde

Hinter der Uhr im Glockenturm. Wer nach dem Sieg über Lady Gwen hineingeht, hebt geblendet den Arm, das Bild wird weiß, nach einem kurzen Ladebild erwacht er vor der Treppe eines Hauses. Beim ersten Mal nimmt ihm die Uhr die Rüstung (`AlteRuestung` im Spielstand merkt sie sich). Die Uhrwerkpuppe steht im Garten, der alte Uhrmacher sitzt im Haus in seinem Räderstuhl und gibt ihm das Stundengewand. Danach wirkt dort auch das Medaillon. Die Sternblumenwiese mit der großen stehenden Uhr liegt hinter dem verschlossenen Tor und ist für den letzten Kampf gedacht.

Modelle: `traum.py` (Gebiet und Plan), `traumvolk.py` (Puppe, Uhrmacher), `jaeger.py` (Gewand), `koerper.py` (Körper). Die Namen `Traum_` und `J_` sind nur intern. Ins Spiel: `WR_TEIL=traum,netze,nackt,inventar` mit `WR_ZUSATZ="-EnablePlugins=GeometryScripting"`. Test: `-WRBot=mauertraum`.

**Gehen, Laufen, Rennen** von Ritter und Gegnern stammen aus [Mesh2Motion](https://github.com/Mesh2Motion/mesh2motion-app) (Animationen CC0 1.0), übertragen auf unser Skelett.

## Stimme des Königs

Vladek sagt im Kampf alle 10 Sekunden eine Zeile, erst alle sechs der Reihe nach, danach zufällig (`AWRKampfmodus::Rede`). Rohfassung: Windows-Stimme Stefan über `Werkzeuge/bau/stimme_roh.ps1`; `stimme.py` macht sie tief. Ins Spiel: `WR_TEIL=ton WR_NUR=S_Vladek1,… sh ue.sh einbau.py`.

## Inventar und Ausrüstung

Tab, I oder die Ansicht-Taste öffnet drei Seiten: Ausrüstung, Inventar, Werte. Die Welt läuft dabei weiter, der Ritter steht. In Zwischenszenen und im Tod geht es nicht auf.

- `WRInventar.h/.cpp`: Katalog, Besitz, 22 Plätze und alle Werte. Kennt weder Anzeige noch Kampf und liegt als `Stand->Inv` im Spielstand. Ein neuer Gegenstand ist ein Eintrag im Katalog und ein Bild `T_Inv_<Id>`. Ins Gepäck kommt er mit `Stand->Inv.Gib(TEXT("Id"), Zahl)`.
- `WRInventarMenue.h/.cpp`: die Anzeige und ihre Bedienung. Spricht mit dem Spiel nur über `FWRWirt`.
- `WRKampfinventar.cpp`: Tasten, Wirkung im Kampf, Verbrauch, Selbsttest. Nach jeder Änderung an `Stand->Inv` gehört `AusruestungAnwenden()` dazu.

Ein neuer Ritter in voller Rüstung hat genau die alten Kampfwerte (1000 Leben, 120 Ausdauer, Schaden 1). Die drei Modulplätze der Armprothese öffnen sich mit `Stand->Inv.bProthese = true`. Die vier Module lassen sich einsetzen, tun im Kampf aber noch nichts. Zauber gibt es noch nicht. `bWichtig` im Katalog macht ein Ding zum wichtigen Gegenstand: golden markiert, nicht wegzuwerfen.

**Glutflasche.** `flasche.py` baut die Flasche für die Hand des Ritters und für die Bilder in Anzeige und Inventar. Ins Spiel: `blender -b -P architektur.py -- Flasche` und `blender -b -P inventar_bilder.py -- Flasche`, dann `WR_TEIL=flasche,bilder,netze WR_NUR=T_Sym_Flasche,Flasche sh ue.sh einbau.py` und `WR_NUR=T_Inv_Flasche,T_Inv_Z_Verbrauch sh ue.sh inventar_einbau.py`. Test: `-WRBot=flasche` lässt den Ritter dreimal trinken und nimmt ihn von vorn und von beiden Seiten auf.

Die Bilder rechnet Blender: `blender -b -P Werkzeuge/bau/inventar_bilder.py -- [Namen]`, Rahmen und Tafeln zeichnet `inventar_rahmen.py`. Ins Spiel: `sh ue.sh inventar_einbau.py`. Test: `-WRBot=inventar -WRProbe` füllt das Gepäck und geht alle Seiten durch.

## Selbsttest des Kampfes

`WeldenRing-Win64-Shipping.exe -WRTest=D:/Ordner/m -WRWeiter -WRKampf=D:/Ordner -WRBot=sieg` (die fertige Fassung ignoriert Kartenangaben, der Test geht deshalb durch das Menü) spielt ohne Eingaben, macht Bilder und schreibt `protokoll.txt`. `-WRBot=tod` prüft Niederlage, Zwischenszene und den Neustart aus dem Ringhort, `-WRBot=reich` misst die Reichweite jedes Schlags. `-WRMal=3` verdreifacht den Schaden, damit der Sieg schneller kommt. `-WRNur=7` lässt den König in Phase 2 nur einen Angriff zeigen (6 Flammenwelle, 7 Sprung), `-WRBot=hub` beginnt im Ringhort und läuft ihn einmal ab, `-WRBot=ringhort` spielt die Raben-Aufgabe mit allen Leuten einmal durch, `-WRBot=pause` geht das Pausenmenü durch, `-WRBot=anzeige` zeigt jeden Zustand der Anzeige, `-WRBot=titel` kehrt zum Titelbild zurück, `-WROhneBild` misst die Bildrate ohne Aufnahmen.

## Offen

- Große Scherben lassen sich noch nicht verschmieden, der Schmied hört bei +3 auf.
- Die Menüschrift ist Felix Titling, dieselbe wie im Schriftzug. Sie wird vom PC geladen und nicht mitgeliefert. Auf PCs ohne diese Schrift erscheint Roboto. Vor einer Veröffentlichung eine frei nutzbare Schrift einbauen.
