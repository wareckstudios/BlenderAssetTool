# Einen neuen Asset-Typ ergänzen

## Überblick

BlenderTool 0.13 besitzt ein registrierungsbasiertes Asset-Framework. Ein
Asset-Typ liefert seine Geometrie selbst, beschreibt aber Parameter, Varianten,
Materialrollen, Collision, Merge, Export, Manifest und UI in genau einer
`AssetDefinition`. Die gemeinsame Infrastruktur übernimmt Registrierung,
Validierung des Vertrags, Generate/Regenerate/Delete, Ownership-Metadaten,
UI-Darstellung, temporäre Exportkopien, Merge, Manifest und Cleanup.

Die drei ausgelieferten Lampentypen und `park_bench` sind
Referenzimplementierungen. Die Parkbank zeigt als erster strukturell anderer
Typ Varianten, Holzrollen und lokale rollenbasierte Collision. Das kopierbare, absichtlich
nicht registrierte Gerüst liegt in
`generators/asset_generator_template.py`.

## Reale Architektur

Die für Erweiterungen relevanten Dateien sind:

- `assets/model.py`: unveränderliche Verträge (`AssetDefinition`, Parameter,
  Varianten, UI-, Collision-, Merge- und Exportbeschreibung).
- `assets/registry.py`: zentrale `AssetRegistry` und der Prozess-Singleton
  `ASSET_REGISTRY`.
- `assets/builtin_assets.py`: Lampendefinitionen und zentrale Bootstrap-Liste;
  umfangreichere Definitionen dürfen wie `assets/park_bench.py` lokal liegen.
- `assets/metadata.py`: Custom-Property-Vertrag, UUIDs und defensive Migration
  alter 0.10-Hierarchien.
- `assets/naming.py`: kanonische Objekt-, Collection- und Exportnamen.
- `generators/base_generator.py`: gemeinsamer Generator- und
  Lebenszyklusvertrag.
- `operators/asset_lifecycle.py`: Blender-unabhängige Dispatch-Funktionen für
  registrierte Generatoren.
- `operators/generic_asset.py`: generische Blender-Operatoren für neue Typen.
- `properties/tool_properties.py`: robuste hybride Property-Registrierung. Die
  Registry liefert die UI; Blender-`PropertyGroup`-Klassen bleiben statisch.
- `ui/main_panel.py`: zeichnet Parameter und Aktionen aus der Definition.
- `export/export_preparation.py`: Ownership-basierte Quellsuche,
  nichtdestruktive Kopien, Merge und garantiertes Cleanup.
- `export/collision_generation.py`: gemeinsame Primitive und Aufruf der lokal
  registrierten Collision-Strategie.
- `export/export_config.py`, `export/fbx_exporter.py` und
  `export/manifest_writer.py`: registry-gesteuerte Namen, Batchliste und
  Manifestdaten.
- `tests/asset_framework_test.py`: Registry-, Metadaten- und
  Lebenszyklusreferenz.

Beim Aktivieren ruft `BlenderTool.register()` zuerst
`bootstrap_builtin_assets()` auf. Die Registry wird atomar ersetzt und danach
werden Properties, Operatoren und UI registriert. Beim Deaktivieren wird die
Registry geleert. Dadurch bleiben Enable, Disable und Modul-Reload
deterministisch.

## Zentrale Begriffe

Asset-Typ
: Stabile Produktdefinition wie `classic_street_lamp`. Die `asset_id` ist ein
  technischer Vertrag und wird nach Veröffentlichung nicht umbenannt.

Variante
: Diskrete, asset-spezifische Konstruktionsform innerhalb eines Asset-Typs.
  Jede Definition besitzt mindestens `default`. Eine Variante ist kein
  Style-Preset.

Style-Preset
: Gemeinsame Wertebasis aus `styles/style_config.py`, beispielsweise
  `GROUNDED_STYLIZED`. Generatoren werten die Werte des `StyleConfig` aus und
  prüfen keine Preset-Namen.

Instanz
: Ein konkretes, erzeugtes Asset in einer Szene. Jede Instanz besitzt eine
  UUID in `blender_tool_instance_id`. Mehrere Instanzen desselben Typs dürfen
  parallel existieren.

Komponente
: Ein sichtbares Mesh oder Hilfsobjekt unter dem Root einer Instanz. Die
  semantische Rolle steht in `blender_tool_component_role`; Material-, Export-
  und Collision-Rollen sind davon getrennt.

Preset und Variante dürfen nicht als Synonyme verwendet werden: Das Preset
steuert generatorübergreifende Stilwerte, die Variante wählt einen diskreten
Aufbau des konkreten Asset-Typs.

