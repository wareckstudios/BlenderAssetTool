"""Non-destructive temporary preparation of generated BlenderTool assets."""

from contextlib import contextmanager
from dataclasses import dataclass, field, replace
import json
import uuid

import bpy
from mathutils import Matrix

from ..assets.metadata import (
    ASSET_VARIANT_PROPERTY,
    COLLISION_ROLE_NONE,
    COLLISION_ROLE_PROPERTY,
    COMPONENT_ROLE_PROPERTY,
    EXPORT_ROLE_PROPERTY,
    EXPORT_ROLE_VISIBLE,
    INSTANCE_ID_PROPERTY,
    LOD_INDEX_PROPERTY,
    apply_object_metadata,
    migrate_legacy_hierarchy,
    object_asset_id,
    object_lod_index,
)
from ..assets.naming import TEMP_COLLECTION_PREFIX
from ..materials.material_roles import MATERIAL_ROLE_PROPERTY
from ..utils.collection_utils import (
    get_generated_objects,
)
from .export_config import UnrealExportValidationError, get_asset_export_spec
from ..lod.model import lod_asset_name
from ..lod.generation import read_lod_result


EXPORT_ASSET_PROPERTY = "blender_tool_export_asset"
EXPORT_COLLISION_PROPERTY = "blender_tool_export_collision"


@dataclass
class PreparedComponent:
    """One copied visible component and immutable manifest metadata."""

    source_object: object
    source_name: str
    export_object: object
    material_role: str | None
    component_role: str
    export_role: str
    collision_role: str
    vertex_count: int
    polygon_count: int
    material_names: tuple

    def as_manifest_dict(self):
        return {
            "name": self.source_name,
            "material_role": self.material_role,
            "component_role": self.component_role,
            "export_role": self.export_role,
            "collision_role": self.collision_role,
            "materials": list(self.material_names),
            "vertices": self.vertex_count,
            "polygons": self.polygon_count,
        }


@dataclass
class PreparedAsset:
    """All temporary data required by one FBX export."""

    spec: object
    source_root: object
    collection: object
    components: list = field(default_factory=list)
    visible_objects: list = field(default_factory=list)
    collision_objects: list = field(default_factory=list)
    dimensions_m: dict = field(default_factory=dict)
    bounds_min: tuple = (0.0, 0.0, 0.0)
    bounds_max: tuple = (0.0, 0.0, 0.0)
    lod_index: int = 0
    lod_metadata: dict = field(default_factory=dict)

    @property
    def export_objects(self):
        return tuple(self.visible_objects) + tuple(self.collision_objects)

    @property
    def component_names(self):
        return tuple(component.source_name for component in self.components)

    def material_entries(self):
        roles_by_material = {}
        for component in self.components:
            for material_name in component.material_names:
                roles_by_material.setdefault(material_name, set())
                if component.material_role:
                    roles_by_material[material_name].add(component.material_role)
        return [
            {"name": name, "roles": sorted(roles)}
            for name, roles in sorted(roles_by_material.items())
        ]


def _remove_object_and_mesh(obj):
    if obj is None:
        return
    try:
        exists = bpy.data.objects.get(obj.name) is obj
    except ReferenceError:
        return
    if not exists:
        return
    data = obj.data if obj.type == "MESH" else None
    bpy.data.objects.remove(obj, do_unlink=True)
    if isinstance(data, bpy.types.Mesh) and data.users == 0:
        bpy.data.meshes.remove(data)


def cleanup_prepared_asset(prepared):
    """Remove every temporary object, mesh, and collection if still present."""
    collection = getattr(prepared, "collection", None)
    if collection is not None:
        try:
            objects = list(collection.objects)
        except ReferenceError:
            objects = []
        for obj in objects:
            _remove_object_and_mesh(obj)
        try:
            exists = bpy.data.collections.get(collection.name) is collection
        except ReferenceError:
            exists = False
        if exists:
            bpy.data.collections.remove(collection)


