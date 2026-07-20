# Generisches hybrides LOD-System

Stand: BlenderTool 0.15.0, Blender 4.5.1 LTS.

## Architektur und Stufen

Das LOD-System ist assetübergreifend in `lod/model.py`, `lod/quality.py` und
`lod/generation.py` implementiert. Es kennt genau vier zentral benannte Stufen:

| Stufe | Bedeutung | produktive Geometrie |
|---|---|---|
| `LOD0` | unverändertes Basisasset | ja |
| `LOD1` | leichte Vereinfachung | nein, verwaltete LOD-Kopie |
| `LOD2` | mittlere Vereinfachung | nein, verwaltete LOD-Kopie |
| `LOD3` | starke Vereinfachung | nein, verwaltete LOD-Kopie |

`LOD0` ist zwingend aktiv, verwendet ausschließlich `SOURCE`, hat das
Reduktionsziel `1.0` und wird nie durch Decimation oder einen alternativen
Generatorpfad ersetzt. Zusätzliche Stufen liegen als eigene, über
`blender_tool_lod_index` markierte Hierarchien unter dem produktiven Root.

`LODConfiguration`, `LODLevelDefinition`, `LODQualityProfile` und
`LODCleanupRules` validieren Indizes, zentrale Namen, Strategien, Ratios,
absolute Budgets, Toleranzen, Rollenlisten und widersprüchliche
Protected-/Allowed-Rollen beim Erstellen der Konfiguration. Die Profile sind:

| Profil | LOD1/LOD2/LOD3-Zielratio | Silhouette | Bounds |
|---|---|---|---|
| `silhouette` | 0,78 / 0,58 / 0,38 | 2,5 % | 1,2 % |
| `balanced` | 0,68 / 0,45 / 0,25 | 4,5 % | 2,0 % |
| `aggressive` | 0,58 / 0,34 / 0,16 | 8,0 % | 3,5 % |

Ein relatives Ziel kann durch ein positives absolutes Triangle-Budget ergänzt
werden; das strengere Ziel gilt. Budgettoleranzen sind profilabhängig.

## Strategieauswahl und native Hooks

Jede zusätzliche Stufe verwendet `AUTO`, `NATIVE` oder `FALLBACK`. `AUTO`
bevorzugt einen nativen Hook, wenn `supported_native_lod_indices()` die Stufe
meldet. Sonst wird der gemeinsame Fallback verwendet. Ein explizites `NATIVE`
fällt standardmäßig kontrolliert zurück, wenn der Hook fehlt, eine Exception
auslöst oder einen kritischen Qualitätsvertrag verletzt. Angeforderte und
tatsächlich verwendete Strategie sowie der Fallbackgrund werden gespeichert.

`BaseGenerator.native_lod_indices` ist leer. Bestehende Generatoren ohne Hook
bleiben daher unverändert. Optional implementiert ein Generator:

```python
native_lod_indices = frozenset({1, 2})

def build_native_lod(self, context, index, source_root, collection):
    ...
    return lod_root
```

`ParkBenchGenerator` implementiert `LOD1` bis `LOD3` nativ. Er rekonstruiert
die Bank aus den in LOD0 gespeicherten Generatorparametern, behält Sitz- und
Rückenlatten sowie die tragende Außensilhouette und reduziert gezielt:

- Segmente der gerundeten Seitenprofile;
- Abtastschritte der Kurven;
- Bevel-Segmente und ab LOD2 die Bevel-Breite;
- Seitenzierrollen, geringere Fastener-Dichte in LOD1 und keine
  Befestigungsköpfe ab LOD2;
- den silhouettenirrelevanten Mittelträger ab LOD2.

Materialzuweisung und vorhandene Builder werden wiederverwendet. Der Hook
erzeugt keine Collision und mutiert LOD0 nicht.

`RoadStraightGenerator` implementiert ebenfalls LOD1 bis LOD3 nativ. Er liest
die kanonischen LOD0-Parameter und baut dasselbe Anschlussprofil mit weniger
kollinearen Längsstützringen neu. Anschlusspositionen, Fahrbahnhöhe,
Gesamtprofil, Pivot, Rollen und Materialslots bleiben exakt. LOD2 verwendet
jeden zweiten Markierungsstrich, LOD3 einen mittigen Strich. Die
Anschlussbereiche werden nicht automatisch reduziert; Collision entsteht
weiterhin ausschließlich aus dem zentralen LOD0-Straßenvertrag.

