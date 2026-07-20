"""Blender properties and preset callbacks for BlenderTool styles."""

from collections.abc import Mapping

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty

from ..assets.registry import get_asset_registry
from ..styles.style_config import (
    DEFAULT_STYLE_PRESET,
    SCENE_PROPERTY_NAME,
    STYLE_PARAMETER_NAMES,
    STYLE_PARAMETER_SPECS,
    STYLE_PRESETS,
    get_preset_config,
    get_style_settings,
)
from .material_tuning_properties import BlenderToolMaterialTuningProperties
from .export_properties import BlenderToolUnrealExportProperties
from .lod_properties import BlenderToolLODProperties


_PRESET_UPDATE_GUARD = "_blendertool_applying_style_preset"
_DEFAULT_CONFIG = get_preset_config(DEFAULT_STYLE_PRESET)
_PRESET_ITEMS = tuple(
    (preset.identifier, preset.name, preset.description)
    for preset in STYLE_PRESETS.values()
)

CLASSIC_STREET_LAMP_ASSET_TYPE = "CLASSIC_STREET_LAMP"
BAD_STREET_LAMP_ASSET_TYPE = "BAD_STREET_LAMP"
RICH_STREET_LAMP_ASSET_TYPE = "RICH_STREET_LAMP"
PARK_BENCH_ASSET_TYPE = "PARK_BENCH"
_ASSET_TYPE_ITEMS_CACHE = ()
_ASSET_VARIANT_ITEMS_CACHE = ()


def _registered_asset_type_items(_self, _context):
    """Build the selector from registered definitions and retain its strings."""
    global _ASSET_TYPE_ITEMS_CACHE
    _ASSET_TYPE_ITEMS_CACHE = tuple(
        (
            definition.ui.selection_identifier,
            definition.display_name,
            f"Zeigt Parameter und Aktionen für {definition.display_name}",
        )
        for definition in get_asset_registry().all()
    )
    return _ASSET_TYPE_ITEMS_CACHE


def _registered_asset_variant_items(settings, _context):
    """Build variant choices for the currently selected registered asset."""
    global _ASSET_VARIANT_ITEMS_CACHE
    definitions = get_asset_registry().all()
    if not definitions:
        _ASSET_VARIANT_ITEMS_CACHE = (("default", "Standard", ""),)
        return _ASSET_VARIANT_ITEMS_CACHE
    selection = getattr(settings, "lamp_asset_type", "")
    try:
        definition = get_asset_registry().get_by_selection_identifier(selection)
    except RuntimeError:
        definition = definitions[0]
    _ASSET_VARIANT_ITEMS_CACHE = tuple(
        (variant.identifier, variant.label, variant.description)
        for variant in definition.variants
    )
    return _ASSET_VARIANT_ITEMS_CACHE


class _SelectionProfileMapping(Mapping):
    """Compatibility view for the public 0.10 selection-to-profile mapping."""

    def __getitem__(self, selection_identifier):
        definition = get_asset_registry().get_by_selection_identifier(
            selection_identifier
        )
        return definition.material_profile_id

    def __iter__(self):
        return (
            definition.ui.selection_identifier
            for definition in get_asset_registry().all()
        )

    def __len__(self):
        return len(get_asset_registry())


LAMP_ASSET_TYPE_TO_PROFILE_IDENTIFIER = _SelectionProfileMapping()


def _is_applying_preset(style_properties):
    return bool(style_properties.get(_PRESET_UPDATE_GUARD, False))


def _mark_preset_modified(style_properties, _context):
    if not _is_applying_preset(style_properties):
        style_properties.preset_modified = True


def apply_style_preset(style_properties, preset_identifier=None):
    """Apply centrally defined preset values to Blender properties."""
    if style_properties is None:
        raise ValueError("Style properties are not available.")

    preset_identifier = preset_identifier or style_properties.preset
    config = get_preset_config(preset_identifier)
    style_properties[_PRESET_UPDATE_GUARD] = True
    try:
        if style_properties.preset != preset_identifier:
            style_properties.preset = preset_identifier
        for name in STYLE_PARAMETER_NAMES:
            setattr(style_properties, name, getattr(config, name))
        style_properties.preset_modified = False
    finally:
        if _PRESET_UPDATE_GUARD in style_properties:
            del style_properties[_PRESET_UPDATE_GUARD]
    return config


def _apply_selected_preset(style_properties, _context):
    if not _is_applying_preset(style_properties):
        apply_style_preset(style_properties, style_properties.preset)


def _spec(name):
    return STYLE_PARAMETER_SPECS[name]