def _find_source_asset(generator_id, lod_index=0, instance_id=None):
    managed_objects = get_generated_objects(generator_id)
    roots = [
        obj
        for obj in managed_objects
        if obj.type == "EMPTY"
        and object_asset_id(obj) == generator_id
        and int(obj.get(LOD_INDEX_PROPERTY, 0)) == 0
        and (
            instance_id is None
            or obj.get(INSTANCE_ID_PROPERTY) == str(instance_id)
        )
    ]
    if not roots:
        spec = get_asset_export_spec(generator_id)
        raise UnrealExportValidationError(
            f"{spec.label} wurde noch nicht erzeugt."
        )
    for root in roots:
        migrate_legacy_hierarchy(root, asset_id=generator_id)
    if len(roots) != 1:
        raise UnrealExportValidationError(
            f"Für '{generator_id}' wurden mehrere Asset-Roots gefunden; "
            "Regenerate muss zuerst einen eindeutigen Stand herstellen."
        )
    root = roots[0]
    if lod_index:
        lod_roots = [
            obj
            for obj in managed_objects
            if obj.type == "EMPTY"
            and obj.parent is root
            and object_lod_index(obj) == lod_index
            and obj.get(INSTANCE_ID_PROPERTY) == root.get(INSTANCE_ID_PROPERTY)
        ]
        if len(lod_roots) != 1:
            raise UnrealExportValidationError(
                f"LOD{lod_index} for '{generator_id}' is missing or ambiguous; "
                "generate/update LODs before export."
            )
        root = lod_roots[0]
    components = [
        obj
        for obj in managed_objects
        if obj.type == "MESH"
        and obj.parent is root
        and object_lod_index(obj) == lod_index
        and obj.get(INSTANCE_ID_PROPERTY) == root.get(INSTANCE_ID_PROPERTY)
        and obj.get(EXPORT_ROLE_PROPERTY, EXPORT_ROLE_VISIBLE) == EXPORT_ROLE_VISIBLE
        and not obj.hide_render
    ]
    if not components:
        raise UnrealExportValidationError(
            f"Asset '{generator_id}' enthält keine sichtbaren Mesh-Komponenten."
        )
    return root, sorted(components, key=lambda obj: obj.name)


def source_asset_exists(generator_id, instance_id=None):
    """Return whether exactly one exportable source asset currently exists."""
    try:
        _find_source_asset(generator_id, instance_id=instance_id)
    except UnrealExportValidationError:
        return False
    return True


def _clear_modifiers(obj):
    for modifier in list(obj.modifiers):
        obj.modifiers.remove(modifier)


def _apply_modifiers_to_copy(obj, depsgraph):
    old_mesh = obj.data
    evaluated_object = obj.evaluated_get(depsgraph)
    evaluated_mesh = None
    try:
        evaluated_mesh = bpy.data.meshes.new_from_object(
            evaluated_object,
            preserve_all_data_layers=True,
            depsgraph=depsgraph,
        )
        evaluated_mesh.name = f"{obj.name}_EvaluatedMesh"
        obj.data = evaluated_mesh
        _clear_modifiers(obj)
        if old_mesh.users == 0:
            bpy.data.meshes.remove(old_mesh)
    except Exception:
        if evaluated_mesh is not None and evaluated_mesh.users == 0:
            bpy.data.meshes.remove(evaluated_mesh)
        raise


def _copy_component(source, root, collection, token, index):
    relative_matrix = root.matrix_world.inverted_safe() @ source.matrix_world
    duplicate = None
    copied_mesh = None
    try:
        duplicate = source.copy()
        duplicate.animation_data_clear()
        duplicate.parent = None
        duplicate.name = f"__BT_ExportObject_{token}_{index:02d}"
        copied_mesh = source.data.copy()
        duplicate.data = copied_mesh
        copied_mesh.name = f"__BT_ExportMesh_{token}_{index:02d}"
        duplicate.matrix_world = relative_matrix
        duplicate.hide_render = False
        duplicate.hide_set(False)
        collection.objects.link(duplicate)
        apply_object_metadata(
            duplicate,
            asset_id=object_asset_id(source),
            variant=source.get(ASSET_VARIANT_PROPERTY, "default"),
            instance_id=source[INSTANCE_ID_PROPERTY],
            component_role=source.get(COMPONENT_ROLE_PROPERTY, "COMPONENT"),
            export_role=source.get(EXPORT_ROLE_PROPERTY, EXPORT_ROLE_VISIBLE),
            collision_role=source.get(COLLISION_ROLE_PROPERTY, COLLISION_ROLE_NONE),
            temporary=True,
        )
        return duplicate
    except Exception:
        if duplicate is not None and bpy.data.objects.get(duplicate.name) is duplicate:
            bpy.data.objects.remove(duplicate, do_unlink=True)
        if copied_mesh is not None and copied_mesh.users == 0:
            bpy.data.meshes.remove(copied_mesh)
        raise


