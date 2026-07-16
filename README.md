# BlenderTool

BlenderTool ist ein modular erweiterbares Blender-Add-on für prozedurale
3D-Assets. Version 0.6 enthält das gemeinsame Style-System sowie zwei klar
getrennte Straßenlaternen-Generatoren: `ClassicStreetLampGenerator` und
`BadStreetLampGenerator`. Materialien, Texturen und Exportfunktionen sind
bewusst noch nicht enthalten.

## Voraussetzungen und Installation

- Getestet mit Blender 4.5.1 LTS
- Blender 3.6 oder neuer laut Add-on-Metadaten
- Keine externen Python-Abhängigkeiten

Zur Installation den Projektordner als `BlenderTool.zip` packen. Im Archiv
muss der Ordner `BlenderTool` liegen, dessen oberste Ebene `__init__.py`,
`generators/`, `operators/`, `properties/`, `styles/`, `ui/` und `utils/`
enthält. Danach in Blender unter **Edit > Preferences > Add-ons > Install from
Disk...** auswählen und aktivieren.

## Verwendung

1. Im 3D-Viewport mit `N` die Sidebar öffnen und **BlenderTool** wählen.
2. Unter **Style Settings** ein Preset wählen oder Style-Werte anpassen.
3. Unter **Lamp Generator** zwischen **Classic Street Lamp** und **Bad Street
   Lamp** wählen.
4. Die typabhängigen Maße einstellen und das Asset erzeugen.
5. **Regenerate ...** ersetzt nur Assets derselben Generator-ID.
6. **Erzeugte Assets löschen** entfernt alle verwalteten Objekte aus
   `BlenderTool_Generated`.

Classic und Bad Street Lamp können gleichzeitig in derselben Szene existieren.

## Gemeinsames Style-System

- **Grounded Stylized**: ausgewogene reale Proportionen, kontrollierte
  Rundungen und mittlerer Detailgrad.
- **More Realistic**: feinere Profile, höhere Segmentdichte und zusätzliche
  konstruktive Details.
- **More Simplified**: reduzierte Profil- und Rundungsauflösung, weniger
  Einzelteile und stärker betonte Hauptformen.

Generatoren erhalten eine validierte, unveränderliche `StyleConfig`-Momentaufnahme.
Die Generatoren prüfen keine Preset-Namen; sämtliche Varianten entstehen aus
den zentralen Style-Werten.

## ClassicStreetLampGenerator

Die Classic Street Lamp stellt eine moderne, gepflegte und hochwertigere
Serienleuchte dar. Ihr Kopf wird nicht mehr als einfacher Vierpunkt-Quader
aufgebaut, sondern als konturiertes Gehäuse mit gekröntem Querschnitt:

- kräftiger hinterer Gehäusebereich am Mastanschluss
- sichtbare Verjüngung und Abflachung zur Vorderkante
- gerundete Schulter-, Seiten- und Unterkanten
- leicht abfallende Oberseite
- ausgeformte Unterseite
- eingelassenes LED-Modul mit schmaler Einfassung
- kontrollierter Adapter zwischen Mast und Gehäuse
- dezente Gehäusefuge nur bei hohem Detailgrad

Der Pfahl besitzt abgeleitete, weich übergehende Verstärkungszonen unten und
vor dem Lampenkopf. Dafür wurden keine zusätzlichen UI-Parameter eingeführt:
Höhen und Übergangslängen werden aus Gesamthöhe, Kopfmaß und Style berechnet.
Der breitere und höhere Sockel besitzt in jedem Preset mindestens zwei klar
erkennbare moderne Formstufen.

Standardmaße:

| Maß | Standardwert |
|---|---:|
| Gesamthöhe | 5,80 m |
| Pfahldicke unten | 0,20 m |
| Pfahldicke oben | 0,14 m |
| Standfußbreite | 0,46 m |
| Standfußhöhe | 0,32 m |
| Kopflänge | 1,15 m |
| Kopfbreite | 0,36 m |
| Kopfhöhe | 0,21 m |
| Kopfauskragung | 0,98 m |
| LED-Panel-Länge | 0,80 m |
| LED-Panel-Breite | 0,22 m |
| Pfahlseiten | 18 |

Preset-Unterschiede bei Standardmaßen:

| Preset | Aufbau | Objekte inkl. Root | Vertices |
|---|---|---:|---:|
| Grounded Stylized | konturierter Kopf, moderater Adapter und eingefasstes LED-Modul | 6 | 454 |
| More Realistic | feinster Kopf, detaillierter Adapter, separates LED-Gehäuse, Fuge und Befestiger | 9 | 677 |
| More Simplified | gleiche moderne Grundform, integrierter Adapter und einfache LED-Einfassung | 5 | 302 |

Von links nach rechts: Grounded Stylized, More Realistic, More Simplified.

![Classic Street Lamp – drei Style-Presets](docs/classic_street_lamp_presets.png)

![Classic Street Lamp – Kopfvergleich](docs/classic_street_lamp_heads.png)

