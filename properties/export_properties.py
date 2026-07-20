"""Scene-level UI storage for the generator-independent Unreal export."""

import bpy
from bpy.props import BoolProperty, EnumProperty, StringProperty

from ..export.export_config import (
    EXPORT_MODE_ALL,
    EXPORT_MODE_SELECTED,
    UnrealExportConfig,
)
from ..utils.localization import ENGLISH, UI_TRANSLATION_CONTEXT, get_language, tr


_EXPORT_MODE_ITEMS_CACHE = ()


def _export_mode_items(_properties, context):
    global _EXPORT_MODE_ITEMS_CACHE
    language = get_language(context)
    _EXPORT_MODE_ITEMS_CACHE = (
        (
            EXPORT_MODE_SELECTED,
            tr("export.mode.selected.label", language),
            tr("export.mode.selected.description", language),
        ),
        (
            EXPORT_MODE_ALL,
            tr("export.mode.all.label", language),
            tr("export.mode.all.description", language),
        ),
    )
    return _EXPORT_MODE_ITEMS_CACHE


def _disable_collision_without_merge(properties, _context):
    if not properties.merge_components:
        properties.generate_simple_collision = False


def _export_property(name, language=ENGLISH, *, dynamic_enum=False):
    definitions = {
        "export_directory": lambda: StringProperty(
            name=tr("export.directory.label", language),
            description=tr("export.directory.description", language),
            translation_context=UI_TRANSLATION_CONTEXT,
            default="",
            subtype="DIR_PATH",
        ),
        "export_mode": lambda: EnumProperty(
            name=tr("export.mode.label", language),
            description=tr("export.mode.description", language),
            translation_context=UI_TRANSLATION_CONTEXT,
            items=(
                _export_mode_items
                if dynamic_enum
                else _export_mode_items(None, None)
            ),
            **({} if dynamic_enum else {"default": EXPORT_MODE_SELECTED}),
        ),
        "merge_components": lambda: BoolProperty(
            name=tr("export.merge.label", language),
            description=tr("export.merge.description", language),
            translation_context=UI_TRANSLATION_CONTEXT,
            default=True,
            update=_disable_collision_without_merge,
        ),
        "apply_modifiers": lambda: BoolProperty(
            name=tr("export.modifiers.label", language),
            description=tr("export.modifiers.description", language),
            translation_context=UI_TRANSLATION_CONTEXT,
            default=True,
        ),
        "generate_simple_collision": lambda: BoolProperty(
            name=tr("export.collision.label", language),
            description=tr("export.collision.description", language),
            translation_context=UI_TRANSLATION_CONTEXT,
            default=True,
        ),
        "export_json_manifest": lambda: BoolProperty(
            name=tr("export.manifest.label", language),
            description=tr("export.manifest.description", language),
            translation_context=UI_TRANSLATION_CONTEXT,
            default=True,
        ),
        "overwrite_existing_files": lambda: BoolProperty(
            name=tr("export.overwrite.label", language),
            description=tr("export.overwrite.description", language),
            translation_context=UI_TRANSLATION_CONTEXT,
            default=False,
        ),
        "export_lods": lambda: BoolProperty(
            name=tr("export.lods.label", language),
            description=tr("export.lods.description", language),
            translation_context=UI_TRANSLATION_CONTEXT,
            default=False,
        ),
    }
    return definitions[name]()


class BlenderToolUnrealExportProperties(bpy.types.PropertyGroup):
    """Editable export settings converted to a detached config snapshot."""

    export_directory: _export_property("export_directory")
    export_mode: _export_property("export_mode")
    merge_components: _export_property("merge_components")
    apply_modifiers: _export_property("apply_modifiers")
    generate_simple_collision: _export_property("generate_simple_collision")
    export_json_manifest: _export_property("export_json_manifest")
    overwrite_existing_files: _export_property("overwrite_existing_files")
    export_lods: _export_property("export_lods")


def refresh_localized_metadata(language):
    """Rebind export RNA metadata while retaining stored values."""
    for name in (
        "export_directory",
        "export_mode",
        "merge_components",
        "apply_modifiers",
        "generate_simple_collision",
        "export_json_manifest",
        "overwrite_existing_files",
        "export_lods",
    ):
        setattr(
            BlenderToolUnrealExportProperties,
            name,
            _export_property(name, language, dynamic_enum=False),
        )


def get_unreal_export_property_group(context):
    """Return registered editable export settings."""
    scene = getattr(context, "scene", None)
    settings = getattr(scene, "blender_tool", None)
    export_properties = getattr(settings, "unreal_export", None)
    if export_properties is None:
        raise RuntimeError("BlenderTool Unreal-Export ist nicht registriert.")
    return export_properties


def get_unreal_export_config(context, export_mode=None):
    """Create a validated export snapshot independent of the UI."""
    properties = get_unreal_export_property_group(context)
    raw_directory = properties.export_directory.strip()
    directory = bpy.path.abspath(raw_directory) if raw_directory else ""
    settings = getattr(getattr(context, "scene", None), "blender_tool", None)
    lod_enabled = bool(getattr(getattr(settings, "lod", None), "enabled", False))
    return UnrealExportConfig(
        export_directory=directory,
        export_mode=export_mode or properties.export_mode,
        merge_components=bool(properties.merge_components),
        apply_modifiers=bool(properties.apply_modifiers),
        generate_simple_collision=bool(properties.generate_simple_collision),
        export_json_manifest=bool(properties.export_json_manifest),
        overwrite_existing_files=bool(properties.overwrite_existing_files),
        export_lods=bool(properties.export_lods) and lod_enabled,
    )
