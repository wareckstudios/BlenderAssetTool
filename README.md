# BlenderTool

BlenderTool ist ein modular erweiterbares Blender-Add-on für prozedurale
3D-Assets. Version 0.13 ergänzt `public_trash_can` als radialen, hohlen
Architekturtest des registrierungsbasierten Frameworks. Neben drei
unveränderten Straßenlaternen und beiden Parkbankvarianten steht nun eine
offene, aufgeweitete Stadtmöbel-Mülltonne mit Lamellenkörper, Innenbehälter,
rollenbasierter Collision sowie Komponenten- und Merge-Export bereit. LODs,
externe Bildtexturen und eine direkte Unreal-Anbindung sind bewusst noch nicht
enthalten.

## Voraussetzungen und Installation

- Getestet mit Blender 4.5.1 LTS
- Blender 4.5.1 LTS laut Add-on-Metadaten
- Keine externen Python-Abhängigkeiten

Ein reproduzierbares Installations-ZIP wird aus dem Projektordner erzeugt mit:

```powershell
python tools/package_addon.py
```

Das Standardziel ist der zum Quellpaket benachbarte Ordner
`D:/Programmierung/BlenderTool-dist/BlenderTool-0.13.0.zip`. Ein anderes Ziel
außerhalb des Add-on-Pakets kann mit `--output` angegeben werden. Das Skript
verwendet eine feste Allowlist und schließt Tests, `.git`, Caches,
Blender-Arbeitsdateien, frühere ZIPs und lokale Ausgaben aus. Im Archiv liegt
genau ein oberster Ordner `BlenderTool` mit `__init__.py`, `version.py`, den
Markdown-Entwicklerdokumenten unter `docs/` und den
Runtime-Paketen `assets/`, `export/`, `generators/`, `materials/`, `operators/`,
`properties/`, `styles/`, `ui/` und `utils/`.

Das erzeugte ZIP anschließend in Blender unter **Edit > Preferences > Add-ons
> Install from Disk...** auswählen und aktivieren.

Das exakte Release-ZIP kann vor der Weitergabe in einer vollständig isolierten
temporären Blender-Konfiguration geprüft werden:

```powershell
python tests/zip_installation_test.py `
  --zip D:/Programmierung/BlenderTool-dist/BlenderTool-0.13.0.zip `
  --blender "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe"
```

Der Test installiert ausschließlich das angegebene Archiv, prüft Discovery,
Version, Registrierung und Operatoren, deaktiviert das Add-on und entfernt
Installation sowie temporäres Benutzerprofil vollständig.

## Verwendung

1. Im 3D-Viewport mit `N` die Sidebar öffnen und **BlenderTool** wählen.
2. Unter **Style Settings** ein Preset wählen oder Style-Werte anpassen.
3. Unter **Asset Generator** eine Straßenlaterne, **Park Bench** oder
   **Public Trash Can** wählen.
4. Die Variante und relevanten Maße einstellen und das Asset erzeugen. Die
   Mülltonne verwendet `Flared Open Top` als ausgearbeitete Defaultvariante.
5. **Regenerate ...** ersetzt die ausgewählte oder einzige Instanz dieses
   Asset-Typs und lässt gleichartige sowie andere Instanzen unverändert.
6. Unter **Material Tuning** kleine typabhängige Abweichungen einstellen und
   mit **Apply Material Tuning** ohne Geometrieneuerzeugung anwenden.
7. **Reset Material Defaults** stellt das ausgewählte Profil wieder her.
8. Unter **Level of Detail** LOD-Erzeugung aktivieren, Qualitätsprofil und
   Strategie je Stufe wählen und **Generate / Update LODs** ausführen.
9. **Delete Asset** löscht die ausgewählte oder einzige Instanz; **Erzeugte
   Assets löschen** entfernt alle verwalteten Objekte aus
   `BlenderTool_Generated`.
10. Unter **Unreal Export** einen existierenden Exportordner wählen, optional
    **Export Generated LODs** aktivieren und den ausgewählten Typ oder alle
    registrierten Assets exportieren.

