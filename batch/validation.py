"""Pure planning and validation for versioned BlenderTool batch documents."""

import math
from pathlib import Path
import re

from ..assets.model import AssetDefinitionError
from ..assets.registry import UnknownAssetError, get_asset_registry
from ..lod.model import QUALITY_PROFILES
from ..styles.style_config import DEFAULT_STYLE_PRESET
from .model import (
    BATCH_SCHEMA_VERSION,
    FAILURE_POLICY_ATOMIC,
    OVERWRITE_ERROR,
    OVERWRITE_REPLACE,
    REPRESENTATION_COMPONENTS,
    REPRESENTATION_MERGED,
    BatchIssue,
    BatchPlan,
    BatchValidationError,
    ExportPlan,
    InstancePlan,
    LODPlan,
    TransformPlan,
)
from .reporting import canonical_sha256


_BATCH_FIELDS = frozenset(
    {"schema_version", "batch_id", "failure_policy", "defaults", "export", "instances"}
)
_BATCH_REQUIRED = frozenset(
    {"schema_version", "batch_id", "failure_policy", "export", "instances"}
)
_DEFAULT_FIELDS = frozenset({"preset", "lod"})
_EXPORT_FIELDS = frozenset(
    {"representation", "include_collision", "overwrite_policy"}
)
_INSTANCE_FIELDS = frozenset(
    {"instance_id", "asset_id", "variant", "preset", "parameters", "transform", "lod"}
)
_INSTANCE_REQUIRED = frozenset(
    {"instance_id", "asset_id", "parameters", "transform"}
)
_TRANSFORM_FIELDS = frozenset({"location", "rotation_degrees", "scale"})
_LOD_FIELDS = frozenset({"enabled", "profile", "levels"})
_SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,39}$")
_WINDOWS_RESERVED = frozenset(
    {
        "CON",
        "PRN",
        "AUX",
        "NUL",
        *(f"COM{index}" for index in range(1, 10)),
        *(f"LPT{index}" for index in range(1, 10)),
    }
)
_RESERVED_INSTANCE_IDS = frozenset({"assets", "batch_manifest", "batch_report"})


def _issue(issues, code, message, *, instance_id=None, details=None):
    issues.append(
        BatchIssue(
            code,
            message,
            instance_id=instance_id,
            details=dict(details or {}),
        )
    )


def _unknown_fields(value, allowed, issues, *, scope, instance_id=None):
    if not isinstance(value, dict):
        return
    unknown = sorted(set(value) - set(allowed))
    if unknown:
        _issue(
            issues,
            "UNKNOWN_FIELD",
            f"{scope} contains unsupported fields: {unknown}.",
            instance_id=instance_id,
            details={"fields": unknown, "scope": scope},
        )


def _missing_fields(value, required, issues, *, scope, instance_id=None):
    if not isinstance(value, dict):
        return
    missing = sorted(set(required) - set(value))
    if missing:
        _issue(
            issues,
            "REQUIRED_FIELD_MISSING",
            f"{scope} is missing required fields: {missing}.",
            instance_id=instance_id,
            details={"fields": missing, "scope": scope},
        )


def _valid_identifier(value, label, issues, *, instance_id=None, reserved=()):
    if not isinstance(value, str):
        _issue(
            issues,
            "ID_TYPE_INVALID",
            f"{label} must be a string.",
            instance_id=instance_id,
        )
        return False
    if not _SAFE_ID.fullmatch(value):
        _issue(
            issues,
            "ID_UNSAFE",
            f"{label} must contain only letters, digits, '_' or '-' and may not "
            "contain path separators or relative path segments.",
            instance_id=instance_id,
            details={"value": value},
        )
        return False
    if value.upper() in _WINDOWS_RESERVED or value.casefold() in {
        item.casefold() for item in reserved
    }:
        _issue(
            issues,
            "ID_RESERVED",
            f"{label} uses a reserved Windows or batch output name.",
            instance_id=instance_id,
            details={"value": value},
        )
        return False
    return True