class BlenderToolStyleProperties(bpy.types.PropertyGroup):
    """Editable Blender storage for the shared style configuration."""

    preset: EnumProperty(
        name="Preset",
        description="Wendet ein gemeinsames Style-Profil auf alle Werte an",
        items=_PRESET_ITEMS,
        default=DEFAULT_STYLE_PRESET,
        update=_apply_selected_preset,
    )
    preset_modified: BoolProperty(
        name="Preset verändert",
        description="Mindestens ein Style-Wert weicht vom gewählten Preset ab",
        default=False,
        options={"HIDDEN"},
    )
    detail_level: FloatProperty(
        name=_spec("detail_level").label,
        description=_spec("detail_level").description,
        min=_spec("detail_level").minimum,
        max=_spec("detail_level").maximum,
        default=_DEFAULT_CONFIG.detail_level,
        subtype="FACTOR",
        update=_mark_preset_modified,
    )
    proportion_realism: FloatProperty(
        name=_spec("proportion_realism").label,
        description=_spec("proportion_realism").description,
        min=_spec("proportion_realism").minimum,
        max=_spec("proportion_realism").maximum,
        default=_DEFAULT_CONFIG.proportion_realism,
        subtype="FACTOR",
        update=_mark_preset_modified,
    )
    shape_exaggeration: FloatProperty(
        name=_spec("shape_exaggeration").label,
        description=_spec("shape_exaggeration").description,
        min=_spec("shape_exaggeration").minimum,
        max=_spec("shape_exaggeration").maximum,
        default=_DEFAULT_CONFIG.shape_exaggeration,
        subtype="FACTOR",
        update=_mark_preset_modified,
    )
    bevel_width: FloatProperty(
        name=_spec("bevel_width").label,
        description=_spec("bevel_width").description,
        min=_spec("bevel_width").minimum,
        max=_spec("bevel_width").maximum,
        default=_DEFAULT_CONFIG.bevel_width,
        subtype="DISTANCE",
        precision=3,
        update=_mark_preset_modified,
    )
    bevel_segments: IntProperty(
        name=_spec("bevel_segments").label,
        description=_spec("bevel_segments").description,
        min=int(_spec("bevel_segments").minimum),
        max=int(_spec("bevel_segments").maximum),
        default=_DEFAULT_CONFIG.bevel_segments,
        update=_mark_preset_modified,
    )
    geometry_smoothness: FloatProperty(
        name=_spec("geometry_smoothness").label,
        description=_spec("geometry_smoothness").description,
        min=_spec("geometry_smoothness").minimum,
        max=_spec("geometry_smoothness").maximum,
        default=_DEFAULT_CONFIG.geometry_smoothness,
        subtype="FACTOR",
        update=_mark_preset_modified,
    )
    polygon_density: FloatProperty(
        name=_spec("polygon_density").label,
        description=_spec("polygon_density").description,
        min=_spec("polygon_density").minimum,
        max=_spec("polygon_density").maximum,
        default=_DEFAULT_CONFIG.polygon_density,
        subtype="FACTOR",
        update=_mark_preset_modified,
    )
    edge_sharpness: FloatProperty(
        name=_spec("edge_sharpness").label,
        description=_spec("edge_sharpness").description,
        min=_spec("edge_sharpness").minimum,
        max=_spec("edge_sharpness").maximum,
        default=_DEFAULT_CONFIG.edge_sharpness,
        subtype="FACTOR",
        update=_mark_preset_modified,
    )
    base_saturation: FloatProperty(
        name=_spec("base_saturation").label,
        description=_spec("base_saturation").description,
        min=_spec("base_saturation").minimum,
        max=_spec("base_saturation").maximum,
        default=_DEFAULT_CONFIG.base_saturation,
        precision=2,
        update=_mark_preset_modified,
    )
    surface_roughness: FloatProperty(
        name=_spec("surface_roughness").label,
        description=_spec("surface_roughness").description,
        min=_spec("surface_roughness").minimum,
        max=_spec("surface_roughness").maximum,
        default=_DEFAULT_CONFIG.surface_roughness,
        subtype="FACTOR",
        update=_mark_preset_modified,
    )
    metallic_strength: FloatProperty(
        name=_spec("metallic_strength").label,
        description=_spec("metallic_strength").description,
        min=_spec("metallic_strength").minimum,
        max=_spec("metallic_strength").maximum,
        default=_DEFAULT_CONFIG.metallic_strength,
        subtype="FACTOR",
        update=_mark_preset_modified,
    )
    wear_amount: FloatProperty(
        name=_spec("wear_amount").label,
        description=_spec("wear_amount").description,
        min=_spec("wear_amount").minimum,
        max=_spec("wear_amount").maximum,
        default=_DEFAULT_CONFIG.wear_amount,
        subtype="FACTOR",
        update=_mark_preset_modified,
    )


class BlenderToolProperties(bpy.types.PropertyGroup):
    """Root property group for all add-on settings."""

    style: PointerProperty(type=BlenderToolStyleProperties)
    lamp_asset_type: EnumProperty(
        name="Lampentyp",
        description="Wählt den zu konfigurierenden Asset-Generator",
        items=_registered_asset_type_items,
    )
    asset_variant: EnumProperty(
        name="Variante",
        description="Wählt die Konstruktionsvariante des registrierten Assets",
        items=_registered_asset_variant_items,
    )
    unreal_export: PointerProperty(type=BlenderToolUnrealExportProperties)
    lod: PointerProperty(type=BlenderToolLODProperties)