## Schritt für Schritt

### 1. Asset-ID festlegen

Die ID verwendet ausschließlich Kleinbuchstaben, Ziffern und Unterstriche,
beginnt mit einem Buchstaben und bleibt dauerhaft stabil, zum Beispiel
`park_bench`. Vor dem Festlegen mit
`get_asset_registry().get(...)` beziehungsweise den vorhandenen IDs prüfen,
dass sie frei ist. Doppelte IDs und doppelte UI-Selektionswerte lösen
`DuplicateAssetRegistrationError` aus.

### 2. Statische Blender-Properties anlegen

Die vorhandenen Dateien
`properties/classic_street_lamp_properties.py`,
`properties/bad_street_lamp_properties.py` und
`properties/rich_street_lamp_properties.py` zeigen das verbindliche Muster:

1. unveränderliche Spezifikation je Parameter;
2. unveränderlicher Snapshot mit Wertebereichs- und Querprüfung;
3. statische Blender-`PropertyGroup`;
4. Getter, der aus `context` einen validierten Snapshot erzeugt.

Blender-Properties werden bewusst nicht zur Laufzeit aus beliebigen Daten
erzeugt. Blender registriert RNA-Klassen und gespeicherte `.blend`-Daten
zuverlässiger mit statischen Annotationen. Die Hybridlösung registriert die in
`AssetUIMetadata.property_group_type` angegebene Klasse dynamisch, zeichnet
deren Felder aber in der Reihenfolge der generischen Parameterdefinition. So
bleiben RNA und gespeicherte Szenen stabil, während die UI keine Asset-
Fallunterscheidung benötigt.

Jeder Parameter in `AssetDefinition.parameters` beschreibt:

- `name`: identisch mit dem Property-Namen;
- `label` und `description`: UI-Text und Tooltip;
- `data_type`: `FLOAT`, `INTEGER`, `BOOLEAN`, `ENUM` oder `STRING`;
- `default`, `minimum`, `maximum` und `step`;
- `unit`, zum Beispiel `LENGTH` oder `COUNT`;
- `ui_group`;
- `regenerate_relevant`.

Default und Bereich müssen exakt mit der statischen `PropertyGroup`
übereinstimmen. Die Registry erkennt doppelte Namen, unbekannte Datentypen,
ungültige Bereiche und unbekannte UI-Gruppen.

### 3. Generator implementieren

Den Aufbau aus `generators/asset_generator_template.py` kopieren und
`BaseGenerator` ableiten:

```python
class MyAssetGenerator(BaseGenerator):
    generator_id = "my_asset"

    def build_asset(self, context):
        collection = self.get_target_collection(context)
        root = bpy.data.objects.new("SM_MyAsset_Root", None)
        collection.objects.link(root)
        self.tag_generated_object(root)

        # Mesh erzeugen, linken und parenten.
        component.parent = root
        set_material_role(component, MaterialRole.METAL_PRIMARY)
        self.tag_generated_object(component, component_role="BODY")

        root["blender_tool_part_count"] = 1
        style = self.get_style_settings(context)
        self.assign_materials(context, (root, component), style)
        return root
```

`build_asset()` enthält nur asset-spezifische Validierungsableitungen und
Geometrie. Nicht überschrieben werden sollen:

- `generate()`;
- `regenerate()`;
- `delete()`;
- `get_components()`;
- `get_exportable_components()`;
- `cleanup_temporary_data()`.

Der Basisklasse gehören UUID-Erzeugung, Variantenprüfung, finale Metadaten,
isolierte Transaktion, Namenskanonisierung und Lifecycle-Dispatch. Der
Generator führt bei einem Fehler seine in diesem Aufruf bereits erzeugten
Objekte und Mesh-Datablocks zurück. Lampen, Parkbank und Mülltonne zeigen das Muster
`created_objects` plus `remove_objects(...)` im Exception-Pfad.

### 4. Komponentenrollen und Materialien setzen

Eine Komponente wird direkt nach Erstellung an den Root geparentet und mit
`self.tag_generated_object(component, component_role="SEMANTIC_ROLE")`
markiert. Die Namensableitung bleibt nur als kompatibler Fallback bestehen.
Der gemeinsame Abschluss bewahrt die stabile `blender_tool_component_role`.
Collision und Export
verwenden diese Rolle und Ownership-Metadaten, nicht den Objektnamen als
Eigentumsquelle.

Vor `assign_materials()` erhält jedes sichtbare Mesh mit
`set_material_role()` eine Rolle. Derzeit implementiert
`materials/material_roles.py`:

- `METAL_PRIMARY`;
- `METAL_DECORATIVE`;
- `GLASS`;
- `LIGHT_SOURCE`.
- `WOOD`;
- `PAINTED_METAL`;
- `FASTENER`.

Neue Materialsemantiken werden zuerst dort ergänzt. Danach wird ein Profil mit
genau den benötigten Rollen nach dem Muster in
`materials/material_profiles.py` angelegt und seine ID in
`AssetDefinition.material_profile_id` eingetragen. Bestehende Profile müssen
keine ungenutzten neuen Rollen definieren.
`AssetDefinition.material_roles` listet alle tatsächlich erzeugbaren Rollen.
Materialnamen werden über die bestehende Factory stabil wiederverwendet;
Generatoren dürfen keine `.001`-Materialduplikate erzeugen.

### 5. Varianten definieren

Mindestens eine Variante ist erforderlich:

```python
variants=(VariantDefinition("default", "Standard"),)
```

Mehrere Varianten werden lokal beschrieben:

```python
variants=(
    VariantDefinition("default", "Standard"),
    VariantDefinition("wide", "Wide", "Breitere Konstruktion"),
)
```

Die aktuelle Variante ist während `build_asset()` über
`self._active_variant` verfügbar. Verzweigungen gehören in den konkreten
Generator, nicht in Registry, UI, Export oder Materialkern. Jede Variante
braucht eigene Lifecycle- und Regressionstests.

Nur für bestimmte Varianten sinnvolle Parameter deklarieren
`visible_in_variants=("variant_id",)`. Die generische UI blendet sie aus; der
Generator stellt zusätzlich sicher, dass sie andere Varianten nicht
beeinflussen.

### 6. Asset-Definition erstellen

`generators/asset_generator_template.py` enthält mit
`build_template_asset_definition()` ein minimales vollständiges Beispiel. Es
zeigt zwei Varianten, Parameter, zwei Materialrollen, Collision, Merge,
Export, Manifest, Validierung und Capabilities.

Eine produktive Definition muss mindestens enthalten:

```python
AssetDefinition(
    asset_id="my_asset",
    display_name="My Asset",
    category="Street Furniture",
    generator_factory=MyAssetGenerator,
    variants=(VariantDefinition("default", "Standard"),),
    supported_style_presets=tuple(STYLE_PRESETS),
    parameters=PARAMETERS,
    ui=UI_METADATA,
    material_roles=("METAL_PRIMARY",),
    material_profile_id="my_asset",
    collision_strategy=CollisionStrategy("simple_ucx", collision_builder),
    merge_strategy=MergeStrategy(),
    export_behavior=ExportBehavior("SM_MyAsset", "MyAsset"),
    manifest_metadata={"asset_family": "street_furniture"},
    validation_rules=("Documented cross-parameter rule",),
    validator=get_my_asset_dimensions,
    capabilities=frozenset({
        "generate", "regenerate", "delete", "multiple_instances",
        "style_presets", "material_tuning", "component_export",
        "merge_components", "simple_collision", "unreal_fbx_export",
        "json_manifest",
    }),
    generator_version=ADDON_VERSION_STRING,
)
```

Capabilities beschreiben nur implementierte Funktionen. `lod` und
`batch_generation` werden erst gesetzt, wenn die entsprechenden gemeinsamen
Systeme existieren.

### 7. Definition registrieren

Die mitgelieferten Definitionen werden in
`assets/builtin_assets.py::build_builtin_asset_definitions()` gesammelt. Für
einen fest eingebauten Asset-Typ dessen frische Definition in das dort
zurückgegebene Tupel aufnehmen. Dies ist der einzige zentrale Bootstrap-
Eintrag. Keine weiteren Asset-ID-Listen oder `if`/`elif`-Blöcke anlegen.

`ASSET_REGISTRY.register()` lehnt Duplikate ab. Der normale Add-on-Start nutzt
`replace_all()`, damit ein Reload keine doppelten Altregistrierungen behält.

Die Datei `generators/asset_generator_template.py` darf nicht in die
Bootstrap-Liste aufgenommen werden. Der Test prüft explizit, dass
`example_asset` unsichtbar bleibt.

### 8. UI anbinden

`AssetUIMetadata` enthält:

- stabilen Enum-Wert `selection_identifier`;
- `property_group_name` und die statische `property_group_type`;
- getrennten Tuning-Property-Namen;
- Generate-/Regenerate-Operator;
- geordnete Parametergruppen und Icon.

Neue Assets verwenden im Regelfall die bereits registrierten Operatoren:

```python
generate_operator="blendertool.generate_registered_asset"
regenerate_operator="blendertool.regenerate_registered_asset"
```