def _finite_vector(value, label, issues, *, instance_id, positive=False):
    if not isinstance(value, list) or len(value) != 3:
        _issue(
            issues,
            "TRANSFORM_INVALID",
            f"Transform {label} must be an array of exactly three numbers.",
            instance_id=instance_id,
        )
        return None
    output = []
    for component in value:
        if isinstance(component, bool) or not isinstance(component, (int, float)):
            _issue(
                issues,
                "TRANSFORM_INVALID",
                f"Transform {label} must contain only finite numbers.",
                instance_id=instance_id,
            )
            return None
        number = float(component)
        if not math.isfinite(number) or (positive and number <= 0.0):
            requirement = "finite positive numbers" if positive else "finite numbers"
            _issue(
                issues,
                "TRANSFORM_INVALID",
                f"Transform {label} must contain only {requirement}.",
                instance_id=instance_id,
            )
            return None
        output.append(number)
    return tuple(output)


def _transform(value, issues, *, instance_id):
    if not isinstance(value, dict):
        _issue(
            issues,
            "TRANSFORM_TYPE_INVALID",
            "transform must be a JSON object.",
            instance_id=instance_id,
        )
        return None
    _unknown_fields(
        value,
        _TRANSFORM_FIELDS,
        issues,
        scope="transform",
        instance_id=instance_id,
    )
    _missing_fields(
        value,
        _TRANSFORM_FIELDS,
        issues,
        scope="transform",
        instance_id=instance_id,
    )
    location = _finite_vector(
        value.get("location"), "location", issues, instance_id=instance_id
    )
    rotation = _finite_vector(
        value.get("rotation_degrees"),
        "rotation_degrees",
        issues,
        instance_id=instance_id,
    )
    scale = _finite_vector(
        value.get("scale"),
        "scale",
        issues,
        instance_id=instance_id,
        positive=True,
    )
    if None in (location, rotation, scale):
        return None
    return TransformPlan(location, rotation, scale)


def _lod(value, default_value, definition, issues, *, instance_id):
    merged = dict(default_value or {}) if isinstance(default_value, dict) else {}
    if value is not None:
        if not isinstance(value, dict):
            _issue(
                issues,
                "LOD_TYPE_INVALID",
                "lod must be a JSON object.",
                instance_id=instance_id,
            )
            return None
        merged.update(value)
    _unknown_fields(merged, _LOD_FIELDS, issues, scope="lod", instance_id=instance_id)
    enabled = merged.get("enabled", False)
    if not isinstance(enabled, bool):
        _issue(
            issues,
            "LOD_ENABLED_TYPE_INVALID",
            "lod.enabled must be boolean.",
            instance_id=instance_id,
        )
        return None
    profile = merged.get("profile", "balanced")
    if not isinstance(profile, str) or profile not in QUALITY_PROFILES:
        _issue(
            issues,
            "LOD_PROFILE_INVALID",
            f"lod.profile must be one of {sorted(QUALITY_PROFILES)}.",
            instance_id=instance_id,
        )
        return None
    raw_levels = merged.get("levels", [1] if enabled else [])
    if (
        not isinstance(raw_levels, list)
        or any(isinstance(index, bool) or not isinstance(index, int) for index in raw_levels)
        or len(raw_levels) != len(set(raw_levels))
        or any(index not in {1, 2, 3} for index in raw_levels)
    ):
        _issue(
            issues,
            "LOD_LEVELS_INVALID",
            "lod.levels must contain unique integer identifiers from 1 through 3.",
            instance_id=instance_id,
        )
        return None
    if enabled and not raw_levels:
        _issue(
            issues,
            "LOD_LEVELS_EMPTY",
            "Enabled LOD generation needs at least one level.",
            instance_id=instance_id,
        )
        return None
    if enabled and not definition.supports("lod"):
        _issue(
            issues,
            "LOD_CAPABILITY_MISSING",
            f"Asset '{definition.asset_id}' does not support the lod capability.",
            instance_id=instance_id,
        )
        return None
    return LODPlan(enabled, profile, tuple(sorted(raw_levels)))


