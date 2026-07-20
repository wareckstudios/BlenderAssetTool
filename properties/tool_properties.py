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
from ..utils.localization import (
    ENGLISH,
    UI_TRANSLATION_CONTEXT,
    asset_label_key,
    get_language,
    tr,
    variant_key,
)


_PRESET_UPDATE_GUARD = "_blendertool_applying_style_preset"
_DEFAULT_CONFIG = get_preset_config(DEFAULT_STYLE_PRESET)
_PRESET_ITEMS_CACHE = ()

CLASSIC_STREET_LAMP_ASSET_TYPE = "CLASSIC_STREET_LAMP"
BAD_STREET_LAMP_ASSET_TYPE = "BAD_STREET_LAMP"
RICH_STREET_LAMP_ASSET_TYPE = "RICH_STREET_LAMP"
PARK_BENCH_ASSET_TYPE = "PARK_BENCH"
ROAD_STRAIGHT_ASSET_TYPE = "ROAD_STRAIGHT"
ROAD_CURVE_ASSET_TYPE = "ROAD_CURVE"
ROAD_INTERSECTION_ASSET_TYPE = "ROAD_INTERSECTION"
_ASSET_TYPE_ITEMS_CACHE = ()
_ASSET_VARIANT_ITEMS_CACHE = ()


def _registered_asset_type_items(_self, _context):
    """Build the selector from registered definitions and retain its strings."""
    global _ASSET_TYPE_ITEMS_CACHE
    language = get_language(_context)
    _ASSET_TYPE_ITEMS_CACHE = tuple(
        (
            definition.ui.selection_identifier,
            tr(asset_label_key(definition.asset_id), language),
            tr(
                "asset.select.description",
                language,
                asset=tr(asset_label_key(definition.asset_id), language),
            ),
        )
        for definition in get_asset_registry().all()
    )
    return _ASSET_TYPE_ITEMS_CACHE


def _registered_asset_variant_items(settings, _context):
    """Build variant choices for the currently selected registered asset."""
    global _ASSET_VARIANT_ITEMS_CACHE
    definitions = get_asset_registry().all()
    language = get_language(_context)
    if not definitions:
        _ASSET_VARIANT_ITEMS_CACHE = (
            ("default", tr("asset.variant.default.label", language), ""),
        )
        return _ASSET_VARIANT_ITEMS_CACHE
    selection = getattr(settings, "lamp_asset_type", "")
    try:
        definition = get_asset_registry().get_by_selection_identifier(selection)
    except RuntimeError:
        definition = definitions[0]
    items = []
    for variant in definition.variants:
        if variant.identifier == "default":
            label = tr("asset.variant.default.label", language)
            description = ""
        else:
            label = tr(
                variant_key(definition.asset_id, variant.identifier),
                language,
            )
            description = tr(
                variant_key(
                    definition.asset_id,
                    variant.identifier,
                    "description",
                ),
                language,
            )
        items.append((variant.identifier, label, description))
    _ASSET_VARIANT_ITEMS_CACHE = tuple(items)
    return _ASSET_VARIANT_ITEMS_CACHE


def _style_preset_items(_style, context):
    global _PRESET_ITEMS_CACHE
    language = get_language(context)
    _PRESET_ITEMS_CACHE = tuple(
        (
            identifier,
            tr(f"style.preset.{identifier.lower()}.label", language),
            tr(f"style.preset.{identifier.lower()}.description", language),
        )
        for identifier in STYLE_PRESETS
    )
    return _PRESET_ITEMS_CACHE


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


def _preset_property(language=ENGLISH, *, dynamic_enum=False):
    return EnumProperty(
        name=tr("field.preset", language),
        description=tr("field.preset.description", language),
        translation_context=UI_TRANSLATION_CONTEXT,
        items=_style_preset_items if dynamic_enum else _style_preset_items(None, None),
        **({} if dynamic_enum else {"default": DEFAULT_STYLE_PRESET}),
        update=_apply_selected_preset,
    )


def _style_parameter_property(name, language=ENGLISH):
    spec = _spec(name)
    common = {
        "name": tr(f"style.{name}.label", language),
        "description": tr(f"style.{name}.description", language),
        "translation_context": UI_TRANSLATION_CONTEXT,
        "min": spec.minimum,
        "max": spec.maximum,
        "default": getattr(_DEFAULT_CONFIG, name),
        "update": _mark_preset_modified,
    }
    if spec.is_integer:
        common["min"] = int(common["min"])
        common["max"] = int(common["max"])
        common["default"] = int(common["default"])
        return IntProperty(**common)
    subtype = {
        "detail_level": "FACTOR",
        "proportion_realism": "FACTOR",
        "shape_exaggeration": "FACTOR",
        "bevel_width": "DISTANCE",
        "geometry_smoothness": "FACTOR",
        "polygon_density": "FACTOR",
        "edge_sharpness": "FACTOR",
        "surface_roughness": "FACTOR",
        "metallic_strength": "FACTOR",
        "wear_amount": "FACTOR",
    }.get(name)
    if subtype:
        common["subtype"] = subtype
    if name == "bevel_width":
        common["precision"] = 3
    elif name == "base_saturation":
        common["precision"] = 2
    return FloatProperty(**common)


