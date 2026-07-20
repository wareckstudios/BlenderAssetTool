"""Scene-level Blender storage adapted to the pure LOD configuration model."""

import bpy
from bpy.props import BoolProperty, EnumProperty, StringProperty

from ..lod.model import (
    LOD_STRATEGY_AUTO,
    LOD_STRATEGY_FALLBACK,
    LOD_STRATEGY_NATIVE,
    default_lod_configuration,
)
from ..utils.localization import ENGLISH, UI_TRANSLATION_CONTEXT, get_language, tr


_PROFILE_ITEMS_CACHE = ()
_STRATEGY_ITEMS_CACHE = ()


def _profile_items(_properties, context):
    global _PROFILE_ITEMS_CACHE
    language = get_language(context)
    _PROFILE_ITEMS_CACHE = tuple(
        (
            identifier,
            tr(f"lod.profile.{identifier}.label", language),
            tr(f"lod.profile.{identifier}.description", language),
        )
        for identifier in ("silhouette", "balanced", "aggressive")
    )
    return _PROFILE_ITEMS_CACHE


def _strategy_items(_properties, context):
    global _STRATEGY_ITEMS_CACHE
    language = get_language(context)
    keys = (
        (LOD_STRATEGY_AUTO, "auto"),
        (LOD_STRATEGY_NATIVE, "native"),
        (LOD_STRATEGY_FALLBACK, "fallback"),
    )
    _STRATEGY_ITEMS_CACHE = tuple(
        (
            identifier,
            tr(f"lod.strategy.{key}.label", language),
            tr(f"lod.strategy.{key}.description", language),
        )
        for identifier, key in keys
    )
    return _STRATEGY_ITEMS_CACHE


def _lod_property(name, language=ENGLISH, *, dynamic_enum=False):
    if name == "enabled":
        return BoolProperty(
            name=tr("lod.enabled.label", language),
            description=tr("lod.enabled.description", language),
            translation_context=UI_TRANSLATION_CONTEXT,
            default=False,
        )
    if name == "profile":
        return EnumProperty(
            name=tr("lod.profile.label", language),
            description=tr("lod.profile.description", language),
            translation_context=UI_TRANSLATION_CONTEXT,
            items=_profile_items if dynamic_enum else _profile_items(None, None),
            **({} if dynamic_enum else {"default": "balanced"}),
        )
    if name.endswith("_enabled"):
        index = name[3]
        return BoolProperty(
            name=f"LOD{index}",
            description=tr("lod.level.description", language, index=index),
            translation_context=UI_TRANSLATION_CONTEXT,
            default=True,
        )
    if name.endswith("_strategy"):
        index = name[3]
        return EnumProperty(
            name=tr("lod.strategy.label", language, index=index),
            description=tr("lod.strategy.description", language, index=index),
            translation_context=UI_TRANSLATION_CONTEXT,
            items=_strategy_items if dynamic_enum else _strategy_items(None, None),
            **({} if dynamic_enum else {"default": LOD_STRATEGY_AUTO}),
        )
    raise KeyError(name)


class BlenderToolLODProperties(bpy.types.PropertyGroup):
    """Minimal controls for shared LOD generation and status reporting."""

    enabled: _lod_property("enabled")
    profile: _lod_property("profile")
    lod1_enabled: _lod_property("lod1_enabled")
    lod2_enabled: _lod_property("lod2_enabled")
    lod3_enabled: _lod_property("lod3_enabled")
    lod1_strategy: _lod_property("lod1_strategy")
    lod2_strategy: _lod_property("lod2_strategy")
    lod3_strategy: _lod_property("lod3_strategy")
    last_status: StringProperty(name="LOD Status", default="NOT_GENERATED", options={"HIDDEN"})
    last_summary: StringProperty(name="LOD Summary", default="", options={"HIDDEN"})


def refresh_localized_metadata(language):
    """Rebind visible LOD RNA metadata while retaining stored values."""
    for name in (
        "enabled",
        "profile",
        "lod1_enabled",
        "lod2_enabled",
        "lod3_enabled",
        "lod1_strategy",
        "lod2_strategy",
        "lod3_strategy",
    ):
        setattr(
            BlenderToolLODProperties,
            name,
            _lod_property(
                name,
                language,
                dynamic_enum=False,
            ),
        )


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
