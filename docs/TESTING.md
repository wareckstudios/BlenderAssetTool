# BlenderTool 0.15 – Test- und Releaseablauf

Alle Blender-Tests werden aus dem Repository-Root mit Blender 4.5.1 LTS
ausgeführt. `--python-exit-code 1` macht Assertions und unbehandelte Fehler für
CI sichtbar.

## Statische Prüfung

```powershell
& "C:/Program Files/Blender Foundation/Blender 4.5/4.5/python/bin/python.exe" `
  -m compileall -q .
```

## Add-on und Framework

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
  --python tests/road_curve_test.py

& "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" `
  --background --factory-startup --python-exit-code 1 `
  --python tests/road_intersection_test.py

& "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" `
  --background --factory-startup --python-exit-code 1 `
  --python tests/lod_system_test.py

& "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" `
  --background --factory-startup --python-exit-code 1 `
  --python tests/localization_test.py
```

Der Lokalisierungstest prüft Englisch als stabilen Default, vollständige
ENGLISH/GERMAN-Kataloge, englischen Fallback, unbekannte Schlüssel,
ENGLISH → GERMAN → ENGLISH ohne Neustart, lokalisierte RNA-Metadaten und
generische Exportbegriffe. Scene-, Generator-, Material-, LOD- und
Exporteinstellungen sowie Namen, Rollen, Slots, Dateinamen und Manifestdaten
müssen vor und nach dem Sprachwechsel identisch bleiben.

Der Parkbanktest deckt Registrierung, Defaults, beide Varianten mit allen drei
Styles, Style-Namensunabhängigkeit, integrierte Armlehnen-/Seitenrahmen,
Rückenstützen hinter dem Holz, Meshqualität, Vertexbudgets, Materialrollen und
Holztuning, mehrere Instanzen, UUID-/Matrixerhalt, isoliertes Regenerate und
Delete, Lampenkoexistenz, UCX, Komponenten-/Merge-FBX und Manifest ab. Die
Backless-Metriken sind als explizite Regressionswerte festgeschrieben.

Der Mülltonnentest prüft zentrale Defaults und Querbedingungen, radiale
Lamellenabstände, die freie Öffnung, Außen-/Innennormalen des Liners, geschlossene
Manifold-Komponenten, Style-Namensunabhängigkeit, Vertexbudgets,
Materialwiederverwendung und -Tuning, UUID-/Matrixerhalt, Lampen-/Bankkoexistenz,
eine konvexe Zylinder-UCX, Komponenten-/Merge-FBX und Manifest.

Der Straßentest prüft den zentralen V1-Vertrag, Rasterquantisierung, Pivot,
Achsen und strukturierte Anschlüsse, alle unterstützten Sidewalk-/Curb-Profile,
die kontrollierte ungültige Kombination, geschlossene Manifold-Meshes,
Normalen, Degenerates, Bounds, Markierungsabstand und -verteilung,
Materialwiederverwendung, mehrere Instanzen, Fremdasset-Isolation,
profilabhängige UCX, native LOD1–LOD3, komponentenweisen und gemergten Export,
Manifest, echten FBX-Reimport, fünfteiligen Batch und drei ohne Lücke oder
Höhenversatz verbundene Module.

Der Kurventest prüft den zentralen 16-m-/90-Grad-Vertrag, analytische Frames,
Radien und exakte Connectoren, alle Profilvarianten, geschlossene Meshes sowie
Querschnittssamples bei 0, 22,5, 45, 67,5 und 90 Grad. Zusätzlich deckt er die
gemeinsame Markierungsphase über Gerade–Kurve–Gerade, isolierten UUID-Lifecycle,
18 beziehungsweise 6 konvexe UCX-Körper, native LOD1–LOD3, Komponenten- und
Merge-Export, additive Manifeste, einen echten FBX-Reimport, den sechsteiligen
Batch und Speichern/Neuladen einer `.blend`-Datei ab.