`ui/main_panel.py` setzt deren versteckte `asset_id` automatisch. Die drei
Lampen behalten aus Rückwärtskompatibilität ihre öffentlichen alten
Operator-IDs. Eine neue Panel-Fallunterscheidung ist nicht erforderlich.

### 9. Collision anbinden

Eine Collision-Strategie erhält das `PreparedAsset` aus
`export/export_preparation.py` und liefert eine Sequenz aus
`((vertices, faces), shape_label)`. Wiederverwendbare Box- und
Zylinderprimitive stehen in `export/collision_generation.py`. Komponenten
werden dort über `PreparedComponent.component_role` gruppiert.

Die Strategie wird lokal als `CollisionStrategy` in der Definition
eingetragen. `create_simple_collision()` enthält keine Asset-ID-Tabelle.
Collisionobjekte erhalten automatisch:

- Unreal-Namen `UCX_<SM-Assetname>_<Index>`;
- `blender_tool_collision_role = "UCX"`;
- `blender_tool_temporary = true`;
- dieselbe Asset- und Instanz-ID wie die Quelle;
- keine Materialien.

Collision bleibt in 0.13 an `merge_components=True` gebunden. Alternative
Strategien sind im Modell vorgesehen, aber noch nicht implementiert.

### 10. Merge und Export bestimmen

`MergeStrategy` gibt an, ob Komponentenmodus, Merge-Modus und der Default
unterstützt werden. Der gemeinsame Export verändert ausschließlich temporäre
Kopien. Generatoren dürfen Quellobjekte nicht für den Export duplizieren oder
Modifier auf Quellen anwenden.

`ExportBehavior` definiert:

- Unreal-Assetname mit `SM_`-Präfix;
- Unterordnername für Batch-Export;
- optional abweichenden Dateistamm;
- FBX- und Manifestfähigkeit.

Das exportierte Hauptmesh liegt im Root-lokalen Raum, wird unten auf `Z = 0`
normalisiert und besitzt Location/Rotation `0` sowie Scale `1`. Diese Regeln
dürfen asset-spezifisch nur über einen dokumentierten späteren Export-Hook
verändert werden; 0.13 implementiert keinen solchen Sonderfall.

### 11. Manifest ergänzen

`manifest_metadata` muss klein, JSON-kompatibel und stabil sein. Der gemeinsame
Writer ergänzt automatisch:

- `asset_id`, Anzeigename und Kategorie;
- Variante und Instanz-UUID;
- Capabilities und Generatorversion;
- Abmessungen, Komponenten- und Materialrollen;
- Merge, Collision, Style und FBX-Einstellungen.
- validierte Parameter, Materialslots, Collision-Komponenten, exportierte
  Objekte, Bounds und Pivotinformationen.

Keine Blender-Datablocks, Callables oder nicht endlichen Zahlen in
`manifest_metadata` ablegen.

Wenn ein Asset zusätzlich dynamische, aus seinen kanonischen Parametern
ableitbare Vertragsdaten benötigt, kann `AssetDefinition.manifest_builder`
eine reine Funktion aufnehmen. Sie erhält ein Parameter-Dictionary und liefert
ein JSON-kompatibles Mapping, das Export- und Batchmanifeste additiv unter
`asset_contract` speichern. Der Builder darf keine Blender-Datablocks lesen,
keine Dateien schreiben und keine bestehenden Top-Level-Schlüssel ersetzen.
`road_straight` ist das Referenzbeispiel: Profil-ID, Anschlüsse, Achsen, Raster,
Materialreihenfolge und Toleranzen werden so aus demselben zentralen Vertrag wie
die Geometrie erzeugt.

### 12. Tests erstellen

Die minimale Abdeckung folgt `tests/asset_framework_test.py`:

1. Definition ist genau einmal registriert.
2. Pflichtfelder, Parameter, Varianten und Capabilities sind vollständig.
3. Generate über `definition.create_generator()`.
4. Metadaten auf Root und allen Komponenten.
5. Regenerate derselben UUID, zweimal hintereinander.
6. zwei Instanzen desselben Typs; Regenerate/Delete einer UUID lässt die
   andere unverändert.
7. Koexistenz mit mindestens einem anderen Asset-Typ.
8. temporäres Cleanup.
9. Collision-Metadaten im `prepared_asset(...)`-Kontext.
10. Merge- und Komponentenexport, Manifest und FBX-Roundtrip.
11. Defaultmaße, Objektzahl, Vertexzahl, Material-Slots, Pivot und Bounds.
12. Add-on-Enable/Disable und isolierte ZIP-Installation.

