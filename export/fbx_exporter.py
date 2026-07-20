"""Atomic, non-destructive FBX export orchestration for Unreal Engine."""

from contextlib import contextmanager
from dataclasses import dataclass
import os
from pathlib import Path
import uuid

import bpy

from ..assets.registry import get_asset_registry
from ..lod.generation import persistent_lod_roots
from ..assets.metadata import object_lod_index
from .export_config import (
    FBX_EXPORT_SETTINGS,
    UnrealExportError,
    UnrealExportValidationError,
    get_asset_export_spec,
    lod_fbx_path,
    output_paths,
)
from .export_preparation import prepared_asset, source_asset_exists
from .manifest_writer import build_lod_manifest_entry, build_manifest, write_manifest


@dataclass(frozen=True)
class ExportObjectState:
    """Diagnostic transform and slot state captured immediately before FBX export."""

    name: str
    collision: bool
    location: tuple
    rotation: tuple
    scale: tuple
    material_names: tuple
    used_material_names: tuple
    vertex_count: int
    polygon_count: int
    bounds_min: tuple
    bounds_max: tuple


@dataclass(frozen=True)
class ExportResult:
    """Durable result metadata returned after temporary cleanup."""

    generator_id: str
    asset_name: str
    fbx_path: Path
    manifest_path: Path | None
    dimensions_m: dict
    merged: bool
    collision_names: tuple
    material_names: tuple
    component_names: tuple
    object_states: tuple
    lod_fbx_paths: tuple = ()
    lod_object_states: tuple = ()


def _validate_base_directory(config):
    directory = config.resolved_export_directory()
    if not directory.exists():
        raise UnrealExportValidationError(
            f"Exportordner existiert nicht: {directory}"
        )
    if not directory.is_dir():
        raise UnrealExportValidationError(
            f"Exportpfad ist kein Ordner: {directory}"
        )
    if not os.access(directory, os.W_OK):
        raise UnrealExportValidationError(
            f"Exportordner ist nicht beschreibbar: {directory}"
        )
    return directory


def _validate_destination(config, fbx_path, manifest_path):
    protected = [fbx_path]
    if config.export_json_manifest:
        protected.append(manifest_path)
    if not config.overwrite_existing_files:
        existing = [path for path in protected if path.exists()]
        if existing:
            raise UnrealExportValidationError(
                "Exportdatei existiert und Überschreiben ist deaktiviert: "
                + ", ".join(str(path) for path in existing)
            )


def _ensure_target_directory(base_directory, target_directory):
    try:
        target_directory.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise UnrealExportValidationError(
            f"Zielordner konnte nicht erstellt werden: {target_directory}"
        ) from exc
    if not target_directory.is_dir() or not os.access(target_directory, os.W_OK):
        raise UnrealExportValidationError(
            f"Zielordner ist nicht beschreibbar: {target_directory}"
        )
    try:
        target_directory.relative_to(base_directory)
    except ValueError as exc:
        raise UnrealExportValidationError(
            "Der aufgelöste Zielordner liegt außerhalb des Exportordners."
        ) from exc


def _temporary_path(final_path, token):
    return final_path.with_name(
        f".{final_path.stem}.{token}.tmp{final_path.suffix}"
    )


def _safe_unlink(path):
    try:
        Path(path).unlink(missing_ok=True)
    except OSError:
        pass


@contextmanager
def _temporary_component_names(prepared):
    """Reserve original component names for copies and restore sources reliably."""
    if not prepared.components or prepared.components[0].export_object is None:
        yield
        return

    token = uuid.uuid4().hex
    renamed = []
    try:
        for index, component in enumerate(prepared.components):
            source = component.source_object
            export_object = component.export_object
            source_name = component.source_name
            source.name = f"__BT_SourceNameHold_{token}_{index:02d}"
            export_object.name = source_name
            renamed.append((source, export_object, source_name, index))
        yield
    finally:
        for source, export_object, source_name, index in renamed:
            try:
                if bpy.data.objects.get(export_object.name) is export_object:
                    export_object.name = f"__BT_ExportNameRestore_{token}_{index:02d}"
            except ReferenceError:
                pass
            try:
                if bpy.data.objects.get(source.name) is source:
                    source.name = source_name
            except ReferenceError:
                pass