Der Kreuzungstest prüft Mittelpunktpivot, vier 12-m-Connectoren, alle vier
Straight-Anschlussquerschnitte, tatsächliche 90°/180°/270°-Punkt-, Flächen-
und Materialsignatursymmetrie,
zusammenhängende und intern trennflächenfreie Fahrbahn, analytische Ecken,
alle Profile sowie die konfliktzonenfreie Markierung. Hinzu kommen isolierter
Straight-/Curve-/Intersection-Lifecycle, explizite Instance-ID, 9/21 konvexe
UCX-Körper, streng sinkende native LODs, Komponenten-/Merge-/LOD-FBX,
additives Manifest, echte Reimports von Basis-, LOD- und Komponenten-FBX, den
achtteiligen Phase-8.3-Batch sowie Save/Reload/Regenerate einer `.blend`-Datei.

Der LOD-Systemtest prüft das generische Datenmodell und seine Fehlerfälle,
native Parkbank-LODs, den gemeinsamen Fallback am strukturell anderen Public
Trash Can, LOD1–LOD3, Protected-Rollen, Budgets, Silhouetten, Bounds, Pivot,
Transforms, Slots, Meshvalidität, Idempotenz, Regenerate- und Material-Tuning-
Verhalten. Zusätzlich laufen Selected und All mit Merge an/aus, Collision nur
in LOD0, additive Manifeste, ein realer FBX-Reimport und vollständiges
temporäres Cleanup.

## Vollständiger Smoke- und FBX-Roundtrip

```powershell
& "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" `
  --background --factory-startup --python-exit-code 1 `
  --python tests/blender_smoke_test.py
```

Der Test erzeugt alle drei Lampen, die Slatted-Back-Parkbank, die
Flared-Open-Top-Mülltonne, Straight Road, Road Curve und Road Intersection,
prüft die
Lampenstandardwerte und ihre etablierten Metriken, Material-Tuning, getrennten
und gemergten Export, UCX, JSON sowie einen separaten FBX-Import in eine zweite
Headless-Blender-Instanz. Maße, Pivot, Achsen, Objektzahl, Slots, Collision und
unerwartete Hilfsobjekte werden dabei geprüft. Für als `open_top` deklarierte
Assets weist der Reimport zusätzlich eine versehentliche Deckelfläche über dem
Öffnungsmittelpunkt zurück.

## Reproduzierbare Blender-Sichtprüfung der Kurve

```powershell
& "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" `
  --background --factory-startup --python-exit-code 1 `
  --python tests/road_curve_visual_test.py -- `
  "D:/BlenderToolVisualChecks/road_curve_phase2"
```

Der Zielpfad muss außerhalb des Add-on-Pakets liegen. Das Skript erzeugt eine
Vollprofil- und eine räumlich getrennte Bare-Road-Folge aus Gerade, Kurve und
gedrehter Ausgangsgerade, prüft die Connectoren numerisch, erzeugt LOD1–LOD3,
führt Komponenten- und Merge-Export aus, speichert eine `.blend`-Prüfszene und
rendert `road_curve_phase2_visual.png`. Das Bild muss anschließend tatsächlich
auf Lücken, Höhen- und Seitensprünge, Tangentenknicke, Radien, Profilbreite,
Markierungsrhythmus, Restkomponenten und Z-Fighting geprüft werden. Dieser
Blender-Test ersetzt weder eine interaktive Viewport-Abnahme noch den späteren
verbindlichen Unreal-Verbundtest.

## Reproduzierbare Blender-Sichtprüfung der Kreuzung

```powershell
& "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" `
  --background --factory-startup --python-exit-code 1 `
  --python tests/road_intersection_visual_test.py -- `
  "<temporary-output>/BlenderTool_RoadIntersection_Phase3B"
```

Das Skript legt außerhalb des Add-on-Pakets eine Vollprofil-Kreuzung mit vier
Geraden, eine Bare-Road-Kreuzung mit zwei Geraden, eine Kreuzung ohne
Markierungen, das Profil ohne Curbs und separat sichtbare LOD0–LOD3 an. Es
rendert ein finales Abnahmebild,
schreibt die `.blend`-Szene und erzeugt gezielte Merge-/Komponenten-FBX sowie
Manifest. Der Render ist auf Ecklücken, Anschlussversatz, Symmetrie,
Markierungsausschluss, Restkomponenten und sichtbare LOD-Ecken zu prüfen.

