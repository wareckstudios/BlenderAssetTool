"""Transactional native/fallback LOD generation and persistent lifecycle."""

from dataclasses import dataclass
import json
import math
import uuid

import bmesh
import bpy
from mathutils import Matrix

from ..assets.metadata import (
    ASSET_VARIANT_PROPERTY,
    CANONICAL_NAME_PROPERTY,
    COLLISION_ROLE_NONE,
    COLLISION_ROLE_PROPERTY,
    COMPONENT_ROLE_PROPERTY,
    EXPORT_ROLE_VISIBLE,
    INSTANCE_ID_PROPERTY,
    LOD_CONFIGURATION_PROPERTY,
    LOD_INDEX_PROPERTY,
    LOD_RESULT_PROPERTY,
    TEMPORARY_PROPERTY,
    apply_lod_metadata,
    apply_object_metadata,
    object_asset_id,
    object_lod_index,
)
from ..assets.registry import get_asset_registry
from ..materials.material_roles import MATERIAL_ROLE_PROPERTY
from ..utils.collection_utils import (
    get_generated_objects,
    get_or_create_generated_collection,
    remove_objects,
)
from .model import (
    LODConfiguration,
    LODConfigurationError,
    LOD_STRATEGY_FALLBACK,
    LOD_STRATEGY_NATIVE,
    lod_asset_name,
    lod_component_name,
    resolve_lod_strategy,
)
from .quality import capture_geometry, evaluate_lod


LOD_GENERATED_COLLECTION_PREFIX = "__BlenderTool_LODStage_"
FALLBACK_DECIMATE_MODIFIER = "BlenderTool_LOD_ControlledDecimate"


class LODGenerationError(RuntimeError):
    """Raised after staged data was cleaned and productive geometry stayed intact."""


@dataclass(frozen=True)
class LODLevelBuildResult:
    index: int
    name: str
    requested_strategy: str
    used_strategy: str
    fallback_status: str
    exported_object_name: str
    component_names: tuple
    quality: dict
    protected_components: tuple
    warnings: tuple
    configuration: dict

    def as_manifest_dict(self):
        return {
            "index": self.index,
            "name": self.name,
            "requested_strategy": self.requested_strategy,
            "used_strategy": self.used_strategy,
            "native": self.used_strategy == LOD_STRATEGY_NATIVE,
            "fallback": self.used_strategy == LOD_STRATEGY_FALLBACK,
            "fallback_status": self.fallback_status,
            "exported_object_name": self.exported_object_name,
            "component_names": list(self.component_names),
            "protected_components": list(self.protected_components),
            "quality": self.quality,
            "warnings": list(self.warnings),
            "configuration": self.configuration,
            "error_status": self.quality["status"] == "ERROR",
        }


@dataclass(frozen=True)
class LODBuildResult:
    asset_id: str
    instance_id: str
    levels: tuple

    @property
    def status(self):
        statuses = {level.quality["status"] for level in self.levels}
        return "ERROR" if "ERROR" in statuses else "WARNING" if "WARNING" in statuses else "PASS"

    def as_manifest_dict(self):
        return {
            "asset_id": self.asset_id,
            "instance_id": self.instance_id,
            "status": self.status,
            "levels": [level.as_manifest_dict() for level in self.levels],
        }


def _base_hierarchy(asset_id, instance_id=None):
    objects = get_generated_objects(asset_id, instance_id)
    roots = [
        obj
        for obj in objects
        if obj.type == "EMPTY"
        and obj.get(COMPONENT_ROLE_PROPERTY) == "ROOT"
        and object_lod_index(obj) == 0
    ]
    if not roots:
        raise LODGenerationError(f"Asset '{asset_id}' has no productive LOD0 root.")
    if len(roots) != 1:
        raise LODGenerationError(
            f"Asset '{asset_id}' has multiple instances; select one before LOD generation."
        )
    root = roots[0]
    components = tuple(
        sorted(
            (
                obj
                for obj in objects
                if obj.type == "MESH"
                and obj.parent is root
                and object_lod_index(obj) == 0
                and obj.get(COLLISION_ROLE_PROPERTY, COLLISION_ROLE_NONE)
                == COLLISION_ROLE_NONE
                and obj.get("blender_tool_export_role", EXPORT_ROLE_VISIBLE)
                == EXPORT_ROLE_VISIBLE
            ),
            key=lambda obj: obj.name,
        )
    )
    if not components:
        raise LODGenerationError(f"Asset '{asset_id}' has no visual LOD0 components.")
    return root, components