Classic, Bad und Rich Street Lamp, beide Parkbankvarianten und die Mülltonne können
gleichzeitig in derselben Szene existieren. Jeder Typ besitzt eine stabile
Asset-ID, jede konkrete Instanz eine
UUID. Bei mehreren Instanzen desselben Typs muss die gewünschte Instanz vor
**Regenerate** im Viewport ausgewählt sein.

## Generisches Asset-Framework

Jeder aktive Typ ist als immutable `AssetDefinition` registriert. Die
Definition beschreibt ID, Anzeigename, Kategorie, Generatorfactory, Varianten,
Style-Presets, Parameter, UI-Metadaten, Materialrollen/-profil, Collision,
Merge, Export, Manifest, Validierungsregeln und Capabilities. UI, Lifecycle,
Collision und Export fragen diese zentrale Registry ab; neue Typen benötigen
keine parallelen ID-Mappings oder `if`/`elif`-Ketten.

`BaseGenerator` übernimmt Generate, isoliertes Regenerate, Delete, Validierung,
Komponentenermittlung, optionale native LOD-Hook-Erkennung und temporäres
Cleanup. Generatoren implementieren `build_asset()` und nur bei Bedarf
`build_native_lod()`. Ownership wird durch Custom
Properties mit Asset-ID, Variante, Instanz-UUID, Komponenten-, Export- und
Collisionrolle sowie Generatorversion ausgedrückt. Die alten 0.10-Felder
bleiben für bestehende Szenen erhalten und werden bei Bedarf defensiv ergänzt.

Die vollständige Entwickleranleitung steht in
[`docs/ADDING_NEW_ASSET.md`](docs/ADDING_NEW_ASSET.md), die Ausbauplanung in
[`docs/ASSET_PIPELINE_ROADMAP.md`](docs/ASSET_PIPELINE_ROADMAP.md) und die
Bestandsanalyse in
[`docs/ARCHITECTURE_ANALYSIS_0.11.md`](docs/ARCHITECTURE_ANALYSIS_0.11.md).
Die Parkbank ist in
[`docs/PARK_BENCH_TECHNICAL.md`](docs/PARK_BENCH_TECHNICAL.md) dokumentiert;
die radiale und hohle Mülltonnenkonstruktion in
[`docs/PUBLIC_TRASH_CAN_TECHNICAL.md`](docs/PUBLIC_TRASH_CAN_TECHNICAL.md);
alle reproduzierbaren Prüfkommandos stehen in
[`docs/TESTING.md`](docs/TESTING.md).

## Generisches hybrides LOD-System

BlenderTool unterstützt zentral `LOD0` bis `LOD3`. LOD0 bleibt immer die
unveränderte produktive Geometrie. `AUTO` bevorzugt einen nativen
Generator-Hook und verwendet andernfalls den kontrollierten gemeinsamen
Fallback. Die Parkbank besitzt native LOD1–LOD3; Lampen und Public Trash Can
nutzen den gemeinsamen Fallback.

Der Fallback decimiert ausschließlich evaluierte Meshkopien. Geschützte
Rollen, kleine Komponenten und Komponenten mit mehreren verwendeten
Materialindizes bleiben unangetastet. Danach werden Normalen, Degenerates,
lose Geometrie, Triangles, Budget, sechs Ansichts-Silhouetten, Bounds, Pivot,
Transforms und Materialslots geprüft. Kritische Verstöße werden nicht
persistiert oder exportiert; Budgetabweichungen und sichere Fallbacks stehen im
Status und Manifest.

Persistent erzeugte Stufen heißen `SM_Asset_LOD1` bis `SM_Asset_LOD3`.
Regenerate/Delete des Basisassets räumt sie mit derselben Instanz-UUID auf,
Material Tuning aktualisiert nur die gemeinsam verwendeten Materialien. Die
vollständigen Profile, Toleranzen, Lifecycle-, Manifest- und manuellen
Unreal-Prüfschritte stehen in
[`docs/LOD_SYSTEM.md`](docs/LOD_SYSTEM.md).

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

## ParkBenchGenerator

`park_bench` ist in der Kategorie **Street Furniture** registriert und nutzt
denselben Generate-/Regenerate-/Delete- und Exportvertrag wie die Lampen.

- **Slatted Back Bench**: fünf Sitzlatten, vier geneigte Rückenlatten, zwei
  integrierte Seitenrahmen mit optionalen Armlehnen und sichtbare
  Befestigungen;