`RoadCurveGenerator` rekonstruiert LOD1 bis LOD3 ebenfalls nativ aus demselben
Straßenprofil. Die gemeinsame analytische Bogeninfrastruktur erzeugt für jede
Stufe exakte Start- und Endquerschnitte; nur die inneren Winkelstationen werden
von 32 auf 20, 12 und 6 Segmente reduziert. LOD0/LOD1 behalten alle
vollständigen distanzphasigen Dashes, LOD2 jeden zweiten und LOD3 genau den dem
Bogenmittelpunkt nächsten vollständigen Dash. Pivot, `(0,0,0)`- und
`(16,16,0)`-Connector, Tangenten, Profilbreiten, Höhen, Rollen und Slots bleiben
unverändert. Die sechs Collision-Segmente pro aktivem Kollisionsband stammen
unabhängig von LOD immer aus dem Basisvertrag.

`RoadIntersectionGenerator` rekonstruiert die vierfach rotationssymmetrische
Kreuzung nativ. Eine kanonische Ecke wird für jede Stufe exakt viermal gedreht;
die Ecksegmente sinken von 12 auf 8, 4 und 1, die koplanaren Armstützen von 6
auf 4, 2 und 1. Connectoren, lineare Anschlussquerschnitte, 2-m-Eckradius,
Pivot, Zentrum, Fahrbahnhöhe, Profil-ID, Bounds, Rollen und Slots bleiben exakt.
LOD2 verwendet jedes zweite begrenzte Arm-Dash-Intervall, LOD3 genau einen
identischen Dash pro Arm. Die 9 beziehungsweise 21 UCX-Körper werden weiterhin
ausschließlich aus dem LOD0-Vertrag erzeugt.

Die abgenommenen Vollprofilmetriken LOD0–LOD3 sind 720/1.388, 528/1.004,
336/620 und 200/348 Vertices/Dreiecke. Alle vier Stufen bleiben geschlossen,
manifold, degeneratfrei und besitzen dieselbe Rollen- und Materialreihenfolge.

## Kontrollierter gemeinsamer Fallback

Der Fallback wird unter Blender 4.5.1 mit einem `COLLAPSE`-Decimate-Modifier
auf einer vollständig unabhängigen, bereits evaluierten Meshkopie ausgeführt.
Die Reihenfolge lautet:

1. sichtbare, nicht als Collision markierte LOD0-Komponenten ermitteln;
2. Modifier ausschließlich in einer ausgewerteten Meshkopie anwenden;
3. Root-, Parent- und Komponentenmatrizen unverändert übernehmen;
4. geschützte Komponenten und das globale Restbudget bestimmen;
5. nur zulässige Komponenten deterministisch decimieren;
6. Doubles innerhalb der zentralen Distanz zusammenführen, degenerierte
   Flächen und lose Geometrie entfernen, Normalen neu berechnen und validieren;
7. Qualitätsvertrag prüfen;
8. bei kritischer Silhouetten- oder Geometrieverletzung bis zu zwei sicherere
   Ratios testen;
9. erst nach erfolgreicher Prüfung die bisherigen LODs atomar ersetzen.

Eine Komponente wird nicht reduziert, wenn ihre Rolle geschützt oder nicht
erlaubt ist, sie höchstens 24 Triangles besitzt oder mehrere tatsächlich
verwendete Materialindizes enthält. Der letzte Fall bewahrt Materialgrenzen
vollständig, statt sie durch einen Collapse über Slotgrenzen zu riskieren.
Materialslots werden nie sortiert oder entfernt. Alle LODs referenzieren die
vorhandenen Materialdatablocks; Material Tuning aktualisiert sie ohne
LOD-Neugenerierung oder Materialduplikate.

Protected-Rollen haben Vorrang vor dem Budget. Kann ein Budget deshalb nicht
erreicht werden, wird `triangle_budget` als Warnung im Ergebnis und Manifest
geführt. Leere Meshes, nicht finite Koordinaten, ungültige Normalen,
Degenerates, Materialslotwechsel, Pivot-/Transformfehler sowie überschrittene
Silhouetten- oder Boundsgrenzen sind kritisch und verhindern den Austausch
beziehungsweise Export der fehlerhaften Stufe.

## Qualitätsvertrag

`lod/quality.py` wertet Quell- und Ergebnisgeometrie über den Depsgraph aus und
prüft:

- Ausgangs-/Ergebnis-Triangles, tatsächliche Reduktion und Zielbudget;
- Bounds und Root-/Komponententransformationen;
- Pivottranslation;
- Slotreihenfolge je beibehaltener Komponentenrolle;
- endliche Koordinaten, gültige Normalen, Degenerates und lose Vertices;
- Non-Manifold-Kanten als Warnung oder profilabhängig kritisch;
- leere oder vollständig zerstörte Ergebnisse.

Die Silhouette wird nicht gerendert. Sechs zentrale Ansichtsrichtungen
(`X`, `Y`, `Z`, zwei XY-Diagonalen und eine XZ-Diagonale) projizieren alle
Vertices. Pro Ansicht werden 16 deterministische Support-Richtungen der
konvexen Außenkontur verglichen. Das Verfahren ist headless-stabil und erkennt
Bounds-/Außenkonturänderungen, aber keine Löcher oder konkaven Innendetails,
die innerhalb derselben konvexen Hülle liegen. Solche Details und sichtbares
Popping bleiben Bestandteil der manuellen Unreal-Prüfung.

Die Headless-Defaultmessung mit `balanced` ergibt:

| Asset/Pfad | Stufe | Triangles | Reduktion | Budget | Silhouette | Bounds |
|---|---:|---:|---:|---:|---:|---:|
| Park Bench, nativ | LOD0 | 7.580 | – | – | – | – |
| Park Bench, nativ | LOD1 | 4.140 | 45,383 % | 5.154 | 0,005591 | 0,005591 |
| Park Bench, nativ | LOD2 | 1.044 | 86,227 % | 3.411 | 0,007943 | 0,005591 |
| Park Bench, nativ | LOD3 | 468 | 93,826 % | 1.895 | 0,009629 | 0,000000 |
| Public Trash Can, Fallback | LOD0 | 4.920 | – | – | – | – |
| Public Trash Can, Fallback | LOD1 | 3.336 | 32,195 % | 3.345 | 0,001297 | 0,001297 |
| Public Trash Can, Fallback | LOD2 | 2.206 | 55,163 % | 2.214 | 0,002279 | 0,001297 |
| Public Trash Can, Fallback | LOD3 | 1.228 | 75,041 % | 1.230 | 0,006725 | 0,000897 |
| Straight Road, nativ | LOD0 | 524 | – | – | – | – |
| Straight Road, nativ | LOD1 | 284 | 45,802 % | 357 | 0,000000 | 0,000000 |
| Straight Road, nativ | LOD2 | 152 | 70,992 % | 236 | 0,000000 | 0,000000 |
| Straight Road, nativ | LOD3 | 72 | 86,260 % | 131 | 0,000000 | 0,000000 |
| Road Curve, nativ | LOD0 | 1.468 | – | – | – | – |
| Road Curve, nativ | LOD1 | 948 | 35,422 % | 998 | 0,000443 | 0,000000 |
| Road Curve, nativ | LOD2 | 540 | 63,215 % | 660 | 0,000706 | 0,000000 |
| Road Curve, nativ | LOD3 | 272 | 81,471 % | 367 | 0,010634 | 0,000000 |
| Road Intersection, nativ | LOD0 | 1.388 | – | – | – | – |
| Road Intersection, nativ | LOD1 | 1.004 | 27,666 % | 944 | 0,000000 | 0,000000 |
| Road Intersection, nativ | LOD2 | 620 | 55,331 % | 625 | 0,000000 | 0,000000 |
| Road Intersection, nativ | LOD3 | 348 | 74,928 % | 347 | 0,000000 | 0,000000 |

Triangles sind ausgewertete Mesh-Triangles einschließlich der auf LOD0
vorhandenen Modifier. Andere Style-/Parameterwerte erzeugen entsprechend
andere, im jeweiligen Manifest festgehaltene Messwerte.

## Lifecycle und Cleanup

LOD-Erzeugung läuft in einer eindeutig benannten Stage-Collection. Erst wenn
alle angeforderten Stufen nichtkritisch sind, werden alte Stufen entfernt,
zentrale Namen erneut gesetzt und neue Objekte nach
`BlenderTool_Generated` verschoben. Gleiche Eingaben liefern gleiche Rollen,
Namen, Topologiekennzahlen, Slots, Pivots und Bounds; es entstehen keine
`.001`-Suffixketten. Fehler entfernen Stage-Objekte, Meshes und Collections.