def _export(value, issues):
    if not isinstance(value, dict):
        _issue(issues, "EXPORT_TYPE_INVALID", "export must be a JSON object.")
        return None
    _unknown_fields(value, _EXPORT_FIELDS, issues, scope="export")
    _missing_fields(value, _EXPORT_FIELDS, issues, scope="export")
    representation = value.get("representation")
    collision = value.get("include_collision")
    overwrite = value.get("overwrite_policy")
    if representation not in {REPRESENTATION_COMPONENTS, REPRESENTATION_MERGED}:
        _issue(
            issues,
            "EXPORT_REPRESENTATION_INVALID",
            "export.representation must be COMPONENTS or MERGED.",
        )
    if not isinstance(collision, bool):
        _issue(
            issues,
            "EXPORT_COLLISION_TYPE_INVALID",
            "export.include_collision must be boolean.",
        )
    if overwrite not in {OVERWRITE_ERROR, OVERWRITE_REPLACE}:
        _issue(
            issues,
            "OVERWRITE_POLICY_INVALID",
            "export.overwrite_policy must be ERROR or REPLACE.",
        )
    if representation == REPRESENTATION_COMPONENTS and collision is True:
        _issue(
            issues,
            "EXPORT_COLLISION_REQUIRES_MERGED",
            "Simple UCX Collision requires the MERGED representation.",
        )
    if any(
        issue.code.startswith("EXPORT_") or issue.code == "OVERWRITE_POLICY_INVALID"
        for issue in issues
    ):
        return None
    return ExportPlan(representation, collision, overwrite)


def _instance_paths(instance_id, lod):
    prefix = f"assets/{instance_id}/{instance_id}"
    paths = [f"{prefix}.fbx", f"{prefix}.json"]
    if lod.enabled:
        paths.extend(f"{prefix}_LOD{index}.fbx" for index in lod.levels)
    return tuple(paths)


def _parameter_precheck(definition, overrides, variant, issues, *, instance_id):
    if not isinstance(overrides, dict):
        _issue(
            issues,
            "PARAMETERS_TYPE_INVALID",
            "parameters must be a JSON object.",
            instance_id=instance_id,
        )
        return None
    definitions = {parameter.name: parameter for parameter in definition.parameters}
    unknown = sorted(set(overrides) - set(definitions))
    if unknown:
        _issue(
            issues,
            "PARAMETER_UNKNOWN",
            f"Unknown parameters for '{definition.asset_id}': {unknown}.",
            instance_id=instance_id,
            details={"parameters": unknown},
        )
        return None
    unavailable = sorted(
        name
        for name in overrides
        if not definitions[name].is_visible_for_variant(variant)
    )
    if unavailable:
        _issue(
            issues,
            "PARAMETER_NOT_AVAILABLE",
            f"Parameters are not available for variant '{variant}': {unavailable}.",
            instance_id=instance_id,
            details={"parameters": unavailable},
        )
        return None
    try:
        return definition.validate_batch_parameters(overrides, variant)
    except TypeError as exc:
        code, message = "PARAMETER_TYPE_INVALID", str(exc)
    except (ValueError, AssetDefinitionError) as exc:
        code, message = "PARAMETER_VALUE_INVALID", str(exc)
    except Exception as exc:
        code, message = "PARAMETER_VALIDATION_FAILED", str(exc)
    _issue(issues, code, message, instance_id=instance_id)
    return None


