"""Blender 4.5 headless integration coverage for the Public Trash Can."""

import json
import math
from pathlib import Path
import re
import sys
import tempfile


sys.dont_write_bytecode = True
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT.parent))

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import BlenderTool  # noqa: E402
from BlenderTool.assets.metadata import (  # noqa: E402
    ASSET_VARIANT_PROPERTY,
    COMPONENT_ROLE_PROPERTY,
    INSTANCE_ID_PROPERTY,
    PARAMETER_VALUES_PROPERTY,
)
from BlenderTool.assets.registry import get_asset_registry  # noqa: E402
from BlenderTool.export.export_config import UnrealExportConfig  # noqa: E402
from BlenderTool.export.export_preparation import (  # noqa: E402
    prepared_asset,
    temporary_collection_names,
)
from BlenderTool.export.fbx_exporter import export_lamp_type  # noqa: E402
from BlenderTool.generators.public_trash_can_generator import (  # noqa: E402
    PUBLIC_TRASH_CAN_GENERATOR_ID,
    resolve_public_trash_can_style,
)
from BlenderTool.materials.material_factory import (  # noqa: E402
    MATERIAL_STYLE_SIGNATURE_PROPERTY,
)
from BlenderTool.materials.material_profiles import (  # noqa: E402
    MATERIAL_PROFILES,
    get_material_profile,
)
from BlenderTool.materials.material_roles import (  # noqa: E402
    MATERIAL_PROFILE_PROPERTY,
    MATERIAL_ROLE_PROPERTY,
)
from BlenderTool.properties.public_trash_can_properties import (  # noqa: E402
    FLARED_OPEN_TOP_VARIANT,
    PUBLIC_TRASH_CAN_PARAMETER_SPECS,
    get_public_trash_can_parameters,
)
from BlenderTool.properties.tool_properties import apply_style_preset  # noqa: E402
from BlenderTool.styles.style_config import (  # noqa: E402
    STYLE_PARAMETER_NAMES,
    get_style_settings,
)
from BlenderTool.utils.collection_utils import (  # noqa: E402
    get_generated_objects,
    remove_generated_objects,
)


PRESETS = (
    "GROUNDED_STYLIZED",
    "MORE_REALISTIC",
    "MORE_SIMPLIFIED",
)
BASE_ROLES = {
    "BODY_SLATS",
    "UPPER_FLARED_SLATS",
    "TOP_RING",
    "UPPER_BODY_RING",
    "BOTTOM_RING",
    "BASE",
    "INNER_LINER",
}


def _definition():
    return get_asset_registry().get(PUBLIC_TRASH_CAN_GENERATOR_ID)


def _root(instance_id=None):
    roots = [
        obj
        for obj in get_generated_objects(PUBLIC_TRASH_CAN_GENERATOR_ID, instance_id)
        if obj.type == "EMPTY"
    ]
    assert len(roots) == 1, [obj.name for obj in roots]
    return roots[0]


def _by_role(root):
    return {
        child[COMPONENT_ROLE_PROPERTY]: child
        for child in root.children
        if child.type == "MESH"
    }


def _mesh_signature(root):
    return tuple(
        (
            child[COMPONENT_ROLE_PROPERTY],
            tuple(
                tuple(round(float(value), 7) for value in vertex.co)
                for vertex in child.data.vertices
            ),
            tuple(tuple(polygon.vertices) for polygon in child.data.polygons),
            tuple(
                (
                    modifier.type,
                    round(float(getattr(modifier, "width", 0.0)), 7),
                    int(getattr(modifier, "segments", 0)),
                )
                for modifier in child.modifiers
            ),
        )
        for child in sorted(root.children, key=lambda obj: obj[COMPONENT_ROLE_PROPERTY])
        if child.type == "MESH"
    )


