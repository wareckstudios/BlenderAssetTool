"""Scene-level Blender storage adapted to the pure LOD configuration model."""

import bpy
from bpy.props import BoolProperty, EnumProperty, StringProperty

from ..lod.model import (
    LOD_STRATEGY_AUTO,
    LOD_STRATEGY_FALLBACK,
    LOD_STRATEGY_NATIVE,
    default_lod_configuration,
)


_PROFILE_ITEMS = (
    ("silhouette", "Silhouette", "Conservative reduction with tight outline limits"),
    ("balanced", "Balanced", "Balanced triangle targets and outline protection"),
    ("aggressive", "Aggressive", "Stronger reduction with wider documented limits"),
)
_STRATEGY_ITEMS = (
    (LOD_STRATEGY_AUTO, "Auto", "Prefer a native hook, otherwise use controlled fallback"),
    (LOD_STRATEGY_NATIVE, "Native", "Request generator-native geometry and safely fall back"),
    (LOD_STRATEGY_FALLBACK, "Fallback", "Always use the shared controlled reducer"),
)


class BlenderToolLODProperties(bpy.types.PropertyGroup):
    """Minimal controls for shared LOD generation and status reporting."""

    enabled: BoolProperty(
        name="Enable LOD Generation",
        description="Aktiviert die hybride LOD-Konfiguration für das gewählte Asset",
        default=False,
    )
    profile: EnumProperty(
        name="Quality Profile",
        items=_PROFILE_ITEMS,
        default="balanced",
    )
    lod1_enabled: BoolProperty(name="LOD1", default=True)
    lod2_enabled: BoolProperty(name="LOD2", default=True)
    lod3_enabled: BoolProperty(name="LOD3", default=True)
    lod1_strategy: EnumProperty(name="LOD1 Strategy", items=_STRATEGY_ITEMS, default=LOD_STRATEGY_AUTO)
    lod2_strategy: EnumProperty(name="LOD2 Strategy", items=_STRATEGY_ITEMS, default=LOD_STRATEGY_AUTO)
    lod3_strategy: EnumProperty(name="LOD3 Strategy", items=_STRATEGY_ITEMS, default=LOD_STRATEGY_AUTO)
    last_status: StringProperty(name="LOD Status", default="Not generated", options={"HIDDEN"})
    last_summary: StringProperty(name="LOD Summary", default="", options={"HIDDEN"})


def get_lod_property_group(context):
    scene = getattr(context, "scene", None)
    settings = getattr(scene, "blender_tool", None)
    properties = getattr(settings, "lod", None)
    if properties is None:
        raise RuntimeError("BlenderTool LOD settings are not registered.")
    return properties


def get_lod_configuration(context):
    properties = get_lod_property_group(context)
    enabled_indices = tuple(
        index
        for index in (1, 2, 3)
        if bool(getattr(properties, f"lod{index}_enabled"))
    )
    strategies = {
        index: str(getattr(properties, f"lod{index}_strategy"))
        for index in (1, 2, 3)
    }
    return default_lod_configuration(
        properties.profile,
        enabled=bool(properties.enabled),
        enabled_indices=enabled_indices,
        strategies=strategies,
    )
