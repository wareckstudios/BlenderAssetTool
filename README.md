# BlenderTool

BlenderTool ist ein modular erweiterbares Blender-Add-on für prozedurale
3D-Assets. Version 0.9 enthält das gemeinsame Style- und Materialsystem sowie drei klar
getrennte Straßenlaternen-Generatoren: `ClassicStreetLampGenerator` und
`BadStreetLampGenerator` sowie `RichStreetLampGenerator`. Texturen und
Exportfunktionen sind bewusst noch nicht enthalten.

## Voraussetzungen und Installation

- Getestet mit Blender 4.5.1 LTS
- Blender 3.6 oder neuer laut Add-on-Metadaten
- Keine externen Python-Abhängigkeiten

Zur Installation den Projektordner als `BlenderTool.zip` packen. Im Archiv
muss der Ordner `BlenderTool` liegen, dessen oberste Ebene `__init__.py`,
`generators/`, `materials/`, `operators/`, `properties/`, `styles/`, `ui/` und
`utils/` enthält. Danach in Blender unter **Edit > Preferences > Add-ons >
Install from Disk...** auswählen und aktivieren.

## Verwendung

1. Im 3D-Viewport mit `N` die Sidebar öffnen und **BlenderTool** wählen.
2. Unter **Style Settings** ein Preset wählen oder Style-Werte anpassen.
3. Unter **Lamp Generator** zwischen **Classic Street Lamp**, **Bad Street
   Lamp** und **Rich Street Lamp** wählen.
4. Die typabhängigen Maße einstellen und das Asset erzeugen.
5. **Regenerate ...** ersetzt nur Assets derselben Generator-ID.
6. Unter **Material Tuning** kleine typabhängige Abweichungen einstellen und
   mit **Apply Material Tuning** ohne Geometrieneuerzeugung anwenden.
7. **Reset Material Defaults** stellt das ausgewählte Profil wieder her.
8. **Erzeugte Assets löschen** entfernt alle verwalteten Objekte aus
   `BlenderTool_Generated`.

Classic, Bad und Rich Street Lamp können gleichzeitig in derselben Szene
existieren. Jeder Typ besitzt eine eigene Generator-ID; **Regenerate** ersetzt
nur den ausgewählten Typ.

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

## RichStreetLampGenerator

Die Rich Street Lamp ist der eigenständige dekorative Lampentyp für ein
hochwertiges Villenviertel. Die Silhouette orientiert sich an der klassischen
Referenz unter `docs/references/rich_street_lamp_reference.png`, ergänzt sie
aber entsprechend der Generatorvorgabe um einen geschwungenen Arm, eine
sichtbare Stütze und eine hängende Laterne. Der Aufbau bleibt kontrolliert und
spielgeeignet:

- massiver, mehrfach abgestufter Sockel
- verstärkte untere und obere Mastzonen mit schlankem Mittelschaft
- getrennte Zierringe und dekorativer oberer Mastabschluss
- geschwungener Arm mit sichtbarer Stütze
- hängende Laterne mit geschlossenem Metallrahmen
- vier getrennte Glasflächen, pyramidenförmiges Dach und unterer Abschluss
- zusätzliche Kragen-, Rahmen- und Dachdetails nur bei hohem Detailgrad

Standardmaße:

| Maß | Standardwert |
|---|---:|
| Gesamthöhe | 6,20 m |
| Hauptmast-Durchmesser | 0,15 m |
| Unterer Mast-Durchmesser | 0,25 m |
| Oberer Mast-Durchmesser | 0,19 m |
| Sockelbreite | 0,58 m |
| Sockelhöhe | 0,62 m |
| Sockelstufen | 4 |
| Zierring-Anzahl | 4 |
| Armlänge | 1,35 m |
| Armstärke | 0,11 m |
| Armkrümmung | 0,42 m |
| Stützenstärke | 0,065 m |
| Laternenbreite | 0,52 m |
| Laternenhöhe | 0,78 m |
| Laternentiefe | 0,44 m |
| Dachüberstand | 0,09 m |
| Rahmenstärke | 0,045 m |
| Mastseiten | 18 |

Erzeugte Kernkomponenten:

- `SM_RichStreetLamp_Root`
- `SM_RichStreetLamp_Base`
- `SM_RichStreetLamp_Pole`
- `SM_RichStreetLamp_DetailRings` (ab mittlerem Detailgrad)
- `SM_RichStreetLamp_UpperCrown`
- `SM_RichStreetLamp_Arm`
- `SM_RichStreetLamp_ArmSupport`
- `SM_RichStreetLamp_Hanger` (ab mittlerem Detailgrad)
- `SM_RichStreetLamp_LanternHousing`
- `SM_RichStreetLamp_GlassPanels`
- `SM_RichStreetLamp_LightSource`
- `SM_RichStreetLamp_Roof`
- `SM_RichStreetLamp_BottomFinial` (ab mittlerem Detailgrad)
- `SM_RichStreetLamp_ArmCollar` und `SM_RichStreetLamp_RoofTrim` bei hohem
  Detailgrad