def _source_snapshot():
    return tuple(
        (
            obj.as_pointer(),
            obj.name,
            obj.parent.as_pointer() if obj.parent else None,
            tuple(float(value) for row in obj.matrix_world for value in row),
            tuple(tuple(float(value) for value in vertex.co) for vertex in obj.data.vertices)
            if obj.type == "MESH"
            else (),
        )
        for obj in sorted(
            get_generated_objects(PUBLIC_TRASH_CAN_GENERATOR_ID),
            key=lambda value: value.name,
        )
    )


def _vertex_islands(obj):
    adjacency = {vertex.index: set() for vertex in obj.data.vertices}
    for edge in obj.data.edges:
        first, second = edge.vertices
        adjacency[first].add(second)
        adjacency[second].add(first)
    remaining = set(adjacency)
    islands = []
    while remaining:
        seed = remaining.pop()
        pending = [seed]
        indices = {seed}
        while pending:
            current = pending.pop()
            for following in adjacency[current]:
                if following in remaining:
                    remaining.remove(following)
                    indices.add(following)
                    pending.append(following)
        islands.append(tuple(obj.data.vertices[index].co.copy() for index in indices))
    return tuple(islands)


def _assert_radial_islands(obj, expected_count):
    islands = _vertex_islands(obj)
    assert len(islands) == expected_count, (obj.name, len(islands), expected_count)
    assert all(len(island) == 8 for island in islands)
    angles = sorted(
        math.atan2(
            sum(vertex.y for vertex in island),
            sum(vertex.x for vertex in island),
        )
        % math.tau
        for island in islands
    )
    gaps = [
        (angles[(index + 1) % len(angles)] - angle) % math.tau
        for index, angle in enumerate(angles)
    ]
    expected_gap = math.tau / expected_count
    assert max(abs(gap - expected_gap) for gap in gaps) < 1e-5


def _assert_mesh_quality(root):
    raw_vertices = 0
    for obj in root.children:
        if obj.type != "MESH":
            continue
        raw_vertices += len(obj.data.vertices)
        assert obj.parent is root
        assert obj.location.length < 1e-8
        assert obj.rotation_euler.to_matrix().is_identity
        assert all(abs(value - 1.0) < 1e-8 for value in obj.scale)
        mesh_copy = obj.data.copy()
        try:
            assert not mesh_copy.validate(clean_customdata=False), obj.name
        finally:
            bpy.data.meshes.remove(mesh_copy)
        face_signatures = set()
        for polygon in obj.data.polygons:
            coordinates = tuple(
                sorted(
                    tuple(round(float(value), 8) for value in obj.data.vertices[index].co)
                    for index in polygon.vertices
                )
            )
            assert coordinates not in face_signatures, (obj.name, "duplicate face")
            face_signatures.add(coordinates)
        bm = bmesh.new()
        try:
            bm.from_mesh(obj.data)
            bm.normal_update()
            assert bm.verts and bm.faces, obj.name
            assert all(vertex.link_edges for vertex in bm.verts), obj.name
            assert all(edge.is_manifold for edge in bm.edges), obj.name
            assert all(face.calc_area() > 1e-12 for face in bm.faces), obj.name
            assert bm.calc_volume(signed=True) > 1e-10, obj.name
            assert not bmesh.ops.find_doubles(
                bm,
                verts=bm.verts,
                dist=1e-8,
            )["targetmap"], obj.name
        finally:
            bm.free()
    return raw_vertices


def _assert_open_hollow_construction(root, parameters):
    components = _by_role(root)
    top_ring = components["TOP_RING"]
    threshold = parameters.total_height - parameters.top_ring_thickness - 1e-6
    for polygon in top_ring.data.polygons:
        coordinates = [top_ring.data.vertices[index].co for index in polygon.vertices]
        if min(vertex.z for vertex in coordinates) < threshold:
            continue
        assert not (
            min(vertex.x for vertex in coordinates) <= 0.0 <= max(vertex.x for vertex in coordinates)
            and min(vertex.y for vertex in coordinates) <= 0.0 <= max(vertex.y for vertex in coordinates)
        ), "A top-ring face closes the insertion opening."

    liner = components["INNER_LINER"]
    bm = bmesh.new()
    try:
        bm.from_mesh(liner.data)
        bm.normal_update()
        radial_alignment = []
        for face in bm.faces:
            center = face.calc_center_median()
            radial = Vector((center.x, center.y, 0.0))
            if radial.length <= 1e-8 or abs(face.normal.z) > 0.45:
                continue
            radial.normalize()
            radial_alignment.append(face.normal.dot(radial))
        assert any(value > 0.70 for value in radial_alignment)
        assert any(value < -0.70 for value in radial_alignment)
    finally:
        bm.free()


