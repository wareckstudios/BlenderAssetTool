"""Shared validation and atomic generation service for every batch caller."""

from dataclasses import asdict
import math
from pathlib import Path
import time
import uuid

import bpy

from ..assets.metadata import COMPONENT_ROLE_PROPERTY
from ..assets.registry import get_asset_registry
from ..export.export_config import UnrealExportConfig
from ..export.fbx_exporter import export_lamp_type
from ..lod.generation import generate_lods
from ..lod.model import default_lod_configuration
from ..properties.tool_properties import apply_style_preset
from ..utils.collection_utils import remove_generated_objects
from ..version import ADDON_VERSION_STRING
from .fbx_determinism import normalize_binary_fbx
from .model import (
    BATCH_MANIFEST_SCHEMA_VERSION,
    BATCH_REPORT_SCHEMA_VERSION,
    REPRESENTATION_MERGED,
    BatchExecutionError,
    BatchServiceResult,
    BatchValidationError,
)
from .reporting import output_file_record, utc_timestamp, write_json
from .transaction import BlenderDataTransaction, FileStageTransaction
from .validation import validate_document


def _validation_failure_report(error):
    return {
        "report_schema_version": BATCH_REPORT_SCHEMA_VERSION,
        "batch_id": error.batch_id,
        "overall_status": "INVALID",
        "phase": "PREVALIDATION",
        "instances": [
            {**record, "errors": [], "warnings": []}
            for record in error.instance_records
        ],
        "global_errors": [issue.as_dict() for issue in error.issues],
        "warnings": [],
        "planned_output_files": [],
    }


def _valid_report(plan):
    return {
        "report_schema_version": BATCH_REPORT_SCHEMA_VERSION,
        "batch_id": plan.batch_id,
        "overall_status": "VALID",
        "phase": "PREVALIDATION",
        "instances": [
            {
                "instance_id": instance.instance_id,
                "asset_id": instance.asset_id,
                "state": "VALID",
                "errors": [],
                "warnings": [],
                "planned_output_files": list(instance.relative_output_paths),
            }
            for instance in plan.instances
        ],
        "global_errors": [],
        "warnings": [],
        "planned_output_files": list(plan.planned_output_paths),
        "input_sha256": plan.input_sha256,
    }


def validate_batch(document, output_root):
    """Prevalidate a complete document without mutating Blender or the filesystem."""
    try:
        plan = validate_document(document, output_root)
    except BatchValidationError as exc:
        return BatchServiceResult(2, _validation_failure_report(exc))
    return BatchServiceResult(0, _valid_report(plan), plan=plan)


def _internal_instance_id(plan, instance):
    return str(
        uuid.uuid5(
            uuid.NAMESPACE_URL,
            f"BlenderTool:{plan.input_sha256}:{instance.instance_id}",
        )
    )


def _configure_instance(context, definition, instance):
    settings = context.scene.blender_tool
    apply_style_preset(settings.style, instance.preset)
    properties = getattr(settings, definition.ui.property_group_name)
    allowed = {parameter.name for parameter in definition.parameters}
    if set(instance.parameters) != allowed:
        raise BatchExecutionError(
            "PARAMETER_PLAN_STALE",
            f"Validated parameter plan for '{instance.asset_id}' is incomplete.",
            phase="GENERATION",
            instance_id=instance.instance_id,
        )
    for name in sorted(allowed):
        setattr(properties, name, instance.parameters[name])


def _name_hierarchy(transaction, root, instance_id):
    transaction.assign_object_name(root, f"{instance_id}_ROOT")
    counters = {}
    children = sorted(
        root.children,
        key=lambda obj: (str(obj.get(COMPONENT_ROLE_PROPERTY, "COMPONENT")), obj.name),
    )
    for child in children:
        role = str(child.get(COMPONENT_ROLE_PROPERTY, "COMPONENT"))
        counters[role] = counters.get(role, 0) + 1
        transaction.assign_object_name(
            child,
            f"{instance_id}_{role}_{counters[role]:02d}",
        )


def _apply_transform(root, transform):
    root.location = transform.location
    root.rotation_mode = "XYZ"
    root.rotation_euler = tuple(math.radians(value) for value in transform.rotation_degrees)
    root.scale = transform.scale


def _state_dict(state):
    value = asdict(state)
    for name in (
        "location",
        "rotation",
        "scale",
        "material_names",
        "used_material_names",
        "bounds_min",
        "bounds_max",
    ):
        value[name] = list(value[name])
    return value


def _rename_export_files(result, instance, asset_directory):
    renamed = []
    base_target = asset_directory / f"{instance.instance_id}.fbx"
    Path(result.fbx_path).replace(base_target)
    renamed.append(base_target)
    if len(result.lod_fbx_paths) != len(instance.lod.levels):
        raise BatchExecutionError(
            "LOD_EXPORT_COUNT_MISMATCH",
            f"Expected {len(instance.lod.levels)} LOD files but exporter returned "
            f"{len(result.lod_fbx_paths)}.",
            phase="EXPORT",
            instance_id=instance.instance_id,
        )
    for index, source in zip(instance.lod.levels, result.lod_fbx_paths):
        target = asset_directory / f"{instance.instance_id}_LOD{index}.fbx"
        Path(source).replace(target)
        renamed.append(target)
    for path in renamed:
        normalize_binary_fbx(path)
    return tuple(renamed)


