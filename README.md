# Welden Ring

Souls-like in Unreal Engine 5.9. Bisher fertig: Vorspann (Bron Studios, Titan Games) und Hauptmenü.

**Starten:** Doppelklick auf `Welden Ring starten.bat`.

## Aufbau

| Ort | Inhalt |
|---|---|
| `Quellen/` | Originalbilder und Musik. Nach einem Austausch `Werkzeuge\importieren.bat` ausführen |
| `Source/WeldenRing/WRMenue.cpp` | Vorspann, Menüseiten, Bedienung. Zeiten der Logos und Farben stehen ganz oben |
| `Source/WeldenRing/WRSpielmodus.cpp` | Musik mit Überblendung vom Ende in den Anfang, Testlauf |
| `Source/WeldenRing/WRSpielstand.*` | Spielstände und Einstellungen |
| `Werkzeuge/importieren.py` | Import und das Menübild `M_Menue` mit Schriftzug, Glut und Nebel |
| `Spiel/` | fertige Windows-Fassung |

## Werkzeuge

- `bauen.bat` übersetzt den C++-Teil.
- `test.ps1` spielt alles ohne Fenster durch und legt Bilder unter `D:\WeldenRing_Cache\test` ab.
- `verpacken.bat` baut die Windows-Fassung nach `D:\WeldenRing_Cache\paket\Windows`; den Inhalt danach nach `Spiel` kopieren.

## Anschlussstelle für das Spiel

`SWRMenue::Beginne` lädt den Spielstand und zeigt bisher nur eine Platzhalterseite. Dort kommt der Wechsel in die Spielwelt hin.

## Offen

- Die Menüschrift ist Felix Titling, dieselbe wie im Schriftzug. Sie wird vom PC geladen und nicht mitgeliefert. Auf PCs ohne diese Schrift erscheint Roboto. Vor einer Veröffentlichung eine frei nutzbare Schrift einbauen.
