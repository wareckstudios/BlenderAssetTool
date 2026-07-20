# Road System Phase 1 Implementation Plan

## Scope

Phase 1 delivers the shared road contract and the productive reference asset
`road_straight`. `road_curve`, `road_intersection`, and `road_bridge` remain
outside this phase and the complete roadmap item remains open.

## Existing architecture

- `AssetDefinition` and the central registry drive UI, validation, lifecycle,
  batch capabilities, material profiles, collision strategy, export names, and
  static manifest metadata.
- `BaseGenerator` owns generate, regenerate, delete, ownership metadata,
  parameter persistence, and material assignment. Asset generators only build
  deterministic geometry.
- LOD generation is hybrid. A generator can provide native LOD1-LOD3 meshes;
  the generic subsystem stages, checks, names, persists, exports, and cleans
  them transactionally.
- Collision is created only in the generic non-destructive export preparation.
  An asset supplies closed low-poly shapes through its registered strategy.
- Batch validation consumes the registry parameter contract and batch execution
  uses the same generator, LOD, collision, FBX, and manifest infrastructure as
  interactive work.

No road-specific lifecycle, LOD, collision-export, batch, or FBX pipeline will
be introduced.

## Contract and module layout

1. Add a pure-Python `roads` package containing immutable dimensions,
   compatibility/profile IDs, axes, pivot, grid, connection records, component
   layout, marking layout, collision layout, material-slot order, and numeric
   tolerances.
2. Add validated Blender storage for the only editable inputs: length, road
   markings, sidewalks, and curbs. Length is quantized to the central grid.
   `sidewalks=False, curbs=True` is canonicalized to both options off.
3. Add a registry-local `road_straight` definition and a generator that consumes
   only the central contract and layout records.

## General framework extensions

- Add an optional, JSON-compatible asset manifest-data builder to
  `AssetDefinition`. Export and batch manifests expose its output under the
  additive `asset_contract` key. Existing asset manifests remain compatible.
- Allow the generic preparation/export entry points to receive an optional
  instance ID. Existing callers retain their current behavior; lifecycle and
  batch can export a selected/explicit instance when several instances of the
  same asset type exist.
- Add explicit generic bounds to the main JSON manifest. LOD manifests already
  contain the same information.

## Geometry and LOD strategy

- Local forward is `+Y`, local up is `+Z`, and the root origin is the center of
  the start connection on the ground/grid plane. Geometry grows from `Y=0` to
  `Y=length`, with identity transforms and positive scale.
- Every visible structural component is a closed longitudinal prism. Markings
  are closed dashed prisms with a controlled technical surface offset.
- Native LOD1-LOD3 retain every active component role, connector coordinate,
  material slot, pivot, and outer profile. They reduce only longitudinal support
  loops and the deterministic marking representation. Collision is generated
  once from LOD0 and is never derived from visual LOD meshes.

## Verification

- Add a Blender integration test for the contract, all supported profiles,
  lifecycle isolation, manifold geometry, normals, degenerates, markings,
  collision, native LODs, component/merged FBX, manifests, roundtrip, and a
  connected multi-module placement.
- Extend registry, export, localization, package, release-candidate, and batch
  coverage where those suites enumerate all shipped assets.
- Run compile checks, focused Blender tests, relevant regression suites,
  packaging/installation checks, and the real Blender FBX roundtrip available in
  the repository.

## Version decision

The repository publishes only completed releases and is currently `0.15.0`.
Phase 1 therefore keeps both public version sources at `0.15.0`. It is documented
as an unreleased part of the planned `0.16.0` road system; no incomplete
`0.16.0` release is declared.