def _execute_instance(context, transaction, file_transaction, plan, instance):
    definition = get_asset_registry().get(instance.asset_id)
    internal_id = _internal_instance_id(plan, instance)
    asset_directory = file_transaction.stage_directory / "assets" / instance.instance_id
    asset_directory.mkdir(parents=True)
    phase = "GENERATION"
    try:
        _configure_instance(context, definition, instance)
        generator = definition.create_generator(
            variant=instance.variant,
            instance_id=internal_id,
        )
        root = generator.generate(
            context,
            variant=instance.variant,
            instance_id=internal_id,
        )
        _name_hierarchy(transaction, root, instance.instance_id)
        _apply_transform(root, instance.transform)
        context.view_layer.update()
        generator.validate(context)
        components = generator.get_exportable_components(root=root)
        if not components:
            raise BatchExecutionError(
                "ASSET_VALIDATION_FAILED",
                f"Generated asset '{instance.instance_id}' has no exportable components.",
                phase="GENERATION",
                instance_id=instance.instance_id,
            )

        lod_manifest = None
        if instance.lod.enabled:
            configuration = default_lod_configuration(
                instance.lod.profile,
                enabled=True,
                enabled_indices=instance.lod.levels,
            )
            lod_result = generate_lods(
                context,
                instance.asset_id,
                configuration,
                instance_id=internal_id,
            )
            if lod_result.status == "ERROR":
                raise BatchExecutionError(
                    "LOD_VALIDATION_FAILED",
                    f"LOD generation failed for '{instance.instance_id}'.",
                    phase="GENERATION",
                    instance_id=instance.instance_id,
                )
            lod_manifest = lod_result.as_manifest_dict()
            lod_manifest["instance_id"] = instance.instance_id

        phase = "EXPORT"
        export_config = UnrealExportConfig(
            export_directory=str(asset_directory),
            merge_components=plan.export.representation == REPRESENTATION_MERGED,
            apply_modifiers=True,
            generate_simple_collision=plan.export.include_collision,
            export_json_manifest=False,
            overwrite_existing_files=False,
            export_lods=instance.lod.enabled,
        )
        result = export_lamp_type(
            context,
            instance.asset_id,
            export_config,
            instance_id=internal_id,
        )
        if plan.export.include_collision and not result.collision_names:
            raise BatchExecutionError(
                "COLLISION_MISSING",
                f"Collision was requested but not generated for '{instance.instance_id}'.",
                phase="EXPORT",
                instance_id=instance.instance_id,
            )
        exported_files = _rename_export_files(result, instance, asset_directory)
        file_records = [
            output_file_record(path, file_transaction.stage_directory)
            for path in exported_files
        ]
        asset_contract = definition.build_manifest_data(instance.parameters)
        if asset_contract:
            asset_contract = dict(asset_contract)
            asset_contract.update(
                {
                    "asset_instance": {
                        "instance_id": instance.instance_id,
                        "variant": instance.variant,
                    },
                    "tool_version": ADDON_VERSION_STRING,
                    "export_mode": "BATCH",
                    "export_representation": plan.export.representation,
                }
            )
        instance_manifest = {
            "instance_manifest_schema_version": 1,
            "instance_id": instance.instance_id,
            "asset_id": instance.asset_id,
            "variant": instance.variant,
            "preset": instance.preset,
            "parameters": dict(instance.parameters),
            "transform": instance.transform.as_dict(),
            "capabilities": sorted(definition.capabilities),
            "lod": lod_manifest
            or {"enabled": False, "instance_id": instance.instance_id, "levels": []},
            "collision": {
                "requested": plan.export.include_collision,
                "generated": bool(result.collision_names),
                "objects": list(result.collision_names),
                "lod0_only": True,
            },
            "asset_metadata": dict(definition.manifest_metadata),
            "export": export_config.as_manifest_dict(),
            "dimensions_m": dict(result.dimensions_m),
            "component_names": list(result.component_names),
            "materials": list(result.material_names),
            "object_states": [_state_dict(state) for state in result.object_states],
            "lod_object_states": [
                {
                    "index": index,
                    "objects": [_state_dict(state) for state in states],
                }
                for index, states in result.lod_object_states
            ],
            "output_files": file_records,
        }
        if asset_contract:
            instance_manifest["asset_contract"] = asset_contract
        instance_manifest_path = asset_directory / f"{instance.instance_id}.json"
        write_json(instance_manifest_path, instance_manifest)
        file_records.append(
            output_file_record(instance_manifest_path, file_transaction.stage_directory)
        )
        record = {
            "instance_id": instance.instance_id,
            "asset_id": instance.asset_id,
            "variant": instance.variant,
            "preset": instance.preset,
            "parameters": dict(instance.parameters),
            "transform": instance.transform.as_dict(),
            "capabilities": sorted(definition.capabilities),
            "lod_levels": list(instance.lod.levels) if instance.lod.enabled else [],
            "collision_generated": bool(result.collision_names),
            "outputs": file_records,
            "asset_metadata": dict(definition.manifest_metadata),
            "export_metadata": {
                "representation": plan.export.representation,
                "include_collision": plan.export.include_collision,
                "dimensions_m": dict(result.dimensions_m),
                "components": list(result.component_names),
                "materials": list(result.material_names),
            },
        }
        if asset_contract:
            record["asset_contract"] = asset_contract
        return record
    except BatchExecutionError:
        raise
    except Exception as exc:
        raise BatchExecutionError(
            "INSTANCE_EXECUTION_FAILED",
            f"Instance '{instance.instance_id}' failed: {type(exc).__name__}: {exc}",
            phase=phase,
            instance_id=instance.instance_id,
        ) from exc
    finally:
        remove_generated_objects(instance.asset_id, internal_id)