Die vollständigen Befehle stehen am Ende dieses Dokuments.

## Verbindliche Regeln

### Benennung

- Asset-ID: `lower_snake_case`, unveränderlich.
- sichtbares Mesh: `SM_<PascalAsset>_<Role>`.
- Root: `SM_<PascalAsset>_Root`.
- Mesh-Datablock: `<Objektname>_Mesh`.
- Material: `BT_MAT_<PascalAsset>_<MaterialRole>`.
- UCX: `UCX_<ExportAssetName>_<zweistelliger Index>`.
- Export: Definition aus `ExportBehavior`, nicht lokal zusammengesetzte
  Strings.
- temporäre Collections: Präfix `__BlenderTool_ExportTemp_`.

`assets/naming.py` ist die zentrale Quelle. Objektnamen sind lesbare Namen,
nicht die Quelle für Ownership.

### Collection-Struktur

Aus Rückwärtskompatibilität zu 0.10 speichert die Blender-Adapterebene alle
dauerhaften Roots und Komponenten direkt in `BlenderTool_Generated`. Die
Collection trägt `blender_tool_storage_layout = "FLAT_COMPATIBLE_0_11"`.
Instanzen werden logisch über Metadaten gruppiert. Die Helfer
`asset_collection_name()` und `instance_collection_name()` reservieren bereits
konforme Namen, werden aber auch in 0.13 nicht zur Umstrukturierung alter Szenen
verwendet.

Exportkopien und UCX-Objekte liegen nur in einer temporären Exportcollection
und werden in `finally` entfernt.

### Custom Properties

Jeder verwaltete Root und jede Komponente besitzt:

| Property | Bedeutung |
|---|---|
| `blender_tool_generated` | verwaltetes Objekt |
| `blender_tool_generator` | 0.10-kompatible Asset-ID |
| `blender_tool_asset_id` | primäre stabile Asset-ID |
| `blender_tool_asset_type` | defensiver Altvertrag |
| `blender_tool_asset_variant` | stabile Varianten-ID |
| `blender_tool_instance_id` | UUID der konkreten Instanz |
| `blender_tool_component_role` | semantische Komponentenrolle |
| `blender_tool_generator_version` | erzeugende BlenderTool-Version |
| `blender_tool_export_role` | `NONE`, `VISIBLE` oder `HELPER` |
| `blender_tool_collision_role` | `NONE` oder `UCX` |
| `blender_tool_temporary` | temporärer Lebenszyklus |
| `blender_tool_canonical_name` | suffixfreier technischer Name |

0.10-Roots werden beim Lifecycle- oder Exportzugriff defensiv migriert. Kinder
erhalten dieselbe neue UUID. Fremdobjekte werden nicht migriert.

### Pivot, Maße und Transformationen

- Generatorwerte sind Meter.
- Root-Pivot liegt am unteren Mittelpunkt des Assets.
- Dauerhafte Komponenten behalten Identity-Transform und liegen als Meshdaten
  im Root-lokalen Raum.
- Alle Komponenten hängen direkt unter genau einem Root.
- Regenerate einer expliziten Instanz behält die Root-Weltmatrix.
- Keine negativen oder nicht angewendeten Scales als Generatorstandard.
- Exportkopien werden auf Identity transformiert und unten normalisiert.

### Material-Slots

- Jede sichtbare Komponente besitzt eine gültige Materialrolle.
- `assign_materials()` wird einmal nach vollständiger Geometrieerzeugung
  aufgerufen.
- Slotreihenfolge und verwendete Namen sind Regressionstestbestandteil.
- Merge dedupliziert Slots nach Materialdatablock, nicht nach losem String.
- Collisionobjekte besitzen keine Slots.

### Cleanup und Seiteneffekte

- Bei Fehlern alle in diesem Build erzeugten Objekte und unbenutzten Meshes
  entfernen.
- Temporäres immer über den gemeinsamen Exportkontext oder
  `cleanup_temporary_data()` aufräumen.
- Keine Änderung fremder Auswahl, aktiver Objekte oder nicht verwalteter
  Collections hinterlassen.
- Keine globalen Handler oder Timer aus einem Generator registrieren.
- Keine direkte Abhängigkeit von einer anderen Generatorimplementierung.
- Gemeinsame Style-, Material- und Exportmodule nicht aus einem Generator
  zurückimportieren oder mutieren.
- Verwaltete Materialien bleiben absichtlich zur stabilen Wiederverwendung im
  Blend-Dokument und werden aktualisiert statt dupliziert.

### LOD-Unterstützung

