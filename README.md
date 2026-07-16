# BlenderTool

BlenderTool ist ein modular erweiterbares Blender-Add-on für prozedurale
3D-Assets. Der aktuelle Stand enthält ein gemeinsames Style-System sowie zwei
getrennte Straßenlaternen-Generatoren: `ClassicStreetLampGenerator` und
`BadStreetLampGenerator`. Materialien, Texturen und Exportfunktionen sind
bewusst noch nicht enthalten.

## Voraussetzungen

- Getestet mit Blender 4.5.1 LTS
- Blender 3.6 oder neuer laut Add-on-Metadaten
- Keine externen Python-Abhängigkeiten

## Installation

1. Den Projektordner als `BlenderTool.zip` packen. Im Archiv muss der Ordner
   `BlenderTool` liegen, dessen oberste Ebene `__init__.py`, `generators/`,
   `operators/`, `properties/`, `styles/`, `ui/` und `utils/` enthält.
2. In Blender **Edit > Preferences > Add-ons** öffnen.
3. **Install from Disk...** wählen und `BlenderTool.zip` auswählen.
4. Das Add-on **BlenderTool** aktivieren.

Für eine Entwicklungsinstallation kann der Projektordner alternativ direkt in
Blenders Add-on-Verzeichnis kopiert werden.

## Verwendung

1. Im 3D-Viewport mit `N` die Sidebar öffnen und **BlenderTool** wählen.
2. Unter **Style Settings** ein Preset wählen oder einzelne Style-Werte ändern.
3. Unter **Lamp Generator** bei **Asset Type** zwischen **Classic Street Lamp**
   und **Bad Street Lamp** wählen.
4. Die eingeblendeten Maße des gewählten Typs einstellen.
5. **Generate ...** erzeugt ein weiteres Asset am Weltursprung.
6. **Regenerate ...** ersetzt ausschließlich Assets desselben Lampentyps.
7. **Erzeugte Assets löschen** entfernt alle von BlenderTool verwalteten
   Objekte aus `BlenderTool_Generated`.

Classic und Bad Street Lamp verwenden getrennte Generator-IDs und dürfen
gleichzeitig in derselben Szene existieren.

## Gemeinsames Style-System

Verfügbare Presets:

- **Grounded Stylized**: ausgewogene, weitgehend reale Proportionen, moderate
  Details und kontrollierte Rundungen.
- **More Realistic**: höhere Detail- und Polygondichte, schlankere Proportionen
  und zurückhaltende Formüberzeichnung.
- **More Simplified**: reduzierte Geometrie, kräftigere Hauptformen und eine
  klarere Silhouette.

Die gemeinsamen Werte steuern Detailgrad, Proportionen, Formüberzeichnung,
Bevels, Geometrieglätte, Polygondichte, Kantenschärfe sowie zukünftige Farb-,
Rauheits-, Metall- und Verschleißfaktoren. Nach einer manuellen Änderung bleibt
das gewählte Preset sichtbar und wird als verändert markiert. **Reset Preset**
stellt dessen zentral definierte Werte wieder her.

Generatoren erhalten eine validierte, unveränderliche `StyleConfig`-Momentaufnahme
und sind dadurch nicht von der UI-Struktur abhängig. Keiner der beiden
Generatoren prüft Preset-Namen.

## ClassicStreetLampGenerator

Der bisherige Generator trägt nun vollständig die Identität **Classic Street
Lamp**. Seine Geometrie und Style-Auswertung sind unverändert: niedriger
Standfuß, gerader verjüngter Pfahl, kompakter Adapter, horizontaler
Leuchtenkopf und eingelassenes LED-Feld. Alle Teile liegen unter
`SM_ClassicStreetLamp_Root`; die Generator-ID lautet `classic_street_lamp`.

Standardmaße:

| Maß | Standardwert |
|---|---:|
| Gesamthöhe | 5,50 m |
| Pfahldicke unten | 0,16 m |
| Pfahldicke oben | 0,12 m |
| Standfußbreite | 0,34 m |
| Standfußhöhe | 0,22 m |
| Kopflänge | 1,05 m |
| Kopfbreite | 0,30 m |
| Kopfhöhe | 0,16 m |
| Kopfauskragung | 0,88 m |
| LED-Panel-Länge | 0,72 m |
| LED-Panel-Breite | 0,18 m |
| Pfahlseiten | 16 |

Preset-Unterschiede bei Standardmaßen:

| Preset | Aufbau | Objekte inkl. Root | Vertices |
|---|---|---:|---:|
| Grounded Stylized | moderater Adapter, eingefasstes LED-Feld, mittleres Kopfprofil | 6 | 252 |
| More Realistic | detaillierter Adapter, separates LED-Gehäuse, Kopfnaht und Befestiger | 9 | 431 |
| More Simplified | Adapter im Pfahl, flaches LED-Feld und reduziertes Kopfprofil | 5 | 134 |

![Classic Street Lamp – drei Style-Presets](docs/classic_street_lamp_presets.png)

![Classic Street Lamp – Kopfvergleich](docs/classic_street_lamp_heads.png)

Die Übersetzung liegt zentral in `resolve_classic_street_lamp_style()`:

- `detail_level` wählt Konstruktionstiefe, Adapter, LED-Einfassung und Details.
- `proportion_realism` steuert Pfahlschlankheit, Verjüngung und Kopfmaßstab.
- `shape_exaggeration` beeinflusst Standfuß, Kopf und Unterseite.
- `geometry_smoothness` und `polygon_density` bestimmen Profil- und
  Rundungsauflösung sowie Pfahlseiten.
