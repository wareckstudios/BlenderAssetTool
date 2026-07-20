"""Blender 4.5 coverage for modular-road contract Phase 1."""

import json
from pathlib import Path
import subprocess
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
    COMPONENT_ROLE_PROPERTY,
    INSTANCE_ID_PROPERTY,
    LOD_INDEX_PROPERTY,
    PARAMETER_VALUES_PROPERTY,
)
from BlenderTool.assets.registry import get_asset_registry  # noqa: E402
from BlenderTool.batch.service import run_batch, validate_batch  # noqa: E402
from BlenderTool.export.export_config import UnrealExportConfig  # noqa: E402
from BlenderTool.export.export_preparation import (  # noqa: E402
    prepared_asset,
    temporary_collection_names,
)
from BlenderTool.export.fbx_exporter import export_lamp_type  # noqa: E402
from BlenderTool.generators.road_straight_generator import (  # noqa: E402
    ROAD_STRAIGHT_GENERATOR_ID,
)
from BlenderTool.lod.generation import (  # noqa: E402
    generate_lods,
    persistent_lod_roots,
)
from BlenderTool.lod.model import default_lod_configuration  # noqa: E402
from BlenderTool.materials.material_roles import (  # noqa: E402
    MATERIAL_PROFILE_PROPERTY,
    MATERIAL_ROLE_PROPERTY,
)
from BlenderTool.properties.tool_properties import ROAD_STRAIGHT_ASSET_TYPE  # noqa: E402
from BlenderTool.roads.contract import (  # noqa: E402
    CURB_LEFT_ROLE,
    CURB_RIGHT_ROLE,
    ROAD_CONTRACT,
    ROAD_MARKINGS_ROLE,
    ROAD_SURFACE_ROLE,
    SIDEWALK_LEFT_ROLE,
    SIDEWALK_RIGHT_ROLE,
    SUPPORTED_PROFILE_IDS,
    RoadProfileOptions,
    collision_specs,
    component_specs,
    connection_records,
    marking_intervals,
    profile_identifier,
    quantize_length,
    road_manifest_data,
)
from BlenderTool.utils.collection_utils import (  # noqa: E402
    get_generated_objects,
    remove_generated_objects,
)


TOLERANCE = ROAD_CONTRACT.dimension_tolerance_m


def _close(actual, expected, tolerance=TOLERANCE):
    assert abs(float(actual) - float(expected)) <= tolerance, (actual, expected)


def _bounds(obj):
    coordinates = tuple(vertex.co for vertex in obj.data.vertices)
    return (
        tuple(min(value[axis] for value in coordinates) for axis in range(3)),
        tuple(max(value[axis] for value in coordinates) for axis in range(3)),
    )


def _role_map(root):
    return {
        child[COMPONENT_ROLE_PROPERTY]: child
        for child in root.children
        if child.type == "MESH"
    }


def _mesh_signature(root):
    values = []
    for child in sorted(root.children, key=lambda item: item[COMPONENT_ROLE_PROPERTY]):
        values.append(
            (
                child[COMPONENT_ROLE_PROPERTY],
                child.name,
                tuple(tuple(round(float(value), 8) for value in vertex.co) for vertex in child.data.vertices),
                tuple(tuple(polygon.vertices) for polygon in child.data.polygons),
                tuple(material.name for material in child.data.materials),
            )
        )
    return tuple(values)


def _source_snapshot():
    return tuple(
        sorted(
            (
                obj.as_pointer(),
                obj.name,
                obj.data.as_pointer() if obj.type == "MESH" else None,
                tuple(round(float(value), 8) for row in obj.matrix_world for value in row),
            )
            for obj in get_generated_objects()
        )
    )