def _assert_closed_convex_collision(obj):
    assert obj.type == "MESH"
    assert not obj.data.materials
    bm = bmesh.new()
    try:
        bm.from_mesh(obj.data)
        bm.normal_update()
        assert all(edge.is_manifold for edge in bm.edges)
        assert bm.calc_volume(signed=True) > 1e-10
        tolerance = max(float(obj.dimensions.length), 1.0) * 1e-6
        for face in bm.faces:
            origin = face.verts[0].co
            distances = [face.normal.dot(vertex.co - origin) for vertex in bm.verts]
            assert not (min(distances) < -tolerance and max(distances) > tolerance)
    finally:
        bm.free()


def _assert_registration_and_defaults(settings):
    definition = _definition()
    assert definition.display_name == "Public Trash Can"
    assert definition.category == "Street Furniture"
    assert tuple(variant.identifier for variant in definition.variants) == (
        FLARED_OPEN_TOP_VARIANT,
    )
    assert definition.default_variant == FLARED_OPEN_TOP_VARIANT
    assert set(definition.material_roles) == {
        "PAINTED_METAL", "METAL_DECORATIVE", "METAL_PRIMARY"
    }
    assert definition.material_profile_id == PUBLIC_TRASH_CAN_GENERATOR_ID
    assert definition.collision_strategy.identifier == "simple_ucx"
    assert definition.export_behavior.asset_name == "SM_PublicTrashCan"
    assert definition.generator_version == "0.15.0"
    assert definition.manifest_metadata["open_top"] is True
    assert definition.manifest_metadata["reference_image_packaged"] is False

    settings.lamp_asset_type = "PUBLIC_TRASH_CAN"
    settings.asset_variant = FLARED_OPEN_TOP_VARIANT
    properties = settings.public_trash_can
    for name, spec in PUBLIC_TRASH_CAN_PARAMETER_SPECS.items():
        actual = getattr(properties, name)
        if isinstance(spec.default, bool):
            assert bool(actual) is spec.default
        else:
            assert abs(float(actual) - float(spec.default)) < 1e-6, name
    parameters = get_public_trash_can_parameters(bpy.context)
    for key, expected in {
        "width": 0.68,
        "depth": 0.68,
        "height": 1.0,
    }.items():
        assert abs(parameters.overall_dimensions()[key] - expected) < 1e-6

    generator_source = (
        PROJECT_ROOT / "generators" / "public_trash_can_generator.py"
    ).read_text(encoding="utf-8")
    for preset in PRESETS:
        assert preset not in generator_source
    common_sources = [
        path
        for folder in ("export", "operators", "ui", "styles")
        for path in (PROJECT_ROOT / folder).glob("*.py")
    ]
    forbidden = re.compile(r"\b(?:if|elif|match|case)\b[^\n]*public_trash_can")
    for source in common_sources:
        assert not forbidden.search(source.read_text(encoding="utf-8")), source


def _assert_variant(root, expected_roles):
    assert root[ASSET_VARIANT_PROPERTY] == FLARED_OPEN_TOP_VARIANT
    assert root.location.length < 1e-8
    assert root[PARAMETER_VALUES_PROPERTY]
    roles = {child[COMPONENT_ROLE_PROPERTY] for child in root.children}
    assert roles == set(expected_roles), roles
    _assert_mesh_quality(root)
    material_by_role = {}
    for child in root.children:
        assert child.get(MATERIAL_PROFILE_PROPERTY) == PUBLIC_TRASH_CAN_GENERATOR_ID
        role = child.get(MATERIAL_ROLE_PROPERTY)
        assert role in {"PAINTED_METAL", "METAL_DECORATIVE", "METAL_PRIMARY"}
        assert len(child.data.materials) == 1
        material = child.data.materials[0]
        assert material.get(MATERIAL_ROLE_PROPERTY) == role
        pointer = material_by_role.setdefault(role, material.as_pointer())
        assert material.as_pointer() == pointer
    assert len(material_by_role) == 3
    return roles