def _create_stage_collection(scene):
    token = uuid.uuid4().hex
    collection = bpy.data.collections.new(f"{LOD_GENERATED_COLLECTION_PREFIX}{token}")
    scene.collection.children.link(collection)
    return collection, token


def _remove_collection(collection):
    if collection is None:
        return
    try:
        objects = list(collection.objects)
    except ReferenceError:
        objects = []
    remove_objects(objects)
    try:
        if bpy.data.collections.get(collection.name) is collection:
            bpy.data.collections.remove(collection)
    except ReferenceError:
        pass


def _tag_tree(root, asset_id, source_root, level, strategy):
    instance_id = source_root[INSTANCE_ID_PROPERTY]
    variant = source_root.get(ASSET_VARIANT_PROPERTY, "default")
    if object_asset_id(root) != asset_id:
        apply_object_metadata(
            root,
            asset_id=asset_id,
            variant=variant,
            instance_id=instance_id,
            component_role="LOD_ROOT",
            export_role="NONE",
            temporary=True,
        )
    else:
        root[COMPONENT_ROLE_PROPERTY] = "LOD_ROOT"
    apply_lod_metadata(root, level.index, strategy, temporary=True)
    for obj in root.children:
        if obj.type != "MESH":
            continue
        if obj.get(COLLISION_ROLE_PROPERTY, COLLISION_ROLE_NONE) != COLLISION_ROLE_NONE:
            raise LODGenerationError("A native LOD hook returned collision geometry.")
        if object_asset_id(obj) != asset_id:
            apply_object_metadata(
                obj,
                asset_id=asset_id,
                variant=variant,
                instance_id=instance_id,
                component_role=obj.get(COMPONENT_ROLE_PROPERTY, "COMPONENT"),
                export_role=EXPORT_ROLE_VISIBLE,
                temporary=True,
            )
        apply_lod_metadata(obj, level.index, strategy, temporary=True)


def _evaluated_mesh_copy(source, depsgraph, mesh_name):
    evaluated = source.evaluated_get(depsgraph)
    mesh = bpy.data.meshes.new_from_object(
        evaluated,
        preserve_all_data_layers=True,
        depsgraph=depsgraph,
    )
    mesh.name = mesh_name
    return mesh


def _replace_with_evaluated_mesh(obj, depsgraph, mesh_name):
    old_mesh = obj.data
    evaluated = obj.evaluated_get(depsgraph)
    new_mesh = bpy.data.meshes.new_from_object(
        evaluated,
        preserve_all_data_layers=True,
        depsgraph=depsgraph,
    )
    new_mesh.name = mesh_name
    obj.data = new_mesh
    for modifier in list(obj.modifiers):
        obj.modifiers.remove(modifier)
    if old_mesh.users == 0:
        bpy.data.meshes.remove(old_mesh)


def _cleanup_mesh(mesh, rules):
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        if rules.merge_distance_m > 0.0 and bm.verts:
            bmesh.ops.remove_doubles(
                bm,
                verts=bm.verts,
                dist=rules.merge_distance_m,
            )
        degenerate = [
            face
            for face in bm.faces
            if not math.isfinite(float(face.calc_area()))
            or face.calc_area() <= rules.degenerate_area_m2
        ]
        if degenerate:
            bmesh.ops.delete(bm, geom=degenerate, context="FACES")
        if rules.remove_loose_geometry:
            loose_verts = [vert for vert in bm.verts if not vert.link_faces]
            if loose_verts:
                bmesh.ops.delete(bm, geom=loose_verts, context="VERTS")
        if bm.faces:
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh)
    finally:
        bm.free()
    if mesh.validate(clean_customdata=False):
        raise LODGenerationError(f"Cleanup found invalid mesh data in '{mesh.name}'.")
    mesh.update(calc_edges=True)
    mesh.calc_loop_triangles()
    if not mesh.vertices or not mesh.loop_triangles:
        raise LODGenerationError(f"Cleanup destroyed mesh '{mesh.name}'.")


def _used_material_indices(mesh):
    return {int(polygon.material_index) for polygon in mesh.polygons}


def _component_triangles(mesh):
    mesh.calc_loop_triangles()
    return len(mesh.loop_triangles)


