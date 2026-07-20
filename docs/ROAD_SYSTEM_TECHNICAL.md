# Modular Road System – Phase 1 and 2 Technical Contract

Status: Phase 1 straight and Phase 2 curve generators are complete on the
current `0.15.0` development line. The complete road-system roadmap item
remains open until `road_intersection`, `road_bridge`, final integration, and
the real Unreal connected-module acceptance test are delivered.

## One shared V1 profile

`roads/contract.py` is the only source for connector-relevant measurements.
Future road generators must import this contract rather than repeat values.

| Value | V1 contract |
|---|---:|
| Profile family | `bt_road_two_lane_v1` |
| Roadway width | 7.00 m |
| Lanes | 2 |
| Lane width | 3.50 m |
| Roadway height/top | 0.20 m |
| Sidewalk width per side | 1.50 m |
| Sidewalk rise in the curb profile | 0.15 m |
| Curb rise above roadway | 0.15 m |
| Curb width | 0.18 m |
| Module grid | 2.00 m |
| Marking width | 0.15 m |
| Marking surface offset | 0.001 m |
| Marking thickness | 0.003 m |
| Dash/gap | 3.00 m / 3.00 m |
| Straight length | 8.00–100.00 m, quantized to grid |

The length field snaps to the nearest grid step in both Blender properties and
batch validation. The canonical snapshot is written back to the UI and stored
on the root; no displayed value is silently ignored.

## Axes, pivot, bounds, and connections

- `+Z` is local up and `+Y` is local forward.
- The root pivot is `(0, 0, 0)`, the center of the start connector on the
  ground/grid plane.
- Geometry grows only from `Y=0` to `Y=length`.
- `START` is at `(0, 0, 0)` with outward direction `(0, -1, 0)`.
- `END` is at `(0, length, 0)` with outward direction `(0, 1, 0)`.
- Roots and components use identity local transforms and positive unit scale.
- Connector coordinates and bounds are direct contract results; there is no
  geometry-dependent pivot or hidden export correction.

Both connectors carry the same profile ID, width, cross-section bands, and
directions in the additive `asset_contract` manifest section. Position and
dimension tests use `1e-6 m`; degenerate areas use `1e-12 m²`.

## Supported profile options

| Sidewalks | Curbs | Profile ID | Connector width | Effective side top |
|---|---|---|---:|---:|
| On | On | `bt_road_two_lane_v1__sw1_cb1` | 10.36 m | 0.35 m |
| On | Off | `bt_road_two_lane_v1__sw1_cb0` | 10.00 m | 0.20 m |
| Off | Off | `bt_road_two_lane_v1__sw0_cb0` | 7.00 m | none |

`Sidewalks Off / Curbs On` is not a fourth profile. UI callbacks and immutable
parameter validation canonicalize it to `Off / Off`, including batch input and
regeneration. With curbs off, sidewalks are flush with the road surface so no
raised curb-like remainder survives. Different profile IDs are not fully
connector-compatible and the example batch keeps their groups 20 m apart.

## `road_straight` geometry

The registered generator creates these deterministic component roles:

- `ROAD_SURFACE`;
- optional `SIDEWALK_LEFT` and `SIDEWALK_RIGHT`;
- optional `CURB_LEFT` and `CURB_RIGHT`;
- optional `ROAD_MARKINGS`.

Every component is a closed manifold prism with outward normals. Structural
prisms share exact boundary planes, without gaps or overlapping volume.
Keeping their contact planes is required for closed standalone component
export; the generic merge pipeline preserves them as material/component
boundaries. Markings form one disconnected but manifold mesh of closed dash
prisms. Their 1 mm technical separation prevents Z-fighting while the 3 mm
thickness avoids a visibly floating line at normal asset scale.

Changing length changes only longitudinal support loops and the end connection
coordinate. Widths, height, side profile, pivot, profile ID, roles, and material
order remain unchanged.

## Materials and slot order

