# BlenderTool 0.14 – Test- und Releaseablauf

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

Der Test erzeugt alle drei Lampen, die Slatted-Back-Parkbank und die
Flared-Open-Top-Mülltonne, prüft die
Lampenstandardwerte und ihre etablierten Metriken, Material-Tuning, getrennten
und gemergten Export, UCX, JSON sowie einen separaten FBX-Import in eine zweite
Headless-Blender-Instanz. Maße, Pivot, Achsen, Objektzahl, Slots, Collision und
unerwartete Hilfsobjekte werden dabei geprüft. Für als `open_top` deklarierte
Assets weist der Reimport zusätzlich eine versehentliche Deckelfläche über dem
Öffnungsmittelpunkt zurück.

## Deterministisches Paket und isolierte Installation

```powershell
& "C:/Program Files/Blender Foundation/Blender 4.5/4.5/python/bin/python.exe" `
  tools/package_addon.py

& "C:/Program Files/Blender Foundation/Blender 4.5/4.5/python/bin/python.exe" `
  tests/zip_installation_test.py `
  --zip D:/Programmierung/BlenderTool-dist/BlenderTool-0.14.0.zip `
  --blender "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe"

& "C:/Program Files/Blender Foundation/Blender 4.5/4.5/python/bin/python.exe" `
  tests/language_persistence_test.py `
  --zip D:/Programmierung/BlenderTool-dist/BlenderTool-0.14.0.zip `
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
