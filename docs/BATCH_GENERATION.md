# BlenderTool batch generation

BlenderTool 0.15 provides one shared service for source-tree, installed-ZIP and
headless batch execution. The JSON document is data only; it cannot execute
Python. All technical identifiers, reports and manifests use canonical English
and are independent of the selected interface language.

## Schema version 1

Required batch fields are `schema_version`, `batch_id`, `failure_policy`,
`export`, and `instances`. `schema_version` is `1`, `failure_policy` is exactly
`atomic`, and at least one instance is required. Optional `defaults` supports
`preset` and `lod`.

Each instance requires:

- `instance_id`: 1–40 ASCII letters, digits, `_` or `-`; unique ignoring case;
- `asset_id`: a registered productive asset with `batch_generation`;
- `parameters`: a JSON object containing only whitelisted asset parameters;
- `transform`: `location`, `rotation_degrees`, and `scale`, each with three
  finite numbers. Scale values must be greater than zero.

Optional instance fields are `variant`, `preset`, and `lod`. Missing variants,
presets and parameters resolve to the registered defaults. Instance values
override batch defaults.

Real asset IDs are `classic_street_lamp`, `bad_street_lamp`,
`rich_street_lamp`, `park_bench`, `public_trash_can`, `road_straight`,
`road_curve`, and `road_intersection`.
Lamp variant is
`default`; Park Bench variants are `slatted_back` and `backless`; Public Trash
Can uses `flared_open_top`; Straight Road, Road Curve, and Road Intersection
use `default`. Presets are
`GROUNDED_STYLIZED`, `MORE_REALISTIC`,
and `MORE_SIMPLIFIED`.

## Controlled parameters

Every permitted parameter comes from the owning immutable `AssetDefinition`.
The definition supplies exact type, default, numeric range, variant visibility,
and an asset-specific pure cross-parameter validator. Unknown, misspelled,
hidden-for-variant, wrong-type, non-finite, out-of-range, or contradictory
values fail prevalidation. Execution applies only the already validated set to
the registered property group; arbitrary JSON-driven `setattr` is impossible.

Parameter names and current ranges can be read from each asset's registered
`parameters` tuple. The example intentionally overrides only `total_height`,
`armrests`, `fasteners`, and `inner_liner`; `{}` selects all registered defaults.

`road_intersection` accepts `road_markings`, hidden `marking_phase_m`,
`sidewalks`, and `curbs`; connector positions, corner radius, exclusion zone,
and LOD segmentation remain immutable contract values.
`examples/batches/road_intersection_phase3a.json` is the Phase-8.3 acceptance
batch: a full-profile center with four outward START-connected straights and a
separate bare-road center with two matching straights. Its connector phase is
zero, placing every module boundary in the normal 3 m marking gap.

## LOD and Collision

`lod` supports:

```json
{"enabled": true, "profile": "balanced", "levels": [1]}
```

Profiles are `silhouette`, `balanced`, and `aggressive`; levels are unique
integers `1` through `3`. Enabled LOD requires the asset's tested `lod`
capability and calls the existing generic LOD service. Collision is generated
only through the registered asset collision strategy and remains a LOD0-only
concern. `include_collision: true` therefore requires `MERGED` representation.

## Export, naming, and overwrite

`export.representation` is `MERGED` or `COMPONENTS`.
`export.include_collision` is boolean. `export.overwrite_policy` is `ERROR` or
`REPLACE`.

`instance_id` is the canonical name for temporary roots, FBX stems, instance
manifests and batch entries. Output is:

```text
<output>/<batch_id>/
  batch_manifest.json
  batch_report.json
  assets/<instance_id>/<instance_id>.fbx
  assets/<instance_id>/<instance_id>_LOD1.fbx
  assets/<instance_id>/<instance_id>.json
```

All final relative paths are planned before generation and compared with
case-insensitive Windows semantics. Separators, `.`/`..`, device names such as
`CON`, reserved batch names, duplicate IDs and case-only collisions are
rejected.

`ERROR` fails if the final batch directory exists. `REPLACE` builds everything
in a same-filesystem staging directory, renames the old output to a backup,
commits the new directory, and restores the backup if commit fails. Existing
output is never deleted before successful staging.

## Atomic lifecycle

Prevalidation reads registry metadata and the target filesystem only. It does
not create scenes, collections, objects, meshes, materials, files, or output
directories and does not change selection or active scene.