def _assert_styles(settings):
    metrics = {}
    expected_counts = {
        "GROUNDED_STYLIZED": 32,
        "MORE_REALISTIC": 38,
        "MORE_SIMPLIFIED": 24,
    }
    for preset in PRESETS:
        remove_generated_objects(PUBLIC_TRASH_CAN_GENERATOR_ID)
        apply_style_preset(settings.style, preset)
        parameters = get_public_trash_can_parameters(bpy.context)
        resolved = resolve_public_trash_can_style(
            get_style_settings(bpy.context), parameters
        )
        root = _definition().create_generator(
            variant=FLARED_OPEN_TOP_VARIANT
        ).generate(bpy.context, variant=FLARED_OPEN_TOP_VARIANT)
        expected_roles = set(BASE_ROLES)
        if resolved.include_liner_rim:
            expected_roles.add("LINER_RIM")
        _assert_variant(root, expected_roles)
        _assert_open_hollow_construction(root, parameters)
        components = _by_role(root)
        assert resolved.slat_count == expected_counts[preset]
        _assert_radial_islands(components["BODY_SLATS"], resolved.slat_count)
        _assert_radial_islands(
            components["UPPER_FLARED_SLATS"], resolved.slat_count
        )
        assert len(components["TOP_RING"].data.vertices) == resolved.ring_segments * 4

        config = UnrealExportConfig(
            tempfile.gettempdir(),
            merge_components=True,
            apply_modifiers=True,
            generate_simple_collision=True,
            export_json_manifest=False,
            overwrite_existing_files=True,
        )
        with prepared_asset(
            bpy.context, PUBLIC_TRASH_CAN_GENERATOR_ID, config
        ) as prepared:
            evaluated_vertices = sum(
                component.vertex_count for component in prepared.components
            )
            assert abs(prepared.bounds_min[2]) < 1e-8
            assert abs(prepared.dimensions_m["width"] - 0.68) < 2e-4
            assert abs(prepared.dimensions_m["depth"] - 0.68) < 2e-4
            assert abs(prepared.dimensions_m["height"] - 1.0) < 2e-4
            assert len(prepared.collision_objects) == 1
            collision = prepared.collision_objects[0]
            assert collision["blender_tool_collision_shape"] == "BODY"
            _assert_closed_convex_collision(collision)
            if preset == "MORE_SIMPLIFIED":
                assert evaluated_vertices < 2000, (preset, evaluated_vertices)
            elif preset == "GROUNDED_STYLIZED":
                assert evaluated_vertices < 4500, (
                    preset,
                    evaluated_vertices,
                    [(component.component_role, component.vertex_count) for component in prepared.components],
                )
            else:
                assert evaluated_vertices < 7000, (preset, evaluated_vertices)
            metrics[preset] = (
                len(root.children),
                sum(len(child.data.vertices) for child in root.children),
                evaluated_vertices,
                resolved.slat_count,
                resolved.ring_segments,
            )
    assert len(set(metrics.values())) == 3
    return metrics


def _assert_liner_toggle(settings):
    remove_generated_objects(PUBLIC_TRASH_CAN_GENERATOR_ID)
    apply_style_preset(settings.style, "GROUNDED_STYLIZED")
    settings.public_trash_can.inner_liner = False
    try:
        root = _definition().create_generator().generate(
            bpy.context,
            variant=FLARED_OPEN_TOP_VARIANT,
        )
        roles = {child[COMPONENT_ROLE_PROPERTY] for child in root.children}
        assert "INNER_LINER" not in roles
        assert "LINER_RIM" not in roles
        assert root["blender_tool_inner_liner_enabled"] is False
        values = json.loads(root[PARAMETER_VALUES_PROPERTY])
        assert values["inner_liner"] is False
    finally:
        settings.public_trash_can.inner_liner = True