def _fallback_tree(
    context,
    definition,
    source_root,
    source_components,
    collection,
    token,
    level,
    reduction_ratio,
):
    root = bpy.data.objects.new(f"__BT_LODRoot_{token}_{level.index}", None)
    collection.objects.link(root)
    root.parent = source_root
    root.matrix_parent_inverse = Matrix.Identity(4)
    root.matrix_basis = Matrix.Identity(4)
    _tag_tree(root, definition.asset_id, source_root, level, LOD_STRATEGY_FALLBACK)
    context.view_layer.update()
    depsgraph = context.evaluated_depsgraph_get()

    source_counts = {}
    protected = {}
    reducible_total = 0
    protected_total = 0
    for source in source_components:
        mesh = source.evaluated_get(depsgraph).to_mesh(
            preserve_all_data_layers=True,
            depsgraph=depsgraph,
        )
        try:
            count = _component_triangles(mesh)
            role = str(source.get(COMPONENT_ROLE_PROPERTY, "COMPONENT"))
            reasons = []
            if role in level.protected_roles:
                reasons.append("protected_role")
            if level.allowed_roles and role not in level.allowed_roles:
                reasons.append("role_not_allowed")
            if count <= level.cleanup.minimum_component_triangles:
                reasons.append("small_component")
            if (
                level.cleanup.preserve_material_boundaries
                and len(_used_material_indices(mesh)) > 1
            ):
                reasons.append("multi_material_boundary")
            source_counts[source.as_pointer()] = count
            protected[source.as_pointer()] = tuple(reasons)
            if reasons:
                protected_total += count
            else:
                reducible_total += count
        finally:
            source.evaluated_get(depsgraph).to_mesh_clear()

    source_total = protected_total + reducible_total
    requested_target = level.triangle_budget(source_total)
    reducible_target = max(1, requested_target - protected_total)
    allocated_ratio = (
        min(1.0, max(0.01, reducible_target / reducible_total))
        if reducible_total
        else 1.0
    )
    allocated_ratio = max(allocated_ratio, float(reduction_ratio))

    created = []
    try:
        for index, source in enumerate(source_components):
            duplicate = source.copy()
            duplicate.animation_data_clear()
            duplicate.name = f"__BT_LODObject_{token}_{level.index}_{index:02d}"
            duplicate.data = _evaluated_mesh_copy(
                source,
                depsgraph,
                f"__BT_LODMesh_{token}_{level.index}_{index:02d}",
            )
            for modifier in list(duplicate.modifiers):
                duplicate.modifiers.remove(modifier)
            collection.objects.link(duplicate)
            duplicate.parent = root
            duplicate.matrix_local = source.matrix_local.copy()
            duplicate.hide_render = False
            duplicate.hide_set(False)
            apply_object_metadata(
                duplicate,
                asset_id=definition.asset_id,
                variant=source_root.get(ASSET_VARIANT_PROPERTY, "default"),
                instance_id=source_root[INSTANCE_ID_PROPERTY],
                component_role=source.get(COMPONENT_ROLE_PROPERTY, "COMPONENT"),
                export_role=EXPORT_ROLE_VISIBLE,
                temporary=True,
            )
            if source.get(MATERIAL_ROLE_PROPERTY) is not None:
                duplicate[MATERIAL_ROLE_PROPERTY] = source[MATERIAL_ROLE_PROPERTY]
            apply_lod_metadata(
                duplicate,
                level.index,
                LOD_STRATEGY_FALLBACK,
                temporary=True,
            )
            created.append(duplicate)

            if not protected[source.as_pointer()] and allocated_ratio < 0.999999:
                modifier = duplicate.modifiers.new(
                    FALLBACK_DECIMATE_MODIFIER,
                    "DECIMATE",
                )
                modifier.decimate_type = "COLLAPSE"
                modifier.ratio = allocated_ratio
                modifier.use_collapse_triangulate = True
                modifier.use_symmetry = False
                context.view_layer.update()
                _replace_with_evaluated_mesh(
                    duplicate,
                    context.evaluated_depsgraph_get(),
                    f"__BT_LODMesh_{token}_{level.index}_{index:02d}_Reduced",
                )
            _cleanup_mesh(duplicate.data, level.cleanup)
        return root, tuple(
            source.name
            for source in source_components
            if protected[source.as_pointer()]
        )
    except Exception:
        remove_objects(created)
        remove_objects([root])
        raise


def _tree_objects(root):
    return tuple(obj for obj in root.children if obj.type == "MESH")


