# Unreleased Road System Phase 2

This development milestone implements the second completed part of the modular
road-system roadmap without declaring the full BlenderTool 0.16.0 release.

## Added

- productive registered `road_curve` asset: one analytic 90-degree right turn
  with a centrally fixed 16 m centerline radius;
- reusable circular-arc frames, offset profiles, exact end cross-sections, and
  closed extruded arc strips in the neutral `roads` package;
- shared centerline-distance marking phase for straight and curved modules;
- native curve LOD1–LOD3 with 20, 12, and 6 angular segments;
- profile-dependent convex segmented UCX collision with at most 18 bodies;
- additive curve contract metadata, deterministic straight–curve–straight
  batch example, component/merge FBX, LOD export, and roundtrip coverage;
- English/German UI registration and installed-ZIP smoke coverage.

## Compatibility and version decision

The public add-on version remains `0.15.0`. `road_curve` reuses the three Phase
1 road profile IDs, material profile, component roles, lifecycle, collision,
LOD, batch, export, and generic manifest hook. No curve-specific branch was
added to the common exporter or manifest writer. The internal marking phase is
additive, deterministic, batch-reproducible, and hidden from interactive UI.

BlenderTool `0.16.0` remains reserved for the complete road system. Phase 8.3
`road_intersection`, Phase 8.4 `road_bridge`, final integration, and the real
Unreal connected-module acceptance test remain open.