Die zentrale Übersetzung in `resolve_classic_street_lamp_style()` steuert
unter anderem Kopfverjüngung, hinteres Gehäusevolumen, Unterseitenform,
Profilstationen, Pfahlverstärkungen, Adaptertiefe, LED-Einfassung und Bevels.

## BadStreetLampGenerator

Die Bad Street Lamp bleibt ein einfacher gebogener Kommunalmast, verwendet
aber keinen modernen rechteckigen LED-Kopf mehr. Der neue Kopf erinnert an eine
ältere Leuchte mit austauschbarem Leuchtmittel:

- funktionales ovales Metallgehäuse
- getrennte, deutlich sichtbare ovale Glaskuppel
- einfacher Anschluss an den gebogenen Mast
- optionaler Anschlusskragen ab mittlerem Detailgrad
- separater Metallrand nur bei hohem Detailgrad
- keine moderne eingelassene LED-Fläche

Neue Parameter:

- `glass_dome_length`: Länge der ovalen Glaskuppel
- `glass_dome_height`: sichtbare Tiefe der Kuppel

Entfernte Bad-Lamp-Parameter:

- `light_panel_length`
- `light_panel_width`

Classic behält seine LED-Panel-Parameter unverändert.

Standardmaße:

| Maß | Standardwert |
|---|---:|
| Gesamthöhe | 5,20 m |
| Pfahldicke unten | 0,145 m |
| Pfahldicke oben | 0,105 m |
| Standfußbreite | 0,26 m |
| Standfußhöhe | 0,14 m |
| Gerade Pfahlhöhe | 4,30 m |
| Kurvenradius | 0,52 m |
| Horizontale Auskragung | 0,58 m |
| Kopflänge | 0,62 m |
| Kopfbreite | 0,34 m |
| Kopfhöhe | 0,20 m |
| Glaskuppel-Länge | 0,44 m |
| Glaskuppel-Höhe | 0,11 m |
| Pfahlseiten | 12 |

Erzeugte Kernkomponenten:

- `SM_BadStreetLamp_Root`
- `SM_BadStreetLamp_Base`
- `SM_BadStreetLamp_Pole`
- `SM_BadStreetLamp_HeadHousing`
- `SM_BadStreetLamp_GlassDome`
- optional `SM_BadStreetLamp_HeadCollar`
- optional `SM_BadStreetLamp_HeadRim`

Preset-Unterschiede bei Standardmaßen:

| Preset | Aufbau | Objekte inkl. Root | Vertices | Kurvensegmente |
|---|---|---:|---:|---:|
| Grounded Stylized | ausgewogenes Ovalgehäuse, klare Kuppel, integrierter Rand und Kragen | 6 | 678 | 14 |
| More Realistic | feinste Kuppel, detaillierter Übergang und separater Metallrand | 7 | 1007 | 19 |
| More Simplified | gröbere Rundungen, kein Kragen/Rand und weniger Profilstationen | 5 | 328 | 9 |

Von links nach rechts: Grounded Stylized, More Realistic, More Simplified.

![Bad Street Lamp – drei Style-Presets](docs/bad_street_lamp_presets.png)

![Bad Street Lamp – Kopf- und Glaskuppelvergleich](docs/bad_street_lamp_heads.png)

`resolve_bad_street_lamp_style()` steuert Kuppel- und Gehäusevolumen,
Loft-Auflösung, Kurvensegmente, Anschlusskragen, Metallrand, Pfahlstärke und
Bevels ausschließlich aus den gemeinsamen Style-Werten.

## Architektur und Tests

- `generators/base_generator.py`: gemeinsame Collection-, Style- und
  Kennzeichnungsbasis.
- `generators/classic_street_lamp_generator.py`: Classic-Geometrie und
  Style-Auflösung.
- `generators/bad_street_lamp_generator.py`: Bad-Geometrie, Kurven-Sweep,
  Ovalgehäuse und Kuppel-Loft.
- `properties/`: getrennte validierte Maß-Snapshots beider Lampentypen.
- `operators/`: getrennte Generate/Regenerate-Pfade.
- `ui/`: typabhängige Maße und gemeinsame Style-Einstellungen.

Der Headless-Test prüft Standardwerte, beide Generatoren und Presets,
Custom-Maße, Regenerate-Isolation, globale Löschung, Identitätstransformationen,
Z-Grenzen, offene Kanten, degenerierte Flächen, doppelte Vertices, Normalen und
positives Volumen:

```powershell
blender --background --factory-startup --python tests/blender_smoke_test.py
```

## Aktuelle Einschränkungen

- Ausschließlich Geometrie; keine Materialien, Farben, Emission oder Texturen.
- Die Glaskuppel ist geometrisch getrennt, besitzt aber noch kein transparentes
  Material.
- Kein Export, keine Collision und keine LODs.
- Einzelne Bauteile überlappen kontrolliert an ihren Verbindungen und sind
  nicht zu einem einzigen Mesh verschmolzen.
- Extreme, untereinander unplausible Maßkombinationen werden beim Erzeugen mit
  einer Fehlermeldung abgewiesen.

Der technische Testwürfel bleibt als unabhängige Sichtprüfung des gemeinsamen
Style-Systems erhalten.