def _assert_closed_mesh(obj):
    assert obj.type == "MESH"
    assert tuple(obj.scale) == (1.0, 1.0, 1.0)
    assert all(value >= 0.0 for value in obj.scale)
    assert obj.matrix_local == Matrix.Identity(4)
    mesh = obj.data
    mesh.calc_loop_triangles()
    assert mesh.vertices and mesh.polygons and mesh.loop_triangles
    coordinate_keys = [
        tuple(round(float(value), 9) for value in vertex.co)
        for vertex in mesh.vertices
    ]
    assert len(coordinate_keys) == len(set(coordinate_keys)), obj.name
    face_keys = [
        tuple(sorted(coordinate_keys[index] for index in polygon.vertices))
        for polygon in mesh.polygons
    ]
    assert len(face_keys) == len(set(face_keys)), obj.name
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        bm.normal_update()
        assert all(edge.is_manifold for edge in bm.edges), obj.name
        assert all(face.calc_area() > ROAD_CONTRACT.degenerate_area_tolerance_m2 for face in bm.faces)
        assert all(face.normal.length > ROAD_CONTRACT.normal_tolerance for face in bm.faces)
        assert bm.calc_volume(signed=True) > 0.0, obj.name
    finally:
        bm.free()


def _assert_contract():
    assert ROAD_CONTRACT.lane_count == 2
    _close(ROAD_CONTRACT.lane_width_m * 2, ROAD_CONTRACT.roadway_width_m)
    assert ROAD_CONTRACT.local_forward_axis == "+Y"
    assert ROAD_CONTRACT.local_up_axis == "+Z"
    assert ROAD_CONTRACT.material_slot_order == (
        "ASPHALT", "CONCRETE", "ROAD_MARKING"
    )
    assert quantize_length(12.9) == 12.0
    assert quantize_length(13.1) == 14.0
    assert SUPPORTED_PROFILE_IDS == (
        "bt_road_two_lane_v1__sw1_cb1",
        "bt_road_two_lane_v1__sw1_cb0",
        "bt_road_two_lane_v1__sw0_cb0",
    )
    assert profile_identifier(False, True) == SUPPORTED_PROFILE_IDS[-1]
    options = RoadProfileOptions(True, True)
    start, end = connection_records(12.0, options)
    assert start.position_m == (0.0, 0.0, 0.0)
    assert start.outward_direction == (0.0, -1.0, 0.0)
    assert end.position_m == (0.0, 12.0, 0.0)
    assert end.outward_direction == (0.0, 1.0, 0.0)
    assert start.profile_id == end.profile_id == options.identifier
    assert end.position_m[1] % ROAD_CONTRACT.module_grid_m == 0.0
    data = road_manifest_data(
        {"length": 12.0, "road_markings": True, "sidewalks": True, "curbs": True}
    )
    assert data["profile_id"] == options.identifier
    assert data["pivot"]["local_position_m"] == [0.0, 0.0, 0.0]
    assert data["connections"][1]["position_m"] == [0.0, 12.0, 0.0]


def _set_parameters(settings, *, length=12.0, markings=True, sidewalks=True, curbs=True):
    properties = settings.road_straight
    properties.length = length
    properties.road_markings = markings
    properties.sidewalks = sidewalks
    properties.curbs = curbs
    return properties


def _generate(settings, **values):
    _set_parameters(settings, **values)
    definition = get_asset_registry().get(ROAD_STRAIGHT_GENERATOR_ID)
    return definition.create_generator().generate(bpy.context)


