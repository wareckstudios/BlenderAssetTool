"""Blender storage and snapshots for constrained material fine tuning."""

import bpy
from bpy.props import FloatProperty, FloatVectorProperty

from ..assets.registry import get_asset_registry
from ..materials.material_tuning import (
    DEFAULT_MATERIAL_TUNING,
    LIGHT_COLOR_DEFAULT,
    LIGHT_COLOR_DESCRIPTION,
    LIGHT_COLOR_LABEL,
    LIGHT_COLOR_MAXIMUM,
    LIGHT_COLOR_MINIMUM,
    MATERIAL_TUNING_SPECS,
    MaterialTuningConfig,
)
from ..styles.style_config import SCENE_PROPERTY_NAME
from ..utils.localization import ENGLISH, UI_TRANSLATION_CONTEXT, tr


PROFILE_PROPERTY_NAMES = {
    "classic_street_lamp": "classic_material_tuning",
    "bad_street_lamp": "bad_material_tuning",
    "rich_street_lamp": "rich_material_tuning",
}


def _scalar_property(name, language=ENGLISH):
    spec = MATERIAL_TUNING_SPECS[name]
    return FloatProperty(
        name=tr(f"material.{name}.label", language),
        description=tr(f"material.{name}.description", language),
        translation_context=UI_TRANSLATION_CONTEXT,
        min=spec.minimum,
        max=spec.maximum,
        default=spec.default,
        precision=3,
    )


class BlenderToolMaterialTuningProperties(bpy.types.PropertyGroup):
    """Constrained offsets stored separately for each asset profile."""

    metal_hue_shift: _scalar_property("metal_hue_shift")
    metal_brightness: _scalar_property("metal_brightness")
    roughness_offset: _scalar_property("roughness_offset")
    metallic_offset: _scalar_property("metallic_offset")
    surface_structure_strength: _scalar_property("surface_structure_strength")
    glass_roughness_offset: _scalar_property("glass_roughness_offset")
    glass_transmission_offset: _scalar_property("glass_transmission_offset")
    light_color: FloatVectorProperty(
        name=tr("material.light_color.label", ENGLISH),
        description=tr("material.light_color.description", ENGLISH),
        translation_context=UI_TRANSLATION_CONTEXT,
        size=4,
        subtype="COLOR_GAMMA",
        min=LIGHT_COLOR_MINIMUM,
        max=LIGHT_COLOR_MAXIMUM,
        default=LIGHT_COLOR_DEFAULT,
    )
    emission_strength_scale: _scalar_property("emission_strength_scale")
    wood_brightness: _scalar_property("wood_brightness")
    wood_saturation: _scalar_property("wood_saturation")
    wood_roughness_offset: _scalar_property("wood_roughness_offset")
    wood_grain_strength: _scalar_property("wood_grain_strength")
    wood_grain_scale: _scalar_property("wood_grain_scale")
    wood_bump_strength: _scalar_property("wood_bump_strength")
    wood_aging: _scalar_property("wood_aging")


def refresh_localized_metadata(language):
    """Rebind material RNA metadata while retaining every tuning value."""
    for name in MATERIAL_TUNING_SPECS:
        setattr(
            BlenderToolMaterialTuningProperties,
            name,
            _scalar_property(name, language),
        )
    BlenderToolMaterialTuningProperties.light_color = FloatVectorProperty(
        name=tr("material.light_color.label", language),
        description=tr("material.light_color.description", language),
        translation_context=UI_TRANSLATION_CONTEXT,
        size=4,
        subtype="COLOR_GAMMA",
        min=LIGHT_COLOR_MINIMUM,
        max=LIGHT_COLOR_MAXIMUM,
        default=LIGHT_COLOR_DEFAULT,
    )


def get_material_tuning_property_group(context, profile_identifier):
    """Return editable tuning storage declared by the registered asset."""
    scene = getattr(context, "scene", None)
    if scene is None:
        raise RuntimeError("No active Blender scene is available.")
    tool_properties = getattr(scene, SCENE_PROPERTY_NAME, None)
    if tool_properties is None:
        raise RuntimeError("BlenderTool settings are not registered.")
    definitions = [
        definition
        for definition in get_asset_registry().all()
        if definition.material_profile_id == profile_identifier
    ]
    if definitions:
        property_name = definitions[0].ui.material_tuning_property_name
    else:
        try:
            property_name = PROFILE_PROPERTY_NAMES[profile_identifier]
        except KeyError as exc:
            raise ValueError(
                f"Unknown material tuning profile: {profile_identifier}"
            ) from exc
    properties = getattr(tool_properties, property_name, None)
    if properties is None:
        raise RuntimeError(
            f"Material tuning for '{profile_identifier}' is not registered."
        )
    return properties


def get_material_tuning_settings(context, profile_identifier):
    """Return a detached tuning snapshot for material logic."""
    properties = get_material_tuning_property_group(context, profile_identifier)
    return MaterialTuningConfig.from_properties(properties)


def reset_material_tuning(properties):
    """Reset one profile's editable storage to the neutral profile defaults."""
    if properties is None:
        raise ValueError("Material tuning properties are not available.")
    for name, value in DEFAULT_MATERIAL_TUNING.as_dict().items():
        setattr(properties, name, value)
    return DEFAULT_MATERIAL_TUNING
