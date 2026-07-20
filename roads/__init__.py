"""Shared contracts and geometry records for modular road assets."""

from .contract import (
    ROAD_CONTRACT,
    RoadProfileOptions,
    advance_marking_phase,
    connection_records,
    curve_connection_records,
    marking_intervals,
    normalize_marking_phase,
    profile_identifier,
    quantize_length,
    road_manifest_data,
)
from .arc_geometry import arc_frame, arc_strip_geometry, offset_point
from .curve_contract import road_curve_manifest_data


__all__ = (
    "ROAD_CONTRACT",
    "RoadProfileOptions",
    "advance_marking_phase",
    "arc_frame",
    "arc_strip_geometry",
    "connection_records",
    "curve_connection_records",
    "marking_intervals",
    "normalize_marking_phase",
    "offset_point",
    "profile_identifier",
    "quantize_length",
    "road_curve_manifest_data",
    "road_manifest_data",
)
