"""Blender 4.5 integration coverage for modular-road contract Phase 2."""

import json
import math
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
from BlenderTool.generators.road_curve_generator import (  # noqa: E402
    ROAD_CURVE_GENERATOR_ID,
)
from BlenderTool.generators.road_straight_generator import (  # noqa: E402
    ROAD_STRAIGHT_GENERATOR_ID,
)
from BlenderTool.lod.generation import generate_lods, persistent_lod_roots  # noqa: E402
from BlenderTool.lod.model import default_lod_configuration  # noqa: E402
from BlenderTool.materials.material_roles import (  # noqa: E402
    MATERIAL_PROFILE_PROPERTY,
    MATERIAL_ROLE_PROPERTY,
)
from BlenderTool.properties.tool_properties import ROAD_CURVE_ASSET_TYPE  # noqa: E402
from BlenderTool.roads.arc_geometry import (  # noqa: E402
    arc_frame,
    arc_station_distances,
    arc_strip_geometry,
    offset_point,
    offset_radius,
)
from BlenderTool.roads.contract import (  # noqa: E402
    ROAD_CONTRACT,
    ROAD_MARKINGS_ROLE,
    ROAD_SURFACE_ROLE,
    SUPPORTED_PROFILE_IDS,
    RoadProfileOptions,
    advance_marking_phase,
    curve_connection_records,
    curve_segments,
    marking_intervals,
    profile_bands,
)
from BlenderTool.roads.curve_contract import (  # noqa: E402
    curve_bounds,
    curve_collision_records,
    curve_profile_radii,
    road_curve_manifest_data,
)
from BlenderTool.utils.collection_utils import (  # noqa: E402
    get_generated_objects,
    remove_generated_objects,
)


TOLERANCE = ROAD_CONTRACT.dimension_tolerance_m


def _close(actual, expected, tolerance=TOLERANCE):
    assert abs(float(actual) - float(expected)) <= tolerance, (actual, expected)


def _point_close(actual, expected, tolerance=TOLERANCE):
    assert len(actual) == len(expected)
    for left, right in zip(actual, expected):
        _close(left, right, tolerance)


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
                tuple(
                    tuple(round(float(value), 8) for value in vertex.co)
                    for vertex in child.data.vertices
                ),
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
    assert obj.matrix_local == Matrix.Identity(4)
    mesh = obj.data
    mesh.calc_loop_triangles()
    assert mesh.vertices and mesh.polygons and mesh.loop_triangles
    coordinates = [
        tuple(round(float(value), 9) for value in vertex.co)
        for vertex in mesh.vertices
    ]
    assert len(coordinates) == len(set(coordinates)), obj.name
    faces = [
        tuple(sorted(coordinates[index] for index in polygon.vertices))
        for polygon in mesh.polygons
    ]
    assert len(faces) == len(set(faces)), obj.name
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        bm.normal_update()
        assert all(edge.is_manifold for edge in bm.edges), obj.name
        assert all(
            face.calc_area() > ROAD_CONTRACT.degenerate_area_tolerance_m2
            for face in bm.faces
        )
        assert all(face.normal.length > ROAD_CONTRACT.normal_tolerance for face in bm.faces)
        assert bm.calc_volume(signed=True) > 0.0, obj.name
    finally:
        bm.free()