def _mesh_bounds(objects):
    coordinates = [
        vertex.co
        for obj in objects
        for vertex in obj.data.vertices
    ]
    if not coordinates:
        raise UnrealExportValidationError("Exportkopien enthalten keine Vertices.")
    minimum = tuple(min(coordinate[axis] for coordinate in coordinates) for axis in range(3))
    maximum = tuple(max(coordinate[axis] for coordinate in coordinates) for axis in range(3))
    return minimum, maximum


def _normalize_bottom(objects):
    minimum, _maximum = _mesh_bounds(objects)
    z_offset = -minimum[2]
    if abs(z_offset) > 1e-10:
        transform = Matrix.Translation((0.0, 0.0, z_offset))
        for obj in objects:
            obj.data.transform(transform)
            obj.data.update()


def _merge_components(prepared, token):
    materials = []
    material_indices = {}
    vertices = []
    faces = []
    face_material_indices = []
    face_smoothing = []

    for component in prepared.components:
        obj = component.export_object
        mesh = obj.data
        vertex_offset = len(vertices)
        vertices.extend(tuple(vertex.co) for vertex in mesh.vertices)

        local_to_global = {}
        for slot_index, material in enumerate(mesh.materials):
            if material is None:
                continue
            pointer = material.as_pointer()
            global_index = material_indices.get(pointer)
            if global_index is None:
                global_index = len(materials)
                material_indices[pointer] = global_index
                materials.append(material)
            local_to_global[slot_index] = global_index

        for polygon in mesh.polygons:
            faces.append(tuple(vertex_offset + index for index in polygon.vertices))
            face_material_indices.append(local_to_global.get(polygon.material_index, 0))
            face_smoothing.append(bool(polygon.use_smooth))

    merged_mesh = None
    merged_object = None
    try:
        merged_mesh = bpy.data.meshes.new(f"{prepared.spec.asset_name}_Mesh")
        merged_mesh.from_pydata(vertices, (), faces)
        for material in materials:
            merged_mesh.materials.append(material)
        for polygon, material_index, smooth in zip(
            merged_mesh.polygons,
            face_material_indices,
            face_smoothing,
        ):
            polygon.material_index = material_index
            polygon.use_smooth = smooth
        if merged_mesh.validate(clean_customdata=False):
            raise RuntimeError("Zusammengeführtes Exportmesh enthielt ungültige Daten.")
        merged_mesh.update(calc_edges=True)

        merged_object = bpy.data.objects.new(prepared.spec.asset_name, merged_mesh)
        prepared.collection.objects.link(merged_object)
        merged_object.matrix_world = Matrix.Identity(4)
        for key in prepared.source_root.keys():
            merged_object[key] = prepared.source_root[key]
        apply_object_metadata(
            merged_object,
            asset_id=prepared.spec.generator_id,
            variant=prepared.source_root.get(ASSET_VARIANT_PROPERTY, "default"),
            instance_id=prepared.source_root[INSTANCE_ID_PROPERTY],
            component_role="MERGED_EXPORT",
            export_role=EXPORT_ROLE_VISIBLE,
            temporary=True,
        )
        merged_object[EXPORT_ASSET_PROPERTY] = prepared.spec.asset_name
        roles = sorted(
            {
                component.material_role
                for component in prepared.components
                if component.material_role
            }
        )
        merged_object["blender_tool_material_roles"] = json.dumps(roles)
        merged_object["blender_tool_component_count"] = len(prepared.components)
    except Exception:
        if merged_object is not None and bpy.data.objects.get(merged_object.name) is merged_object:
            bpy.data.objects.remove(merged_object, do_unlink=True)
        if merged_mesh is not None and merged_mesh.users == 0:
            bpy.data.meshes.remove(merged_mesh)
        raise

    for component in prepared.components:
        _remove_object_and_mesh(component.export_object)
        component.export_object = None
    prepared.visible_objects = [merged_object]


