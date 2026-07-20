# Unreleased Road System Phase 1

This development milestone implements the first completed part of the modular
road-system roadmap without declaring the full BlenderTool 0.16.0 release.

## Added

- immutable shared V1 two-lane road contract with structured connectors,
  profile IDs, grid, pivot, axes, material order, and tolerances;
- productive registered `road_straight` generator with quantized length,
  sidewalks, curbs, and deterministic dashed center markings;
- `ASPHALT`, `CONCRETE`, and `ROAD_MARKING` material roles and one reusable
  managed road material profile;
- profile-driven closed UCX collision and native LOD1–LOD3;
- additive asset-specific manifest contracts and generic explicit-instance
  selected export;
- connected multi-module batch example and full Blender/FBX roundtrip coverage.

## Compatibility and version decision

The public add-on version remains `0.15.0`. This repository uses public version
increments for completed release milestones. `0.16.0` remains reserved for the
complete road system; `road_curve`, `road_intersection`, and `road_bridge` are
not included and the overall roadmap item remains open.

Existing asset definitions need no manifest builder and retain their prior
behavior. The new `bounds` and optional `asset_contract` manifest keys are
additive. Export calls that omit an instance UUID retain the prior single-root
validation.
