"""Pure-Python configuration contracts for generator-independent LODs."""

from dataclasses import dataclass, field
import math
import re
from types import MappingProxyType


LOD_MIN_INDEX = 0
LOD_MAX_INDEX = 3
LOD_STRATEGY_SOURCE = "SOURCE"
LOD_STRATEGY_AUTO = "AUTO"
LOD_STRATEGY_NATIVE = "NATIVE"
LOD_STRATEGY_FALLBACK = "FALLBACK"
LOD_STRATEGIES = frozenset(
    {
        LOD_STRATEGY_SOURCE,
        LOD_STRATEGY_AUTO,
        LOD_STRATEGY_NATIVE,
        LOD_STRATEGY_FALLBACK,
    }
)
_PROFILE_ID_PATTERN = re.compile(r"^[a-z][a-z0-9_]*$")
_ROLE_PATTERN = re.compile(r"^[A-Z][A-Z0-9_]*$")


class LODConfigurationError(ValueError):
    """Raised before geometry changes when a LOD contract is contradictory."""


def _finite_number(value, label):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise LODConfigurationError(f"{label} must be numeric.")
    output = float(value)
    if not math.isfinite(output):
        raise LODConfigurationError(f"{label} must be finite.")
    return output


def _normalized_roles(values, label):
    roles = tuple(str(value).strip().upper() for value in values)
    if len(roles) != len(set(roles)):
        raise LODConfigurationError(f"{label} contains duplicate component roles.")
    invalid = tuple(role for role in roles if not _ROLE_PATTERN.fullmatch(role))
    if invalid:
        raise LODConfigurationError(f"{label} contains invalid roles: {invalid}.")
    return roles


@dataclass(frozen=True)
class LODQualityProfile:
    """Central geometric tolerances used by every asset family."""

    identifier: str
    max_silhouette_deviation: float
    max_bounds_deviation: float
    max_pivot_deviation_m: float = 1e-6
    max_transform_deviation: float = 1e-6
    budget_tolerance: float = 0.08
    maximum_degenerate_faces: int = 0
    require_manifold: bool = False

    def __post_init__(self):
        if not _PROFILE_ID_PATTERN.fullmatch(str(self.identifier)):
            raise LODConfigurationError(
                f"Invalid LOD quality profile identifier: {self.identifier!r}."
            )
        for name in (
            "max_silhouette_deviation",
            "max_bounds_deviation",
            "budget_tolerance",
        ):
            value = _finite_number(getattr(self, name), name)
            if not 0.0 <= value <= 1.0:
                raise LODConfigurationError(f"{name} must be between 0 and 1.")
            object.__setattr__(self, name, value)
        for name in ("max_pivot_deviation_m", "max_transform_deviation"):
            value = _finite_number(getattr(self, name), name)
            if value < 0.0:
                raise LODConfigurationError(f"{name} cannot be negative.")
            object.__setattr__(self, name, value)
        if (
            isinstance(self.maximum_degenerate_faces, bool)
            or not isinstance(self.maximum_degenerate_faces, int)
            or self.maximum_degenerate_faces < 0
        ):
            raise LODConfigurationError(
                "maximum_degenerate_faces must be a non-negative integer."
            )
        if not isinstance(self.require_manifold, bool):
            raise LODConfigurationError("require_manifold must be boolean.")

    def as_manifest_dict(self):
        return {
            "identifier": self.identifier,
            "max_silhouette_deviation": self.max_silhouette_deviation,
            "max_bounds_deviation": self.max_bounds_deviation,
            "max_pivot_deviation_m": self.max_pivot_deviation_m,
            "max_transform_deviation": self.max_transform_deviation,
            "budget_tolerance": self.budget_tolerance,
            "maximum_degenerate_faces": self.maximum_degenerate_faces,
            "require_manifold": self.require_manifold,
        }