- **Backless Bench**: fünf Sitzlatten und zwei Träger ohne Rücken- oder
  Armlehnenparameter.

Die Defaultmaße betragen 1,80 m Breite und 0,45 m Sitzhöhe. Slatted Back zielt
auf 0,60 m Gesamttiefe und 0,85 m Gesamthöhe; Backless auf 0,45 m Tiefe und
Höhe. Der Pivot liegt mittig unter der Bank auf `Z = 0`.

Holzlatten verwenden die prozedurale Rolle `WOOD`, die Träger
`PAINTED_METAL` und alle Schraubenköpfe gemeinsam `FASTENER`. Bei Slatted Back
führt jeder gerundete Seitenrahmen vom Vorderbein über die Armlehne in die
hinter den Holzlatten liegende Rückenstütze. More Realistic ergänzt einen
Mittelträger, eine feinere Profilauflösung und einen kontrollierten Zierbogen
unter dem Sitz; Grounded Stylized nutzt die ausgewogene geschwungene Form;
More Simplified lässt Armlehne und Zierbogen weg. Diese Entscheidungen werden
ausschließlich aus aufgelösten Style-Werten getroffen.

Die Default-Slatted-Back-Geometrie besitzt nach Modifierauswertung 3.836
Vertices in Grounded Stylized, 5.088 in More Realistic und 1.528 in More
Simplified. Collision umfasst Sitz, die vereinfachten Bounds der integrierten
Seitenrahmen, den optionalen Mittelträger und bei Slatted Back die Rückenlehne.

## PublicTrashCanGenerator

`public_trash_can` ist in **Street Furniture** registriert. Die Defaultvariante
`flared_open_top` besitzt einen 0,60 m breiten Lamellenkörper, einen 0,68 m
breiten oberen Ring, eine 0,48 m freie Einwurföffnung und eine Gesamthöhe von
1,00 m. Der Pivot liegt mittig auf Bodenhöhe.

Gerade Lamellen und geneigte obere Streben bilden jeweils nur eine semantische
Meshkomponente. Annulare Ringe lassen die Öffnung frei; ein geschlossenes
Gefäßmesh stellt Außenwand, korrekt ausgerichtete Innenwand, Boden und Linerrand
bereit. `PAINTED_METAL`, `METAL_DECORATIVE` und `METAL_PRIMARY` werden als
vorhandene Rollen profilisoliert wiederverwendet. Die evaluierten Defaultwerte
liegen bei 1.728, 2.592 und 6.368 Vertices für Simplified, Grounded und
Realistic. Eine geschlossene zwölfseitige UCX deckt den maximalen Umfang ab.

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

Alle registrierten Assets verwenden dieselbe technische Materialpipeline.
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

Jedes Profil definiert seine deklarierten Rollen als unveränderliche Daten. Die Factory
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

Jeder Asset-Typ besitzt getrennte Tuning-Werte. Änderungen eines Typs verändern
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

## Nichtdestruktiver Unreal-Export

Der einklappbare Bereich **Unreal Export** exportiert ausschließlich verwaltete
Registry-Einträge mit der Capability `unreal_fbx_export`. In 0.13 sind dies
`classic_street_lamp`, `bad_street_lamp`, `rich_street_lamp`, `park_bench` und
`public_trash_can`. Fremde oder
manuell ausgewählte Blender-Objekte werden nicht berücksichtigt.

### Verwendung und empfohlene Optionen

1. Einen bereits existierenden und beschreibbaren **Exportordner** auswählen.
2. Für einen üblichen Unreal-Static-Mesh-Export **Merge Components**, **Apply
   Modifiers**, **Generate Simple Collision** und **Export JSON Manifest**
   aktiviert lassen.
3. Mit **Export Selected Lamp Type** nur den im Lamp Generator gewählten Typ
   exportieren oder mit **Export All Assets** alle fünf Typen schreiben.
4. **Export Generated LODs** nur aktivieren, wenn die gewählten Assets zuvor
   über **Generate / Update LODs** geprüft wurden. LOD1–LOD3 werden als
   getrennte FBX-Dateien geschrieben.
5. **Overwrite Existing Files** nur aktivieren, wenn vorhandene FBX- und
   JSON-Dateien atomar ersetzt werden dürfen.

