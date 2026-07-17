"""Validated configuration and stable names for Unreal FBX exports."""

from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType

from ..version import ADDON_VERSION_STRING

BLENDER_TOOL_VERSION = ADDON_VERSION_STRING
EXPORT_MODE_SELECTED = "SELECTED"
EXPORT_MODE_ALL = "ALL"
EXPORT_MODES = frozenset((EXPORT_MODE_SELECTED, EXPORT_MODE_ALL))


class UnrealExportError(RuntimeError):
    """Base exception for actionable BlenderTool export failures."""


class UnrealExportValidationError(UnrealExportError):
    """Raised before export when settings or source data are invalid."""


@dataclass(frozen=True)
class AssetExportSpec:
    """Stable Unreal naming for one supported BlenderTool generator."""

    generator_id: str
    asset_name: str
    folder_name: str
    label: str

    @property
    def fbx_filename(self):
        return f"{self.asset_name}.fbx"

    @property
    def manifest_filename(self):
        return f"{self.asset_name}.json"


_ASSET_EXPORT_SPEC_SEQUENCE = (
    AssetExportSpec(
        "classic_street_lamp",
        "SM_ClassicStreetLamp",
        "ClassicStreetLamp",
        "Classic Street Lamp",
    ),
    AssetExportSpec(
        "bad_street_lamp",
        "SM_BadStreetLamp",
        "BadStreetLamp",
        "Bad Street Lamp",
    ),
    AssetExportSpec(
        "rich_street_lamp",
        "SM_RichStreetLamp",
        "RichStreetLamp",
        "Rich Street Lamp",
    ),
)
ASSET_EXPORT_SPECS = MappingProxyType(
    {spec.generator_id: spec for spec in _ASSET_EXPORT_SPEC_SEQUENCE}
)
ALL_LAMP_GENERATOR_IDS = tuple(spec.generator_id for spec in _ASSET_EXPORT_SPEC_SEQUENCE)


# Central FBX values. Sets are converted only at the bpy operator boundary.
FBX_EXPORT_SETTINGS = MappingProxyType(
    {
        "axis_forward": "-Y",
        "axis_up": "Z",
        "global_scale": 1.0,
        "apply_unit_scale": True,
        "apply_scale_options": "FBX_SCALE_UNITS",
        "use_space_transform": True,
        "bake_space_transform": False,
        "object_types": ("MESH",),
        "use_mesh_modifiers": False,
        "mesh_smooth_type": "FACE",
        "use_custom_props": True,
        "add_leaf_bones": False,
        "bake_anim": False,
        "path_mode": "AUTO",
        "embed_textures": False,
    }
)


@dataclass(frozen=True)
class UnrealExportConfig:
    """Detached export settings consumed without UI dependencies."""

    export_directory: str
    export_mode: str = EXPORT_MODE_SELECTED
    merge_components: bool = True
    apply_modifiers: bool = True
    generate_simple_collision: bool = True
    export_json_manifest: bool = True
    overwrite_existing_files: bool = False

    def __post_init__(self):
        if self.export_mode not in EXPORT_MODES:
            raise UnrealExportValidationError(
                f"Unbekannter Exportmodus: {self.export_mode}"
            )
        for name in (
            "merge_components",
            "apply_modifiers",
            "generate_simple_collision",
            "export_json_manifest",
            "overwrite_existing_files",
        ):
            if not isinstance(getattr(self, name), bool):
                raise TypeError(f"Exportwert '{name}' muss boolesch sein.")
        if self.generate_simple_collision and not self.merge_components:
            raise UnrealExportValidationError(
                "Simple Collision benötigt aktiviertes Merge Components."
            )

    def resolved_export_directory(self):
        raw_path = str(self.export_directory).strip()
        if not raw_path:
            raise UnrealExportValidationError("Kein Exportordner ausgewählt.")
        return Path(raw_path).expanduser().resolve()

    def as_manifest_dict(self):
        return {
            "mode": self.export_mode,
            "merge_components": self.merge_components,
            "apply_modifiers": self.apply_modifiers,
            "generate_simple_collision": self.generate_simple_collision,
            "export_json_manifest": self.export_json_manifest,
            "overwrite_existing_files": self.overwrite_existing_files,
        }


def get_asset_export_spec(generator_id):
    """Return stable export names for a supported generator ID."""
    try:
        return ASSET_EXPORT_SPECS[str(generator_id)]
    except KeyError as exc:
        raise UnrealExportValidationError(
            f"Generator '{generator_id}' wird vom Unreal-Export nicht unterstützt."
        ) from exc


def output_paths(config, spec, use_type_subdirectory=False):
    """Resolve final output paths without creating or modifying directories."""
    base_directory = config.resolved_export_directory()
    target_directory = (
        base_directory / spec.folder_name if use_type_subdirectory else base_directory
    )
    return (
        target_directory / spec.fbx_filename,
        target_directory / spec.manifest_filename,
    )