def _assert_contract_and_arc_helpers():
    radius = ROAD_CONTRACT.curve_centerline_radius_m
    length = ROAD_CONTRACT.curve_arc_length_m
    assert ROAD_CONTRACT.curve_angle_degrees == 90.0
    assert radius == 16.0
    assert radius % ROAD_CONTRACT.module_grid_m == 0.0
    _close(length, 8.0 * math.pi)
    assert ROAD_CONTRACT.curve_center_m == (16.0, 0.0, 0.0)
    assert ROAD_CONTRACT.curve_lod_segments == (32, 20, 12, 6)
    assert ROAD_CONTRACT.curve_collision_segments == 6
    assert curve_segments(0) > curve_segments(1) > curve_segments(2) > curve_segments(3)

    start = arc_frame(0.0)
    middle = arc_frame(length * 0.5)
    end = arc_frame(length)
    _point_close(start.position_m, (0.0, 0.0, 0.0))
    _point_close(start.tangent, (0.0, 1.0, 0.0))
    _point_close(start.right_normal, (1.0, 0.0, 0.0))
    _point_close(middle.position_m, (16.0 - 8.0 * math.sqrt(2.0), 8.0 * math.sqrt(2.0), 0.0))
    _point_close(end.position_m, (16.0, 16.0, 0.0))
    _point_close(end.tangent, (1.0, 0.0, 0.0))
    _point_close(end.right_normal, (0.0, -1.0, 0.0))
    _point_close(offset_point(0.0, 2.0, 0.2), (2.0, 0.0, 0.2))
    _point_close(offset_point(length, 2.0, 0.2), (16.0, 14.0, 0.2))
    _close(offset_radius(2.0), 14.0)
    stations = arc_station_distances(32)
    assert len(stations) == 33
    _close(stations[0], 0.0)
    _close(stations[-1], length)
    assert all(left < right for left, right in zip(stations, stations[1:]))

    geometry = arc_strip_geometry(-1.0, 1.0, 0.0, 0.2, segment_count=32)
    assert len(geometry.vertices) == 132
    assert len(geometry.faces) == 130
    _point_close(geometry.vertices[0], (-1.0, 0.0, 0.0))
    _point_close(geometry.vertices[-1], (16.0, 17.0, 0.2))

    options = RoadProfileOptions(True, True)
    connections = curve_connection_records(options)
    assert connections[0].position_m == (0.0, 0.0, 0.0)
    assert connections[0].outward_direction == (0.0, -1.0, 0.0)
    assert connections[1].position_m == (16.0, 16.0, 0.0)
    assert connections[1].outward_direction == (1.0, 0.0, 0.0)
    assert connections[0].profile_id == connections[1].profile_id == options.identifier

    profile_radii = curve_profile_radii(options)
    assert len(profile_radii) == 5
    assert min(value["inner_radius_m"] for value in profile_radii) > 0.0
    for value in profile_radii:
        assert value["outer_radius_m"] > value["inner_radius_m"]

    manifest = road_curve_manifest_data(
        {
            "road_markings": True,
            "marking_phase_m": 4.5,
            "sidewalks": True,
            "curbs": True,
        }
    )
    assert manifest["asset_type"] == "road_curve"
    assert manifest["profile_id"] == SUPPORTED_PROFILE_IDS[0]
    assert manifest["curve"]["turn"] == "RIGHT"
    assert manifest["curve"]["centerline_radius_m"] == 16.0
    assert manifest["connections"][1]["position_m"] == [16.0, 16.0, 0.0]
    assert manifest["collision"]["ucx_body_count"] == 18
    assert manifest["lod"]["segment_counts"] == {
        "LOD0": 32,
        "LOD1": 20,
        "LOD2": 12,
        "LOD3": 6,
    }

    intervals = marking_intervals(length, 0, 4.5)
    assert intervals == ((3.0, 6.0), (9.0, 12.0), (15.0, 18.0), (21.0, 24.0))
    assert all(abs(end_value - start_value - 3.0) <= TOLERANCE for start_value, end_value in intervals)
    phase_at_end = advance_marking_phase(4.5, length)
    _close(phase_at_end, 5.632741228718345)
    next_intervals = marking_intervals(12.0, 0, phase_at_end)
    _close((length - intervals[-1][1]) + next_intervals[0][0], 3.0)


def _set_curve(settings, *, markings=True, phase=0.0, sidewalks=True, curbs=True):
    properties = settings.road_curve
    properties.road_markings = markings
    properties.marking_phase_m = phase
    properties.sidewalks = sidewalks
    properties.curbs = curbs
    return properties


def _generate_curve(settings, **values):
    _set_curve(settings, **values)
    return get_asset_registry().get(ROAD_CURVE_GENERATOR_ID).create_generator().generate(
        bpy.context
    )