Das gemeinsame LOD-Modell ist nicht Teil einer konkreten Asset-Definition und
benötigt keine Asset-ID-Verzweigung. Jeder produktive Generator wählt genau
eine der folgenden Integrationsstufen.

#### 1. Keine besondere LOD-Unterstützung

Nichts implementieren. `BaseGenerator.native_lod_indices` ist leer und
Generate, Regenerate, Delete, Material Tuning sowie Export ohne aktivierte LODs
bleiben unverändert. Wird in der UI `AUTO` gewählt, verwendet das Asset den
gemeinsamen Fallback. Die Capability `lod` darf nur gesetzt werden, wenn der
Asset-Typ sichtbare Meshrollen besitzt und der gemeinsame Fallback durch einen
realen Blender-Test bestanden ist.

#### 2. Gemeinsamen Fallback verwenden

Keine Generator-API überschreiben. Tests müssen mindestens ein Asset mit
`LOD_STRATEGY_FALLBACK` durch `generate_lods()` schicken und prüfen:

- LOD0-Objekt- und Meshpointer bleiben unverändert;
- Collisionrollen werden nie kopiert;
- kleine, explizit geschützte und Multi-Material-Komponenten bleiben erhalten;
- Slots, Pivot, Transform und Bounds bleiben stabil;
- Triangle-, Budget-, Silhouetten- und Meshchecks stehen im Ergebnis;
- eine identische Wiederholung liefert identische Namen und Strukturwerte.

Asset-spezifisch wichtige Rollen können in `LODLevelDefinition.protected_roles`
geschützt werden. `allowed_roles` begrenzt umgekehrt die einzigen Rollen, die
reduziert werden dürfen. Eine Rolle darf nicht in beiden Mengen liegen.

#### 3. Einen oder mehrere native Hooks implementieren

Unterstützte Indizes deklarieren und den optionalen Hook implementieren:

```python
class ExampleAssetGenerator(BaseGenerator):
    native_lod_indices = frozenset({1, 2})

    def build_native_lod(self, context, index, source_root, collection):
        # Gespeicherte LOD0-Parameter lesen, vorhandene Builder wiederverwenden,
        # gezielt Segmente/Details reduzieren und in collection erzeugen.
        return lod_root
```

Der zurückgegebene Root muss dieselbe Asset-ID, Variante und Instanz-UUID
verwenden, unter `source_root` mit Identity-Lokaltransform liegen und direkte
sichtbare Meshkinder mit expliziten Komponenten- und Materialrollen besitzen.
Der Hook darf keine Collision erzeugen, keine LOD0-Datablocks referenzierend
mutieren und keine eigenen finalen Namen erfinden; `lod/generation.py` setzt
die zentralen `_LOD1`- bis `_LOD3`-Namen.

Ein bewusst entfallener Material-/Komponentenrolle wird im Qualitätsresultat
als `removed_component_roles` dokumentiert. Slots beibehaltener Rollen müssen
in gleicher Reihenfolge bestehen bleiben. Kritische Qualitätsfehler führen bei
aktivem `fallback_on_native_failure` zum gemeinsamen Fallback, andernfalls zum
vollständigen Abbruch und Stage-Cleanup.

`ParkBenchGenerator.build_native_lod()` ist das reale Referenzbeispiel. Es
liest die auf LOD0 gespeicherten Parameter, verwendet dieselben Meshbuilder und
Materialpfade und reduziert Rundprofilsegmente, Kurvenschritte, Bevels,
Zierrolle, Fastener und ab LOD2 den Mittelträger.

## Beispiele

### Minimales vollständiges Beispiel

Das ausführbare Definitionsgerüst ist
`generators/asset_generator_template.py::build_template_asset_definition()`.
Es ist vollständig genug, um Vertragstests auszuführen, aber sein Generator
wirft absichtlich `NotImplementedError`, bis eine Kopie echte Geometrie baut.

### Mehrere Varianten

Das Template registriert `default` und `wide`. Im Generator wird ausschließlich
`self._active_variant` ausgewertet. Beide Varianten müssen denselben
Ownership-, Material- und Cleanup-Vertrag erfüllen.

### Mehrere Materialrollen

Das Template listet exemplarische Rollen. Eine produktive Definition darf nur
Rollen registrieren, die in `materials/material_roles.py` und in ihrem lokalen
Profil implementiert sind. `park_bench` zeigt die Kombination `WOOD`,
`PAINTED_METAL` und `FASTENER`, ohne die Lampenprofile um ungenutzte Einträge zu
erweitern.

### Asset-spezifische Parameter