def _assert_style_name_independence(settings):
    remove_generated_objects(PUBLIC_TRASH_CAN_GENERATOR_ID)
    apply_style_preset(settings.style, "GROUNDED_STYLIZED")
    values = {name: getattr(settings.style, name) for name in STYLE_PARAMETER_NAMES}
    first = _definition().create_generator().generate(
        bpy.context,
        variant=FLARED_OPEN_TOP_VARIANT,
    )
    first_signature = _mesh_signature(first)
    remove_generated_objects(PUBLIC_TRASH_CAN_GENERATOR_ID)

    apply_style_preset(settings.style, "MORE_REALISTIC")
    for name, value in values.items():
        setattr(settings.style, name, value)
    assert settings.style.preset == "MORE_REALISTIC"
    second = _definition().create_generator().generate(
        bpy.context,
        variant=FLARED_OPEN_TOP_VARIANT,
    )
    assert _mesh_signature(second) == first_signature


def _assert_lifecycle_and_isolation(settings):
    remove_generated_objects()
    apply_style_preset(settings.style, "GROUNDED_STYLIZED")
    classic = get_asset_registry().get("classic_street_lamp")
    lamp_root = classic.create_generator().generate(bpy.context)
    bench_root = get_asset_registry().get("park_bench").create_generator(
        variant="backless"
    ).generate(bpy.context, variant="backless")
    protected = {
        obj.as_pointer()
        for asset_id in ("classic_street_lamp", "park_bench")
        for obj in get_generated_objects(asset_id)
    }
    definition = _definition()
    first = definition.create_generator().generate(
        bpy.context, variant=FLARED_OPEN_TOP_VARIANT
    )
    second = definition.create_generator().generate(
        bpy.context, variant=FLARED_OPEN_TOP_VARIANT
    )
    first_id = first[INSTANCE_ID_PROPERTY]
    second_id = second[INSTANCE_ID_PROPERTY]
    assert first_id != second_id
    first.matrix_world = Matrix.Translation((2.0, -1.1, 0.4)) @ Matrix.Rotation(
        0.31, 4, "Z"
    )
    first_matrix = first.matrix_world.copy()
    second_pointers = {
        obj.as_pointer()
        for obj in get_generated_objects(PUBLIC_TRASH_CAN_GENERATOR_ID, second_id)
    }
    generator = definition.create_generator()
    replacement, removed = generator.regenerate(bpy.context, instance_id=first_id)
    assert removed > 0
    assert replacement[INSTANCE_ID_PROPERTY] == first_id
    assert all(
        abs(left - right) < 1e-8
        for left, right in zip(
            (value for row in replacement.matrix_world for value in row),
            (value for row in first_matrix for value in row),
        )
    )
    replacement, removed_again = generator.regenerate(
        bpy.context, instance_id=first_id
    )
    assert removed_again > 0
    assert replacement[INSTANCE_ID_PROPERTY] == first_id
    assert {
        obj.as_pointer()
        for obj in get_generated_objects(PUBLIC_TRASH_CAN_GENERATOR_ID, second_id)
    } == second_pointers
    assert generator.delete(bpy.context, instance_id=first_id) > 0
    assert get_generated_objects(PUBLIC_TRASH_CAN_GENERATOR_ID, second_id)
    current_protected = {
        obj.as_pointer()
        for asset_id in ("classic_street_lamp", "park_bench")
        for obj in get_generated_objects(asset_id)
    }
    assert current_protected == protected
    assert bpy.data.objects.get(lamp_root.name) is lamp_root
    assert bpy.data.objects.get(bench_root.name) is bench_root
    assert generator.delete(bpy.context, instance_id=second_id) > 0
    assert not get_generated_objects(PUBLIC_TRASH_CAN_GENERATOR_ID)
    assert not temporary_collection_names()


