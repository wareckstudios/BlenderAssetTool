# Technische Bestandsanalyse und Zielarchitektur 0.11

## Bestand vor 0.11

Die Add-on-Registrierung bestand aus den drei Modulgruppen `properties`,
`operators` und `ui`. `bl_info` war statisch und die Releasepipeline prüfte es
mit `ast.literal_eval`. Style-Presets waren generatorunabhängige immutable
Snapshots. Maße lagen in drei getrennten Property-/Snapshot-Modulen. Die drei
Generatoren erzeugten jeweils einen Empty-Root und mehrere Meshkomponenten in
`BlenderTool_Generated`, setzten Materialrollen und nutzten das gemeinsame
Materialprofil-/Tuning-System.

Generate und Regenerate lagen in sechs asset-spezifischen Operatoren.
Regenerate erzeugte zuerst eine neue Hierarchie, entfernte danach alle Objekte
derselben Generator-ID und kanonisierte Blender-Suffixnamen. Delete entfernte
global alle verwalteten Objekte. Ownership bestand aus
`blender_tool_generated`, `blender_tool_generator`, einem Root-Feld
`blender_tool_asset_type`, Parentbeziehung und teilweise
`blender_tool_component`.

Der Unreal-Export kopierte Komponenten Root-relativ in eine temporäre
Collection, wertete Modifier nur auf Kopien aus, normalisierte die Unterkante,
mergte optional, erzeugte UCX, schrieb FBX atomar und ergänzte ein
deterministisches JSON-Manifest. Ein `AssetExportSpec`-Tupel, eine feste Liste
der drei Generator-IDs und eine Collision-Builder-Tabelle begrenzten den
Export. Collision gruppierte Komponenten nach Namensteilen. UI und
Material-Tuning übersetzten den sichtbaren Lampentyp über zentrale
Fallunterscheidungen beziehungsweise Mappings.

Die Tests deckten alle Presets, Default- und Sondermaße, Meshqualität,
Materialprofile/-tuning, Profilisolation, Koexistenz der drei Typen,
Regenerate-Isolation, Merge, Collision, Manifeste, Fehlercleanup,
FBX-Roundtrip, Enable/Disable, Paket-Audit und isolierte ZIP-Installation ab.

## Erkannte Kopplungen und Duplikationen

- drei fast identische Generate- und drei fast identische
  Regenerate-Operatorabläufe;
- Root-, Komponenten- und Materialzuweisungsabläufe in jedem Generator;
- UI-`if`/`elif` für Parameter und Aktionen;
- getrennte zentrale ID-Tabellen in UI, Material-Tuning, Export und Collision;
- Exportfähigkeit an „Lampentyp“ statt einen Assetvertrag gekoppelt;
- Collision-Semantik aus sichtbaren Namen abgeleitet;
- keine stabile Instanz-ID, Variante, Export-/Collision-Rolle oder temporäre
  Rolle auf allen Objekten;
- Regenerate konnte mehrere gleichartige Instanzen nicht einzeln adressieren;
- `BaseGenerator` definierte nur Generate als abstrakte Aktion und keinen
  vollständigen Lifecycle;
- neue Asset-Typen hätten Properties, UI, Operatoren, Exportliste,
  Collision-Tabelle und weitere Mappings gleichzeitig ändern müssen.

## Zielarchitektur ab 0.11

`assets/model.py` definiert den vollständigen immutable Vertrag. Die
validierende `AssetRegistry` erkennt unbekannte IDs, doppelte IDs und doppelte
UI-Selektionswerte. `assets/builtin_assets.py` beschreibt die drei Lampen mit
Generatorfactory, Variante, Presets, Parametern, UI-Metadaten, Materialrollen,
Profil, Collisionhook, Merge, Export, Manifest, Regeln und Capabilities.

`BaseGenerator` besitzt nun Generate, Regenerate, Delete, Validate,
Komponentenermittlung, Exportkomponentenermittlung und temporäres Cleanup.
Die bestehenden Geometriefunktionen wurden unverändert in `build_asset()`
eingehängt. Die Operatoren behalten ihre öffentlichen IDs, delegieren aber an
`operators/asset_lifecycle.py`. Neue Asset-Typen können die generischen
Operatoren aus `operators/generic_asset.py` nutzen.

Jede Instanz erhält eine UUID. Root und Komponenten tragen Asset-ID, Variante,
Instanz, Komponentenrolle, Generatorversion, Exportrolle, Collisionrolle,
temporären Status und kanonischen Namen. Die alten 0.10-Felder bleiben gesetzt.
Alte eindeutig verwaltete Hierarchien werden beim Lifecycle-/Exportzugriff
defensiv ergänzt.

Die flache Collectionstruktur bleibt absichtlich kompatibel. Ownership und
Gruppierung beruhen auf Metadaten; Namen bleiben nur technische und lesbare
Benennungen. UI-Parameter werden aus Definitionen gezeichnet, während statische
Blender-PropertyGroups die RNA-Stabilität bewahren. Collision und Export
dispatchen über die registrierte Definition. Manifeste enthalten zusätzlich
Assettyp, Kategorie, Variante, Instanz, Capabilities und lokale Metadaten.

## Bewusst unverändert

- sämtliche Geometriealgorithmen und Style-Auflösungen;
- Defaultmaße und UI-Regler;
- Materialprofile, Materialfactory und Tuningbereiche;
- Root-/Komponentennamen und Materialnamen;
- Pivot-, Achsen-, Einheiten- und Transformregeln;
- Merge- und UCX-Geometrie;
- FBX-Einstellungen, Dateinamen und Batchordner;
- bestehende öffentliche Operator-IDs;
- Manifestfelder aus 0.10; 0.11 ergänzt nur Felder;
- reproduzierbare Paketstruktur und isolierter Installationstest.

## Bewusst verschoben

LOD, neue sichtbare Assets, automatische Batch-Generierung, alternative
Collisionverfahren, Texturen, Unreal-Materialerzeugung und direkter Unreal-
Import bleiben außerhalb von 0.11. Die Definition kann Capabilities dafür
später ausdrücken; sie werden aktuell nicht gesetzt.