Der Template-Parameter `width` enthält Typ, Default, Bereich, Schrittweite,
Einheit, Gruppe und Regenerate-Relevanz. Die reale Blender-Property muss
dieselben Werte besitzen; der Validator erzeugt den unveränderlichen Snapshot.

### Reales Referenzbeispiel: Park Bench

Die vollständige 0.12-Referenz ist auf vier lokale Bausteine verteilt:

- `assets/park_bench.py` definiert ID, Kategorie, zwei Varianten, Parameter,
  UI, Materialrollen, Collision, Merge, Export, Manifest und Capabilities;
- `properties/park_bench_properties.py` enthält zentrale Defaultmaße,
  statische Properties und Querprüfungen;
- `generators/park_bench_generator.py` erzeugt `slatted_back` und `backless`,
  löst Style-Entscheidungen ausschließlich aus numerischen Werten auf und
  registriert die lokale rollenbasierte UCX-Strategie;
- `tests/park_bench_test.py` prüft beide Varianten und alle Styles, identische
  Geometrie bei identischen Werten trotz anderer Preset-Namen, Lifecycle,
  Materialien, Collision, Komponenten-/Merge-FBX und Manifest.

Die Komponentenrollen `SEAT_SLATS`, `BACK_SLATS`, `LEFT_SUPPORT`,
`RIGHT_SUPPORT`, `CENTER_SUPPORT` und `FASTENERS` werden explizit gesetzt. Bei
Slatted Back bilden Bein, Armlehne und rückwärtige Rückenstütze innerhalb der
beiden Support-Rollen jeweils einen integrierten Seitenrahmen. Collision
gruppiert diese Rollen und verwendet keine Namenssuche. Maße, Budgets und
bekannte Grenzen stehen in `docs/PARK_BENCH_TECHNICAL.md`.

### Reales Referenzbeispiel: Public Trash Can

`public_trash_can` zeigt in 0.13 dieselben Verträge für radiale und hohle
Assets:

- `assets/public_trash_can.py` registriert ausschließlich lokale Parameter,
  Rollen, Collision, Export und Manifestdaten;
- `generators/public_trash_can_generator.py` fasst alle geraden Lamellen sowie
  alle geneigten oberen Streben jeweils in einer semantischen Komponente
  zusammen. Gleichmäßige Winkelverteilung ersetzt Einzelobjekte;
- der Liner ist ein geschlossenes Gefäß mit Außenwand, Innenwand, Boden und
  Rand. Der annular aufgebaute Top-Ring lässt die Einwurfmitte offen, ohne
  non-manifold Einzelkomponenten zu erzeugen;
- kontrollierte Überlappungen zwischen Ringen und Lamellen bleiben beim
  generischen Merge erhalten. Der Export arbeitet ausschließlich auf
  temporären Kopien und dedupliziert Materialslots;
- das Profil verwendet vorhandene Rollen für dunkle Lamellen, helle Ringe und
  den matten Liner. Wiederholte Elemente erhalten kein eigenes Material;
- `public_trash_can_collision()` erzeugt über den generischen
  `cylinder_geometry()`-Helfer genau ein geschlossenes konvexes UCX-Primitive.

Meshqualität, Innen-/Außennormalen, Open-Top-Roundtrip, Maße und Budgets stehen
in `docs/PUBLIC_TRASH_CAN_TECHNICAL.md`. Das Beispiel benötigt keine
Asset-ID-Verzweigung in UI, Lifecycle, Materialsystem, Export oder Manifest.

## Prüfcheckliste