Der Einzelexport schreibt `SM_<Lampentyp>.fbx` und optional die gleichnamige
JSON-Datei direkt in den Exportordner. **Export All Lamp Types** erzeugt:

```text
<Exportordner>/
├── ClassicStreetLamp/
│   ├── SM_ClassicStreetLamp.fbx
│   ├── SM_ClassicStreetLamp_LOD1.fbx   (optional)
│   └── SM_ClassicStreetLamp.json
├── BadStreetLamp/
│   ├── SM_BadStreetLamp.fbx
│   └── SM_BadStreetLamp.json
├── RichStreetLamp/
│   ├── SM_RichStreetLamp.fbx
│   └── SM_RichStreetLamp.json
├── ParkBench/
│   ├── SM_ParkBench.fbx
│   ├── SM_ParkBench_LOD1.fbx           (optional)
│   ├── SM_ParkBench_LOD2.fbx           (optional)
│   ├── SM_ParkBench_LOD3.fbx           (optional)
│   └── SM_ParkBench.json
└── PublicTrashCan/
    ├── SM_PublicTrashCan.fbx
    └── SM_PublicTrashCan.json
```

### Nichtdestruktive Vorbereitung

Für jeden Export werden Root-relative Kopien der sichtbaren Mesh-Komponenten
in einer eindeutig benannten temporären Collection angelegt. Nur diese Kopien
werden ausgewertet, transformiert, optional zusammengeführt und exportiert.
Modifier, Meshdaten, Transformationen, Materialien und Custom Properties der
Originalobjekte bleiben unverändert. Die temporäre Collection sowie alle
temporären Objekt- und Mesh-Daten werden bei Erfolg und bei Fehlern entfernt.
Bei zusätzlichem LOD-Export wird derselbe Vorbereitungspfad pro persistenter
Stufe verwendet; die Source-Szene und die persistenten LOD-Meshes bleiben
ebenfalls unverändert.

Die Position und Z-Rotation des Asset-Roots in der Arbeitsszene sind für den
Export irrelevant. Die Exportkopien werden im lokalen Root-Raum aufgebaut,
ihre Unterkante auf `Z = 0` normalisiert und mit folgenden Objekttransforms
geschrieben:

- Location: `0, 0, 0`
- Rotation: `0, 0, 0`
- Scale: `1, 1, 1`

Der Pivot des zusammengeführten Hauptmeshes liegt damit am unteren Mittelpunkt
des Assets. Die konfigurierte Geometriehöhe bleibt erhalten.

### FBX-Achsen und Maßeinheiten

Die Einstellungen sind zentral in `export/export_config.py` definiert:

| Einstellung | Wert |
|---|---|
| Auswahl | nur temporär ausgewählte Exportmeshes |
| Objekttyp | Mesh |
| Forward | `-Y` |
| Up | `Z` |
| Global Scale | `1.0` |
| Unit Scale | aktiviert, `FBX_SCALE_UNITS` |
| Animation | deaktiviert |
| Kameras/Lichter | nicht exportiert |
| Modifier im FBX-Operator | deaktiviert, da vorher kontrolliert ausgewertet |
| Custom Properties | aktiviert |
| Leaf Bones | deaktiviert |

BlenderTool interpretiert die Generatorwerte als Meter. Die FBX-Unit-Metadaten
sorgen dafür, dass ein Blender-Meter beim Unreal-Import 100 Zentimetern
entspricht; der Import Scale bleibt `1.0`.

### Merge und Komponentenmodus

Mit aktiviertem **Merge Components** werden alle sichtbaren Komponenten eines
Assettyps zu genau einem Static-Mesh-Objekt verbunden, darunter:

- `SM_ClassicStreetLamp`
- `SM_BadStreetLamp`
- `SM_RichStreetLamp`
- `SM_ParkBench`
- `SM_PublicTrashCan`

Material-Slots werden anhand der bestehenden Materialdatablocks dedupliziert,
und die Materialindizes jeder Fläche werden übernommen. Bei deaktiviertem Merge
werden alle Komponenten gemeinsam in eine FBX-Datei geschrieben, behalten aber
ihre aussagekräftigen Objektnamen. Modifier können auch in diesem Modus auf den
temporären Kopien angewendet werden.

