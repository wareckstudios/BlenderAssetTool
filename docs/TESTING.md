# BlenderTool 0.12 – Test- und Releaseablauf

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
```

Der Parkbanktest deckt Registrierung, Defaults, beide Varianten mit allen drei
Styles, Style-Namensunabhängigkeit, integrierte Armlehnen-/Seitenrahmen,
Rückenstützen hinter dem Holz, Meshqualität, Vertexbudgets, Materialrollen und
Holztuning, mehrere Instanzen, UUID-/Matrixerhalt, isoliertes Regenerate und
Delete, Lampenkoexistenz, UCX, Komponenten-/Merge-FBX und Manifest ab. Die
Backless-Metriken sind als explizite Regressionswerte festgeschrieben.

## Vollständiger Smoke- und FBX-Roundtrip

```powershell
& "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" `
  --background --factory-startup --python-exit-code 1 `
  --python tests/blender_smoke_test.py
```

Der Test erzeugt alle drei Lampen und die Slatted-Back-Parkbank, prüft die
Lampenstandardwerte und ihre etablierten Metriken, Material-Tuning, getrennten
und gemergten Export, UCX, JSON sowie einen separaten FBX-Import in eine zweite
Headless-Blender-Instanz. Maße, Pivot, Achsen, Objektzahl, Slots, Collision und
unerwartete Hilfsobjekte werden dabei geprüft.

## Deterministisches Paket und isolierte Installation

```powershell
& "C:/Program Files/Blender Foundation/Blender 4.5/4.5/python/bin/python.exe" `
  tools/package_addon.py

& "C:/Program Files/Blender Foundation/Blender 4.5/4.5/python/bin/python.exe" `
  tests/zip_installation_test.py `
  --zip D:/Programmierung/BlenderTool-dist/BlenderTool-0.12.0.zip `
  --blender "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe"
```

Für die Reproduzierbarkeitsprüfung wird der Build zweimal ausgeführt und der
SHA-256 beider Archive verglichen. Der Installationstest verwendet getrennte
temporäre Blender-Pfade, prüft Discovery, Enable, eine installierte
Backless-Generierung, Disable und Entfernung und löscht das Testprofil im
`finally`-Pfad.
