# Road System Phase 8.2 Implementation Plan

## Reused Phase-8.1 contracts

`road_curve` uses the existing immutable V1 road cross-section, profile IDs,
component and material roles, two-meter grid, `+Y` forward/`+Z` up convention,
start-connector pivot, UUID ownership, generic lifecycle, registered Collision
strategy, hybrid LOD pipeline, batch service, component/merge FBX export, and
the optional asset-neutral manifest builder. No curve-specific branch is added
to the generic export or manifest core.

The existing road material profile remains owned once under `road_straight` and
is referenced by `road_curve`; the curve does not create visually identical
asphalt, concrete, or marking materials under a second profile.

## Central curve contract

- right-hand angle: exactly 90 degrees;
- centerline radius: exactly 16 m;
- center: `(16, 0, 0)`;
- start/pivot: `(0, 0, 0)`, tangent `+Y`, outward connector direction `-Y`;
- end: `(16, 16, 0)`, tangent and outward connector direction `+X`;
- rotation: analytic right turn around `+Z`, without mirroring or negative
  scale.

Sixteen meters is eight module-grid steps. The widest profile has a half-width
of 5.18 m, leaving a strictly positive inner radius of 10.82 m. Both connector
coordinates are exact grid coordinates and are emitted analytically rather
than accumulated over segments.

## Shared arc infrastructure

Pure-Python helpers in `roads/` provide analytic arc frames, tangents, planar
right normals, offset radii, common station distances, closed extruded annular
strips, exact connector cross-sections, and convex per-segment collision
prisms. This belongs to the road layer because future transition and
intersection geometry needs the same profile-offset and connector math, while
no individual generator should depend on another generator.

All structural components at a given LOD use the same full-arc station list.
LOD0/1/2/3 use 32/20/12/6 segments. The first and last station are always the
exact analytic 0- and 90-degree cross-sections; lower LODs cannot move a
connector vertex or tangent.

## Marking phase

Straight and curve modules use one distance-based marking interval helper. A
hidden, constrained `marking_phase_m` records cumulative network distance
modulo the six-meter dash period. It is stored and batch-validatable but never
shown as a free UI control. Dash positions are evaluated from traveled
centerline distance; curve distances are converted analytically to angles.

The default phase remains zero, preserving the established 12 m straight-road
layout. A connected batch propagates
`next_phase = (start_phase + path_length) mod period`. The example chooses a
connector phase that leaves module boundaries inside normal marking gaps, so
no short split dash, duplicate marking, overlap, or visual reset occurs.

## Collision and verification

Collision uses six convex arc-following trapezoid prisms for the roadway and,
when active, six per combined side profile: at most 18 closed UCX bodies. It is
built from the central profile and radius, retains exact endpoint
cross-sections, and is independent of visual LOD segmentation.

Dedicated Blender tests cover the central contract, five angular
cross-sections, topology, variants, marking phase, lifecycle isolation,
Collision, native LODs, manifests, component/merge export, real FBX re-import,
and a straight-curve-straight batch. Existing straight-road and complete
release suites remain mandatory regressions.

## Phase boundary and version

This phase implements only the canonical 90-degree right curve. Arbitrary
angles/radii, S-curves, splines, intersections, bridges, final road-system
integration, Unreal compound validation, and public 0.16.0 release remain out
of scope. Public version sources stay at 0.15.0; any ZIP is a temporary local
validation artifact only.