def _run_failure_report(plan, records, failure, started_at, elapsed_seconds):
    failed_id = failure.issue.instance_id
    seen_failed = False
    output = []
    for record in records:
        state = record["state"]
        errors = list(record.get("errors", []))
        if record["instance_id"] == failed_id:
            state = "FAILED"
            errors.append(failure.issue.as_dict())
            seen_failed = True
        elif not seen_failed and state == "SUCCESS":
            state = "ROLLED_BACK"
        elif seen_failed or state == "PENDING":
            state = "SKIPPED"
        output.append({**record, "state": state, "errors": errors})
    if failed_id is None:
        output = [{**record, "state": "ROLLED_BACK"} for record in records]
    return {
        "report_schema_version": BATCH_REPORT_SCHEMA_VERSION,
        "batch_id": plan.batch_id,
        "overall_status": "FAILED",
        "phase": failure.phase,
        "started_at": started_at,
        "finished_at": utc_timestamp(),
        "duration_seconds": round(elapsed_seconds, 6),
        "instances": output,
        "global_errors": [failure.issue.as_dict()] if failed_id is None else [],
        "warnings": [],
        "planned_output_files": list(plan.planned_output_paths),
        "input_sha256": plan.input_sha256,
    }


def run_batch(document, output_root, *, context=None):
    """Execute one fully prevalidated batch with atomic scene and file rollback."""
    validation = validate_batch(document, output_root)
    if validation.exit_code:
        return validation
    plan = validation.plan
    started_at = utc_timestamp()
    started_clock = time.monotonic()
    records = [
        {
            "instance_id": instance.instance_id,
            "asset_id": instance.asset_id,
            "state": "PENDING",
            "errors": [],
            "warnings": [],
            "planned_output_files": list(instance.relative_output_paths),
        }
        for instance in plan.instances
    ]
    manifest_instances = []
    try:
        with FileStageTransaction(plan) as files:
            with BlenderDataTransaction(plan.batch_id) as blender_data:
                with blender_data.context() as batch_context:
                    for index, instance in enumerate(plan.instances):
                        manifest_entry = _execute_instance(
                            batch_context,
                            blender_data,
                            files,
                            plan,
                            instance,
                        )
                        manifest_instances.append(manifest_entry)
                        records[index]["state"] = "SUCCESS"
                        records[index]["output_files"] = manifest_entry["outputs"]

            manifest = {
                "manifest_schema_version": BATCH_MANIFEST_SCHEMA_VERSION,
                "addon_version": ADDON_VERSION_STRING,
                "blender_version": ".".join(str(value) for value in bpy.app.version),
                "batch_id": plan.batch_id,
                "input_sha256": plan.input_sha256,
                "failure_policy": plan.failure_policy,
                "export": plan.export.as_dict(),
                "instances": manifest_instances,
            }
            write_json(files.stage_directory / "batch_manifest.json", manifest)
            report = {
                "report_schema_version": BATCH_REPORT_SCHEMA_VERSION,
                "batch_id": plan.batch_id,
                "overall_status": "SUCCESS",
                "phase": "COMMIT",
                "started_at": started_at,
                "finished_at": utc_timestamp(),
                "duration_seconds": round(time.monotonic() - started_clock, 6),
                "instances": records,
                "global_errors": [],
                "warnings": [],
                "planned_output_files": list(plan.planned_output_paths),
                "input_sha256": plan.input_sha256,
            }
            write_json(files.stage_directory / "batch_report.json", report)
            final_directory = files.commit()
        return BatchServiceResult(
            0,
            report,
            plan=plan,
            manifest=manifest,
            final_directory=final_directory,
        )
    except BatchExecutionError as exc:
        report = _run_failure_report(
            plan,
            records,
            exc,
            started_at,
            time.monotonic() - started_clock,
        )
        return BatchServiceResult(3, report, plan=plan)