Zusätzliche Stufen verwenden im Merge-Modus exakt `SM_Asset_LOD1`,
`SM_Asset_LOD2` und `SM_Asset_LOD3`. Im Komponentenmodus erhält jede
Komponente denselben LOD-Suffix. Selected und All teilen diese zentrale
Benennung.

### Simple Collision

Collision ist in Version 0.13 weiterhin nur zusammen mit **Merge Components** vorgesehen.
Die Option erzeugt wenige geschlossene, konvexe und materiallose Primitive:

- Classic: Sockel, Pfahl und Lampenkopf
- Bad: Sockel, gerader Pfahlbereich, vereinfachter Kurvenbereich und Kopf
- Rich: Sockel, Pfahl, Arm und Laternengehäuse
- Park Bench: Sitz, linker/rechter Träger, optionaler Mittelträger und bei
  Slatted Back die Rückenlehne
- Public Trash Can: ein geschlossener facettierter Zylinder über den maximalen
  Außendurchmesser

Die Namen folgen der Unreal-Konvention, beispielsweise
`UCX_SM_ClassicStreetLamp_00`. UCX-Objekte existieren ausschließlich während
des Exports und werden nie in `BlenderTool_Generated` gespeichert.
Sie werden ausschließlich aus LOD0 erzeugt und genau einmal in der Basis-FBX
exportiert. Keine zusätzliche LOD-Datei enthält oder reduziert Collision.

### Material-Slots und JSON-Manifest

Blender-Materialien werden unverändert als benannte FBX-Material-Slots
übergeben. Materialrollen bleiben über Objekt-/Material-Custom-Properties und
das Manifest dokumentiert. Es findet keine Konvertierung in Unreal-Shader
statt. Das finale Material sollte in Unreal über eigene Materials und Material
Instances aufgebaut und den erhaltenen Slots zugewiesen werden.

Das optionale Manifest enthält mindestens:

- Assetname, Generator-ID und BlenderTool-Version
- stabile Asset-ID, Anzeigename, Kategorie, Variante und Instanz-UUID
- registrierte Capabilities und asset-spezifische Manifest-Metadaten
- tatsächliche Breite, Tiefe und Höhe in Metern
- Merge- und Collision-Status
- Materialnamen und semantische Rollen
- ursprüngliche Komponentennamen und Mesh-Statistiken
- Style-Preset und vollständigen `StyleConfig`-Snapshot
- FBX-Achsen-, Unit- und Exportoptionen

Bei aktiviertem LOD-Export ergänzt `lod_system.levels` pro Stufe Strategie,
Triangles, Zielbudget, Reduktionsquote, Qualitätsgrenzen und Checks,
Materialslots/-rollen, Pivot, Transformation, Bounds, Objektnamen,
Collision-Zuordnung, Warnungen sowie Fallback- und Fehlerstatus. Ohne
aktivierten LOD-Export wird kein `lod_system`-Block geschrieben.

Alle Werte sind JSON-kompatibel; das Manifest dient als Dokumentation und
Vorbereitung einer späteren Unreal-Integration.

### Empfohlene Unreal-Importeinstellungen

- **Import Mesh** aktivieren, **Import Animations** deaktivieren.
- **Import Uniform Scale** auf `1.0` lassen und Scene Units konvertieren lassen.
- Bei Merge-Exporten ist kein zusätzliches **Combine Meshes** erforderlich.
- Bei Komponentenexporten **Combine Meshes** deaktivieren, wenn die einzelnen
  Objekte getrennt bleiben sollen.
- **Import Materials** und **Import Textures** deaktivieren, wenn bestehende
  Unreal-Material-Instances verwendet werden; die Slotnamen bleiben erhalten.
- Bei UCX-Exporten automatische Collision-Erzeugung deaktivieren und die
  importierten Custom-Collision-Meshes verwenden.
- Zusätzliche Dateien im Static Mesh Editor über **LOD Import > Import LOD
  Level** der passenden Stufe zuweisen; LOD0 behält den Basisnamen.

## Architektur und Tests

- `assets/model.py`: immutable Asset-, Parameter-, Varianten-, UI-, Collision-,
  Merge- und Exportverträge.