- `bevel_width`, `bevel_segments` und `edge_sharpness` steuern die
  maßstabsbezogene Kantenbehandlung.

## BadStreetLampGenerator

Die **Bad Street Lamp** orientiert sich an einer einfachen älteren kommunalen
Schwanenhals-Laterne: kleiner Standfuß, langer schmaler Pfahl, weicher gebogener
oberer Bereich und ein direkt angesetzter länglicher Leuchtenkopf ohne
dekorativen Arm. Sie bleibt intakt und spielgeeignet; das preisgünstige
Erscheinungsbild entsteht in diesem Schritt ausschließlich durch die reduzierte
Konstruktion. Alle Teile liegen unter `SM_BadStreetLamp_Root`; die Generator-ID
lautet `bad_street_lamp`.

Standardmaße:

| Maß | Standardwert |
|---|---:|
| Gesamthöhe | 5,20 m |
| Pfahldicke unten | 0,14 m |
| Pfahldicke oben | 0,10 m |
| Standfußbreite | 0,28 m |
| Standfußhöhe | 0,16 m |
| Gerade Pfahlhöhe | 4,35 m |
| Kurvenradius | 0,55 m |
| Horizontale Auskragung | 0,68 m |
| Kopflänge | 0,78 m |
| Kopfbreite | 0,22 m |
| Kopfhöhe | 0,12 m |
| LED-Panel-Länge | 0,55 m |
| LED-Panel-Breite | 0,13 m |
| Pfahlseiten | 14 |

Mindestens erzeugte Komponenten:

- `SM_BadStreetLamp_Root`
- `SM_BadStreetLamp_Base`
- `SM_BadStreetLamp_Pole`
- `SM_BadStreetLamp_Head`
- `SM_BadStreetLamp_LightPanel`

Preset-Unterschiede bei Standardmaßen:

| Preset | Aufbau | Objekte inkl. Root | Vertices | Kurvensegmente |
|---|---|---:|---:|---:|
| Grounded Stylized | ausgewogene Maße, sauberer Bogen, Kopfkragen und integrierte LED-Einfassung | 6 | 412 | 14 |
| More Realistic | schlankerer Pfahl, weicherer Bogen, detaillierter Kopf und separates LED-Gehäuse | 7 | 594 | 19 |
| More Simplified | kräftigerer Pfahl, einfacher Fuß, kein Kragen und flaches LED-Panel | 5 | 210 | 9 |

Von links nach rechts: Grounded Stylized, More Realistic, More Simplified.

![Bad Street Lamp – drei Style-Presets](docs/bad_street_lamp_presets.png)

Die Übersetzung liegt zentral in `resolve_bad_street_lamp_style()`:

- `detail_level` bildet drei Konstruktionsstufen und steuert Standfußprofil,
  Kopfkragen, LED-Einfassung und separates LED-Gehäuse.
- `proportion_realism` macht den Pfahl schlanker und hält Kopf sowie
  Auskragung näher an realen Proportionen.
- `shape_exaggeration` verstärkt dezent Standfuß, Kurve, Auskragung und Kopf.
- `geometry_smoothness` erhöht Kurven-, Kopfprofil- und Rundungsauflösung.
- `polygon_density` skaliert Pfahlseiten und runde Profile.
- `bevel_width` wird relativ zur Gesamthöhe und kleinsten Bauteilstärke
  begrenzt; `bevel_segments` bestimmt die Auflösung.
- `edge_sharpness` steuert das Bevel-Profil und damit die Kantenwirkung.

## Architektur

- `generators/base_generator.py`: gemeinsame Collection-, Style- und
  Kennzeichnungsbasis.
- `generators/classic_street_lamp_generator.py`: Classic-Geometrie und zentrale
  Style-Auflösung.
- `generators/bad_street_lamp_generator.py`: Bad-Geometrie, Kurven-Sweep und
  zentrale Style-Auflösung.
- `properties/`: getrennte, validierte Maß-Snapshots beider Lampentypen sowie
  gemeinsame Tool- und Style-Einstellungen.
- `operators/`: getrennte Generate/Regenerate-Operatoren mit isolierten
  Generator-IDs.
- `ui/`: Style-Bereich und typabhängige Lampenoberfläche.
- `utils/`: Collection- und Löschinfrastruktur.

## Headless-Test

Der reproduzierbare Smoke-Test prüft beide Generatoren, alle Presets,
Mesh-Topologie, Regenerate-Isolation, eigene Maße und die globale Löschfunktion:

```powershell
blender --background --factory-startup --python tests/blender_smoke_test.py
```

## Aktuelle Einschränkungen

- Ausschließlich Geometrie; keine Materialien, Farben, Emission oder Texturen.
- Kein Export, keine Collision und keine LODs.
- Das LED-Panel ist nur als Geometrie erkennbar.
- Alters-, Schmutz- oder Viertelcharakter wird ohne Materialsystem nicht
  dargestellt; die Bad Street Lamp ist bewusst nicht beschädigt.
- Extreme, untereinander unplausible Maßkombinationen werden beim Erzeugen mit
  einer Fehlermeldung abgewiesen.

Der technische Testwürfel bleibt als unabhängige Sichtprüfung des gemeinsamen
Style-Systems erhalten.