def _set_straight(settings, *, length, markings, phase, sidewalks, curbs):
    properties = settings.road_straight
    properties.length = length
    properties.road_markings = markings
    properties.marking_phase_m = phase
    properties.sidewalks = sidewalks
    properties.curbs = curbs


def _generate_straight(settings, **values):
    _set_straight(settings, **values)
    return get_asset_registry().get(ROAD_STRAIGHT_GENERATOR_ID).create_generator().generate(
        bpy.context
    )


def _contains_vertex(obj, point, tolerance=2e-6):
    return any((vertex.co - Vector(point)).length <= tolerance for vertex in obj.data.vertices)


def _assert_root_geometry(root, *, markings, phase, sidewalks, curbs):
    canonical = RoadProfileOptions(sidewalks, curbs)
    assert tuple(root.location) == (0.0, 0.0, 0.0)
    assert tuple(root.scale) == (1.0, 1.0, 1.0)
    assert root["blender_tool_road_profile_id"] == canonical.identifier
    _close(root["blender_tool_road_curve_radius_m"], 16.0)
    _close(root["blender_tool_road_curve_angle_degrees"], 90.0)
    _close(root["blender_tool_road_arc_length_m"], 8.0 * math.pi)
    _close(root["blender_tool_road_marking_phase_m"], phase % 6.0)
    assert root["blender_tool_road_curve_segments"] == 32
    connections = json.loads(root["blender_tool_road_connections"])
    assert connections[0]["position_m"] == [0.0, 0.0, 0.0]
    assert connections[1]["position_m"] == [16.0, 16.0, 0.0]
    stored = json.loads(root[PARAMETER_VALUES_PROPERTY])
    assert stored["road_markings"] is markings
    assert stored["sidewalks"] is canonical.sidewalks
    assert stored["curbs"] is canonical.curbs

    roles = _role_map(root)
    bands = profile_bands(canonical)
    expected_roles = {band.role for band in bands}
    if markings:
        expected_roles.add(ROAD_MARKINGS_ROLE)
    assert set(roles) == expected_roles
    for band in bands:
        obj = roles[band.role]
        _assert_closed_mesh(obj)
        assert obj[MATERIAL_ROLE_PROPERTY] == band.material_role
        assert obj[MATERIAL_PROFILE_PROPERTY] == ROAD_STRAIGHT_GENERATOR_ID
        assert len(obj.data.materials) == 1
        assert obj.data.materials[0][MATERIAL_ROLE_PROPERTY] == band.material_role
        for fraction in (0.0, 0.25, 0.5, 0.75, 1.0):
            distance = ROAD_CONTRACT.curve_arc_length_m * fraction
            for lateral in (band.lateral_min_m, band.lateral_max_m):
                for z_value in (band.z_min_m, band.z_max_m):
                    assert _contains_vertex(obj, offset_point(distance, lateral, z_value)), (
                        band.role,
                        fraction,
                        lateral,
                        z_value,
                    )

    expected_minimum, expected_maximum = curve_bounds(canonical, markings)
    aggregate = tuple(roles.values())
    actual_minimum = tuple(
        min(vertex.co[axis] for obj in aggregate for vertex in obj.data.vertices)
        for axis in range(3)
    )
    actual_maximum = tuple(
        max(vertex.co[axis] for obj in aggregate for vertex in obj.data.vertices)
        for axis in range(3)
    )
    _point_close(actual_minimum, expected_minimum)
    _point_close(actual_maximum, expected_maximum)

    road = roles[ROAD_SURFACE_ROLE]
    start_caps = [
        polygon for polygon in road.data.polygons
        if abs(float(polygon.center.y)) <= TOLERANCE
    ]
    end_caps = [
        polygon for polygon in road.data.polygons
        if abs(float(polygon.center.x) - 16.0) <= TOLERANCE
    ]
    assert any(polygon.normal.y < -0.99 for polygon in start_caps)
    assert any(polygon.normal.x > 0.99 for polygon in end_caps)

    if markings:
        marking = roles[ROAD_MARKINGS_ROLE]
        _assert_closed_mesh(marking)
        assert marking[MATERIAL_ROLE_PROPERTY] == "ROAD_MARKING"
        bottom = ROAD_CONTRACT.roadway_height_m + ROAD_CONTRACT.marking_surface_offset_m
        minimum, maximum = _bounds(marking)
        _close(minimum[2], bottom)
        _close(maximum[2], bottom + ROAD_CONTRACT.marking_thickness_m)
        for vertex in marking.data.vertices:
            radial = math.hypot(float(vertex.co.x) - 16.0, float(vertex.co.y))
            assert 16.0 - ROAD_CONTRACT.marking_width_m * 0.5 - TOLERANCE <= radial
            assert radial <= 16.0 + ROAD_CONTRACT.marking_width_m * 0.5 + TOLERANCE
        expected = marking_intervals(ROAD_CONTRACT.curve_arc_length_m, 0, phase)
        assert len(marking.data.polygons) > len(expected) * 6
        assert all(abs(end - start - 3.0) <= TOLERANCE for start, end in expected)
    assert all(child.parent is root for child in roles.values())