The shared material-role registry contains `ASPHALT`, `CONCRETE`, and
`ROAD_MARKING`. `road_straight` owns one managed profile with stable names:

1. `BT_MAT_RoadV1_Asphalt`;
2. `BT_MAT_RoadV1_Concrete`;
3. `BT_MAT_RoadV1_RoadMarking`.

Component names carry deterministic numeric prefixes, so generic merge export
discovers materials in the contract order. Repeated generation and LODs reuse
the same managed datablocks. Disabled components create no object or material
slot in the active hierarchy/export.

## Collision

Collision uses the registered generic temporary-UCX pipeline:

- one closed `ROAD_SURFACE` driving slab;
- with sidewalks, one closed combined side-profile slab per side;
- without sidewalks, no stale side or curb collision.

The default names are `UCX_SM_RoadStraight_00` through `_02`. Collision is built
from the canonical LOD0 parameters, not visual meshes, is exported only with
LOD0, and is removed with the export staging collection.

## Native LOD contract

`road_straight` supplies native LOD1–LOD3. Connector positions, full outer
profile, roadway height, pivot, roles, transforms, grid location, and material
slots remain exact. Only collinear longitudinal support loops and the marking
representation are reduced:

| Level | Structural loops | Markings | Default 12 m triangles |
|---|---|---|---:|
| LOD0 | one-meter support spacing | full dashed line | 524 |
| LOD1 | 50% support loops | full dashed line | 284 |
| LOD2 | 25% support loops | alternate dashes | 152 |
| LOD3 | end loops only | one centered dash | 72 |

The generic six-view silhouette, bounds, pivot, transform, slot, normals,
degenerate, and manifold checks pass for all three levels. Collision remains
independent and unchanged.

## Export and manifest

The existing component/merge, FBX, LOD, batch, and cleanup code is reused.
Selected export can pass the selected instance UUID to the generic exporter,
so one instance remains exportable when peers of the same asset type exist.

The base manifest now exposes generic `bounds` for every asset. Definitions may
optionally supply JSON-compatible additive data through `manifest_builder`,
written as `asset_contract`. For roads this contains profile family and ID,
length, central measurements, active options, grid, local axes, pivot,
connections and directions, connection bands, material-slot order, marking
strategy, supported profiles, numeric tolerances, and LOD policy. Batch
instance manifests use the same builder.

## Canonical Phase 2 curve

`road_curve` is exactly one analytic 90-degree right turn. Angle and radius are
contract-owned and are not instance or UI parameters. The centerline radius is
**16.00 m**, an exact multiple of the 2 m module grid. The widest supported
profile reaches lateral offsets `-5.18 m` and `+5.18 m`, so its outer and inner
radii are **21.18 m** and **10.82 m**; the inner radius remains safely positive
and cannot fold through the circle center. The centerline arc length is
`8π = 25.132741228718345 m`.

The canonical local construction is:

- pivot and `START` center at `(0,0,0)`;
- circle center at `(16,0,0)`;
- start tangent `+Y`, start outward connector direction `-Y`;
- centerline bends clockwise/right when traveled from the start;
- `END` center at `(16,16,0)`;
- end tangent `+X`, end outward connector direction `+X`;
- local up and the only rotation axis are `+Z`;
- roots and parts retain positive unit scale and identity local transforms.

For centerline distance `s`, `θ=s/16`, the centerline is
`(16-16 cos θ, 16 sin θ)`. Positive lateral offset points to the road's right
and therefore uses radius `16-offset`. `roads/arc_geometry.py` owns reusable
pure helpers for frames, tangents, right normals, profile offsets, exact global
stations, and closed extruded annular strips. This belongs in `roads/` because
all current bands and future controlled road transitions need the same numeric
connector and offset rules; neither road generator imports the other.

Every structural component at one LOD uses the same global angle subdivision.
Endpoints are injected analytically rather than accumulated from prior
segments. Samples at 0°, 22.5°, 45°, 67.5°, and 90° confirm each band's exact
lateral offsets, height, and constant cross-section. The active bounds are:

| Profile | Inner/outer total radius | Local bounds without marking height |
|---|---:|---|
| sidewalks + curbs | 10.82 / 21.18 m | `(-5.18,0,0)` – `(16,21.18,0.35)` |
| sidewalks, no curbs | 11.00 / 21.00 m | `(-5.00,0,0)` – `(16,21.00,0.20)` |
| bare roadway | 12.50 / 19.50 m | `(-3.50,0,0)` – `(16,19.50,0.20)` |

The active bands and profile IDs are exactly those of `road_straight`.
`Sidewalks Off / Curbs On` canonicalizes to the bare-road profile; it does not
create a fourth ID, residual geometry, material, or Collision band.

## Shared marking phase

Straight and curve call the same `marking_intervals()` helper. One pattern is a
3 m dash plus a 3 m gap. Phase means cumulative traveled centerline distance
modulo this 6 m period; the next module phase is
`(start_phase + path_length) mod 6`. Only complete 3 m dashes are emitted, so a
connector never receives an extremely short clipped remainder. Curves use arc
length, and each dash is a closed annular strip with 0.15 m constant width,
1 mm surface offset, and 3 mm thickness—not rotated rectangular chords.

`marking_phase_m` is an internal deterministic registered parameter so batch,
regeneration, export, and `asset_contract` can reproduce a connected sequence.
It is deliberately hidden from interactive UI and normalized into `[0,6)`.
The Phase 2 full-profile batch begins with phase 4.5 m. The curve ends at phase
`5.632741228718345 m`; together with the outgoing straight's first dash this
preserves exactly the normal 3 m gap across the connector.

## Curve Collision and native LODs

Collision uses six convex trapezoid prisms per active collision band. The
default curb profile has roadway plus two combined side bands: **18 UCX
bodies**, named `UCX_SM_RoadCurve_00` through `_17`. The bare profile creates
only six roadway bodies. Each body has 8 vertices and 6 closed faces. The
strategy follows the arc without copying the 32-segment visual mesh, matches
the analytic connector cross-sections, and is regenerated from LOD0 parameters
independently of visual LODs.

| Level | Arc segments | Markings | Default phase 4.5 triangles |
|---|---:|---|---:|
| LOD0 | 32 | all complete phased dashes | 1,468 |
| LOD1 | 20 | all complete phased dashes | 948 |
| LOD2 | 12 | alternating complete dashes | 540 |
| LOD3 | 6 | nearest complete center dash | 272 |

The analytic first and last stations preserve pivot, connector positions,
directions, profile widths, road height, material slots, and bounds at every
level. The generic balanced six-view checks pass with maximum measured
silhouette deviations approximately `0.000443`, `0.000706`, and `0.010634`;
the configured bounds tolerance is not consumed because extremal connector
cross-sections remain exact.

## Curve export, batch, and phase boundary

The curve is a normal `AssetDefinition` with the stable export base
`SM_RoadCurve`. It reuses the `road_straight` material profile and therefore
the exact three managed V1 material names. Selected instance, component/merge,
LOD, FBX, UCX, batch, manifest, and cleanup all use the existing generic paths.
No road asset check exists in the common exporter or manifest writer. Curve
data is additive under the existing `asset_contract`; instance UUID, tool
version, transform, export mode, bounds, actual components, slots, Collision,
and LOD file records remain in their existing generic top-level sections.

`examples/batches/road_curve_phase2.json` contains a full-profile and a bare
straight–curve–straight group. The outgoing straight roots at `(R,R,0)` and is
rotated `-90°` about `+Z`, making its local `+Y` coincide with world `+X`.

Phase 2 intentionally contains no intersection, bridge, arbitrary curve
angle/radius, S-curve, spline network, traffic logic, or Unreal Landscape
Spline integration. Phase 8.3, Phase 8.4, final integration, and the real
Unreal acceptance test remain open; public version `0.16.0` is not released.