class BlenderToolStyleProperties(bpy.types.PropertyGroup):
    """Editable Blender storage for the shared style configuration."""

    preset: _preset_property()
    preset_modified: BoolProperty(
        name=tr("field.preset_modified", ENGLISH),
        description=tr("field.preset_modified.description", ENGLISH),
        translation_context=UI_TRANSLATION_CONTEXT,
        default=False,
        options={"HIDDEN"},
    )
    detail_level: _style_parameter_property("detail_level")
    proportion_realism: _style_parameter_property("proportion_realism")
    shape_exaggeration: _style_parameter_property("shape_exaggeration")
    bevel_width: _style_parameter_property("bevel_width")
    bevel_segments: _style_parameter_property("bevel_segments")
    geometry_smoothness: _style_parameter_property("geometry_smoothness")
    polygon_density: _style_parameter_property("polygon_density")
    edge_sharpness: _style_parameter_property("edge_sharpness")
    base_saturation: _style_parameter_property("base_saturation")
    surface_roughness: _style_parameter_property("surface_roughness")
    metallic_strength: _style_parameter_property("metallic_strength")
    wear_amount: _style_parameter_property("wear_amount")


class BlenderToolProperties(bpy.types.PropertyGroup):
    """Root property group for all add-on settings."""

    style: PointerProperty(type=BlenderToolStyleProperties)
    lamp_asset_type: EnumProperty(
        name=tr("field.asset_type", ENGLISH),
        description=tr("field.asset_type.description", ENGLISH),
        translation_context=UI_TRANSLATION_CONTEXT,
        items=_registered_asset_type_items,
    )
    asset_variant: EnumProperty(
        name=tr("field.asset_variant", ENGLISH),
        description=tr("field.asset_variant.description", ENGLISH),
        translation_context=UI_TRANSLATION_CONTEXT,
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
        raise ValueError(f"Unknown asset type: {asset_type}") from exc


def get_asset_id_for_asset_type(asset_type):
    """Translate a UI selection into its stable registered asset ID."""
    try:
        return get_asset_registry().get_by_selection_identifier(asset_type).asset_id
    except RuntimeError as exc:
        raise ValueError(f"Unknown asset type: {asset_type}") from exc


def get_selected_profile_identifier(context):
    """Return the profile identifier selected in the asset UI."""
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
        name=tr("field.asset_type", ENGLISH),
        description=tr("field.asset_type.description", ENGLISH),
        translation_context=UI_TRANSLATION_CONTEXT,
        items=asset_items,
        default=asset_items[0][0],
    )
    annotations["asset_variant"] = EnumProperty(
        name=tr("field.asset_variant", ENGLISH),
        description=tr("field.asset_variant.description", ENGLISH),
        translation_context=UI_TRANSLATION_CONTEXT,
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


def refresh_localized_metadata(language):
    """Refresh every registered property label and tooltip in place."""
    if not _REGISTERED_CLASSES:
        return

    BlenderToolStyleProperties.preset = _preset_property(
        language,
        dynamic_enum=False,
    )
    BlenderToolStyleProperties.preset_modified = BoolProperty(
        name=tr("field.preset_modified", language),
        description=tr("field.preset_modified.description", language),
        translation_context=UI_TRANSLATION_CONTEXT,
        default=False,
        options={"HIDDEN"},
    )
    for name in STYLE_PARAMETER_NAMES:
        setattr(
            BlenderToolStyleProperties,
            name,
            _style_parameter_property(name, language),
        )

    asset_items = _registered_asset_type_items(None, None)
    BlenderToolProperties.lamp_asset_type = EnumProperty(
        name=tr("field.asset_type", language),
        description=tr("field.asset_type.description", language),
        translation_context=UI_TRANSLATION_CONTEXT,
        items=asset_items,
    )
    BlenderToolProperties.asset_variant = EnumProperty(
        name=tr("field.asset_variant", language),
        description=tr("field.asset_variant.description", language),
        translation_context=UI_TRANSLATION_CONTEXT,
        items=_registered_asset_variant_items,
    )

    from . import (
        bad_street_lamp_properties,
        classic_street_lamp_properties,
        park_bench_properties,
        public_trash_can_properties,
        road_straight_properties,
        road_curve_properties,
        road_intersection_properties,
        rich_street_lamp_properties,
    )
    from .export_properties import refresh_localized_metadata as refresh_export
    from .lod_properties import refresh_localized_metadata as refresh_lod
    from .material_tuning_properties import (
        refresh_localized_metadata as refresh_materials,
    )

    for module in (
        classic_street_lamp_properties,
        bad_street_lamp_properties,
        rich_street_lamp_properties,
        park_bench_properties,
        public_trash_can_properties,
        road_straight_properties,
        road_curve_properties,
        road_intersection_properties,
    ):
        module.refresh_localized_metadata(language)
    refresh_materials(language)
    refresh_lod(language)
    refresh_export(language)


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
