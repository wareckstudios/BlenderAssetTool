# Unreleased Road System Phase 8.3

This development milestone implements and validates the third completed part
of the modular-road roadmap without declaring the complete BlenderTool 0.16.0
release.

## Added

- registered `road_intersection` asset: one centered orthogonal four-way
  crossing with clockwise NORTH/EAST/SOUTH/WEST connectors at exactly 12 m;
- one connected manifold roadway, analytically rounded 2 m corners, three
  shared V1 profiles, open conflict-zone markings, and native LOD1–LOD3;
- profile-driven symmetric Collision with 9 bare-road or 21 sidewalk-profile
  UCX bodies;
- additive connector, profile, marking, Collision, LOD, instance, and export
  metadata through the existing asset-neutral manifest hook;
- full/bare connected batch example, targeted component/merge/LOD export,
  FBX re-import, save/reload/regenerate, visual scene, and installed-ZIP batch
  coverage.

## Corrected during acceptance

- closed triangular roadway gaps at the rounded crossing corners;
- reflected the shared marking phase when the local path direction changes at
  an outward START connector;
- replaced the center Collision cap diagonal with fourfold-symmetric topology;
- expanded symmetry validation from bounds/vertices to faces and materials.

## Compatibility and limits

The public add-on version remains `0.15.0`. This is an unreleased development
milestone and any generated `BlenderTool-0.15.0.zip` is a temporary validation
artifact, not a replacement for the official 0.15.0 release. No Unreal Editor
test is claimed. `road_bridge`, final road-system integration, the real manual
Unreal connected-module acceptance test, and public `0.16.0` remain open.