def _assert_material_tuning(settings):
    remove_generated_objects()
    settings.lamp_asset_type = "PUBLIC_TRASH_CAN"
    apply_style_preset(settings.style, "GROUNDED_STYLIZED")
    old_profiles = {
        identifier: tuple(profile.definitions.items())
        for identifier, profile in MATERIAL_PROFILES.items()
        if identifier != PUBLIC_TRASH_CAN_GENERATOR_ID
    }
    root = _definition().create_generator().generate(
        bpy.context,
        variant=FLARED_OPEN_TOP_VARIANT,
    )
    geometry_before = _mesh_signature(root)
    painted = next(
        material
        for material in bpy.data.materials
        if material.get(MATERIAL_PROFILE_PROPERTY) == PUBLIC_TRASH_CAN_GENERATOR_ID
        and material.get(MATERIAL_ROLE_PROPERTY) == "PAINTED_METAL"
    )
    pointer = painted.as_pointer()
    signature = painted[MATERIAL_STYLE_SIGNATURE_PROPERTY]
    tuning = settings.public_trash_can_material_tuning
    tuning.metal_brightness = 0.84
    tuning.roughness_offset = 0.11
    tuning.metallic_offset = -0.08
    tuning.surface_structure_strength = 0.55
    assert bpy.ops.blendertool.apply_material_tuning() == {"FINISHED"}
    assert painted.as_pointer() == pointer
    assert painted[MATERIAL_STYLE_SIGNATURE_PROPERTY] != signature
    assert _mesh_signature(root) == geometry_before
    assert old_profiles == {
        identifier: tuple(profile.definitions.items())
        for identifier, profile in MATERIAL_PROFILES.items()
        if identifier != PUBLIC_TRASH_CAN_GENERATOR_ID
    }
    assert bpy.ops.blendertool.reset_material_defaults() == {"FINISHED"}


def _assert_exports_and_manifest(settings):
    remove_generated_objects()
    settings.lamp_asset_type = "PUBLIC_TRASH_CAN"
    settings.asset_variant = FLARED_OPEN_TOP_VARIANT
    apply_style_preset(settings.style, "GROUNDED_STYLIZED")
    root = _definition().create_generator().generate(
        bpy.context,
        variant=FLARED_OPEN_TOP_VARIANT,
    )
    instance_id = root[INSTANCE_ID_PROPERTY]
    source_before = _source_snapshot()
    with tempfile.TemporaryDirectory(prefix="blendertool_public_trash_can_export_") as name:
        directory = Path(name)
        merged_config = UnrealExportConfig(
            str(directory),
            merge_components=True,
            apply_modifiers=True,
            generate_simple_collision=True,
            export_json_manifest=True,
            overwrite_existing_files=True,
        )
        merged = export_lamp_type(
            bpy.context,
            PUBLIC_TRASH_CAN_GENERATOR_ID,
            merged_config,
        )
        assert merged.fbx_path.is_file() and merged.fbx_path.stat().st_size > 0
        manifest = json.loads(merged.manifest_path.read_text(encoding="utf-8"))
        assert manifest["asset_id"] == PUBLIC_TRASH_CAN_GENERATOR_ID
        assert manifest["asset_type"] == "Public Trash Can"
        assert manifest["asset_category"] == "Street Furniture"
        assert manifest["asset_variant"] == FLARED_OPEN_TOP_VARIANT
        assert manifest["instance_id"] == instance_id
        assert manifest["generator_version"] == "0.15.0"
        assert manifest["asset_metadata"]["open_top"] is True
        parameters = manifest["parameters"]
        assert abs(parameters["total_height"] - 1.0) < 1e-6
        assert abs(parameters["body_diameter"] - 0.60) < 1e-6
        assert abs(parameters["maximum_outer_diameter"] - 0.68) < 1e-6
        assert abs(parameters["opening_diameter"] - 0.48) < 1e-6
        assert parameters["requested_slat_count"] == 32
        assert parameters["slat_count"] == 32
        assert abs(parameters["flare_angle"] - 8.5) < 1e-6
        assert parameters["inner_liner"] is True
        assert set(manifest["material_roles"]) == {
            "PAINTED_METAL", "METAL_DECORATIVE", "METAL_PRIMARY"
        }
        assert set(manifest["component_roles"]) == {
            child[COMPONENT_ROLE_PROPERTY] for child in root.children
        }
        assert manifest["merged"] is True
        assert manifest["collision_generated"] is True
        assert [entry["shape"] for entry in manifest["collision_components"]] == [
            "BODY"
        ]
        assert manifest["exported_objects"][0] == "SM_PublicTrashCan"
        assert manifest["pivot"]["contract"] == "bottom_center_ground_level"
        assert manifest["pivot"]["export_location_m"] == [0.0, 0.0, 0.0]
        assert abs(manifest["pivot"]["ground_z_m"]) < 1e-8
        assert set(manifest["dimensions_m"]) == {"width", "depth", "height"}
        assert len(merged.collision_names) == 1
        assert _source_snapshot() == source_before
        assert not temporary_collection_names()

        components_directory = directory / "components"
        components_directory.mkdir()
        component_config = UnrealExportConfig(
            str(components_directory),
            merge_components=False,
            apply_modifiers=True,
            generate_simple_collision=False,
            export_json_manifest=True,
            overwrite_existing_files=True,
        )
        component_result = export_lamp_type(
            bpy.context,
            PUBLIC_TRASH_CAN_GENERATOR_ID,
            component_config,
        )
        assert len(component_result.object_states) == len(root.children)
        assert not component_result.collision_names
        assert all(state.material_names for state in component_result.object_states)
        component_manifest = json.loads(
            component_result.manifest_path.read_text(encoding="utf-8")
        )
        assert component_manifest["merged"] is False
        assert component_manifest["collision_generated"] is False
        assert _source_snapshot() == source_before
        assert not temporary_collection_names()


