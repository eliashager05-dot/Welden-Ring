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
| Parieren | F | LT |
| Rolle, im Stand Schritt zurück | Leertaste tippen | B tippen |
| Rennen | Leertaste halten | B halten |
| Flasche trinken | R | X |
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
| `Source/WeldenRing/WRWelt.*` | Gruft, Kathedrale, Tal, Licht, Nebel, feste Hindernisse |
| `Source/WeldenRing/WRFigur.*`, `WRAnim.*` | Ritter und König mit Rüstung, Umhang, Klinge |
| `Source/WeldenRing/WREffekte.*`, `WRTon.*` | Teilchen, Lichtblitze, Klänge, Musik |
| `Source/WeldenRing/WRAnzeige.*` | Balken, Hinweise, Tod, Sieg, Pause |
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

Die Werte stehen in `WRKampfmodus.cpp` unter „Ausweichen und Nachsetzen“: Unverwundbarkeit der Rolle, ab wann weitergerollt oder zugeschlagen werden darf, der Schritt zum anvisierten König beim leichten Angriff (nach einer Rolle weiter als sonst) und `KomboAbstand`, der Mindestabstand zwischen zwei Schlägen in Dreifach und Hinrichtung. `KoenigRate` verlangsamt dafür nur das Ausholen, nicht den Schlag.

`Werkzeuge/rolltest.ps1 -Exe <Spiel>/WeldenRing.exe` prüft das ohne Fenster und schneller als in Echtzeit: Ein Testspieler rollt nur und schlägt nach dem letzten Schlag zurück. Im Protokoll steht, wie viele Schläge trafen und ob der Gegenschlag ankam.

## Stimme des Königs

Vladek sagt im Kampf alle 10 Sekunden eine Zeile, erst alle sechs der Reihe nach, danach zufällig (`AWRKampfmodus::Rede`). Rohfassung: Windows-Stimme Stefan über `Werkzeuge/bau/stimme_roh.ps1`; `stimme.py` macht sie tief. Ins Spiel: `WR_TEIL=ton WR_NUR=S_Vladek1,… sh ue.sh einbau.py`.

## Selbsttest des Kampfes

`WeldenRing-Win64-Shipping.exe -WRTest=D:/Ordner/m -WRWeiter -WRKampf=D:/Ordner -WRBot=sieg` (die fertige Fassung ignoriert Kartenangaben, der Test geht deshalb durch das Menü) spielt ohne Eingaben, macht Bilder und schreibt `protokoll.txt`. `-WRBot=tod` prüft Niederlage und Neustart, `-WRBot=reich` misst die Reichweite jedes Schlags. `-WRMal=3` verdreifacht den Schaden, damit der Sieg schneller kommt. `-WRNur=7` lässt den König in Phase 2 nur einen Angriff zeigen (6 Flammenwelle, 7 Sprung), `-WRBot=tal` beginnt nach dem Sieg und geht das Pausenmenü durch, `-WRBot=titel` kehrt zum Titelbild zurück, `-WROhneBild` misst die Bildrate ohne Aufnahmen.

## Offen

- Die Menüschrift ist Felix Titling, dieselbe wie im Schriftzug. Sie wird vom PC geladen und nicht mitgeliefert. Auf PCs ohne diese Schrift erscheint Roboto. Vor einer Veröffentlichung eine frei nutzbare Schrift einbauen.
