# Modular Road System – Phase 1 Technical Contract

Status: Phase 1 reference generator complete on the current `0.15.0`
development line. The complete road-system roadmap item remains open until
`road_curve`, `road_intersection`, and `road_bridge` are delivered.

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

## Phase boundary

Phase 1 intentionally contains no curve, intersection, bridge, spline network,
traffic logic, metal bridge role, or Unreal Landscape Spline integration.
Those modules must use this contract and may add their own geometry records,
but must not fork connector measurements, profile IDs, ownership, export,
collision, LOD, or manifest infrastructure.