- `assets/registry.py`: validierende zentrale Registry.
- `assets/builtin_assets.py`: Lampendefinitionen und zentraler Bootstrap;
  `assets/park_bench.py` und `assets/public_trash_can.py`: lokale
  Street-Furniture-Definitionen.
- `assets/metadata.py` und `assets/naming.py`: Ownership, UUID-Migration und
  zentrale Namensregeln.
- `generators/base_generator.py`: gemeinsamer Lifecycle für Generate,
  Regenerate, Delete, Validierung, Komponenten und Cleanup.
- `generators/asset_generator_template.py`: absichtlich nicht registrierte
  Vorlage für neue Asset-Typen.
- `generators/classic_street_lamp_generator.py`: Classic-Geometrie und
  Style-Auflösung.
- `generators/bad_street_lamp_generator.py`: Bad-Geometrie, Kurven-Sweep,
  Ovalgehäuse und Kuppel-Loft.
- `generators/rich_street_lamp_generator.py`: Rich-Geometrie, zentrale
  Style-Auflösung und semantische Materialrollen.
- `generators/park_bench_generator.py`: zwei Varianten, explizite
  Komponentenrollen und lokale Collision-Strategie.
- `generators/public_trash_can_generator.py`: radiale, hohle Geometrie,
  wertbasierte Styles und lokale Zylinder-Collision.
- `lod/model.py`: immutable LOD0–LOD3-Konfiguration, Strategien, Profile,
  Budgets und zentrale Unreal-Namen.
- `lod/quality.py`: evaluierte Triangle-, Silhouetten-, Bounds-, Pivot-,
  Transform-, Material- und Meshvalidierung.
- `lod/generation.py`: transaktionale native/Fallback-Erzeugung, kontrollierte
  Decimation, persistenter Lifecycle und Cleanup.
- `materials/material_roles.py`: stabile semantische Rollen und Custom
  Properties.
- `materials/material_profiles.py`: unveränderliche Profile für Lampen,
  Parkbank und Mülltonne.
- `materials/material_factory.py`: gemeinsame Principled-BSDF-Erzeugung und
  Style-Übersetzung.
- `materials/material_assignment.py`: generatorunabhängige Zuweisung anhand
  der Rollen.
- `materials/material_tuning.py`: validierter unveränderlicher Tuning-Snapshot
  und zentrale Wertebereiche.
- `properties/material_tuning_properties.py`: getrennte Blender-Speicherwerte
  für jedes registrierte Profil.
- `export/export_config.py`: registry-gesteuerte Assetnamen, validierter
  Snapshot und zentrale Unreal-FBX-Einstellungen.
- `export/export_preparation.py`: Root-relative Kopien, Modifier-Auswertung,
  Transform-Normalisierung, Merge und garantierte temporäre Bereinigung.
- `export/collision_generation.py`: einfache konvexe UCX-Primitiven.
- `export/fbx_exporter.py`: Auswahlisolation, atomarer FBX-Export,
  Überschreibschutz und Batch-Orchestrierung.
- `export/manifest_writer.py`: JSON-kompatible Asset-Metadaten.
- `properties/export_properties.py`: UI-Speicher und unveränderlicher
  Exportkonfigurations-Snapshot.
- `properties/lod_properties.py` und `operators/lod.py`: minimale UI-Adaption
  sowie Generate/Update/Remove für LODs.
- `properties/`: getrennte validierte Parameter-Snapshots aller Asset-Typen.
- `operators/asset_lifecycle.py` und `operators/generic_asset.py`: gemeinsamer
  Dispatch und generische Aktionen; die bisherigen Lampen-Operator-IDs bleiben
  als Kompatibilitätsadapter erhalten.
- `ui/`: registry-gesteuerte Maße/Aktionen, gemeinsame Style-Einstellungen und
  einklappbares Material-Tuning sowie Unreal Export.
- `tests/asset_framework_test.py`: Registry, Reload, Pflichtmetadaten,
  Instanzisolation, wiederholtes Regenerate/Delete und Cleanup.
- `tests/park_bench_test.py`: beide Varianten und Styles, Budgets, Materialien,
  Lifecycle, Collision, Export und Manifest.
- `tests/public_trash_can_test.py`: radiale Verteilung, Open Top, Liner,
  Manifold/Normalen, Budgets, Lifecycle, Collision, Export und Manifest.