@dataclass(frozen=True)
class LODCleanupRules:
    """Deterministic cleanup and semantic-protection policy."""

    merge_distance_m: float = 1e-7
    degenerate_area_m2: float = 1e-12
    preserve_material_boundaries: bool = True
    remove_loose_geometry: bool = True
    minimum_component_triangles: int = 24

    def __post_init__(self):
        for name in ("merge_distance_m", "degenerate_area_m2"):
            value = _finite_number(getattr(self, name), name)
            if value < 0.0:
                raise LODConfigurationError(f"{name} cannot be negative.")
            object.__setattr__(self, name, value)
        for name in ("preserve_material_boundaries", "remove_loose_geometry"):
            if not isinstance(getattr(self, name), bool):
                raise LODConfigurationError(f"{name} must be boolean.")
        if (
            isinstance(self.minimum_component_triangles, bool)
            or not isinstance(self.minimum_component_triangles, int)
            or self.minimum_component_triangles < 0
        ):
            raise LODConfigurationError(
                "minimum_component_triangles must be a non-negative integer."
            )

    def as_manifest_dict(self):
        return {
            "merge_distance_m": self.merge_distance_m,
            "degenerate_area_m2": self.degenerate_area_m2,
            "preserve_material_boundaries": self.preserve_material_boundaries,
            "remove_loose_geometry": self.remove_loose_geometry,
            "minimum_component_triangles": self.minimum_component_triangles,
        }


@dataclass(frozen=True)
class LODLevelDefinition:
    """One centrally named LOD stage, independent of any generator class."""

    index: int
    name: str
    enabled: bool
    strategy: str
    target_ratio: float | None
    quality_profile: LODQualityProfile
    cleanup: LODCleanupRules = field(default_factory=LODCleanupRules)
    target_triangles: int | None = None
    protected_roles: tuple = ()
    allowed_roles: tuple = ()
    export: bool = True
    fallback_on_native_failure: bool = True

    def __post_init__(self):
        if isinstance(self.index, bool) or not isinstance(self.index, int):
            raise LODConfigurationError("LOD index must be an integer.")
        if not LOD_MIN_INDEX <= self.index <= LOD_MAX_INDEX:
            raise LODConfigurationError(
                f"LOD index must be between {LOD_MIN_INDEX} and {LOD_MAX_INDEX}."
            )
        expected_name = f"LOD{self.index}"
        if self.name != expected_name:
            raise LODConfigurationError(
                f"LOD {self.index} must use central name {expected_name!r}."
            )
        if not isinstance(self.enabled, bool) or not isinstance(self.export, bool):
            raise LODConfigurationError("LOD enabled/export flags must be boolean.")
        strategy = str(self.strategy).upper()
        if strategy not in LOD_STRATEGIES:
            raise LODConfigurationError(f"Unknown LOD strategy: {self.strategy!r}.")
        object.__setattr__(self, "strategy", strategy)
        if not isinstance(self.quality_profile, LODQualityProfile):
            raise LODConfigurationError("quality_profile must be LODQualityProfile.")
        if not isinstance(self.cleanup, LODCleanupRules):
            raise LODConfigurationError("cleanup must be LODCleanupRules.")
        if not isinstance(self.fallback_on_native_failure, bool):
            raise LODConfigurationError(
                "fallback_on_native_failure must be boolean."
            )

        ratio = self.target_ratio
        if ratio is not None:
            ratio = _finite_number(ratio, "target_ratio")
            if not 0.0 < ratio <= 1.0:
                raise LODConfigurationError(
                    "target_ratio must be greater than 0 and at most 1."
                )
            object.__setattr__(self, "target_ratio", ratio)
        if self.target_triangles is not None and (
            isinstance(self.target_triangles, bool)
            or not isinstance(self.target_triangles, int)
            or self.target_triangles <= 0
        ):
            raise LODConfigurationError("target_triangles must be a positive integer.")

        protected = _normalized_roles(self.protected_roles, "protected_roles")
        allowed = _normalized_roles(self.allowed_roles, "allowed_roles")
        overlap = sorted(set(protected).intersection(allowed))
        if overlap:
            raise LODConfigurationError(
                f"Roles cannot be both protected and allowed: {overlap}."
            )
        object.__setattr__(self, "protected_roles", protected)
        object.__setattr__(self, "allowed_roles", allowed)

        if self.index == 0:
            if not self.enabled or self.strategy != LOD_STRATEGY_SOURCE:
                raise LODConfigurationError("LOD0 must be enabled and use SOURCE.")
            if self.target_ratio != 1.0 or self.target_triangles is not None:
                raise LODConfigurationError(
                    "LOD0 must keep target_ratio 1.0 and no triangle budget."
                )
        else:
            if self.strategy == LOD_STRATEGY_SOURCE:
                raise LODConfigurationError("Only LOD0 may use SOURCE geometry.")
            if self.target_ratio is None and self.target_triangles is None:
                raise LODConfigurationError(
                    f"{self.name} needs a target ratio and/or triangle budget."
                )
            if self.target_ratio == 1.0 and self.target_triangles is None:
                raise LODConfigurationError(
                    f"{self.name} must request an actual reduction."
                )

    def triangle_budget(self, source_triangles):
        if isinstance(source_triangles, bool) or int(source_triangles) <= 0:
            raise LODConfigurationError("source_triangles must be positive.")
        candidates = []
        if self.target_ratio is not None:
            candidates.append(max(1, int(math.floor(source_triangles * self.target_ratio))))
        if self.target_triangles is not None:
            candidates.append(self.target_triangles)
        return min(candidates) if candidates else int(source_triangles)

    def as_manifest_dict(self):
        return {
            "index": self.index,
            "name": self.name,
            "enabled": self.enabled,
            "strategy": self.strategy,
            "target_ratio": self.target_ratio,
            "target_triangles": self.target_triangles,
            "quality_profile": self.quality_profile.as_manifest_dict(),
            "cleanup": self.cleanup.as_manifest_dict(),
            "protected_roles": list(self.protected_roles),
            "allowed_roles": list(self.allowed_roles),
            "export": self.export,
            "fallback_on_native_failure": self.fallback_on_native_failure,
        }