Execution uses a dedicated temporary scene and generated collection. Existing
generated collections and managed material names are held and restored so the
existing user state is not reused or modified. Each entry applies preset and
validated parameters, generates through the registered generator, applies the
root transform, validates, generates optional LODs, prepares registered
Collision, exports through the existing FBX service, records metadata, and
cleans its temporary instance. The transaction tracks created Blender
datablocks by identity; it never runs global orphan cleanup.

On any runtime failure, completed entries become `ROLLED_BACK`, the failing
entry becomes `FAILED`, and later entries become `SKIPPED`. No final batch
directory or manifest remains. Reports may also use `VALID`, `INVALID`,
`PENDING`, and `SUCCESS`.

## Manifests and reports

`batch_manifest.json` contains schema and add-on versions, Blender version,
batch ID, canonical SHA-256 of normalized JSON input, atomic policy, export
configuration, ordered instances, validated inputs, transforms, actual
capabilities, LOD/Collision state, technical metadata, relative files, sizes,
and SHA-256 hashes. It excludes absolute paths, user/machine names, timestamps,
durations, UUIDs, temporary paths, and localized UI text.

Binary FBX export contains Blender-generated timestamps and process-hashed
internal IDs. The batch path normalizes only those volatile fields after
export; geometry, materials, names and relationships are unchanged. This makes
the FBX bytes and therefore the manifest file hashes reproducible. A real FBX
re-import test guards compatibility.

`batch_report.json` is the operational result. It may contain timestamps and
duration, plus phase (`PREVALIDATION`, `GENERATION`, `EXPORT`, `COMMIT`), entry
states, stable error codes, canonical English messages, warnings and planned
paths. A requested external `--report` is written even for expected failures.

Representative codes include `SCHEMA_VERSION_UNSUPPORTED`, `ID_UNSAFE`,
`INSTANCE_ID_DUPLICATE`, `ASSET_UNKNOWN`, `BATCH_CAPABILITY_MISSING`,
`PARAMETER_UNKNOWN`, `PARAMETER_TYPE_INVALID`, `PARAMETER_VALUE_INVALID`,
`TRANSFORM_INVALID`, `LOD_CAPABILITY_MISSING`, `OUTPUT_EXISTS`,
`INSTANCE_EXECUTION_FAILED`, and `COMMIT_FAILED`.

## Headless commands

Validation only:

```powershell
& "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" `
  --background --factory-startup --python-exit-code 1 `
  --python tools/run_batch.py -- `
  --spec "examples/batches/build_week_demo.json" `
  --output "D:/BatchOutput" --mode validate `
  --report "D:/BatchOutputValidation.json"
```

Replace `validate` with `run` for the atomic export. Exit codes are `0` success,
`2` input/prevalidation failure, `3` generation/LOD/export/transaction failure,
and `4` unexpected internal failure. Both modes call `batch/service.py`; there
is no reduced CI implementation.

The road-specific reproducible example is
`examples/batches/road_straight_phase1.json`. It places three compatible
full-profile modules at `Y=0`, `12`, and `24` so adjacent start/end connectors
coincide. A separate bare-road group starts at `X=20`; its different profile ID
is intentionally not connected to the full-profile group. The first module
also exercises native LOD1–LOD3. Names, transforms, positive unit scales,
profiles, Collision, and output paths are deterministic.

Phase 8.2 adds `examples/batches/road_curve_phase2.json`. It contains two
spatially separated three-module groups: a full-profile straight at
`(0,-12,0)`, the curve at `(0,0,0)`, and the outgoing straight at `(16,16,0)`
rotated `-90` degrees about `+Z`; the bare-road group repeats the sequence at
`X=40` without sidewalks, curbs, or markings. The curve's canonical end
connector `(16,16,0)` and `+X` tangent determine these transforms exactly.
The internal marking phase is cumulative centerline distance modulo 6 m: the
full group uses phases `4.5`, `4.5`, and `5.632741228718345` m, so no connector
reset or short remainder dash is introduced. This phase remains deterministic
and batch-validatable but hidden from the interactive parameter panel.

## Error example

This fails with `PARAMETER_UNKNOWN` before creating output:

```json
{
  "schema_version": 1,
  "batch_id": "invalid_example",
  "failure_policy": "atomic",
  "export": {
    "representation": "MERGED",
    "include_collision": true,
    "overwrite_policy": "ERROR"
  },
  "instances": [{
    "instance_id": "bad_parameter",
    "asset_id": "classic_street_lamp",
    "parameters": {"totla_height": 5.8},
    "transform": {
      "location": [0, 0, 0],
      "rotation_degrees": [0, 0, 0],
      "scale": [1, 1, 1]
    }
  }]
}
```
