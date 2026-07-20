"""Scene-level UI storage for the generator-independent Unreal export."""

import bpy
from bpy.props import BoolProperty, EnumProperty, StringProperty

from ..export.export_config import (
    EXPORT_MODE_ALL,
    EXPORT_MODE_SELECTED,
    UnrealExportConfig,
)


def _disable_collision_without_merge(properties, _context):
    if not properties.merge_components:
        properties.generate_simple_collision = False


class BlenderToolUnrealExportProperties(bpy.types.PropertyGroup):
    """Editable export settings converted to a detached config snapshot."""

    export_directory: StringProperty(
        name="Exportordner",
        description="Existierender Zielordner für FBX- und JSON-Dateien",
        default="",
        subtype="DIR_PATH",
    )
    export_mode: EnumProperty(
        name="Exportmodus",
        description="Legt die Dateivorschau und den vorgesehenen Exportumfang fest",
        items=(
            (
                EXPORT_MODE_SELECTED,
                "Selected Lamp Type",
                "Exportiert nur den im Lamp Generator ausgewählten Typ",
            ),
            (
                EXPORT_MODE_ALL,
                "All Lamp Types",
                "Exportiert alle drei Lampentypen in getrennte Unterordner",
            ),
        ),
        default=EXPORT_MODE_SELECTED,
    )
    merge_components: BoolProperty(
        name="Merge Components",
        description="Verbindet sichtbare Komponenten zu einem Unreal Static Mesh",
        default=True,
        update=_disable_collision_without_merge,
    )
    apply_modifiers: BoolProperty(
        name="Apply Modifiers",
        description="Wertet Modifier ausschließlich auf temporären Exportkopien aus",
        default=True,
    )
    generate_simple_collision: BoolProperty(
        name="Generate Simple Collision",
        description="Erzeugt wenige temporäre konvexe UCX-Collision-Meshes",
        default=True,
    )
    export_json_manifest: BoolProperty(
        name="Export JSON Manifest",
        description="Schreibt Asset-, Style-, Material- und Exporteinstellungen als JSON",
        default=True,
    )
    overwrite_existing_files: BoolProperty(
        name="Overwrite Existing Files",
        description="Erlaubt das atomare Ersetzen vorhandener FBX- und JSON-Dateien",
        default=False,
    )
    export_lods: BoolProperty(
        name="Export Generated LODs",
        description="Exportiert persistente LOD1-LOD3 als getrennte Unreal-FBX-Dateien",
        default=False,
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