def _assert_profiles(settings):
    signatures = {}
    for sidewalks, curbs, markings in (
        (True, True, True),
        (True, False, True),
        (False, False, True),
        (False, True, True),
    ):
        remove_generated_objects(ROAD_CURVE_GENERATOR_ID)
        root = _generate_curve(
            settings,
            markings=markings,
            phase=4.5,
            sidewalks=sidewalks,
            curbs=curbs,
        )
        canonical = RoadProfileOptions(sidewalks, curbs)
        _assert_root_geometry(
            root,
            markings=markings,
            phase=4.5,
            sidewalks=canonical.sidewalks,
            curbs=canonical.curbs,
        )
        assert settings.road_curve.curbs is canonical.curbs
        signatures[(sidewalks, curbs)] = _mesh_signature(root)
    assert signatures[(False, True)] == signatures[(False, False)]

    remove_generated_objects(ROAD_CURVE_GENERATOR_ID)
    bare = _generate_curve(
        settings,
        markings=False,
        phase=0.0,
        sidewalks=False,
        curbs=False,
    )
    _assert_root_geometry(
        bare,
        markings=False,
        phase=0.0,
        sidewalks=False,
        curbs=False,
    )
    assert set(_role_map(bare)) == {ROAD_SURFACE_ROLE}


def _assert_lifecycle(settings):
    remove_generated_objects()
    lamp = get_asset_registry().get("classic_street_lamp").create_generator().generate(
        bpy.context
    )
    _set_straight(
        settings,
        length=12.0,
        markings=True,
        phase=0.0,
        sidewalks=True,
        curbs=True,
    )
    straight = get_asset_registry().get(ROAD_STRAIGHT_GENERATOR_ID).create_generator().generate(
        bpy.context
    )
    first = _generate_curve(settings, markings=True, phase=4.5, sidewalks=True, curbs=True)
    second = _generate_curve(settings, markings=False, phase=0.0, sidewalks=False, curbs=False)
    first_id = first[INSTANCE_ID_PROPERTY]
    second_id = second[INSTANCE_ID_PROPERTY]
    untouched = {
        "lamp": tuple(obj.as_pointer() for obj in get_generated_objects("classic_street_lamp")),
        "straight": tuple(
            obj.as_pointer() for obj in get_generated_objects(ROAD_STRAIGHT_GENERATOR_ID)
        ),
        "second": tuple(
            obj.as_pointer()
            for obj in get_generated_objects(ROAD_CURVE_GENERATOR_ID, second_id)
        ),
    }
    first.matrix_world = Matrix.Translation((5.0, -2.0, 0.0)) @ Matrix.Rotation(0.2, 4, "Z")
    first_matrix = first.matrix_world.copy()
    first_signature = _mesh_signature(first)
    _set_curve(settings, markings=True, phase=4.5, sidewalks=True, curbs=True)
    replacement, removed = get_asset_registry().get(
        ROAD_CURVE_GENERATOR_ID
    ).create_generator().regenerate(bpy.context, instance_id=first_id)
    assert removed > 0
    assert replacement[INSTANCE_ID_PROPERTY] == first_id
    assert replacement.matrix_world == first_matrix
    assert _mesh_signature(replacement) == first_signature
    assert tuple(
        obj.as_pointer() for obj in get_generated_objects("classic_street_lamp")
    ) == untouched["lamp"]
    assert tuple(
        obj.as_pointer() for obj in get_generated_objects(ROAD_STRAIGHT_GENERATOR_ID)
    ) == untouched["straight"]
    assert tuple(
        obj.as_pointer()
        for obj in get_generated_objects(ROAD_CURVE_GENERATOR_ID, second_id)
    ) == untouched["second"]
    generator = get_asset_registry().get(ROAD_CURVE_GENERATOR_ID).create_generator()
    assert generator.delete(bpy.context, instance_id=first_id) > 0
    assert get_generated_objects(ROAD_CURVE_GENERATOR_ID, second_id)
    assert generator.delete(bpy.context, instance_id=second_id) > 0
    assert bpy.data.objects.get(lamp.name) is lamp
    assert bpy.data.objects.get(straight.name) is straight