Regenerate oder Delete des Basisassets entfernt seine zusätzlichen Stufen über
dieselbe Instanz-UUID. Material Tuning verändert nur gemeinsam verwendete
Materialien. **Remove LODs** entfernt ausschließlich LOD1 bis LOD3. Add-on
Disable/Enable ändert persistente Szenendaten nicht; die Metadaten bleiben beim
erneuten Aktivieren lesbar.

## Unreal-Namen, FBX und Collision

Zentrale Namen sind:

- LOD0: `SM_Asset` und `SM_Asset.fbx`;
- LOD1: `SM_Asset_LOD1` und `SM_Asset_LOD1.fbx`;
- LOD2: `SM_Asset_LOD2` und `SM_Asset_LOD2.fbx`;
- LOD3: `SM_Asset_LOD3` und `SM_Asset_LOD3.fbx`.

Im Komponentenmodus erhält auch jede Komponente den Suffix `_LOD1`, `_LOD2`
oder `_LOD3`. Im Merge-Modus enthält jede Datei genau das gleichnamige
zusammengeführte Static-Mesh-Objekt. Selected und All verwenden dieselben
Helfer. All legt die Dateien wie bisher in Asset-Unterordnern ab.

Separate Dateien wurden bewusst gewählt: Blender 4.5.1 bildet die für Unreal
relevante Static-Mesh-LOD-Group-Semantik nicht so eindeutig ab wie die
bestehende objektbasierte FBX-Pipeline. Die getrennten Dateien lassen sich in
Unreal über **Import LOD Level** reproduzierbar zuordnen und erhalten den
Export ohne aktivierte LODs unverändert.

UCX bleibt strikt unabhängig. Collision wird nur aus LOD0 erzeugt, nie
reduziert, nie mit einer visuellen Stufe gemergt und nur in `SM_Asset.fbx`
exportiert. Namen wie `UCX_SM_Asset_00` bleiben unverändert. Zusätzliche
LOD-Dateien enthalten keine UCX-Objekte; das Manifest verweist auf die einmalige
LOD0-Zuordnung.

## Manifest

Ohne **Export Generated LODs** bleibt die bisherige Top-Level-Struktur erhalten;
`export_lods` ist lediglich eine additive Exportoption. Bei aktivem Export
kommt `lod_system` hinzu:

```json
{
  "lod_system": {
    "enabled": true,
    "file_structure": "separate_fbx_per_lod",
    "collision_exported_once": true,
    "collision_file": "SM_ParkBench.fbx",
    "levels": [
      {
        "lod_index": 1,
        "lod_name": "LOD1",
        "asset_name": "SM_ParkBench_LOD1",
        "requested_strategy": "AUTO",
        "used_strategy": "NATIVE",
        "source_triangles": 7580,
        "result_triangles": 4140,
        "target_budget": 5154,
        "quality": {"status": "PASS", "failed_checks": []},
        "material_slots": [],
        "collision_exported_in_this_file": false
      }
    ]
  }
}
```

Die tatsächlichen Werte hängen von Variante und Style ab. Pro Stufe werden
Konfiguration, Cleanup, Toleranzen, Checks, Bounds, Pivot, Transformation,
Slots, Rollen, Objektnamen, Warnungen sowie Fehler-/Fallbackstatus gespeichert.

## Manuelle Unreal-Prüfung

1. `SM_Asset.fbx` als Static Mesh mit Import Scale `1.0` importieren.
2. Automatische Collision deaktivieren und prüfen, dass nur die erwarteten
   `UCX_SM_Asset_..`-Primitiven aus LOD0 zugeordnet sind.
3. Im Static Mesh Editor über **LOD Import > Import LOD Level 1**
   `SM_Asset_LOD1.fbx` wählen; LOD2/LOD3 entsprechend ergänzen.
4. Triangle-Anzeigen und Screen-Size-Schwellen prüfen.
5. Zwischen allen Stufen wechseln und Außenkontur, kleine semantische Teile,
   sichtbares Popping und Shading kontrollieren.
6. Slotreihenfolge und zugewiesene Material Instances je Stufe vergleichen.
7. Pivot am Bodenmittelpunkt, Bounds und Position ohne Sprung prüfen.
8. Collision-Ansicht aktivieren und bestätigen, dass keine Collision pro LOD
   dupliziert wurde.

Automatisiert abgedeckt sind Blender-FBX-Reimport, Namen, Triangles, Slots,
Identity-Transforms, Bounds und UCX-Abwesenheit in Zusatzstufen. Unreal-spezifische
Screen-Size-Übergänge, Import-UI-Zuordnung und finales Material/Shading müssen
weiterhin manuell geprüft werden.