- `tests/lod_system_test.py`: Konfigurationsfehler, native Parkbank,
  gemeinsamer Fallback, alle Stufen, Qualitätsfehler, Idempotenz,
  Material-Tuning, Selected/All, Merge an/aus, UCX-Trennung, Manifest und
  Blender-FBX-Reimport.
- `tests/unreal_export_smoke.py`: Unverändertheits-, Merge-, Batch-, Fehler-
  und Dateitests.
- `tests/fbx_roundtrip_test.py`: Reimport in eine eigenständige saubere
  Blender-Instanz.

Die Headless-Tests prüfen Standardwerte, alle fünf Assets und Presets,
Custom-Maße, Regenerate-Isolation, globale Löschung, Identitätstransformationen,
gleichzeitige Koexistenz, Materialrollen aller Generatoren, Profiltrennung,
Node-Aufbau, erlaubte prozedurale Struktur, Transparenz, Emission,
Style-Aktualisierung, Apply ohne Geometrieänderung, exakten Reset,
Profilisolation und Materialwiederverwendung,
Z-Grenzen, offene Kanten, degenerierte Flächen, doppelte Vertices, Normalen und
positives Volumen. Zusätzlich werden Einzel- und Batch-FBX, Komponentenmodus,
Material-Slots, Modifier-Isolation, Root-relative Pivots, UCX-Konvexität,
Überschreibschutz, Fehlerbereinigung, JSON-Manifeste und der FBX-Roundtrip aller
fünf Asset-Typen geprüft:

```powershell
blender --background --factory-startup --python tests/addon_installation_test.py
blender --background --factory-startup --python tests/asset_framework_test.py
blender --background --factory-startup --python tests/park_bench_test.py
blender --background --factory-startup --python tests/public_trash_can_test.py
blender --background --factory-startup --python tests/lod_system_test.py
blender --background --factory-startup --python tests/blender_smoke_test.py
```

Der Installationstest verwendet Blenders `addon_utils`-Discovery inklusive
AST-`literal_eval` für `bl_info` und aktiviert/deaktiviert anschließend das
vollständige Add-on über `addon_utils.enable()` beziehungsweise `disable()`.

## Aktuelle Einschränkungen

- Keine externen Texturen, UV-gesteuerten Details oder Normal Maps; lediglich
  eine subtile interne Roughness-Variation mit extrem schwachem Bump.
- Kein zufälliger Rost, Schmutz oder Flackern; Holzalterung bleibt kontrolliert
  und prozedural.
- Die Bad Street Lamp besitzt kein separates Glühbirnen-Mesh; ihre warme
  Lichtwirkung wird derzeit über die trübe Glaskuppel dargestellt.
- Keine automatische Unreal-Materialerzeugung, keine Textur-Bakes und kein
  direkter Import in ein Unreal-Projekt.
- Die geometrische Silhouettenprüfung approximiert die konvexe Außenkontur;
  konkave Löcher und inneres Detail-Popping benötigen eine Sichtprüfung.
- Zusätzliche LODs werden als getrennte FBX-Dateien exportiert und in Unreal
  manuell über **Import LOD Level** zugeordnet; kein Unreal-HLOD, Nanite,
  Streaming oder automatischer Unreal-Import.
- Simple Collision wird nur bei aktiviertem Merge Components unterstützt.
- Der Export verarbeitet ausschließlich registrierte Assets mit der Capability
  `unreal_fbx_export`; in 0.13 sind dies drei Straßenlaternen, die Parkbank und
  die Mülltonne.
  Fremde
  Szenenobjekte werden nicht verarbeitet.
- Der Komponentenmodus erzeugt mehrere Objekte in einer FBX-Datei; die genaue
  Aufteilung in Unreal hängt von dessen Importoption **Combine Meshes** ab.
- Einzelne Bauteile überlappen kontrolliert an ihren Verbindungen und sind
  nicht zu einem einzigen Mesh verschmolzen.
- Extreme, untereinander unplausible Maßkombinationen werden beim Erzeugen mit
  einer Fehlermeldung abgewiesen.

Der technische Testwürfel bleibt als unabhängige Sichtprüfung des gemeinsamen
Style-Systems erhalten.
