# BlenderTool 0.15.0

BlenderTool 0.15.0 completes the local asset-pipeline roadmap for Blender 4.5.1
LTS with declarative batch generation and an audited release-candidate flow.

## Batch generation and validation

- Added versioned JSON input with stable batch/instance IDs, real variants and
  presets, controlled parameter overrides, transforms, LOD and export settings.
- Added mutation-free whole-document prevalidation for schema, IDs, Windows
  naming, capabilities, parameter types/ranges/cross-rules, transforms, LOD,
  Collision, overwrite policy and all relative output paths.
- Added atomic temporary-scene and same-filesystem staging transactions.
  Runtime failure rolls back Blender data and files with per-entry states and
  stable English error codes.
- Added safe `ERROR` and backup-restored `REPLACE` output behavior.
- Added deterministic FBX, instance manifests, `batch_manifest.json`, and a
  separate operational `batch_report.json`.
- Added shared headless `validate`/`run` modes with exit codes 0, 2, 3 and 4.
- Added the representative `examples/batches/build_week_demo.json` dataset.

## Capabilities and release workflow

- Added `batch_generation` only to the five productive assets covered by real
  generation, cleanup, export and installed-ZIP tests.
- Retained `lod` only where the existing native/fallback contract is exercised.
- Added one release-candidate command covering compile, the full Blender suite,
  batch success/rollback/determinism/language tests, double deterministic
  packaging, isolated install/enable/version checks, installed batch/LOD/export
  smoke, disable/remove cleanup, and JSON/Markdown release reports.
- The tested ZIP is copied unchanged as the final local candidate; no external
  publishing is performed.

## Reliability fixes

- Batch export now owns its scene and selection context in background Blender.
- Existing generated collections, selected objects and managed material names
  are isolated and restored without global orphan cleanup.
- Volatile standard FBX timestamps and internal reference IDs are normalized so
  repeated technical outputs and their SHA-256 manifest entries are stable.