_REGISTERED_CLASSES = []
_DYNAMIC_POINTER_NAMES = set()


def get_tool_properties(context):
    """Return scene-level BlenderTool settings or raise a useful error."""
    scene = getattr(context, "scene", None)
    if scene is None:
        raise RuntimeError("No active Blender scene is available.")

    settings = getattr(scene, SCENE_PROPERTY_NAME, None)
    if settings is None:
        raise RuntimeError("BlenderTool settings are not registered on the scene.")
    return settings


def get_style_property_group(context):
    """Return the editable Blender style properties for UI and operators."""
    return get_tool_properties(context).style


def get_profile_identifier_for_asset_type(asset_type):
    """Translate a UI asset selection into its stable material profile ID."""
    try:
        definition = get_asset_registry().get_by_selection_identifier(asset_type)
        return definition.material_profile_id
    except RuntimeError as exc:
        raise ValueError(f"Unknown lamp asset type: {asset_type}") from exc


def get_asset_id_for_asset_type(asset_type):
    """Translate a UI selection into its stable registered asset ID."""
    try:
        return get_asset_registry().get_by_selection_identifier(asset_type).asset_id
    except RuntimeError as exc:
        raise ValueError(f"Unknown lamp asset type: {asset_type}") from exc


def get_selected_profile_identifier(context):
    """Return the profile identifier selected in the lamp UI."""
    settings = get_tool_properties(context)
    return get_profile_identifier_for_asset_type(settings.lamp_asset_type)


def get_selected_asset_id(context):
    """Return the stable asset ID selected in the generator UI."""
    settings = get_tool_properties(context)
    return get_asset_id_for_asset_type(settings.lamp_asset_type)


def get_selected_asset_variant(context, asset_id=None):
    """Return a valid selected variant or the definition's stable default."""
    settings = get_tool_properties(context)
    definition = (
        get_asset_registry().get(asset_id)
        if asset_id is not None
        else get_asset_registry().get_by_selection_identifier(settings.lamp_asset_type)
    )
    selected_definition = get_asset_registry().get_by_selection_identifier(
        settings.lamp_asset_type
    )
    if selected_definition.asset_id != definition.asset_id:
        return definition.default_variant
    value = str(getattr(settings, "asset_variant", ""))
    try:
        definition.variant(value)
    except ValueError:
        return definition.default_variant
    return value


def register():
    definitions = get_asset_registry().all()
    if not definitions:
        raise RuntimeError("Asset registry must be bootstrapped before properties.")

    annotations = BlenderToolProperties.__annotations__
    asset_items = _registered_asset_type_items(None, None)
    annotations["lamp_asset_type"] = EnumProperty(
        name="Lampentyp",
        description="Wählt den zu konfigurierenden Asset-Generator",
        items=asset_items,
        default=asset_items[0][0],
    )
    annotations["asset_variant"] = EnumProperty(
        name="Variante",
        description="Wählt die Konstruktionsvariante des registrierten Assets",
        items=_registered_asset_variant_items,
    )
    asset_property_classes = []
    for definition in definitions:
        ui = definition.ui
        if ui.property_group_type not in asset_property_classes:
            asset_property_classes.append(ui.property_group_type)
        annotations[ui.property_group_name] = PointerProperty(
            type=ui.property_group_type
        )
        annotations[ui.material_tuning_property_name] = PointerProperty(
            type=BlenderToolMaterialTuningProperties
        )
        _DYNAMIC_POINTER_NAMES.update(
            (ui.property_group_name, ui.material_tuning_property_name)
        )

    classes = (
        BlenderToolStyleProperties,
        *asset_property_classes,
        BlenderToolMaterialTuningProperties,
        BlenderToolLODProperties,
        BlenderToolUnrealExportProperties,
        BlenderToolProperties,
    )
    try:
        for cls in classes:
            bpy.utils.register_class(cls)
            _REGISTERED_CLASSES.append(cls)
        setattr(
            bpy.types.Scene,
            SCENE_PROPERTY_NAME,
            PointerProperty(type=BlenderToolProperties),
        )
    except Exception:
        for cls in reversed(_REGISTERED_CLASSES):
            bpy.utils.unregister_class(cls)
        _REGISTERED_CLASSES.clear()
        for name in _DYNAMIC_POINTER_NAMES:
            annotations.pop(name, None)
        _DYNAMIC_POINTER_NAMES.clear()
        raise


def unregister():
    if hasattr(bpy.types.Scene, SCENE_PROPERTY_NAME):
        delattr(bpy.types.Scene, SCENE_PROPERTY_NAME)
    for cls in reversed(_REGISTERED_CLASSES):
        bpy.utils.unregister_class(cls)
    _REGISTERED_CLASSES.clear()
    annotations = BlenderToolProperties.__annotations__
    for name in _DYNAMIC_POINTER_NAMES:
        annotations.pop(name, None)
    _DYNAMIC_POINTER_NAMES.clear()