Preset-Unterschiede bei Standardmaßen:

| Preset | Aufbau | Objekte inkl. Root | Vertices | Armsegmente | Sockelstufen | Zierringe |
|---|---|---:|---:|---:|---:|---:|
| Grounded Stylized | ausgewogene Proportionen, getrennte Ringe, Hänger und Finial | 13 | 1753 | 18 | 4 | 4 |
| More Realistic | schlankster Mast, feinste Kurve, Armkragen, mehr Rahmenstreben und Dachtrim | 15 | 2530 | 23 | 5 | 5 |
| More Simplified | kräftigere Hauptformen, integrierte Kleinteile und gröbere Rundungen | 10 | 898 | 12 | 3 | 3 |

Von links nach rechts: More Simplified, Grounded Stylized, More Realistic.

![Rich Street Lamp – drei Style-Presets](docs/rich_street_lamp_presets.png)

![Rich Street Lamp – Kopfvergleich](docs/rich_street_lamp_heads.png)

`resolve_rich_street_lamp_style()` bildet die gemeinsamen Style-Werte zentral
auf Mastschlankheit, dekorative Skalierung, Sockelstufen, Zierring-Anzahl,
Armkrümmung, Rahmenunterteilung, Rundungsauflösung und Bevels ab. Der Generator
prüft keine Preset-Namen.

## Gemeinsames Materialsystem

Alle drei Lampengeneratoren verwenden dieselbe technische Materialpipeline.
Generatoren kennzeichnen ihre Komponenten ausschließlich über die Custom
Property `blender_tool_material_role`. Die Zuweisung ist dadurch unabhängig
von UI, konkreten Objektnamen und Generatorimplementierung.

Gemeinsame Rollen:

- `METAL_PRIMARY`: primäre Mast-, Sockel- und Gehäuseflächen
- `METAL_DECORATIVE`: Adapter, Zierringe, Kragen, Rahmen und Beschläge
- `GLASS`: transparente oder trübe Abdeckungen
- `LIGHT_SOURCE`: geometrische Leucht- und Diffusorflächen

Materialprofile:

| Lampentyp | Metall | Glas/Diffusor | Lichtwirkung |
|---|---|---|---|
| Classic | helles, leicht warmes Aluminium (`0.48, 0.50, 0.52`), Metallic `0.75`, Roughness `0.38` | milchiger moderner Diffusor | neutrales bis leicht warmes LED-Licht |
| Bad | dunkleres, stumpfes Silber (`0.32, 0.34, 0.35`), Metallic `0.55`, Roughness `0.62` | trübe warme Glaskuppel | schwächeres warmes älteres Leuchtmittel |
| Rich Primary | mattes Schwarzmetall (`0.018, 0.020, 0.024`), Metallic `0.78`, Roughness `0.48` | klares warm getöntes Glas | kräftiges warmes Licht |
| Rich Decorative | minimal helleres Schwarzmetall (`0.030, 0.032, 0.037`), Metallic `0.82`, Roughness `0.42` | – | – |

Jedes Profil definiert alle vier Rollen als unveränderliche Daten. Die Factory
erzeugt nur tatsächlich verwendete Materialien und nutzt stabile Namen wie
`BT_MAT_ClassicStreetLamp_MetalPrimary`. Erneutes Generate oder Regenerate
aktualisiert diese Materialien, statt `.001`-Duplikate anzulegen.

Die gemeinsamen Style-Werte wirken auch auf Materialien:

- `base_saturation` skaliert die Farbsättigung des Profils.
- `surface_roughness` wird kontrolliert mit der profiltypischen Rauheit
  kombiniert.
- `metallic_strength` skaliert die profiltypische Metallwirkung.
- `wear_amount` wird bewusst nicht verwendet, solange Rost, Schmutz und
  Verschleiß außerhalb des aktuellen Funktionsumfangs liegen.

Metallrollen erhalten eine kontrollierte prozedurale Struktur aus **Texture
Coordinate**, **Noise Texture**, **Map Range** und einem extrem schwachen
**Bump**. Der Noise beeinflusst ausschließlich einen engen Roughness-Bereich;
bei Rich ist er etwas stärker, bei Classic und Bad deutlich schwächer. Es gibt
keine externen Texturen, keine Fleckenmasken und keine Silhouettenänderung.

### Material Tuning

Jeder Lampentyp besitzt getrennte Tuning-Werte. Änderungen eines Typs verändern
keine Materialien der beiden anderen Profile. Alle Regler arbeiten relativ zum
zentralen Profil und bleiben absichtlich eng begrenzt:

| Regler | Bereich | Standard |
|---|---:|---:|
| Metall-Farbton | `-0.08 … +0.08` | `0.0` |
| Metall-Helligkeit | `0.75 … 1.25` | `1.0` |
| Roughness Offset | `-0.20 … +0.20` | `0.0` |
| Metallic Offset | `-0.20 … +0.20` | `0.0` |
| Oberflächenstruktur-Stärke | `0 … 1` | `1.0` |
| Glas-Roughness | `-0.20 … +0.20` | `0.0` |
| Glas-Transmission | `-0.20 … +0.20` | `0.0` |
| Lichtfarbe (Tint je Kanal) | `0.75 … 1.0` | Weiß/neutral |
| Emissionsstärke (Faktor) | `0.50 … 1.50` | `1.0` |

**Apply Material Tuning** aktualisiert die stabil benannten Materialdatablocks
vorhandener Lampen, ohne Objekte, Vertices oder Faces zu ersetzen. Generate und
Regenerate verwenden automatisch die aktuellen Werte. **Reset Material
Defaults** setzt die neutralen Offsets zurück und wendet sie auf bestehende
Lampen desselben Typs an. Die globale Objektlöschung lässt verwaltete
Materialien zur duplikatfreien Wiederverwendung im Blend-Dokument bestehen.

![Classic Street Lamp – Silbermaterial V2](docs/classic_street_lamp_materials_v2.png)

![Bad Street Lamp – stumpfes Silbermaterial V2](docs/bad_street_lamp_materials_v2.png)

![Rich Street Lamp – mattes Schwarzmaterial V2](docs/rich_street_lamp_materials_v2.png)

![Materialvergleich aller Straßenlaternen V2](docs/street_lamp_material_comparison_v2.png)

Das finale Material-Feintuning und die Zielshader werden später in Unreal
Engine aufgebaut. Die Blender-Materialien dienen als kontrollierte visuelle
Basis und semantische Vorbereitung, nicht als Unreal-Materialimplementierung.

## Architektur und Tests

- `generators/base_generator.py`: gemeinsame Collection-, Style- und
  Kennzeichnungsbasis.
- `generators/classic_street_lamp_generator.py`: Classic-Geometrie und
  Style-Auflösung.
- `generators/bad_street_lamp_generator.py`: Bad-Geometrie, Kurven-Sweep,
  Ovalgehäuse und Kuppel-Loft.
- `generators/rich_street_lamp_generator.py`: Rich-Geometrie, zentrale
  Style-Auflösung und semantische Materialrollen.
- `materials/material_roles.py`: stabile semantische Rollen und Custom
  Properties.
- `materials/material_profiles.py`: unveränderliche Profile für Classic, Bad
  und Rich.
- `materials/material_factory.py`: gemeinsame Principled-BSDF-Erzeugung und
  Style-Übersetzung.
- `materials/material_assignment.py`: generatorunabhängige Zuweisung anhand
  der Rollen.
- `materials/material_tuning.py`: validierter unveränderlicher Tuning-Snapshot
  und zentrale Wertebereiche.
- `properties/material_tuning_properties.py`: getrennte Blender-Speicherwerte
  für Classic, Bad und Rich.
- `properties/`: getrennte validierte Maß-Snapshots aller drei Lampentypen.
- `operators/`: getrennte Generate/Regenerate-Pfade sowie Apply/Reset für
  Material-Tuning.
- `ui/`: typabhängige Maße, gemeinsame Style-Einstellungen und einklappbares
  Material-Tuning.

Der Headless-Test prüft Standardwerte, alle drei Generatoren und Presets,
Custom-Maße, Regenerate-Isolation, globale Löschung, Identitätstransformationen,
gleichzeitige Koexistenz, Materialrollen aller Generatoren, Profiltrennung,
Node-Aufbau, erlaubte prozedurale Struktur, Transparenz, Emission,
Style-Aktualisierung, Apply ohne Geometrieänderung, exakten Reset,
Profilisolation und Materialwiederverwendung,
Z-Grenzen, offene Kanten, degenerierte Flächen, doppelte Vertices, Normalen und
positives Volumen:

```powershell
blender --background --factory-startup --python tests/blender_smoke_test.py
```

## Aktuelle Einschränkungen

- Keine externen Texturen, UV-gesteuerten Details oder Normal Maps; lediglich
  eine subtile interne Roughness-Variation mit extrem schwachem Bump.
- Kein Rost, Schmutz, Verschleiß oder Flackern.
- Die Bad Street Lamp besitzt kein separates Glühbirnen-Mesh; ihre warme
  Lichtwirkung wird derzeit über die trübe Glaskuppel dargestellt.
- Kein FBX- oder Unreal-Export, keine Unreal-Materialien, Collision oder LODs.
- Einzelne Bauteile überlappen kontrolliert an ihren Verbindungen und sind
  nicht zu einem einzigen Mesh verschmolzen.
- Extreme, untereinander unplausible Maßkombinationen werden beim Erzeugen mit
  einer Fehlermeldung abgewiesen.

Der technische Testwürfel bleibt als unabhängige Sichtprüfung des gemeinsamen
Style-Systems erhalten.