- [ ] stabile, eindeutige Asset-ID festgelegt
- [ ] statische PropertyGroup und unveränderlicher Snapshot vorhanden
- [ ] Parameterdefinitionen stimmen exakt mit Blender-Properties überein
- [ ] Varianten lokal und eindeutig definiert
- [ ] Generator implementiert nur `build_asset()` und lokale Helfer
- [ ] alle Objekte werden sofort getaggt und direkt an den Root geparentet
- [ ] Materialrollen und vollständiges Profil vorhanden
- [ ] Collision-Strategie nutzt Komponentenrollen
- [ ] Merge- und Komponentenmodus festgelegt
- [ ] Exportnamen sind Unreal-konform
- [ ] Manifest-Metadaten sind JSON-kompatibel
- [ ] generische Operatoren und registry-gesteuerte UI verwendet
- [ ] Generate funktioniert
- [ ] Regenerate funktioniert und behält die Instanz-UUID
- [ ] wiederholtes Regenerate funktioniert
- [ ] Delete für Typ und einzelne Instanz funktioniert
- [ ] mehrere Instanzen beeinflussen sich nicht
- [ ] parallele Asset-Typen beeinflussen sich nicht
- [ ] Style-Presets funktionieren
- [ ] Material-Tuning funktioniert und bleibt profilisoliert
- [ ] Fallback-LOD oder native Hooks mit realer Geometrie getestet
- [ ] LOD0 bleibt unverändert; LOD-Namen und Wiederholung sind deterministisch
- [ ] LOD-Qualität, Materialslots, Pivot/Bounds und Collision-Trennung geprüft
- [ ] Collision funktioniert und ist konvex/materiallos
- [ ] Merge funktioniert und Material-Slots bleiben korrekt
- [ ] Komponentenexport funktioniert
- [ ] FBX-Export und Roundtrip funktionieren
- [ ] Manifest ist valide und vollständig
- [ ] Pivot, Maße, Achsen und Transforms sind korrekt
- [ ] keine temporären Objekte, Meshes oder Collections bleiben zurück
- [ ] Headless-Frameworktest besteht
- [ ] vollständiger Smoke-/Regressionstest besteht
- [ ] Add-on-Enable/Disable-Test besteht
- [ ] Release-ZIP-Audit besteht
- [ ] isolierter ZIP-Installationstest besteht
- [ ] `batch_generation` nur bei kontrolliertem Parametervertrag angegeben
- [ ] Batch-Vorvalidierung, Generierung, Export und Cleanup automatisiert getestet
- [ ] `lod` nur bei bestandenem nativen oder generischen LOD-Vertrag angegeben
- [ ] installierter ZIP-Batch-Smoke-Test deckt die neue Capability ab

## Batch- und Capability-Vertrag

`batch_generation` ist optional und darf erst nach einem realen Test in
`AssetDefinition.capabilities` stehen. Jede Batch-Definition benötigt:

- eine vollständige `parameters`-Whitelist mit Datentyp, Default, Grenzen,
  Enum-Identifiern und Varianten-Sichtbarkeit;
- einen reinen `batch_parameter_validator`, der den vollständigen Snapshot mit
  denselben asset-spezifischen Querbedingungen wie die Blender-PropertyGroup
  validiert;
- einen Generator, der in einer kontrollierten Headless-Szene ohne Auswahl,
  Viewport oder Editor-Context erzeugt und vollständig bereinigt werden kann;
- getesteten Merge-/Komponentenexport und, falls angegeben, die registrierte
  Collision-Strategie;
- Batchtests für gültige Overrides, unbekannte Namen, falsche Typen, Grenzen,
  Varianten, Laufzeitrollback, eindeutige Ausgaben und installierte ZIP-Nutzung.

Batchcode darf nur Namen aus der validierten Definition auf die zugehörige
PropertyGroup anwenden. Ungeprüftes JSON-`setattr`, frei programmierbare
Parameter und asset-spezifische Parallelpipelines sind unzulässig.

`lod` bleibt ebenfalls optional. Es setzt erfolgreichen nativen oder
generischen LOD1-Test, stabile Rollen, Pivot/Bounds, Materialslots,
Collision-Trennung und Batchexport voraus. Eine Capability ohne
Implementierungs- und Testnachweis wird nicht registriert. Der vollständige
Batchvertrag steht in `docs/BATCH_GENERATION.md`.

## Verbindliche Testbefehle

Aus dem Repository-Root mit Blender 4.5.1 LTS:

```powershell
& "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" `
  --background --factory-startup --python-exit-code 1 `
  --python tests/addon_installation_test.py

& "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" `
  --background --factory-startup --python-exit-code 1 `
  --python tests/asset_framework_test.py

& "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" `
  --background --factory-startup --python-exit-code 1 `
  --python tests/park_bench_test.py

& "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" `
  --background --factory-startup --python-exit-code 1 `
  --python tests/public_trash_can_test.py

& "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" `
  --background --factory-startup --python-exit-code 1 `
  --python tests/road_straight_test.py

& "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" `
  --background --factory-startup --python-exit-code 1 `
  --python tests/lod_system_test.py

& "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" `
  --background --factory-startup --python-exit-code 1 `
  --python tests/blender_smoke_test.py
```

Der letzte Befehl umfasst Material-, Export-, Manifest- und
FBX-Roundtrip-Regressionen. Danach Release bauen und exakt dieses Archiv
isoliert installieren:

```powershell
& "C:/Program Files/Blender Foundation/Blender 4.5/4.5/python/bin/python.exe" `
  tools/package_addon.py

& "C:/Program Files/Blender Foundation/Blender 4.5/4.5/python/bin/python.exe" `
  tests/zip_installation_test.py `
  --zip D:/Programmierung/BlenderTool-dist/BlenderTool-0.15.0.zip `
  --blender "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe"
```