def _assert_controlled_validation(settings):
    properties = settings.public_trash_can
    original_opening = properties.opening_diameter
    properties.opening_diameter = 0.66
    try:
        _definition().create_generator().generate(
            bpy.context,
            variant=FLARED_OPEN_TOP_VARIANT,
        )
    except ValueError as exc:
        assert "Opening diameter" in str(exc)
    else:
        raise AssertionError("Invalid top-ring opening was accepted.")
    finally:
        properties.opening_diameter = original_opening


def main():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    BlenderTool.register()
    try:
        settings = bpy.context.scene.blender_tool
        _assert_registration_and_defaults(settings)
        style_metrics = _assert_styles(settings)
        _assert_liner_toggle(settings)
        _assert_style_name_independence(settings)
        _assert_lifecycle_and_isolation(settings)
        _assert_material_tuning(settings)
        _assert_exports_and_manifest(settings)
        _assert_controlled_validation(settings)
        profile = get_material_profile(PUBLIC_TRASH_CAN_GENERATOR_ID)
        assert set(profile.definitions) == {
            "PAINTED_METAL", "METAL_DECORATIVE", "METAL_PRIMARY"
        }
        print("PUBLIC_TRASH_CAN_STYLE_METRICS", style_metrics)
        print("PUBLIC_TRASH_CAN_REGISTRY_OK")
        print("PUBLIC_TRASH_CAN_RADIAL_GEOMETRY_OK")
        print("PUBLIC_TRASH_CAN_OPEN_HOLLOW_LINER_OK")
        print("PUBLIC_TRASH_CAN_STYLE_VALUE_INDEPENDENCE_OK")
        print("PUBLIC_TRASH_CAN_MATERIAL_TUNING_OK")
        print("PUBLIC_TRASH_CAN_LIFECYCLE_OK")
        print("PUBLIC_TRASH_CAN_COLLISION_EXPORT_MANIFEST_OK")
        print("BLENDERTOOL_PUBLIC_TRASH_CAN_TEST_OK")
    finally:
        remove_generated_objects()
        BlenderTool.unregister()
    assert not temporary_collection_names()


if __name__ == "__main__":
    main()