def _finalize_names(root, source_root, source_components, definition, level):
    base_by_role = {
        str(source.get(COMPONENT_ROLE_PROPERTY, "COMPONENT")): source.name
        for source in source_components
    }
    asset_name = lod_asset_name(definition.export_behavior.asset_name, level.index)
    root.name = f"{asset_name}_Root"
    root[CANONICAL_NAME_PROPERTY] = root.name
    desired_component_names = []
    for obj in sorted(_tree_objects(root), key=lambda value: value.name):
        role = str(obj.get(COMPONENT_ROLE_PROPERTY, "COMPONENT"))
        base_name = base_by_role.get(role, f"{definition.export_behavior.asset_name}_{role}")
        desired_name = lod_component_name(base_name, level.index)
        obj.name = desired_name
        obj.data.name = f"{obj.name}_Mesh"
        obj[CANONICAL_NAME_PROPERTY] = desired_name
        desired_component_names.append(desired_name)
    root.parent = source_root
    root.matrix_parent_inverse = Matrix.Identity(4)
    root.matrix_basis = Matrix.Identity(4)
    return asset_name, tuple(sorted(desired_component_names))


def _move_tree_to_generated(scene, root, stage_collection):
    generated = get_or_create_generated_collection(scene)
    for obj in (root, *_tree_objects(root)):
        if generated.objects.get(obj.name) is None:
            generated.objects.link(obj)
        if stage_collection.objects.get(obj.name) is obj:
            stage_collection.objects.unlink(obj)
        obj[TEMPORARY_PROPERTY] = False


def _existing_lod_objects(asset_id, instance_id):
    return tuple(
        obj
        for obj in get_generated_objects(asset_id, instance_id)
        if object_lod_index(obj) > 0
    )


def remove_lods(context, asset_id, *, instance_id=None):
    """Remove only persistent visual LODs and retain LOD0 plus source materials."""
    source_root, _components = _base_hierarchy(asset_id, instance_id)
    removed = remove_objects(
        _existing_lod_objects(asset_id, source_root[INSTANCE_ID_PROPERTY])
    )
    if LOD_CONFIGURATION_PROPERTY in source_root:
        del source_root[LOD_CONFIGURATION_PROPERTY]
    return removed


def _build_and_evaluate_level(
    context,
    definition,
    generator,
    source_root,
    source_components,
    collection,
    token,
    level,
):
    native_indices = generator.supported_native_lod_indices()
    used_strategy, automatic_fallback = resolve_lod_strategy(level, native_indices)
    fallback_status = "AUTO_NO_NATIVE" if automatic_fallback else "NOT_USED"
    warnings = []
    protected = ()
    source_snapshot = capture_geometry(
        source_components,
        source_root,
        context.evaluated_depsgraph_get(),
        degenerate_area=level.cleanup.degenerate_area_m2,
    )

    root = None
    if used_strategy == LOD_STRATEGY_NATIVE:
        try:
            root = generator.build_native_lod(
                context,
                level.index,
                source_root,
                collection,
            )
            if root is None:
                raise LODGenerationError("Native LOD hook returned no root object.")
            _tag_tree(root, definition.asset_id, source_root, level, used_strategy)
            context.view_layer.update()
            quality = evaluate_lod(
                source_snapshot,
                capture_geometry(
                    _tree_objects(root),
                    root,
                    context.evaluated_depsgraph_get(),
                    degenerate_area=level.cleanup.degenerate_area_m2,
                ),
                level,
            )
            if quality["status"] == "ERROR" and level.fallback_on_native_failure:
                remove_objects([*_tree_objects(root), root])
                root = None
                used_strategy = LOD_STRATEGY_FALLBACK
                fallback_status = "NATIVE_QUALITY_FALLBACK"
                warnings.append("Native LOD violated a critical quality contract.")
        except Exception as exc:
            if root is not None:
                remove_objects([*_tree_objects(root), root])
                root = None
            if not level.fallback_on_native_failure:
                raise
            used_strategy = LOD_STRATEGY_FALLBACK
            fallback_status = "NATIVE_ERROR_FALLBACK"
            warnings.append(f"Native LOD failed: {exc}")

    if used_strategy == LOD_STRATEGY_FALLBACK:
        desired_ratio = level.target_ratio or 0.5
        attempts = (desired_ratio, (desired_ratio + 1.0) * 0.5, 0.90)
        last_quality = None
        for attempt_index, safe_ratio in enumerate(dict.fromkeys(attempts)):
            root, protected = _fallback_tree(
                context,
                definition,
                source_root,
                source_components,
                collection,
                token,
                level,
                safe_ratio,
            )
            context.view_layer.update()
            last_quality = evaluate_lod(
                source_snapshot,
                capture_geometry(
                    _tree_objects(root),
                    root,
                    context.evaluated_depsgraph_get(),
                    degenerate_area=level.cleanup.degenerate_area_m2,
                ),
                level,
            )
            if last_quality["status"] != "ERROR":
                if attempt_index:
                    fallback_status = "SAFER_RATIO_USED"
                    warnings.append(
                        f"Fallback used safer ratio {safe_ratio:.3f} after quality failure."
                    )
                break
            remove_objects([*_tree_objects(root), root])
            root = None
        quality = last_quality

    if quality is not None and quality["status"] == "ERROR":
        failed = ", ".join(quality["critical_failed_checks"])
        if root is not None:
            remove_objects([*_tree_objects(root), root])
        raise LODGenerationError(
            f"{level.name} failed critical quality checks: {failed}."
        )
    if root is None or quality is None:
        raise LODGenerationError(f"{level.name} could not produce geometry.")
    asset_name, desired_component_names = _finalize_names(
        root,
        source_root,
        source_components,
        definition,
        level,
    )
    result = LODLevelBuildResult(
        index=level.index,
        name=level.name,
        requested_strategy=level.strategy,
        used_strategy=used_strategy,
        fallback_status=fallback_status,
        exported_object_name=asset_name,
        component_names=desired_component_names,
        quality=quality,
        protected_components=tuple(sorted(protected)),
        warnings=tuple([*warnings, *quality.get("warnings", ())]),
        configuration=level.as_manifest_dict(),
    )
    root[LOD_RESULT_PROPERTY] = json.dumps(
        result.as_manifest_dict(),
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )
    return root, result