@dataclass(frozen=True)
class LODConfiguration:
    """Validated ordered configuration shared by generation, UI and export."""

    enabled: bool
    levels: tuple

    def __post_init__(self):
        if not isinstance(self.enabled, bool):
            raise LODConfigurationError("LOD configuration enabled flag must be boolean.")
        levels = tuple(self.levels)
        if not levels or any(not isinstance(level, LODLevelDefinition) for level in levels):
            raise LODConfigurationError(
                "LOD configuration needs LODLevelDefinition entries."
            )
        indices = tuple(level.index for level in levels)
        if indices != tuple(sorted(indices)) or len(indices) != len(set(indices)):
            raise LODConfigurationError("LOD levels must have unique ascending indices.")
        if indices[0] != 0:
            raise LODConfigurationError("LOD configuration must contain LOD0.")
        if self.enabled and not any(level.enabled for level in levels if level.index > 0):
            raise LODConfigurationError(
                "Enabled LOD configuration needs at least one additional active level."
            )
        object.__setattr__(self, "levels", levels)

    @property
    def active_levels(self):
        return tuple(level for level in self.levels if level.enabled)

    @property
    def generated_levels(self):
        return tuple(level for level in self.active_levels if level.index > 0)

    def level(self, index):
        for level in self.levels:
            if level.index == index:
                return level
        raise LODConfigurationError(f"LOD{index} is not configured.")

    def as_manifest_dict(self):
        return {
            "enabled": self.enabled,
            "levels": [level.as_manifest_dict() for level in self.levels],
        }