@contextmanager
def _selected_export_objects(context, objects):
    """Select only temporary meshes and restore the user's selection afterwards."""
    if context.mode != "OBJECT":
        raise UnrealExportValidationError(
            "Unreal-Export ist nur im Object Mode verfügbar."
        )
    view_layer = context.view_layer
    selected_before = [obj for obj in context.selected_objects]
    active_before = view_layer.objects.active
    try:
        for obj in list(context.selected_objects):
            obj.select_set(False)
        for obj in objects:
            obj.hide_set(False)
            obj.hide_viewport = False
            obj.hide_render = False
            obj.select_set(True)
        view_layer.objects.active = objects[0] if objects else None
        yield
    finally:
        for obj in list(context.selected_objects):
            obj.select_set(False)
        for obj in selected_before:
            try:
                if bpy.data.objects.get(obj.name) is obj:
                    obj.select_set(True)
            except ReferenceError:
                pass
        try:
            if active_before is not None and bpy.data.objects.get(active_before.name) is active_before:
                view_layer.objects.active = active_before
            else:
                view_layer.objects.active = None
        except ReferenceError:
            view_layer.objects.active = None


def _fbx_operator_settings():
    values = dict(FBX_EXPORT_SETTINGS)
    values["object_types"] = set(values["object_types"])
    values["use_selection"] = True
    return values


def _capture_object_states(objects):
    states = []
    for obj in objects:
        coordinates = [vertex.co for vertex in obj.data.vertices]
        material_names = tuple(
            material.name
            for material in obj.data.materials
            if material is not None
        )
        used_material_names = tuple(
            sorted(
                {
                    obj.data.materials[polygon.material_index].name
                    for polygon in obj.data.polygons
                    if polygon.material_index < len(obj.data.materials)
                    and obj.data.materials[polygon.material_index] is not None
                }
            )
        )
        bounds_min = tuple(
            min(coordinate[axis] for coordinate in coordinates) for axis in range(3)
        )
        bounds_max = tuple(
            max(coordinate[axis] for coordinate in coordinates) for axis in range(3)
        )
        states.append(
            ExportObjectState(
                name=obj.name,
                collision=obj.name.startswith("UCX_"),
                location=tuple(float(value) for value in obj.location),
                rotation=tuple(float(value) for value in obj.rotation_euler),
                scale=tuple(float(value) for value in obj.scale),
                material_names=material_names,
                used_material_names=used_material_names,
                vertex_count=len(obj.data.vertices),
                polygon_count=len(obj.data.polygons),
                bounds_min=bounds_min,
                bounds_max=bounds_max,
            )
        )
    return tuple(states)


def _export_fbx(context, objects, filepath):
    if not objects:
        raise UnrealExportError("Keine vorbereiteten Meshes für den FBX-Export.")
    if not bpy.ops.export_scene.fbx.poll():
        raise UnrealExportError("Der Blender-FBX-Exporter ist nicht verfügbar.")
    with _selected_export_objects(context, objects):
        result = bpy.ops.export_scene.fbx(
            filepath=str(filepath),
            **_fbx_operator_settings(),
        )
    if result != {"FINISHED"}:
        raise UnrealExportError(
            f"Blender-FBX-Export wurde nicht abgeschlossen: {sorted(result)}"
        )
    if not filepath.exists() or filepath.stat().st_size <= 0:
        raise UnrealExportError("FBX-Datei wurde nicht oder leer erzeugt.")


