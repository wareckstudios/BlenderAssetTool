"""Public entry points for BlenderTool's hybrid LOD subsystem."""

from .model import (
    LODConfiguration,
    LODConfigurationError,
    LODLevelDefinition,
    LODQualityProfile,
    LODCleanupRules,
    LOD_STRATEGY_AUTO,
    LOD_STRATEGY_FALLBACK,
    LOD_STRATEGY_NATIVE,
    LOD_STRATEGY_SOURCE,
    default_lod_configuration,
    lod_asset_name,
    lod_component_name,
)


__all__ = (
    "LODConfiguration",
    "LODConfigurationError",
    "LODLevelDefinition",
    "LODQualityProfile",
    "LODCleanupRules",
    "LOD_STRATEGY_AUTO",
    "LOD_STRATEGY_FALLBACK",
    "LOD_STRATEGY_NATIVE",
    "LOD_STRATEGY_SOURCE",
    "default_lod_configuration",
    "lod_asset_name",
    "lod_component_name",
)