def _collision_signature(prepared):
    return tuple(
        (
            obj.name,
            obj["blender_tool_collision_shape"],
            tuple(
                tuple(round(float(value), 8) for value in vertex.co)
                for vertex in obj.data.vertices
            ),
        )
        for obj in prepared.collision_objects
    )


def _assert_lod_collision_export(settings):
    remove_generated_objects(ROAD_CURVE_GENERATOR_ID)
    root = _generate_curve(settings, markings=True, phase=4.5, sidewalks=True, curbs=True)
    instance_id = root[INSTANCE_ID_PROPERTY]
    peer = _generate_curve(
        settings,
        markings=False,
        phase=0.0,
        sidewalks=False,
        curbs=False,
    )
    assert peer[INSTANCE_ID_PROPERTY] != instance_id
    config = UnrealExportConfig(
        tempfile.gettempdir(),
        merge_components=True,
        apply_modifiers=True,
        generate_simple_collision=True,
        export_json_manifest=False,
        overwrite_existing_files=True,
    )
    expected_collision = curve_collision_records(RoadProfileOptions(True, True))
    with prepared_asset(
        bpy.context,
        ROAD_CURVE_GENERATOR_ID,
        config,
        instance_id=instance_id,
    ) as prepared:
        assert len(prepared.collision_objects) == 18
        assert [obj["blender_tool_collision_shape"] for obj in prepared.collision_objects] == [
            value["label"] for value in expected_collision
        ]
        assert all(obj.name.startswith("UCX_SM_RoadCurve_") for obj in prepared.collision_objects)
        for obj in prepared.collision_objects:
            _assert_closed_mesh(obj)
            assert len(obj.data.vertices) == 8
            assert len(obj.data.polygons) == 6
            assert not obj.data.materials
        collision_before = _collision_signature(prepared)

    with prepared_asset(
        bpy.context,
        ROAD_CURVE_GENERATOR_ID,
        config,
        instance_id=peer[INSTANCE_ID_PROPERTY],
    ) as prepared:
        assert len(prepared.collision_objects) == 6
        assert [
            obj["blender_tool_collision_shape"]
            for obj in prepared.collision_objects
        ] == [
            value["label"]
            for value in curve_collision_records(RoadProfileOptions(False, False))
        ]

    result = generate_lods(
        bpy.context,
        ROAD_CURVE_GENERATOR_ID,
        default_lod_configuration("balanced"),
        instance_id=instance_id,
    )
    assert result.status == "PASS"
    assert all(level.used_strategy == "NATIVE" for level in result.levels)
    counts = [level.quality["result_triangles"] for level in result.levels]
    source_count = result.levels[0].quality["source_triangles"]
    assert source_count > counts[0] > counts[1] > counts[2] > 0
    assert counts == [948, 540, 272], counts
    source_roles = _role_map(root)
    lod_roots = persistent_lod_roots(ROAD_CURVE_GENERATOR_ID, instance_id)
    assert [item["blender_tool_lod_level"] for item in lod_roots] == [1, 2, 3]
    for index, lod_root in enumerate(lod_roots, 1):
        assert lod_root.parent is root
        assert lod_root.matrix_local == Matrix.Identity(4)
        assert lod_root["blender_tool_road_curve_segments"] == curve_segments(index)
        roles = _role_map(lod_root)
        assert set(roles) == set(source_roles)
        for role, source in source_roles.items():
            assert tuple(material.name for material in roles[role].data.materials) == tuple(
                material.name for material in source.data.materials
            )
            _assert_closed_mesh(roles[role])
        road = roles[ROAD_SURFACE_ROLE]
        assert _contains_vertex(
            road,
            offset_point(0.0, -ROAD_CONTRACT.roadway_width_m * 0.5, 0.0),
        )
        assert _contains_vertex(
            road,
            offset_point(
                ROAD_CONTRACT.curve_arc_length_m,
                ROAD_CONTRACT.roadway_width_m * 0.5,
                ROAD_CONTRACT.roadway_height_m,
            ),
        )

    with prepared_asset(
        bpy.context,
        ROAD_CURVE_GENERATOR_ID,
        config,
        instance_id=instance_id,
    ) as prepared:
        assert _collision_signature(prepared) == collision_before

    source_before = _source_snapshot()
    with tempfile.TemporaryDirectory(prefix="blendertool_curve_export_") as raw:
        base = Path(raw)
        merged = base / "merged"
        merged.mkdir()
        export_config = UnrealExportConfig(
            str(merged),
            merge_components=True,
            apply_modifiers=True,
            generate_simple_collision=True,
            export_json_manifest=True,
            overwrite_existing_files=True,
            export_lods=True,
        )
        exported = export_lamp_type(
            bpy.context,
            ROAD_CURVE_GENERATOR_ID,
            export_config,
            instance_id=instance_id,
        )
        assert exported.fbx_path.is_file() and exported.fbx_path.stat().st_size > 0
        assert len(exported.lod_fbx_paths) == 3
        manifest = json.loads(exported.manifest_path.read_text(encoding="utf-8"))
        assert manifest["asset_id"] == ROAD_CURVE_GENERATOR_ID
        assert manifest["instance_id"] == instance_id
        assert manifest["instance_id"] != peer[INSTANCE_ID_PROPERTY]
        assert manifest["blender_tool_version"] == "0.15.0"
        assert manifest["merged"] is True
        assert manifest["export_settings"]["merge_components"] is True
        assert manifest["asset_contract"]["asset_type"] == "road_curve"
        assert manifest["asset_contract"]["profile_id"] == SUPPORTED_PROFILE_IDS[0]
        assert manifest["asset_contract"]["curve"]["center_m"] == [16.0, 0.0, 0.0]
        assert manifest["asset_contract"]["connections"][1]["position_m"] == [16.0, 16.0, 0.0]
        assert manifest["asset_contract"]["markings"]["phase_at_start_m"] == 4.5
        _close(
            manifest["asset_contract"]["markings"]["phase_at_end_m"],
            5.632741228718345,
        )
        _point_close(manifest["bounds"]["min_m"], (-5.18, 0.0, 0.0))
        _point_close(manifest["bounds"]["max_m"], (16.0, 21.18, 0.35))
        assert manifest["material_roles"] == ["ASPHALT", "CONCRETE", "ROAD_MARKING"]
        assert [level["lod_index"] for level in manifest["lod_system"]["levels"]] == [0, 1, 2, 3]
        assert manifest["lod_system"]["collision_exported_once"] is True
        assert len(manifest["collision_components"]) == 18

        components = base / "components"
        components.mkdir()
        component_result = export_lamp_type(
            bpy.context,
            ROAD_CURVE_GENERATOR_ID,
            UnrealExportConfig(
                str(components),
                merge_components=False,
                apply_modifiers=True,
                generate_simple_collision=False,
                export_json_manifest=True,
                overwrite_existing_files=True,
            ),
            instance_id=instance_id,
        )
        assert len(component_result.object_states) == len(source_roles)
        assert not component_result.collision_names
        assert all(state.material_names for state in component_result.object_states)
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
    remove_generated_objects(ROAD_CURVE_GENERATOR_ID)
    remove_generated_objects(ROAD_STRAIGHT_GENERATOR_ID)
    inbound = _generate_straight(
        settings,
        length=12.0,
        markings=True,
        phase=4.5,
        sidewalks=True,
        curbs=True,
    )
    inbound.location = (0.0, -12.0, 0.0)
    curve = _generate_curve(settings, markings=True, phase=4.5, sidewalks=True, curbs=True)
    outgoing_phase = advance_marking_phase(4.5, ROAD_CONTRACT.curve_arc_length_m)
    outgoing = _generate_straight(
        settings,
        length=12.0,
        markings=True,
        phase=outgoing_phase,
        sidewalks=True,
        curbs=True,
    )
    outgoing.location = (16.0, 16.0, 0.0)
    outgoing.rotation_euler.z = math.radians(-90.0)
    bpy.context.view_layer.update()

    inbound_end = inbound.matrix_world @ Vector((0.0, 12.0, 0.0))
    curve_start = curve.matrix_world @ Vector((0.0, 0.0, 0.0))
    curve_end = curve.matrix_world @ Vector((16.0, 16.0, 0.0))
    outgoing_start = outgoing.matrix_world @ Vector((0.0, 0.0, 0.0))
    assert (inbound_end - curve_start).length <= ROAD_CONTRACT.position_tolerance_m
    assert (curve_end - outgoing_start).length <= ROAD_CONTRACT.position_tolerance_m
    assert inbound["blender_tool_road_profile_id"] == curve["blender_tool_road_profile_id"]
    assert curve["blender_tool_road_profile_id"] == outgoing["blender_tool_road_profile_id"]
    for root in (inbound, curve, outgoing):
        road = _role_map(root)[ROAD_SURFACE_ROLE]
        _close(max(vertex.co.z for vertex in road.data.vertices), ROAD_CONTRACT.roadway_height_m)

    curve_intervals = marking_intervals(ROAD_CONTRACT.curve_arc_length_m, 0, 4.5)
    outgoing_intervals = marking_intervals(12.0, 0, outgoing_phase)
    _close(
        ROAD_CONTRACT.curve_arc_length_m
        - curve_intervals[-1][1]
        + outgoing_intervals[0][0],
        ROAD_CONTRACT.marking_gap_length_m,
    )