## Batchvalidierung, Transaktion und Headless-CLI

```powershell
& "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" `
  --background --factory-startup --python-exit-code 1 `
  --python tests/batch_validation_test.py

& "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" `
  --background --factory-startup --python-exit-code 1 `
  --python tests/batch_workflow_test.py

& "C:/Program Files/Blender Foundation/Blender 4.5/4.5/python/bin/python.exe" `
  tests/batch_headless_test.py `
  --blender "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe"
```

Die Tests decken Format- und Feldfehler, Windows-sichere IDs, case-insensitive
Kollisionen, Registry/Capability/Variante/Preset, Parameter-Whitelist, Typen,
Grenzen und Querbedingungen, Transform und LOD ab. Vorvalidierung wird gegen
Scene-, Collection-, Object-, Mesh-, Material-, Auswahl- und aktive
Scene-Snapshots geprüft. Der Workflowtest prüft mehrere Assetfamilien,
Collision, LOD-Trennung, FBX-Reimport, Rohbyte-/Manifestdeterminismus,
ENGLISH/GERMAN-Identität, `REPLACE`, Laufzeitrollback und den Erhalt
vorbestehender Daten. Der Prozesstest belegt `validate`, `run` und Exit Codes
0, 2 und 3 ohne UI-Context.

Der repräsentative Lauf lautet:

```powershell
& "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" `
  --background --factory-startup --python-exit-code 1 `
  --python tools/run_batch.py -- `
  --spec examples/batches/build_week_demo.json `
  --output D:/BlenderToolBatchOutput --mode run `
  --report D:/BlenderToolBatchOutput/build_week_report.json
```

## Deterministisches Paket und isolierte Installation

```powershell
& "C:/Program Files/Blender Foundation/Blender 4.5/4.5/python/bin/python.exe" `
  tools/package_addon.py

& "C:/Program Files/Blender Foundation/Blender 4.5/4.5/python/bin/python.exe" `
  tests/zip_installation_test.py `
  --zip "<output-dir>/BlenderTool-0.15.0.zip" `
  --blender "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe"

& "C:/Program Files/Blender Foundation/Blender 4.5/4.5/python/bin/python.exe" `
  tests/language_persistence_test.py `
  --zip "<output-dir>/BlenderTool-0.15.0.zip" `
  --blender "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe"
```

Für die Reproduzierbarkeitsprüfung wird der Build zweimal ausgeführt und der
SHA-256 beider Archive verglichen. Der Installationstest verwendet getrennte
temporäre Blender-Pfade, prüft Discovery, Enable, installierte Backless- und
Public-Trash-Can-Generierung, Disable und Entfernung und löscht das Testprofil
im `finally`-Pfad.

Der Persistenztest verwendet dasselbe isolierte Profil in zwei echten
Blender-Prozessen: Die erste Sitzung speichert `GERMAN` in den
`AddonPreferences`, die zweite Sitzung bestätigt automatische Reaktivierung,
deutsche Panel-/Property-Metadaten und den unmittelbaren Rückwechsel zu
Englisch. Anschließend wird das vollständige Testprofil entfernt.

## Vollständiger Releasekandidat

```powershell
& "C:/Program Files/Blender Foundation/Blender 4.5/4.5/python/bin/python.exe" `
  tools/build_release_candidate.py `
  --blender "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" `
  --output-dir "<output-dir>"
```

Dieser eine Befehl führt die statische Prüfung, alle oben dokumentierten
Blender- und Batchtests, den Beispielbatch, doppelte Paketierung mit
SHA-256-Vergleich, isolierte Installation samt installiertem Batch-Smoke-Test,
Cleanup und Releasebericht aus. Nur das bereits isoliert getestete erste ZIP
wird unverändert in das Zielverzeichnis kopiert. Details stehen in
`docs/RELEASE_PROCESS.md`.
