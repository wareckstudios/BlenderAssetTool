# BlenderTool

BlenderTool is a modular Blender add-on for procedural, export-ready 3D assets.
It currently provides three street lamps, a park-bench family, a public trash
can, the Phase 1 `road_straight`, Phase 2 `road_curve`, and Phase 8.3
`road_intersection` modular-road assets, shared style and
material controls, a hybrid LOD system, simple Collision,
non-destructive Unreal FBX export, JSON manifests, and atomic declarative batch
generation for local CI and release-candidate builds.

The add-on is developed and tested with **Blender 4.5.1 LTS** and has no
external Python or network dependencies.

## Installation

1. Obtain or build a BlenderTool installation ZIP.
2. In Blender, open **Edit > Preferences > Add-ons**.
3. Choose **Install from Disk...**, select the ZIP, and enable **BlenderTool**.
4. In the 3D Viewport, press `N` and open the **BlenderTool** sidebar tab.

To build a deterministic test archive from the repository root:

```powershell
python tools/package_addon.py
```

The default output for version 0.15.0 is the sibling path
`BlenderTool-dist/BlenderTool-0.15.0.zip`. An alternative path outside the
source package can be provided with `--output`. For a fully tested
release candidate, use the release command below instead of packaging alone.

## Interface language

New installations start entirely in **English**. A compact **Language** menu
is shown at the top of the main BlenderTool panel; choose **German** to switch
the complete add-on interface to German. The same preference is visible in the
add-on preferences.

The selection is stored in Blender's `AddonPreferences`, survives Blender
sessions, and takes effect as soon as the panel redraws. It is independent of
Blender's global interface language. Switching language refreshes panel and
operator titles, buttons, property names, Enum items, hover descriptions,
status messages, warnings, and reports without re-registering the add-on.

Localization is presentation-only. Asset IDs, property and Enum identifiers,
object and material names, component roles, deterministic geometry, LOD and
Collision names, FBX filenames, manifest keys and technical values, export
profiles, pivots, bounds, and saved generator settings stay unchanged.

## Quick start

1. Choose a style preset under **Style Settings**, or tune shared style values.
2. Under **Asset Generator**, select an **Asset Type** and optional variant.
3. Adjust the asset parameters and choose **Generate**.
4. Use **Regenerate** to replace the selected or only instance of that type.
5. Tune supported material roles under **Materials** and apply them without
   regenerating geometry.
6. Under **Level of Detail (LOD)**, enable LOD generation, select a quality
   profile and strategies, then choose **Generate / Update LODs**.
7. Under **Unreal Export**, choose an existing directory and export either the
   **Selected Asset** or **All Assets**.

Multiple asset types and multiple independent instances can coexist in one
scene. Every type has a stable asset ID, while every instance has a UUID. When
several instances of one type exist, select the intended instance before using
Regenerate, Delete, or LOD actions.

## Atomic batch generation

The versioned JSON batch service validates every instance before creating any
Blender data or export files. A batch is always atomic: validation or runtime
failure rolls back generated Blender datablocks and staged files, while an
existing output remains untouched. `ERROR` rejects an existing batch directory;
`REPLACE` commits a successful same-filesystem stage with backup restoration.

The representative six-instance CI example is
[`examples/batches/build_week_demo.json`](examples/batches/build_week_demo.json).
Validate it without scene mutation or asset export:

```powershell
& "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" `
  --background --factory-startup --python-exit-code 1 `
  --python tools/run_batch.py -- `
  --spec "examples/batches/build_week_demo.json" `
  --output "D:/BlenderToolBatchOutput" `
  --mode validate `
  --report "D:/BlenderToolBatchOutput/validation_report.json"
```

Change `--mode validate` to `--mode run` for generation, Collision, optional
LOD, deterministic FBX export, per-instance JSON, `batch_manifest.json`, and
`batch_report.json`. Exit codes are `0` success, `2` invalid input, `3`
transaction/runtime failure, and `4` unexpected internal failure. See
[`docs/BATCH_GENERATION.md`](docs/BATCH_GENERATION.md) for the complete schema.

Build and audit the local release candidate with one command:

```powershell
& "C:/Program Files/Blender Foundation/Blender 4.5/4.5/python/bin/python.exe" `
  tools/build_release_candidate.py `
  --blender "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" `
  --output-dir "<output-dir>"