def _assert_batch():
    document = json.loads(
        (PROJECT_ROOT / "examples" / "batches" / "road_curve_phase2.json").read_text(
            encoding="utf-8"
        )
    )
    with tempfile.TemporaryDirectory(prefix="blendertool_curve_batch_") as raw:
        output = Path(raw) / "output"
        validation = validate_batch(document, output)
        assert validation.exit_code == 0, validation.report
        assert len(validation.plan.instances) == 6
        assert validation.plan.instances[1].asset_id == ROAD_CURVE_GENERATOR_ID
        assert validation.plan.instances[1].lod.levels == (1, 2, 3)
        result = run_batch(document, output, context=bpy.context)
        assert result.exit_code == 0, result.report
        assert result.final_directory.is_dir()
        assert len(result.manifest["instances"]) == 6
        curves = [
            entry for entry in result.manifest["instances"]
            if entry["asset_id"] == ROAD_CURVE_GENERATOR_ID
        ]
        assert len(curves) == 2
        assert {entry["asset_contract"]["profile_id"] for entry in curves} == {
            SUPPORTED_PROFILE_IDS[0],
            SUPPORTED_PROFILE_IDS[-1],
        }
        assert {
            entry["asset_contract"]["collision"]["ucx_body_count"]
            for entry in curves
        } == {6, 18}
        assert curves[0]["asset_contract"]["connections"][1]["position_m"] == [
            16.0,
            16.0,
            0.0,
        ]
        assert all(entry["collision_generated"] for entry in result.manifest["instances"])
        assert not temporary_collection_names()