def _assert_root_geometry(root, *, length, markings, sidewalks, curbs):
    canonical = RoadProfileOptions(sidewalks, curbs)
    assert tuple(root.location) == (0.0, 0.0, 0.0)
    assert tuple(root.scale) == (1.0, 1.0, 1.0)
    assert root["blender_tool_road_profile_id"] == canonical.identifier
    _close(root["blender_tool_road_length_m"], length)
    stored = json.loads(root[PARAMETER_VALUES_PROPERTY])
    assert stored["sidewalks"] is canonical.sidewalks
    assert stored["curbs"] is canonical.curbs
    assert stored["road_markings"] is markings
    roles = _role_map(root)
    expected_specs = component_specs(length, canonical)
    expected_roles = {spec.role for spec in expected_specs}
    if markings:
        expected_roles.add(ROAD_MARKINGS_ROLE)
    assert set(roles) == expected_roles
    for spec in expected_specs:
        child = roles[spec.role]
        _assert_closed_mesh(child)
        minimum, maximum = _bounds(child)
        for actual, expected in zip(minimum, spec.minimum):
            _close(actual, expected)
        for actual, expected in zip(maximum, spec.maximum):
            _close(actual, expected)
        assert child[MATERIAL_ROLE_PROPERTY] == spec.material_role
        assert child[MATERIAL_PROFILE_PROPERTY] == ROAD_STRAIGHT_GENERATOR_ID
        assert len(child.data.materials) == 1
        assert child.data.materials[0][MATERIAL_ROLE_PROPERTY] == spec.material_role
    if markings:
        child = roles[ROAD_MARKINGS_ROLE]
        _assert_closed_mesh(child)
        minimum, maximum = _bounds(child)
        _close(minimum[0], -ROAD_CONTRACT.marking_width_m * 0.5)
        _close(maximum[0], ROAD_CONTRACT.marking_width_m * 0.5)
        _close(
            minimum[2] - ROAD_CONTRACT.roadway_height_m,
            ROAD_CONTRACT.marking_surface_offset_m,
        )
        _close(maximum[2] - minimum[2], ROAD_CONTRACT.marking_thickness_m)
        assert len(child.data.polygons) == 6 * len(marking_intervals(length))
    assert all(child.parent is root for child in roles.values())


def _assert_profiles(settings):
    cases = (
        (True, True, True),
        (True, False, True),
        (False, False, True),
        (False, True, True),
    )
    signatures = {}
    for sidewalks, curbs, markings in cases:
        remove_generated_objects(ROAD_STRAIGHT_GENERATOR_ID)
        root = _generate(
            settings,
            length=13.1,
            markings=markings,
            sidewalks=sidewalks,
            curbs=curbs,
        )
        canonical = RoadProfileOptions(sidewalks, curbs)
        _assert_root_geometry(
            root,
            length=14.0,
            markings=markings,
            sidewalks=canonical.sidewalks,
            curbs=canonical.curbs,
        )
        assert settings.road_straight.length == 14.0
        assert settings.road_straight.curbs is canonical.curbs
        signatures[(sidewalks, curbs)] = _mesh_signature(root)
    assert signatures[(False, True)] == signatures[(False, False)]
    remove_generated_objects(ROAD_STRAIGHT_GENERATOR_ID)
    no_markings = _generate(
        settings,
        length=12.0,
        markings=False,
        sidewalks=False,
        curbs=False,
    )
    _assert_root_geometry(
        no_markings,
        length=12.0,
        markings=False,
        sidewalks=False,
        curbs=False,
    )
    assert ROAD_MARKINGS_ROLE not in _role_map(no_markings)


def _assert_lifecycle(settings):
    remove_generated_objects()
    lamp = get_asset_registry().get("classic_street_lamp").create_generator().generate(
        bpy.context
    )
    lamp_pointers = {
        obj.as_pointer() for obj in get_generated_objects("classic_street_lamp")
    }
    first = _generate(settings, length=12.0, markings=True, sidewalks=True, curbs=True)
    second = _generate(settings, length=16.0, markings=False, sidewalks=False, curbs=False)
    first_id = first[INSTANCE_ID_PROPERTY]
    second_id = second[INSTANCE_ID_PROPERTY]
    assert first_id != second_id
    second_pointers = {
        obj.as_pointer()
        for obj in get_generated_objects(ROAD_STRAIGHT_GENERATOR_ID, second_id)
    }
    first.matrix_world = Matrix.Translation((5.0, -2.0, 0.0)) @ Matrix.Rotation(0.2, 4, "Z")
    first_matrix = first.matrix_world.copy()
    first_signature = _mesh_signature(first)
    _set_parameters(
        settings,
        length=12.0,
        markings=True,
        sidewalks=True,
        curbs=True,
    )
    replacement, removed = get_asset_registry().get(
        ROAD_STRAIGHT_GENERATOR_ID
    ).create_generator().regenerate(bpy.context, instance_id=first_id)
    assert removed > 0
    assert replacement[INSTANCE_ID_PROPERTY] == first_id
    assert replacement.matrix_world == first_matrix
    assert _mesh_signature(replacement) == first_signature
    assert {
        obj.as_pointer()
        for obj in get_generated_objects(ROAD_STRAIGHT_GENERATOR_ID, second_id)
    } == second_pointers
    assert {obj.as_pointer() for obj in get_generated_objects("classic_street_lamp")} == lamp_pointers
    assert bpy.data.objects.get(lamp.name) is lamp
    generator = get_asset_registry().get(ROAD_STRAIGHT_GENERATOR_ID).create_generator()
    assert generator.delete(bpy.context, instance_id=first_id) > 0
    assert get_generated_objects(ROAD_STRAIGHT_GENERATOR_ID, second_id)
    assert generator.delete(bpy.context, instance_id=second_id) > 0
    assert not get_generated_objects(ROAD_STRAIGHT_GENERATOR_ID)
    return lamp