```

On success the tested archive is
`<output-dir>/BlenderTool-0.15.0.zip`; the same directory
contains `release_report.json` and `release_report.md`.

## Included assets

- **Classic Street Lamp** — a modern municipal lamp with a contoured horizontal
  luminaire and three established style profiles.
- **Bad Street Lamp** — an older, economical curved-pole lamp with an oval
  housing and glass dome.
- **Rich Street Lamp** — a decorative premium lamp with a stepped base, curved
  arm, framed lantern, glass, and light-source roles.
- **Park Bench** — `slatted_back` and `backless` variants with reusable wood,
  painted-metal, and fastener materials. The slatted-back variant supplies
  native LOD1–LOD3 geometry.
- **Public Trash Can** — a `flared_open_top` radial-slat design with a true open
  insertion area and inner liner.
- **Straight Road** — a grid-quantized two-lane modular road with structured
  connectors, optional sidewalks, curbs and dashed center markings, native
  LOD1–LOD3, and profile-driven Collision.
- **Road Curve** — a canonical analytic 90-degree right curve with a 16 m
  centerline radius, the same connector profiles and materials as Straight
  Road, distance-phased curved markings, native LOD1–LOD3, and segmented UCX
  Collision.
- **Four-Way Road Intersection** — a centered orthogonal crossing with four
  exact 12 m connectors, three shared road profiles, rounded 2 m corners,
  conflict-zone-clipped open markings, native LOD1–LOD3, and symmetric 9/21
  body UCX Collision.

No asset shapes, material profiles, LOD budgets, Collision geometry, Unreal
axes, pivot conventions, export scale, or manifest formats are changed by the
localization feature.

## Style and materials

The shared presets are **Grounded Stylized**, **More Realistic**, and **More
Simplified**. Generators consume the resolved numeric `StyleConfig`; they do
not branch on preset names. This keeps the same generator input independent of
the visible interface language.

Material tuning is role-based and profile-isolated. Depending on the selected
asset, the panel exposes constrained metal, wood, glass, light, and surface
controls. Applying or resetting material tuning updates matching managed
materials without mutating source geometry.

## Hybrid LOD system

BlenderTool supports `LOD0` through `LOD3`. LOD0 is always the unchanged source
geometry. `AUTO` prefers a generator-native hook and otherwise uses the shared
controlled fallback. The park bench provides native LOD1–LOD3; the lamps and
Public Trash Can use the fallback.

`road_straight`, `road_curve`, and `road_intersection` also provide native
LOD1–LOD3 that preserve
their connector profiles while reducing longitudinal or angular support loops
and marking detail. The
fallback operates on evaluated copies and protects small, role-sensitive,
and multi-material components. Quality checks cover triangles, budgets, six
silhouette views, bounds, pivot, transforms, material slots, coordinates,
normals, degenerate faces, loose geometry, and manifold state. Failed critical
checks are not persisted or exported.

Persistent levels use stable names such as `SM_Asset_LOD1`. Regenerate and
Delete clean them through the source instance UUID. Collision remains a
separate LOD0 concern and is exported once with the base file.

See [docs/LOD_SYSTEM.md](docs/LOD_SYSTEM.md) for the complete contract.

## Unreal FBX and manifests

Export is non-destructive: BlenderTool creates temporary evaluated copies,
optionally merges components, adds simple UCX Collision, writes FBX and JSON,
then removes all temporary objects and collections. Source geometry, selection,
materials, transforms, and managed collections remain intact.

The stable public operator IDs retain their historical names for backward
compatibility, including `blendertool.export_selected_lamp_type` and
`blendertool.export_all_lamp_types`. Their visible labels and descriptions are
asset-neutral: **Export Selected Asset** and **Export All Assets**.

Selected export keeps the base filename, for example `SM_ParkBench.fbx`.
All-assets export writes one registered asset per subdirectory. Optional LODs
use `SM_Asset_LOD1.fbx` through `SM_Asset_LOD3.fbx`; the additive manifest
documents the levels and their Collision relationship.

## Architecture and backward compatibility

Every active asset is an immutable `AssetDefinition` registered in the shared
asset registry. It defines stable identifiers, variants, parameter metadata,
generator factory, material roles and profile, Collision strategy, merge and
export behavior, validation rules, and capabilities.

`BaseGenerator` implements the common lifecycle and ownership metadata.
Existing 0.10-era fields and public compatibility wrappers remain available;
legacy scenes are migrated defensively when an unambiguous hierarchy is found.
Localization does not rename stored properties or migrate `.blend` data.

Developer references:

- [Adding a new asset](docs/ADDING_NEW_ASSET.md)
- [Asset pipeline roadmap](docs/ASSET_PIPELINE_ROADMAP.md)
- [Architecture analysis](docs/ARCHITECTURE_ANALYSIS_0.11.md)
- [Park bench technical notes](docs/PARK_BENCH_TECHNICAL.md)
- [Public trash can technical notes](docs/PUBLIC_TRASH_CAN_TECHNICAL.md)
- [Modular road Phase 1–8.3 technical contract](docs/ROAD_SYSTEM_TECHNICAL.md)
- [Testing](docs/TESTING.md)

## Testing

Run the static check from the repository root:

```powershell
& "C:/Program Files/Blender Foundation/Blender 4.5/4.5/python/bin/python.exe" `
  -m compileall -q .
```

Run the localization and live language-switch coverage:

```powershell
& "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" `
  --background --factory-startup --python-exit-code 1 `
  --python tests/localization_test.py
```

The complete documented headless suite covers metadata discovery,
enable/disable/re-enable, registry and lifecycle behavior, all eight assets,
families, materials, native and fallback LODs, Collision separation, selected
and all-assets export, JSON manifests, real FBX re-import, cleanup, deterministic
packaging, isolated ZIP installation, and language persistence.

To audit an exact temporary installation ZIP:

```powershell
python tests/zip_installation_test.py `
  --zip "<output-dir>/BlenderTool-0.15.0.zip" `
  --blender "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe"
```

See [docs/TESTING.md](docs/TESTING.md) for every test command and its scope.

## Scope

This development line does not yet add `road_bridge`, final road-system
integration, distributed execution, cloud storage, Nanite, Unreal HLOD,
streaming, global
Blender-language changes, automatic Unreal import, or external publishing.
The real connected-module Unreal acceptance test and public `0.16.0` release
remain later phases; temporary 0.15.0 validation ZIPs are not official releases.