def _assert_blend_reload(settings):
    remove_generated_objects(ROAD_CURVE_GENERATOR_ID)
    _generate_curve(settings, markings=True, phase=0.0, sidewalks=True, curbs=True)
    with tempfile.TemporaryDirectory(prefix="blendertool_curve_blend_") as raw:
        blend_path = Path(raw) / "road_curve_reload.blend"
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_path), check_existing=False)
        expression = (
            "import bpy;"
            "expected={'BT_MAT_RoadV1_Asphalt','BT_MAT_RoadV1_Concrete','BT_MAT_RoadV1_RoadMarking'};"
            "missing=[n for n in expected if bpy.data.materials.get(n) is None];"
            "assert not missing,missing;"
            "roots=[o for o in bpy.data.objects if o.type=='EMPTY' and o.get('blender_tool_asset_type')=='road_curve'];"
            "assert roots,'missing curve root';"
            "profiles=[o.get('blender_tool_road_profile_id') for o in roots];"
            "assert all(profiles),profiles;"
            "print('ROAD_CURVE_BLEND_RELOAD_OK')"
        )
        completed = subprocess.run(
            [
                bpy.app.binary_path,
                "--background",
                str(blend_path),
                "--python-exit-code",
                "1",
                "--python-expr",
                expression,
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
        assert "ROAD_CURVE_BLEND_RELOAD_OK" in completed.stdout


def main():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    _assert_contract_and_arc_helpers()
    BlenderTool.register()
    try:
        settings = bpy.context.scene.blender_tool
        settings.lamp_asset_type = ROAD_CURVE_ASSET_TYPE
        definition = get_asset_registry().get(ROAD_CURVE_GENERATOR_ID)
        assert definition.ui.selection_identifier == ROAD_CURVE_ASSET_TYPE
        assert definition.ui.material_tuning_property_name == "road_straight_material_tuning"
        assert definition.material_profile_id == ROAD_STRAIGHT_GENERATOR_ID
        assert definition.material_roles == ROAD_CONTRACT.material_slot_order
        assert definition.create_generator().supported_native_lod_indices() == frozenset({1, 2, 3})
        assert [parameter.name for parameter in definition.parameters] == [
            "road_markings",
            "marking_phase_m",
            "sidewalks",
            "curbs",
        ]
        assert next(
            parameter
            for parameter in definition.parameters
            if parameter.name == "marking_phase_m"
        ).ui_visible is False
        assert all(
            parameter.name not in {"radius", "angle", "marking_phase_m"}
            for parameter in definition.parameters
            if parameter.ui_visible
        )
        _assert_profiles(settings)
        _assert_lifecycle(settings)
        _assert_lod_collision_export(settings)
        _assert_connected_modules(settings)
        _assert_batch()
        _assert_blend_reload(settings)
        print("ROAD_CURVE_CONTRACT_ARC_HELPERS_OK")
        print("ROAD_CURVE_PROFILE_CONNECTORS_OK")
        print("ROAD_CURVE_GEOMETRY_MARKINGS_OK")
        print("ROAD_CURVE_LIFECYCLE_OWNERSHIP_OK")
        print("ROAD_CURVE_COLLISION_LOD_OK")
        print("ROAD_CURVE_EXPORT_MANIFEST_ROUNDTRIP_OK")
        print("ROAD_CURVE_CONNECTED_MODULES_OK")
        print("ROAD_CURVE_BATCH_OK")
        print("ROAD_CURVE_BLEND_RELOAD_OK")
        print("BLENDERTOOL_ROAD_CURVE_TEST_OK")
    finally:
        remove_generated_objects()
        BlenderTool.unregister()
    assert not temporary_collection_names()


if __name__ == "__main__":
    main()