def export_lamp_type(
    context,
    generator_id,
    config,
    *,
    use_type_subdirectory=False,
    instance_id=None,
):
    """Export one generated asset and return an immutable result snapshot."""
    spec = get_asset_export_spec(generator_id)
    base_directory = _validate_base_directory(config)
    fbx_path, manifest_path = output_paths(
        config,
        spec,
        use_type_subdirectory=use_type_subdirectory,
    )
    _validate_destination(config, fbx_path, manifest_path)
    _ensure_target_directory(base_directory, fbx_path.parent)

    lod_indices = (
        tuple(
            object_lod_index(root)
            for root in persistent_lod_roots(generator_id, instance_id)
        )
        if config.export_lods
        else ()
    )
    if config.export_lods and not lod_indices:
        raise UnrealExportValidationError(
            f"No generated LODs exist for '{generator_id}'; generate/update them first."
        )
    lod_paths = tuple(
        lod_fbx_path(
            config,
            spec,
            index,
            use_type_subdirectory=use_type_subdirectory,
        )
        for index in lod_indices
    )
    if not config.overwrite_existing_files:
        existing_lods = [path for path in lod_paths if path.exists()]
        if existing_lods:
            raise UnrealExportValidationError(
                "LOD export file exists and overwrite is disabled: "
                + ", ".join(str(path) for path in existing_lods)
            )

    token = uuid.uuid4().hex
    temporary_fbx = _temporary_path(fbx_path, token)
    temporary_manifest = _temporary_path(manifest_path, token)
    temporary_lod_paths = tuple(
        _temporary_path(path, f"{token}_lod{index}")
        for index, path in zip(lod_indices, lod_paths)
    )
    manifest = None
    object_states = ()
    dimensions_m = {}
    collision_names = ()
    material_names = ()
    component_names = ()
    lod_object_states = []
    lod_entries = []

    try:
        with prepared_asset(
            context,
            generator_id,
            config,
            instance_id=instance_id,
        ) as prepared:
            manifest = build_manifest(context, prepared, config)
            dimensions_m = dict(prepared.dimensions_m)
            collision_names = tuple(obj.name for obj in prepared.collision_objects)
            material_names = tuple(
                entry["name"] for entry in prepared.material_entries()
            )
            component_names = prepared.component_names
            with _temporary_component_names(prepared):
                object_states = _capture_object_states(prepared.export_objects)
                if config.export_lods:
                    lod_entries.append(
                        build_lod_manifest_entry(
                            prepared,
                            config,
                            object_states,
                            collision_names=collision_names,
                        )
                    )
                _export_fbx(context, prepared.export_objects, temporary_fbx)

        for index, temporary_lod in zip(lod_indices, temporary_lod_paths):
            with prepared_asset(
                context,
                generator_id,
                config,
                lod_index=index,
                instance_id=instance_id,
            ) as prepared:
                with _temporary_component_names(prepared):
                    states = _capture_object_states(prepared.export_objects)
                    lod_object_states.append((index, states))
                    lod_entries.append(
                        build_lod_manifest_entry(
                            prepared,
                            config,
                            states,
                            collision_names=collision_names,
                        )
                    )
                    _export_fbx(context, prepared.export_objects, temporary_lod)

        if config.export_lods:
            manifest["lod_system"] = {
                "enabled": True,
                "file_structure": "separate_fbx_per_lod",
                "lod0_keeps_base_name": True,
                "collision_file": fbx_path.name if collision_names else None,
                "collision_exported_once": True,
                "levels": sorted(lod_entries, key=lambda value: value["lod_index"]),
            }
        if config.export_json_manifest:
            write_manifest(temporary_manifest, manifest)

        os.replace(temporary_fbx, fbx_path)
        for temporary_lod, final_lod in zip(temporary_lod_paths, lod_paths):
            os.replace(temporary_lod, final_lod)
        if config.export_json_manifest:
            os.replace(temporary_manifest, manifest_path)
        return ExportResult(
            generator_id=generator_id,
            asset_name=spec.asset_name,
            fbx_path=fbx_path,
            manifest_path=manifest_path if config.export_json_manifest else None,
            dimensions_m=dimensions_m,
            merged=config.merge_components,
            collision_names=collision_names,
            material_names=material_names,
            component_names=component_names,
            object_states=object_states,
            lod_fbx_paths=lod_paths,
            lod_object_states=tuple(lod_object_states),
        )
    except Exception:
        _safe_unlink(temporary_fbx)
        _safe_unlink(temporary_manifest)
        for temporary_lod in temporary_lod_paths:
            _safe_unlink(temporary_lod)
        raise


def export_all_lamp_types(context, config):
    """Compatibility wrapper exporting all registered Unreal-capable assets."""
    return export_all_asset_types(context, config)


def export_all_asset_types(context, config):
    """Export every registered Unreal-capable asset into its type directory."""
    asset_ids = tuple(
        definition.asset_id
        for definition in get_asset_registry().all()
        if definition.supports("unreal_fbx_export")
    )
    base_directory = _validate_base_directory(config)
    for generator_id in asset_ids:
        if not source_asset_exists(generator_id):
            spec = get_asset_export_spec(generator_id)
            raise UnrealExportValidationError(
                f"{spec.label} wurde noch nicht erzeugt."
            )
        spec = get_asset_export_spec(generator_id)
        fbx_path, manifest_path = output_paths(
            config,
            spec,
            use_type_subdirectory=True,
        )
        _validate_destination(config, fbx_path, manifest_path)
        if config.export_lods:
            roots = persistent_lod_roots(generator_id)
            if not roots:
                raise UnrealExportValidationError(
                    f"No generated LODs exist for '{generator_id}'."
                )
            if not config.overwrite_existing_files:
                existing_lods = [
                    lod_fbx_path(config, spec, object_lod_index(root), True)
                    for root in roots
                    if lod_fbx_path(
                        config,
                        spec,
                        object_lod_index(root),
                        True,
                    ).exists()
                ]
                if existing_lods:
                    raise UnrealExportValidationError(
                        "LOD export file exists and overwrite is disabled: "
                        + ", ".join(str(path) for path in existing_lods)
                    )
        try:
            fbx_path.parent.relative_to(base_directory)
        except ValueError as exc:
            raise UnrealExportValidationError("Ungültiger Export-Zielpfad.") from exc

    return tuple(
        export_lamp_type(
            context,
            generator_id,
            config,
            use_type_subdirectory=True,
        )
        for generator_id in asset_ids
    )