def _collision_signature(prepared):
    return tuple(
        (
            obj.name,
            obj["blender_tool_collision_shape"],
            tuple(tuple(round(float(value), 8) for value in vertex.co) for vertex in obj.data.vertices),
        )
        for obj in prepared.collision_objects
    )


def _assert_lod_collision_export(settings):
    remove_generated_objects(ROAD_STRAIGHT_GENERATOR_ID)
    root = _generate(settings, length=12.0, markings=True, sidewalks=True, curbs=True)
    instance_id = root[INSTANCE_ID_PROPERTY]
    merged_config = UnrealExportConfig(
        tempfile.gettempdir(),
        merge_components=True,
        apply_modifiers=True,
        generate_simple_collision=True,
        export_json_manifest=False,
        overwrite_existing_files=True,
    )
    with prepared_asset(
        bpy.context,
        ROAD_STRAIGHT_GENERATOR_ID,
        merged_config,
        instance_id=instance_id,
    ) as prepared:
        assert [obj["blender_tool_collision_shape"] for obj in prepared.collision_objects] == [
            value.label for value in collision_specs(12.0, RoadProfileOptions(True, True))
        ]
        assert len(prepared.collision_objects) == 3
        for obj in prepared.collision_objects:
            _assert_closed_mesh(obj)
            assert not obj.data.materials
        collision_before = _collision_signature(prepared)

    result = generate_lods(
        bpy.context,
        ROAD_STRAIGHT_GENERATOR_ID,
        default_lod_configuration("balanced"),
        instance_id=instance_id,
    )
    counts = [level.quality["result_triangles"] for level in result.levels]
    assert result.status == "PASS"
    assert all(level.used_strategy == "NATIVE" for level in result.levels)
    source_count = result.levels[0].quality["source_triangles"]
    assert source_count > counts[0] > counts[1] > counts[2] > 0
    source_roles = _role_map(root)
    for lod_root in persistent_lod_roots(ROAD_STRAIGHT_GENERATOR_ID, instance_id):
        assert lod_root.parent is root
        assert lod_root.matrix_local == Matrix.Identity(4)
        roles = _role_map(lod_root)
        assert set(roles) == set(source_roles)
        for role, source in source_roles.items():
            assert tuple(material.name for material in roles[role].data.materials) == tuple(
                material.name for material in source.data.materials
            )
        road_min, road_max = _bounds(roles[ROAD_SURFACE_ROLE])
        assert road_min == _bounds(source_roles[ROAD_SURFACE_ROLE])[0]
        assert road_max == _bounds(source_roles[ROAD_SURFACE_ROLE])[1]

    with prepared_asset(
        bpy.context,
        ROAD_STRAIGHT_GENERATOR_ID,
        merged_config,
        instance_id=instance_id,
    ) as prepared:
        assert _collision_signature(prepared) == collision_before

    source_before = _source_snapshot()
    with tempfile.TemporaryDirectory(prefix="blendertool_road_export_") as raw:
        base = Path(raw)
        merged_dir = base / "merged"
        merged_dir.mkdir()
        export_config = UnrealExportConfig(
            str(merged_dir),
            merge_components=True,
            apply_modifiers=True,
            generate_simple_collision=True,
            export_json_manifest=True,
            overwrite_existing_files=True,
            export_lods=True,
        )
        exported = export_lamp_type(
            bpy.context,
            ROAD_STRAIGHT_GENERATOR_ID,
            export_config,
            instance_id=instance_id,
        )
        assert exported.fbx_path.is_file() and exported.fbx_path.stat().st_size > 0
        assert len(exported.lod_fbx_paths) == 3
        manifest = json.loads(exported.manifest_path.read_text(encoding="utf-8"))
        assert manifest["asset_id"] == ROAD_STRAIGHT_GENERATOR_ID
        assert manifest["instance_id"] == instance_id
        assert manifest["parameters"]["length"] == 12.0
        assert manifest["asset_contract"]["profile_id"] == SUPPORTED_PROFILE_IDS[0]
        assert manifest["asset_contract"]["connections"][0]["position_m"] == [0.0, 0.0, 0.0]
        assert manifest["asset_contract"]["connections"][1]["position_m"] == [0.0, 12.0, 0.0]
        assert manifest["pivot"]["contract"] == ROAD_CONTRACT.pivot_contract
        assert manifest["pivot"]["export_location_m"] == [0.0, 0.0, 0.0]
        for actual, expected in zip(
            manifest["bounds"]["min_m"],
            (-5.18, 0.0, 0.0),
        ):
            _close(actual, expected)
        for actual, expected in zip(
            manifest["bounds"]["max_m"],
            (5.18, 12.0, 0.35),
        ):
            _close(actual, expected)
        assert manifest["material_roles"] == ["ASPHALT", "CONCRETE", "ROAD_MARKING"]
        assert [level["lod_index"] for level in manifest["lod_system"]["levels"]] == [0, 1, 2, 3]
        assert manifest["lod_system"]["collision_exported_once"] is True
        assert len(manifest["collision_components"]) == 3

        component_dir = base / "components"
        component_dir.mkdir()
        component_config = UnrealExportConfig(
            str(component_dir),
            merge_components=False,
            apply_modifiers=True,
            generate_simple_collision=False,
            export_json_manifest=True,
            overwrite_existing_files=True,
        )
        components = export_lamp_type(
            bpy.context,
            ROAD_STRAIGHT_GENERATOR_ID,
            component_config,
            instance_id=instance_id,
        )
        assert len(components.object_states) == len(_role_map(root))
        assert not components.collision_names
        assert all(state.material_names for state in components.object_states)
        assert _source_snapshot() == source_before
        assert not temporary_collection_names()

        case_path = base / "roundtrip.json"
        case_path.write_text(
            json.dumps(
                {
                    "cases": [
                        {
                            "asset_name": exported.asset_name,
                            "generator_id": exported.generator_id,
                            "fbx_path": str(exported.fbx_path),
                            "dimensions_m": exported.dimensions_m,
                            "material_names": list(exported.material_names),
                            "collision_names": list(exported.collision_names),
                        }
                    ]
                }
            ),
            encoding="utf-8",
        )
        completed = subprocess.run(
            [
                bpy.app.binary_path,
                "--background",
                "--factory-startup",
                "--python-exit-code",
                "1",
                "--python",
                str(PROJECT_ROOT / "tests" / "fbx_roundtrip_test.py"),
                "--",
                str(case_path),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=180,
        )
        print(completed.stdout)
        if completed.stderr:
            print(completed.stderr)
        assert completed.returncode == 0
        assert "FBX_ROUNDTRIP_OK" in completed.stdout
    assert _source_snapshot() == source_before
    return root


def _assert_connected_modules(settings):
    remove_generated_objects(ROAD_STRAIGHT_GENERATOR_ID)
    roots = []
    for index in range(3):
        root = _generate(settings, length=12.0, markings=True, sidewalks=True, curbs=True)
        root.location = (0.0, index * 12.0, 0.0)
        roots.append(root)
    bpy.context.view_layer.update()
    for left, right in zip(roots, roots[1:]):
        left_end = left.matrix_world @ Vector((0.0, 12.0, 0.0))
        right_start = right.matrix_world @ Vector((0.0, 0.0, 0.0))
        assert (left_end - right_start).length <= ROAD_CONTRACT.position_tolerance_m
        left_road = _role_map(left)[ROAD_SURFACE_ROLE]
        right_road = _role_map(right)[ROAD_SURFACE_ROLE]
        _close(max(vertex.co.z for vertex in left_road.data.vertices), ROAD_CONTRACT.roadway_height_m)
        _close(max(vertex.co.z for vertex in right_road.data.vertices), ROAD_CONTRACT.roadway_height_m)
        assert left["blender_tool_road_profile_id"] == right["blender_tool_road_profile_id"]
    return roots


def _assert_batch():
    document = json.loads(
        (PROJECT_ROOT / "examples" / "batches" / "road_straight_phase1.json").read_text(
            encoding="utf-8"
        )
    )
    with tempfile.TemporaryDirectory(prefix="blendertool_road_batch_") as raw:
        output = Path(raw) / "output"
        validation = validate_batch(document, output)
        assert validation.exit_code == 0, validation.report
        assert len(validation.plan.instances) == 5
        assert validation.plan.instances[0].lod.levels == (1, 2, 3)
        result = run_batch(document, output, context=bpy.context)
        assert result.exit_code == 0, result.report
        assert result.final_directory.is_dir()
        assert len(result.manifest["instances"]) == 5
        profiles = {
            entry["asset_contract"]["profile_id"]
            for entry in result.manifest["instances"]
        }
        assert profiles == {SUPPORTED_PROFILE_IDS[0], SUPPORTED_PROFILE_IDS[-1]}
        assert all(entry["collision_generated"] for entry in result.manifest["instances"])
        assert not temporary_collection_names()


def main():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    _assert_contract()
    BlenderTool.register()
    try:
        settings = bpy.context.scene.blender_tool
        assert settings.lamp_asset_type != ROAD_STRAIGHT_ASSET_TYPE
        settings.lamp_asset_type = ROAD_STRAIGHT_ASSET_TYPE
        definition = get_asset_registry().get(ROAD_STRAIGHT_GENERATOR_ID)
        assert definition.ui.selection_identifier == ROAD_STRAIGHT_ASSET_TYPE
        assert definition.material_roles == ROAD_CONTRACT.material_slot_order
        assert definition.create_generator().supported_native_lod_indices() == frozenset({1, 2, 3})
        _assert_profiles(settings)
        _assert_lifecycle(settings)
        root = _assert_lod_collision_export(settings)
        assert root[LOD_INDEX_PROPERTY] == 0 if LOD_INDEX_PROPERTY in root else True
        connected = _assert_connected_modules(settings)
        assert len(connected) == 3
        _assert_batch()
        print("ROAD_STRAIGHT_CONTRACT_OK")
        print("ROAD_STRAIGHT_PROFILE_OPTIONS_OK")
        print("ROAD_STRAIGHT_GEOMETRY_MARKINGS_OK")
        print("ROAD_STRAIGHT_LIFECYCLE_OWNERSHIP_OK")
        print("ROAD_STRAIGHT_COLLISION_LOD_OK")
        print("ROAD_STRAIGHT_EXPORT_MANIFEST_ROUNDTRIP_OK")
        print("ROAD_STRAIGHT_CONNECTED_MODULES_OK")
        print("ROAD_STRAIGHT_BATCH_OK")
        print("BLENDERTOOL_ROAD_STRAIGHT_TEST_OK")
    finally:
        remove_generated_objects()
        BlenderTool.unregister()
    assert not temporary_collection_names()


if __name__ == "__main__":
    main()
