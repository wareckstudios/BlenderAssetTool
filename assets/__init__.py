"""Public entry points for BlenderTool's generic asset framework."""

from .model import (
    AssetDefinition,
    AssetDefinitionError,
    AssetUIMetadata,
    CollisionStrategy,
    ExportBehavior,
    MergeStrategy,
    ParameterDefinition,
    UIGroupDefinition,
    VariantDefinition,
)
from .registry import (
    ASSET_REGISTRY,
    AssetRegistry,
    AssetRegistryError,
    DuplicateAssetRegistrationError,
    UnknownAssetError,
    get_asset_registry,
)


def bootstrap_builtin_assets():
    """Atomically (re)populate the registry for add-on activation/reload."""
    from .builtin_assets import build_builtin_asset_definitions

    return ASSET_REGISTRY.replace_all(build_builtin_asset_definitions())


def clear_asset_registry():
    """Clear registrations during add-on deactivation without touching scenes."""
    ASSET_REGISTRY.clear()


__all__ = (
    "ASSET_REGISTRY",
    "AssetDefinition",
    "AssetDefinitionError",
    "AssetRegistry",
    "AssetRegistryError",
    "AssetUIMetadata",
    "CollisionStrategy",
    "DuplicateAssetRegistrationError",
    "ExportBehavior",
    "MergeStrategy",
    "ParameterDefinition",
    "UIGroupDefinition",
    "UnknownAssetError",
    "VariantDefinition",
    "bootstrap_builtin_assets",
    "clear_asset_registry",
    "get_asset_registry",
)