def generate_lods(context, asset_id, configuration, *, instance_id=None):
    """Stage, validate and atomically replace every configured persistent LOD."""
    if not isinstance(configuration, LODConfiguration):
        raise LODConfigurationError("configuration must be LODConfiguration.")
    if not configuration.enabled:
        raise LODConfigurationError("LOD generation is disabled in the configuration.")
    scene = getattr(context, "scene", None)
    if scene is None:
        raise LODGenerationError("No active Blender scene is available.")
    definition = get_asset_registry().get(asset_id)
    source_root, source_components = _base_hierarchy(asset_id, instance_id)
    instance_id = source_root[INSTANCE_ID_PROPERTY]
    generator = definition.create_generator(instance_id=instance_id)
    collection, token = _create_stage_collection(scene)
    staged = []
    results = []
    try:
        for level in configuration.generated_levels:
            root, result = _build_and_evaluate_level(
                context,
                definition,
                generator,
                source_root,
                source_components,
                collection,
                token,
                level,
            )
            staged.append(root)
            results.append(result)

        old_objects = _existing_lod_objects(asset_id, instance_id)
        remove_objects(old_objects)
        for root, level in zip(staged, configuration.generated_levels):
            _finalize_names(
                root,
                source_root,
                source_components,
                definition,
                level,
            )
            _move_tree_to_generated(scene, root, collection)
        source_root[LOD_CONFIGURATION_PROPERTY] = json.dumps(
            configuration.as_manifest_dict(),
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
        result = LODBuildResult(asset_id, instance_id, tuple(results))
        source_root[LOD_RESULT_PROPERTY] = json.dumps(
            result.as_manifest_dict(),
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
        return result
    except Exception:
        for root in staged:
            remove_objects([*_tree_objects(root), root])
        raise
    finally:
        _remove_collection(collection)


def persistent_lod_roots(asset_id, instance_id=None):
    """Return generated LOD roots in stable index order for export and tests."""
    return tuple(
        sorted(
            (
                obj
                for obj in get_generated_objects(asset_id, instance_id)
                if obj.type == "EMPTY"
                and obj.get(COMPONENT_ROLE_PROPERTY) == "LOD_ROOT"
                and object_lod_index(obj) > 0
            ),
            key=object_lod_index,
        )
    )


def read_lod_result(root):
    """Decode a validated generated level record for manifest export."""
    raw = root.get(LOD_RESULT_PROPERTY, "")
    try:
        value = json.loads(raw)
    except (TypeError, ValueError, json.JSONDecodeError) as exc:
        raise LODGenerationError(f"LOD root '{root.name}' has invalid result metadata.") from exc
    if not isinstance(value, dict) or value.get("index") != object_lod_index(root):
        raise LODGenerationError(f"LOD root '{root.name}' has stale result metadata.")
    return value
