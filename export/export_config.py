"""Validated configuration and stable names for Unreal FBX exports."""

from dataclasses import dataclass
from collections.abc import Mapping
from pathlib import Path
from types import MappingProxyType

from ..assets.catalog import BUILTIN_ASSET_IDS
from ..assets.registry import UnknownAssetError, get_asset_registry
from ..version import ADDON_VERSION_STRING
from ..lod.model import lod_asset_name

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


ALL_LAMP_GENERATOR_IDS = BUILTIN_ASSET_IDS  # public 0.10 compatibility alias


class _RegistryExportSpecMapping(Mapping):
    """Read-only compatibility view backed by current asset registrations."""

    def __getitem__(self, asset_id):
        return get_asset_export_spec(asset_id)

    def __iter__(self):
        return iter(get_asset_registry().ids())

    def __len__(self):
        return len(get_asset_registry())


ASSET_EXPORT_SPECS = _RegistryExportSpecMapping()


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
    export_lods: bool = False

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
            "export_lods",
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
            "export_lods": self.export_lods,
        }


def get_asset_export_spec(generator_id):
    """Adapt a registered asset's local export behavior to the 0.10 API."""
    try:
        definition = get_asset_registry().get(str(generator_id))
    except UnknownAssetError as exc:
        raise UnrealExportValidationError(
            f"Generator '{generator_id}' wird vom Unreal-Export nicht unterstützt."
        ) from exc
    if not definition.supports("unreal_fbx_export"):
        raise UnrealExportValidationError(
            f"Generator '{generator_id}' wird vom Unreal-Export nicht unterstützt."
        )
    behavior = definition.export_behavior
    return AssetExportSpec(
        definition.asset_id,
        behavior.asset_name,
        behavior.folder_name,
        definition.display_name,
    )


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


def lod_fbx_path(config, spec, index, use_type_subdirectory=False):
    """Resolve one additional LOD FBX beside the unchanged LOD0 output."""
    base_directory = config.resolved_export_directory()
    target_directory = (
        base_directory / spec.folder_name if use_type_subdirectory else base_directory
    )
    return target_directory / f"{lod_asset_name(spec.asset_name, index)}.fbx"