def _finalize_component_metadata(components):
    for component in components:
        obj = component.export_object
        component.vertex_count = len(obj.data.vertices)
        component.polygon_count = len(obj.data.polygons)
        component.material_names = tuple(
            material.name for material in obj.data.materials if material is not None
        )


def prepare_asset(context, generator_id, config, *, lod_index=0, instance_id=None):
    """Create evaluated, transformed temporary copies for one generator asset."""
    scene = getattr(context, "scene", None)
    if scene is None:
        raise UnrealExportValidationError("Keine aktive Blender-Szene verfügbar.")
    base_spec = get_asset_export_spec(generator_id)
    spec = (
        base_spec
        if lod_index == 0
        else replace(
            base_spec,
            asset_name=lod_asset_name(base_spec.asset_name, lod_index),
        )
    )
    root, source_components = _find_source_asset(
        generator_id,
        lod_index,
        instance_id=instance_id,
    )
    token = uuid.uuid4().hex
    collection = bpy.data.collections.new(f"{TEMP_COLLECTION_PREFIX}{token}")
    try:
        scene.collection.children.link(collection)
    except Exception:
        bpy.data.collections.remove(collection)
        raise
    prepared = PreparedAsset(
        spec=spec,
        source_root=root,
        collection=collection,
        lod_index=lod_index,
        lod_metadata=read_lod_result(root) if lod_index else {},
    )

    try:
        for index, source in enumerate(source_components):
            duplicate = _copy_component(source, root, collection, token, index)
            prepared.components.append(
                PreparedComponent(
                    source_object=source,
                    source_name=source.name,
                    export_object=duplicate,
                    material_role=source.get(MATERIAL_ROLE_PROPERTY),
                    component_role=source.get(COMPONENT_ROLE_PROPERTY, "COMPONENT"),
                    export_role=source.get(EXPORT_ROLE_PROPERTY, EXPORT_ROLE_VISIBLE),
                    collision_role=source.get(COLLISION_ROLE_PROPERTY, COLLISION_ROLE_NONE),
                    vertex_count=0,
                    polygon_count=0,
                    material_names=(),
                )
            )

        context.view_layer.update()
        depsgraph = context.evaluated_depsgraph_get()
        for component in prepared.components:
            duplicate = component.export_object
            if config.apply_modifiers:
                _apply_modifiers_to_copy(duplicate, depsgraph)
            else:
                _clear_modifiers(duplicate)
            duplicate.data.transform(duplicate.matrix_world)
            duplicate.data.update()
            duplicate.matrix_world = Matrix.Identity(4)

        component_objects = [component.export_object for component in prepared.components]
        _normalize_bottom(component_objects)
        _finalize_component_metadata(prepared.components)
        minimum, maximum = _mesh_bounds(component_objects)
        prepared.bounds_min = minimum
        prepared.bounds_max = maximum
        prepared.dimensions_m = {
            "width": float(maximum[0] - minimum[0]),
            "depth": float(maximum[1] - minimum[1]),
            "height": float(maximum[2] - minimum[2]),
        }

        if config.generate_simple_collision and lod_index == 0:
            from .collision_generation import create_simple_collision

            prepared.collision_objects = create_simple_collision(prepared)

        if config.merge_components:
            _merge_components(prepared, token)
        else:
            prepared.visible_objects = [
                component.export_object for component in prepared.components
            ]
        return prepared
    except Exception:
        cleanup_prepared_asset(prepared)
        raise


@contextmanager
def prepared_asset(context, generator_id, config, *, lod_index=0, instance_id=None):
    """Yield one prepared asset and guarantee complete temporary cleanup."""
    prepared = prepare_asset(
        context,
        generator_id,
        config,
        lod_index=lod_index,
        instance_id=instance_id,
    )
    try:
        yield prepared
    finally:
        cleanup_prepared_asset(prepared)


def temporary_collection_names():
    """Expose current temporary collections for diagnostics and smoke tests."""
    return tuple(
        collection.name
        for collection in bpy.data.collections
        if collection.name.startswith(TEMP_COLLECTION_PREFIX)
    )