QUALITY_PROFILES = MappingProxyType(
    {
        "silhouette": LODQualityProfile(
            "silhouette",
            max_silhouette_deviation=0.025,
            max_bounds_deviation=0.012,
            budget_tolerance=0.12,
        ),
        "balanced": LODQualityProfile(
            "balanced",
            max_silhouette_deviation=0.045,
            max_bounds_deviation=0.020,
            budget_tolerance=0.10,
        ),
        "aggressive": LODQualityProfile(
            "aggressive",
            max_silhouette_deviation=0.080,
            max_bounds_deviation=0.035,
            budget_tolerance=0.15,
        ),
    }
)

_PROFILE_RATIOS = MappingProxyType(
    {
        "silhouette": (0.78, 0.58, 0.38),
        "balanced": (0.68, 0.45, 0.25),
        "aggressive": (0.58, 0.34, 0.16),
    }
)


def default_lod_configuration(
    profile_identifier="balanced",
    *,
    enabled=True,
    enabled_indices=(1, 2, 3),
    strategies=None,
    protected_roles=(),
):
    """Build the central LOD0..LOD3 policy with profile-specific targets."""
    try:
        profile = QUALITY_PROFILES[str(profile_identifier)]
        ratios = _PROFILE_RATIOS[str(profile_identifier)]
    except KeyError as exc:
        raise LODConfigurationError(
            f"Unknown LOD profile: {profile_identifier!r}."
        ) from exc
    enabled_set = {int(index) for index in enabled_indices}
    invalid = sorted(enabled_set - {1, 2, 3})
    if invalid:
        raise LODConfigurationError(f"Unsupported enabled LOD indices: {invalid}.")
    strategy_map = dict(strategies or {})
    levels = [
        LODLevelDefinition(
            0,
            "LOD0",
            True,
            LOD_STRATEGY_SOURCE,
            1.0,
            profile,
            export=True,
        )
    ]
    for index, ratio in enumerate(ratios, start=1):
        levels.append(
            LODLevelDefinition(
                index,
                f"LOD{index}",
                index in enabled_set,
                strategy_map.get(index, LOD_STRATEGY_AUTO),
                ratio,
                profile,
                protected_roles=tuple(protected_roles),
                export=index in enabled_set,
            )
        )
    return LODConfiguration(bool(enabled), tuple(levels))


def resolve_lod_strategy(level, native_indices):
    """Return requested/used strategy and whether AUTO performed a fallback."""
    if not isinstance(level, LODLevelDefinition) or level.index == 0:
        raise LODConfigurationError("Strategy resolution requires LOD1 or higher.")
    native = level.index in {int(index) for index in native_indices}
    if level.strategy == LOD_STRATEGY_AUTO:
        return (LOD_STRATEGY_NATIVE if native else LOD_STRATEGY_FALLBACK), not native
    if level.strategy == LOD_STRATEGY_NATIVE and not native:
        if level.fallback_on_native_failure:
            return LOD_STRATEGY_FALLBACK, True
        raise LODConfigurationError(
            f"{level.name} requests NATIVE but the generator has no matching hook."
        )
    return level.strategy, False


def lod_asset_name(base_asset_name, index):
    """Return the single Unreal-compatible asset and FBX stem for a LOD."""
    if isinstance(index, bool) or not isinstance(index, int):
        raise LODConfigurationError("LOD index must be an integer.")
    if not LOD_MIN_INDEX <= index <= LOD_MAX_INDEX:
        raise LODConfigurationError(f"Unsupported LOD index: {index}.")
    name = str(base_asset_name)
    if not name.startswith("SM_"):
        raise LODConfigurationError("LOD asset names must start with 'SM_'.")
    return name if index == 0 else f"{name}_LOD{index}"


def lod_component_name(base_component_name, index):
    """Return a deterministic component name without Blender suffix chains."""
    if index == 0:
        return str(base_component_name)
    if not 1 <= int(index) <= LOD_MAX_INDEX:
        raise LODConfigurationError(f"Unsupported component LOD index: {index}.")
    base = re.sub(r"_LOD[1-3]$", "", str(base_component_name))
    return f"{base}_LOD{int(index)}"