def validate_document(document, output_root):
    """Return a reusable plan without creating Blender data or writing files."""
    issues = []
    instance_records = []
    if not isinstance(document, dict):
        raise BatchValidationError(
            (BatchIssue("BATCH_TYPE_INVALID", "The batch document must be a JSON object."),)
        )
    _unknown_fields(document, _BATCH_FIELDS, issues, scope="batch")
    _missing_fields(document, _BATCH_REQUIRED, issues, scope="batch")

    schema_version = document.get("schema_version")
    if isinstance(schema_version, bool) or schema_version != BATCH_SCHEMA_VERSION:
        _issue(
            issues,
            "SCHEMA_VERSION_UNSUPPORTED",
            f"schema_version must be {BATCH_SCHEMA_VERSION}.",
        )
    batch_id = document.get("batch_id")
    _valid_identifier(batch_id, "batch_id", issues)
    failure_policy = document.get("failure_policy")
    if failure_policy != FAILURE_POLICY_ATOMIC:
        _issue(
            issues,
            "FAILURE_POLICY_UNSUPPORTED",
            "failure_policy must be 'atomic'.",
        )

    defaults = document.get("defaults", {})
    if not isinstance(defaults, dict):
        _issue(issues, "DEFAULTS_TYPE_INVALID", "defaults must be a JSON object.")
        defaults = {}
    _unknown_fields(defaults, _DEFAULT_FIELDS, issues, scope="defaults")
    default_preset = defaults.get("preset", DEFAULT_STYLE_PRESET)
    default_lod = defaults.get("lod", {})
    export_plan = _export(document.get("export"), issues)

    raw_instances = document.get("instances")
    if not isinstance(raw_instances, list):
        _issue(issues, "INSTANCES_TYPE_INVALID", "instances must be a JSON array.")
        raw_instances = []
    elif not raw_instances:
        _issue(issues, "INSTANCES_EMPTY", "instances must contain at least one entry.")

    registry = get_asset_registry()
    plans = []
    seen_ids = {}
    for index, raw_instance in enumerate(raw_instances):
        local_issues = []
        provisional_id = (
            raw_instance.get("instance_id")
            if isinstance(raw_instance, dict)
            and isinstance(raw_instance.get("instance_id"), str)
            else f"index:{index}"
        )
        asset_id = raw_instance.get("asset_id") if isinstance(raw_instance, dict) else None
        if not isinstance(raw_instance, dict):
            _issue(
                local_issues,
                "INSTANCE_TYPE_INVALID",
                f"instances[{index}] must be a JSON object.",
                instance_id=provisional_id,
            )
            instance_records.append(
                {"instance_id": provisional_id, "asset_id": asset_id, "state": "INVALID"}
            )
            issues.extend(local_issues)
            continue
        _unknown_fields(
            raw_instance,
            _INSTANCE_FIELDS,
            local_issues,
            scope=f"instances[{index}]",
            instance_id=provisional_id,
        )
        _missing_fields(
            raw_instance,
            _INSTANCE_REQUIRED,
            local_issues,
            scope=f"instances[{index}]",
            instance_id=provisional_id,
        )
        instance_id = raw_instance.get("instance_id")
        id_valid = _valid_identifier(
            instance_id,
            "instance_id",
            local_issues,
            instance_id=provisional_id,
            reserved=_RESERVED_INSTANCE_IDS,
        )
        if id_valid:
            folded = instance_id.casefold()
            if folded in seen_ids:
                _issue(
                    local_issues,
                    "INSTANCE_ID_DUPLICATE",
                    "instance_id values must be unique even when case is ignored.",
                    instance_id=instance_id,
                    details={"conflicts_with": seen_ids[folded]},
                )
            else:
                seen_ids[folded] = instance_id

        definition = None
        if not isinstance(asset_id, str):
            _issue(
                local_issues,
                "ASSET_ID_TYPE_INVALID",
                "asset_id must be a string.",
                instance_id=provisional_id,
            )
        else:
            try:
                definition = registry.get(asset_id)
            except UnknownAssetError:
                _issue(
                    local_issues,
                    "ASSET_UNKNOWN",
                    f"Unknown asset_id '{asset_id}'.",
                    instance_id=provisional_id,
                )
        if definition is not None and not definition.supports("batch_generation"):
            _issue(
                local_issues,
                "BATCH_CAPABILITY_MISSING",
                f"Asset '{asset_id}' does not support batch_generation.",
                instance_id=provisional_id,
            )
        if definition is not None and not definition.supports("unreal_fbx_export"):
            _issue(
                local_issues,
                "EXPORT_CAPABILITY_MISSING",
                f"Asset '{asset_id}' does not support Unreal FBX export.",
                instance_id=provisional_id,
            )

        variant = raw_instance.get("variant")
        if definition is not None:
            variant = variant if variant is not None else definition.default_variant
            try:
                if not isinstance(variant, str):
                    raise AssetDefinitionError("variant must be a string.")
                definition.variant(variant)
            except AssetDefinitionError as exc:
                _issue(
                    local_issues,
                    "VARIANT_INVALID",
                    str(exc),
                    instance_id=provisional_id,
                )

        preset = raw_instance.get("preset", default_preset)
        if definition is not None and (
            not isinstance(preset, str)
            or preset not in definition.supported_style_presets
        ):
            _issue(
                local_issues,
                "PRESET_INVALID",
                f"Preset must be one of {list(definition.supported_style_presets)}.",
                instance_id=provisional_id,
            )

        parameters = None
        transform = None
        lod = None
        if definition is not None and isinstance(variant, str):
            parameters = _parameter_precheck(
                definition,
                raw_instance.get("parameters"),
                variant,
                local_issues,
                instance_id=provisional_id,
            )
            lod = _lod(
                raw_instance.get("lod"),
                default_lod,
                definition,
                local_issues,
                instance_id=provisional_id,
            )
        transform = _transform(
            raw_instance.get("transform"),
            local_issues,
            instance_id=provisional_id,
        )

        state = "INVALID" if local_issues else "VALID"
        instance_records.append(
            {"instance_id": provisional_id, "asset_id": asset_id, "state": state}
        )
        issues.extend(local_issues)
        if not local_issues:
            paths = _instance_paths(instance_id, lod)
            plans.append(
                InstancePlan(
                    instance_id,
                    asset_id,
                    variant,
                    preset,
                    parameters,
                    transform,
                    lod,
                    paths,
                )
            )

    all_paths = ["batch_manifest.json", "batch_report.json"]
    for instance in plans:
        all_paths.extend(instance.relative_output_paths)
    folded_paths = {}
    for path in all_paths:
        folded = path.casefold()
        if folded in folded_paths:
            _issue(
                issues,
                "OUTPUT_PATH_COLLISION",
                f"Planned output paths collide: '{folded_paths[folded]}' and '{path}'.",
            )
        else:
            folded_paths[folded] = path

    try:
        root = Path(output_root).expanduser().resolve()
    except (OSError, RuntimeError, TypeError, ValueError) as exc:
        _issue(issues, "OUTPUT_ROOT_INVALID", f"Invalid output root: {exc}")
        root = Path.cwd().resolve()
    final_directory = root / str(batch_id or "invalid_batch")
    if export_plan is not None and export_plan.overwrite_policy == OVERWRITE_ERROR:
        if final_directory.exists():
            _issue(
                issues,
                "OUTPUT_EXISTS",
                f"Batch output already exists: {final_directory}",
                details={"path": str(final_directory)},
            )
    if root.exists() and not root.is_dir():
        _issue(
            issues,
            "OUTPUT_ROOT_NOT_DIRECTORY",
            f"Output root is not a directory: {root}",
        )

    if issues:
        raise BatchValidationError(
            issues,
            batch_id=batch_id if isinstance(batch_id, str) else None,
            instance_records=instance_records,
        )
    return BatchPlan(
        schema_version,
        batch_id,
        failure_policy,
        export_plan,
        tuple(plans),
        root,
        final_directory,
        canonical_sha256(document),
        dict(document),
        tuple(all_paths),
    )
