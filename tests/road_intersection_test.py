"""Blender 4.5 integration coverage for modular-road Phase 8.3A."""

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
from BlenderTool.generators.road_curve_generator import ROAD_CURVE_GENERATOR_ID  # noqa: E402
from BlenderTool.generators.road_intersection_generator import (  # noqa: E402
    ROAD_INTERSECTION_GENERATOR_ID,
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
from BlenderTool.properties.road_intersection_properties import (  # noqa: E402
    RoadIntersectionParameters,
)
from BlenderTool.properties.tool_properties import (  # noqa: E402
    ROAD_INTERSECTION_ASSET_TYPE,
)
from BlenderTool.roads.contract import (  # noqa: E402
    CURBS_ROLE,
    ROAD_CONTRACT,
    ROAD_MARKINGS_ROLE,
    ROAD_SURFACE_ROLE,
    SIDEWALKS_ROLE,
    SUPPORTED_PROFILE_IDS,
    RoadProfileOptions,
    bounded_marking_intervals,
    intersection_connection_records,
    intersection_corner_segments,
    intersection_road_arm_segments,
    marking_intervals,
    reverse_marking_phase,
)
from BlenderTool.roads.intersection_contract import (  # noqa: E402
    INTERSECTION_CONNECTOR_ORDER,
    intersection_bounds,
    intersection_collision_records,
    intersection_profile_corner_radii,
    road_intersection_manifest_data,
)
from BlenderTool.roads.intersection_geometry import (  # noqa: E402
    canonical_corner_band_polygon,
    plus_prism_geometry,
    rotate_xy,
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


def _role_map(root):
    return {
        child[COMPONENT_ROLE_PROPERTY]: child
        for child in root.children
        if child.type == "MESH"
    }


def _rounded_point(point, digits=6):
    return tuple(round(float(value), digits) for value in point)


def _assert_fourfold_points(points):
    signature = {_rounded_point(point) for point in points}
    assert signature
    for point in tuple(signature):
        for turn in (1, 2, 3):
            assert _rounded_point(rotate_xy(point, turn)) in signature, (point, turn)


def _assert_fourfold_meshes(objects):
    """Compare rotated face topology and per-face material assignment."""
    signatures = set()
    for obj in objects:
        coordinates = [_rounded_point(vertex.co) for vertex in obj.data.vertices]
        for polygon in obj.data.polygons:
            material_name = None
            if polygon.material_index < len(obj.data.materials):
                material = obj.data.materials[polygon.material_index]
                material_name = material.name if material is not None else None
            signatures.add(
                (
                    material_name,
                    tuple(sorted(coordinates[index] for index in polygon.vertices)),
                )
            )
    assert signatures
    for material_name, face in tuple(signatures):
        for turn in (1, 2, 3):
            rotated = tuple(sorted(_rounded_point(rotate_xy(point, turn)) for point in face))
            assert (material_name, rotated) in signatures, (material_name, face, turn)


def _assert_closed_mesh(obj):
    assert obj.type == "MESH"
    assert tuple(obj.scale) == (1.0, 1.0, 1.0)
    assert obj.matrix_local == Matrix.Identity(4)
    mesh = obj.data
    mesh.calc_loop_triangles()
    assert mesh.vertices and mesh.polygons and mesh.loop_triangles
    coordinates = [_rounded_point(vertex.co, 9) for vertex in mesh.vertices]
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
        assert all(vertex.link_faces for vertex in bm.verts), obj.name
        assert all(edge.is_manifold for edge in bm.edges), obj.name
        assert all(
            edge.calc_length() > ROAD_CONTRACT.dimension_tolerance_m
            for edge in bm.edges
        ), obj.name
        assert all(
            face.calc_area() > ROAD_CONTRACT.degenerate_area_tolerance_m2
            for face in bm.faces
        ), obj.name
        assert all(face.normal.length > ROAD_CONTRACT.normal_tolerance for face in bm.faces)
        assert bm.calc_volume(signed=True) > 0.0, obj.name
    finally:
        bm.free()


def _mesh_component_count(obj):
    bm = bmesh.new()
    try:
        bm.from_mesh(obj.data)
        remaining = set(bm.verts)
        count = 0
        while remaining:
            count += 1
            stack = [remaining.pop()]
            while stack:
                vertex = stack.pop()
                for edge in vertex.link_edges:
                    other = edge.other_vert(vertex)
                    if other in remaining:
                        remaining.remove(other)
                        stack.append(other)
        return count
    finally:
        bm.free()


def _triangle_count(root):
    total = 0
    for obj in _role_map(root).values():
        obj.data.calc_loop_triangles()
        total += len(obj.data.loop_triangles)
    return total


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


def _collision_signature(prepared):
    return tuple(
        (
            obj.name,
            obj["blender_tool_collision_shape"],
            tuple(_rounded_point(vertex.co, 8) for vertex in obj.data.vertices),
        )
        for obj in prepared.collision_objects
    )


def _run_fbx_roundtrip(case_path, cases):
    case_path.write_text(
        json.dumps({"cases": cases}, indent=2, sort_keys=True),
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
        timeout=240,
    )
    print(completed.stdout)
    if completed.stderr:
        print(completed.stderr)
    assert completed.returncode == 0
    assert "FBX_ROUNDTRIP_OK" in completed.stdout


def _set_intersection(settings, *, markings=True, phase=0.0, sidewalks=True, curbs=True):
    values = settings.road_intersection
    values.road_markings = markings
    values.marking_phase_m = phase
    values.sidewalks = sidewalks
    values.curbs = curbs


def _generate_intersection(settings, **values):
    _set_intersection(settings, **values)
    return get_asset_registry().get(
        ROAD_INTERSECTION_GENERATOR_ID
    ).create_generator().generate(bpy.context)


def _generate_straight(settings, *, location, rotation_degrees, sidewalks, curbs):
    values = settings.road_straight
    values.length = 12.0
    values.road_markings = True
    values.marking_phase_m = 0.0
    values.sidewalks = sidewalks
    values.curbs = curbs
    root = get_asset_registry().get(
        ROAD_STRAIGHT_GENERATOR_ID
    ).create_generator().generate(bpy.context)
    root.location = location
    root.rotation_euler.z = math.radians(rotation_degrees)
    return root


def _assert_contract_helpers():
    assert ROAD_CONTRACT.intersection_connector_distance_m == 12.0
    assert ROAD_CONTRACT.intersection_arm_angle_degrees == 90.0
    assert ROAD_CONTRACT.intersection_symmetry_order == 4
    assert ROAD_CONTRACT.intersection_corner_radius_m == 2.0
    assert ROAD_CONTRACT.intersection_marking_exclusion_half_extent_m == 3.5
    assert ROAD_CONTRACT.intersection_marking_path_length_m == 8.5
    assert ROAD_CONTRACT.intersection_connector_distance_m % ROAD_CONTRACT.module_grid_m == 0.0
    assert INTERSECTION_CONNECTOR_ORDER == ("NORTH", "EAST", "SOUTH", "WEST")
    options = RoadProfileOptions(True, True)
    connections = intersection_connection_records(options)
    assert [value.identifier for value in connections] == list(INTERSECTION_CONNECTOR_ORDER)
    assert [value.position_m for value in connections] == [
        (0.0, 12.0, 0.0),
        (12.0, 0.0, 0.0),
        (0.0, -12.0, 0.0),
        (-12.0, 0.0, 0.0),
    ]
    assert [value.outward_direction for value in connections] == [
        (0.0, 1.0, 0.0),
        (1.0, 0.0, 0.0),
        (0.0, -1.0, 0.0),
        (-1.0, 0.0, 0.0),
    ]
    assert all(value.profile_id == options.identifier for value in connections)
    for first, second in zip(connections, connections[1:] + connections[:1]):
        dot = sum(
            left * right
            for left, right in zip(first.outward_direction, second.outward_direction)
        )
        _close(dot, 0.0)
    for first, opposite in (
        (connections[0], connections[2]),
        (connections[1], connections[3]),
    ):
        _point_close(first.position_m, tuple(-value for value in opposite.position_m))
        _point_close(
            first.outward_direction,
            tuple(-value for value in opposite.outward_direction),
        )
    _assert_fourfold_points(value.position_m for value in connections)

    assert bounded_marking_intervals(8.5, 0, 0.0) == ((1.5, 4.5),)
    clipped = bounded_marking_intervals(8.5, 0, 1.5)
    assert clipped[-1] == (6.0, 8.5)
    assert clipped[-1][1] - clipped[-1][0] >= 1.5
    for phase, expected in ((0.0, 0.0), (1.5, 4.5), (4.5, 1.5), (5.5, 0.5)):
        _close(reverse_marking_phase(phase), expected)
        _close(reverse_marking_phase(reverse_marking_phase(phase)), phase)
        inward = bounded_marking_intervals(
            ROAD_CONTRACT.intersection_marking_path_length_m,
            0,
            reverse_marking_phase(phase),
        )
        outward = marking_intervals(12.0, 0, phase)
        physical = sorted(
            [(-end, -start) for start, end in inward]
            + list(outward)
        )
        assert all(
            first[1] <= second[0] + TOLERANCE
            for first, second in zip(physical, physical[1:])
        )
        nearest_inward = max(value for value in physical if value[1] <= TOLERANCE)
        nearest_outward = min(value for value in physical if value[0] >= -TOLERANCE)
        _close(nearest_outward[0] - nearest_inward[1], ROAD_CONTRACT.marking_gap_length_m)
    assert intersection_corner_segments(0) > intersection_corner_segments(1)
    assert intersection_corner_segments(1) > intersection_corner_segments(2)
    assert intersection_corner_segments(2) > intersection_corner_segments(3)
    assert intersection_road_arm_segments(0) > intersection_road_arm_segments(1)
    assert intersection_road_arm_segments(1) > intersection_road_arm_segments(2)
    assert intersection_road_arm_segments(2) > intersection_road_arm_segments(3)

    road = plus_prism_geometry(intersection_road_arm_segments(0))
    _assert_fourfold_points(road.vertices)
    corner = canonical_corner_band_polygon(0.18, 1.68, 12)
    _point_close(corner[0], (3.68, 12.0))
    assert min(math.hypot(x_value - 5.5, y_value - 5.5) for x_value, y_value in corner) >= 0.32 - TOLERANCE
    radii = intersection_profile_corner_radii(options)
    assert {value["component_role"] for value in radii} == {SIDEWALKS_ROLE, CURBS_ROLE}
    assert min(value["block_side_radius_m"] for value in radii) > 0.0

    full_collision = intersection_collision_records(options)
    bare_collision = intersection_collision_records(RoadProfileOptions(False, False))
    assert len(full_collision) == ROAD_CONTRACT.intersection_collision_max_bodies == 21
    assert len(bare_collision) == 9
    _assert_fourfold_points(
        point
        for record in full_collision
        for point in record["points_xy"]
    )
    manifest = road_intersection_manifest_data(
        {"road_markings": True, "marking_phase_m": 0.0, "sidewalks": True, "curbs": True}
    )
    assert manifest["asset_type"] == "road_intersection"
    assert manifest["profile_id"] == SUPPORTED_PROFILE_IDS[0]
    assert manifest["connector_order"] == list(INTERSECTION_CONNECTOR_ORDER)
    assert manifest["bounds"] == {"min_m": [-12.0, -12.0, 0.0], "max_m": [12.0, 12.0, 0.35]}
    assert manifest["collision"]["ucx_body_count"] == 21
    assert manifest["symmetry"]["order"] == 4


def _connector_points(root, connector):
    distance = ROAD_CONTRACT.intersection_connector_distance_m
    result = set()
    for obj in _role_map(root).values():
        if obj[COMPONENT_ROLE_PROPERTY] == ROAD_MARKINGS_ROLE:
            continue
        for vertex in obj.data.vertices:
            x_value, y_value, z_value = map(float, vertex.co)
            coordinate = {
                "NORTH": y_value,
                "EAST": x_value,
                "SOUTH": y_value,
                "WEST": x_value,
            }[connector]
            expected = distance if connector in {"NORTH", "EAST"} else -distance
            if abs(coordinate - expected) > TOLERANCE:
                continue
            lateral = {
                "NORTH": x_value,
                "EAST": -y_value,
                "SOUTH": -x_value,
                "WEST": y_value,
            }[connector]
            result.add((round(lateral, 6), round(z_value, 6)))
    return result


def _straight_start_points(root):
    result = set()
    for obj in _role_map(root).values():
        if obj[COMPONENT_ROLE_PROPERTY] == ROAD_MARKINGS_ROLE:
            continue
        for vertex in obj.data.vertices:
            if abs(float(vertex.co.y)) <= TOLERANCE:
                result.add((round(float(vertex.co.x), 6), round(float(vertex.co.z), 6)))
    return result


def _assert_generated_geometry(settings):
    remove_generated_objects()
    root = _generate_intersection(
        settings, markings=True, phase=0.0, sidewalks=True, curbs=True
    )
    assert tuple(root.location) == (0.0, 0.0, 0.0)
    assert root["blender_tool_road_intersection_type"] == "ORTHOGONAL_FOUR_WAY"
    assert root["blender_tool_road_symmetry_order"] == 4
    assert root["blender_tool_road_profile_id"] == SUPPORTED_PROFILE_IDS[0]
    assert json.loads(root["blender_tool_road_connections"])[0]["id"] == "NORTH"
    stored = json.loads(root[PARAMETER_VALUES_PROPERTY])
    assert stored["corner_radius_m"] == 2.0
    roles = _role_map(root)
    assert set(roles) == {ROAD_SURFACE_ROLE, SIDEWALKS_ROLE, CURBS_ROLE, ROAD_MARKINGS_ROLE}
    assert roles[ROAD_SURFACE_ROLE][MATERIAL_ROLE_PROPERTY] == "ASPHALT"
    assert roles[SIDEWALKS_ROLE][MATERIAL_ROLE_PROPERTY] == "CONCRETE"
    assert roles[CURBS_ROLE][MATERIAL_ROLE_PROPERTY] == "CONCRETE"
    assert roles[ROAD_MARKINGS_ROLE][MATERIAL_ROLE_PROPERTY] == "ROAD_MARKING"
    for obj in roles.values():
        _assert_closed_mesh(obj)
        _assert_fourfold_points(vertex.co for vertex in obj.data.vertices)
        _assert_fourfold_meshes((obj,))
        assert obj[MATERIAL_PROFILE_PROPERTY] == ROAD_STRAIGHT_GENERATOR_ID
        assert len(obj.data.materials) == 1
    assert _mesh_component_count(roles[ROAD_SURFACE_ROLE]) == 1
    assert _mesh_component_count(roles[SIDEWALKS_ROLE]) == 4
    assert _mesh_component_count(roles[CURBS_ROLE]) == 4
    assert _mesh_component_count(roles[ROAD_MARKINGS_ROLE]) == 4

    road = roles[ROAD_SURFACE_ROLE]
    minimum = tuple(min(float(v.co[i]) for v in road.data.vertices) for i in range(3))
    maximum = tuple(max(float(v.co[i]) for v in road.data.vertices) for i in range(3))
    _point_close(minimum, (-12.0, -12.0, 0.0))
    _point_close(maximum, (12.0, 12.0, 0.2))
    half_width = ROAD_CONTRACT.roadway_width_m * 0.5
    for polygon in road.data.polygons:
        if abs(float(polygon.normal.z)) >= 0.5:
            continue
        center = polygon.center
        assert not (
            abs(float(center.x)) < half_width - TOLERANCE
            and abs(float(center.y)) < half_width - TOLERANCE
        ), "internal center wall"

    markings = roles[ROAD_MARKINGS_ROLE]
    bottom = ROAD_CONTRACT.roadway_height_m + ROAD_CONTRACT.marking_surface_offset_m
    _close(min(float(v.co.z) for v in markings.data.vertices), bottom)
    for vertex in markings.data.vertices:
        assert max(abs(float(vertex.co.x)), abs(float(vertex.co.y))) >= 7.5 - TOLERANCE
        assert not (
            abs(float(vertex.co.x)) < half_width + TOLERANCE
            and abs(float(vertex.co.y)) < half_width + TOLERANCE
        )

    straight = _generate_straight(
        settings,
        location=(0.0, 12.0, 0.0),
        rotation_degrees=0.0,
        sidewalks=True,
        curbs=True,
    )
    expected_section = _straight_start_points(straight)
    for connector in INTERSECTION_CONNECTOR_ORDER:
        assert _connector_points(root, connector) == expected_section, connector
    assert root["blender_tool_road_profile_id"] == straight["blender_tool_road_profile_id"]

    connected = [straight]
    for location, rotation in (
        ((12.0, 0.0, 0.0), -90.0),
        ((0.0, -12.0, 0.0), 180.0),
        ((-12.0, 0.0, 0.0), 90.0),
    ):
        connected.append(
            _generate_straight(
                settings,
                location=location,
                rotation_degrees=rotation,
                sidewalks=True,
                curbs=True,
            )
        )
    bpy.context.view_layer.update()
    for connection, attached in zip(
        intersection_connection_records(RoadProfileOptions(True, True)), connected
    ):
        _point_close(attached.matrix_world.translation, connection.position_m)
        local_forward = attached.matrix_world.to_3x3() @ Vector((0.0, 1.0, 0.0))
        _point_close(local_forward, connection.outward_direction)


def _assert_profiles(settings):
    remove_generated_objects()
    for sidewalks, curbs, expected_roles, collision_count in (
        (True, True, {ROAD_SURFACE_ROLE, SIDEWALKS_ROLE, CURBS_ROLE, ROAD_MARKINGS_ROLE}, 21),
        (True, False, {ROAD_SURFACE_ROLE, SIDEWALKS_ROLE, ROAD_MARKINGS_ROLE}, 21),
        (False, False, {ROAD_SURFACE_ROLE, ROAD_MARKINGS_ROLE}, 9),
        (False, True, {ROAD_SURFACE_ROLE, ROAD_MARKINGS_ROLE}, 9),
    ):
        root = _generate_intersection(
            settings,
            markings=True,
            phase=1.5,
            sidewalks=sidewalks,
            curbs=curbs,
        )
        canonical = RoadProfileOptions(sidewalks, curbs)
        assert set(_role_map(root)) == expected_roles
        assert root["blender_tool_road_profile_id"] == canonical.identifier
        assert settings.road_intersection.curbs is canonical.curbs
        assert len(intersection_collision_records(canonical)) == collision_count
        remove_generated_objects(ROAD_INTERSECTION_GENERATOR_ID)
    normalized = RoadIntersectionParameters(True, 7.5, False, True)
    assert normalized.marking_phase_m == 1.5
    assert normalized.sidewalks is False and normalized.curbs is False
    bare = _generate_intersection(
        settings, markings=False, phase=0.0, sidewalks=False, curbs=False
    )
    assert set(_role_map(bare)) == {ROAD_SURFACE_ROLE}
    assert len(_role_map(bare)[ROAD_SURFACE_ROLE].data.materials) == 1


def _assert_lifecycle(settings):
    remove_generated_objects()
    straight = _generate_straight(
        settings,
        location=(0.0, 0.0, 0.0),
        rotation_degrees=0.0,
        sidewalks=True,
        curbs=True,
    )
    settings.lamp_asset_type = "ROAD_CURVE"
    curve = get_asset_registry().get(ROAD_CURVE_GENERATOR_ID).create_generator().generate(
        bpy.context
    )
    settings.lamp_asset_type = ROAD_INTERSECTION_ASSET_TYPE
    first = _generate_intersection(settings, sidewalks=True, curbs=True)
    second = _generate_intersection(settings, markings=False, sidewalks=False, curbs=False)
    first_id = first[INSTANCE_ID_PROPERTY]
    second_id = second[INSTANCE_ID_PROPERTY]
    peer_pointers = {
        straight.as_pointer(),
        curve.as_pointer(),
        *(obj.as_pointer() for obj in get_generated_objects(ROAD_INTERSECTION_GENERATOR_ID, second_id)),
    }
    first.matrix_world = Matrix.Translation((4.0, -3.0, 0.0)) @ Matrix.Rotation(0.25, 4, "Z")
    expected_matrix = first.matrix_world.copy()
    _set_intersection(settings, markings=True, phase=0.0, sidewalks=True, curbs=True)
    replacement, removed = get_asset_registry().get(
        ROAD_INTERSECTION_GENERATOR_ID
    ).create_generator().regenerate(bpy.context, instance_id=first_id)
    assert removed > 0
    assert replacement[INSTANCE_ID_PROPERTY] == first_id
    assert replacement.matrix_world == expected_matrix
    current_peers = {
        straight.as_pointer(),
        curve.as_pointer(),
        *(obj.as_pointer() for obj in get_generated_objects(ROAD_INTERSECTION_GENERATOR_ID, second_id)),
    }
    assert current_peers == peer_pointers
    generator = get_asset_registry().get(ROAD_INTERSECTION_GENERATOR_ID).create_generator()
    assert generator.delete(bpy.context, instance_id=first_id) > 0
    assert get_generated_objects(ROAD_INTERSECTION_GENERATOR_ID, second_id)
    assert generator.delete(bpy.context, instance_id=second_id) > 0
    assert bpy.data.objects.get(straight.name) is straight
    assert bpy.data.objects.get(curve.name) is curve


def _assert_collision_lod_export(settings):
    remove_generated_objects()
    settings.lamp_asset_type = ROAD_INTERSECTION_ASSET_TYPE
    root = _generate_intersection(
        settings, markings=True, phase=0.0, sidewalks=True, curbs=True
    )
    instance_id = root[INSTANCE_ID_PROPERTY]
    peer = _generate_intersection(
        settings, markings=False, phase=0.0, sidewalks=False, curbs=False
    )
    config = UnrealExportConfig(
        tempfile.gettempdir(),
        merge_components=True,
        apply_modifiers=True,
        generate_simple_collision=True,
        export_json_manifest=False,
        overwrite_existing_files=True,
    )
    with prepared_asset(
        bpy.context,
        ROAD_INTERSECTION_GENERATOR_ID,
        config,
        instance_id=instance_id,
    ) as prepared:
        assert len(prepared.collision_objects) == 21
        assert [obj["blender_tool_collision_shape"] for obj in prepared.collision_objects] == [
            record["label"]
            for record in intersection_collision_records(RoadProfileOptions(True, True))
        ]
        assert all(obj.name.startswith("UCX_SM_RoadIntersection_") for obj in prepared.collision_objects)
        for obj in prepared.collision_objects:
            _assert_closed_mesh(obj)
            assert not obj.data.materials
        _assert_fourfold_points(
            vertex.co
            for obj in prepared.collision_objects
            for vertex in obj.data.vertices
        )
        _assert_fourfold_meshes(prepared.collision_objects)
        collision_before = _collision_signature(prepared)
    with prepared_asset(
        bpy.context,
        ROAD_INTERSECTION_GENERATOR_ID,
        config,
        instance_id=peer[INSTANCE_ID_PROPERTY],
    ) as prepared:
        assert len(prepared.collision_objects) == 9

    result = generate_lods(
        bpy.context,
        ROAD_INTERSECTION_GENERATOR_ID,
        default_lod_configuration("balanced"),
        instance_id=instance_id,
    )
    print(
        "ROAD_INTERSECTION_LOD_RESULT",
        result.status,
        [level.quality["result_triangles"] for level in result.levels],
    )
    assert result.status == "PASS"
    assert all(level.used_strategy == "NATIVE" for level in result.levels)
    lod_roots = persistent_lod_roots(ROAD_INTERSECTION_GENERATOR_ID, instance_id)
    assert [value["blender_tool_lod_level"] for value in lod_roots] == [1, 2, 3]
    triangle_counts = [_triangle_count(root), *(_triangle_count(value) for value in lod_roots)]
    vertex_counts = [
        sum(len(obj.data.vertices) for obj in _role_map(value).values())
        for value in (root, *lod_roots)
    ]
    print("ROAD_INTERSECTION_LOD_METRICS", vertex_counts, triangle_counts)
    assert all(left > right for left, right in zip(triangle_counts, triangle_counts[1:])), triangle_counts
    base_materials = {
        role: tuple(material.name for material in obj.data.materials)
        for role, obj in _role_map(root).items()
    }
    for index, lod_root in enumerate(lod_roots, 1):
        assert lod_root.parent is root
        assert lod_root.matrix_local == Matrix.Identity(4)
        assert lod_root["blender_tool_road_intersection_corner_segments"] == intersection_corner_segments(index)
        assert lod_root["blender_tool_road_intersection_arm_segments"] == intersection_road_arm_segments(index)
        connections = json.loads(lod_root["blender_tool_road_connections"])
        assert [value["position_m"] for value in connections] == [
            [0.0, 12.0, 0.0], [12.0, 0.0, 0.0], [0.0, -12.0, 0.0], [-12.0, 0.0, 0.0]
        ]
        lod_roles = _role_map(lod_root)
        assert set(lod_roles) == set(base_materials)
        for role, obj in lod_roles.items():
            _assert_closed_mesh(obj)
            _assert_fourfold_points(vertex.co for vertex in obj.data.vertices)
            _assert_fourfold_meshes((obj,))
            assert tuple(material.name for material in obj.data.materials) == base_materials[role]
        minimum, maximum = intersection_bounds(RoadProfileOptions(True, True), True)
        all_vertices = [
            vertex.co
            for obj in _role_map(lod_root).values()
            for vertex in obj.data.vertices
        ]
        _point_close(
            tuple(min(float(value[axis]) for value in all_vertices) for axis in range(3)),
            minimum,
        )
        _point_close(
            tuple(max(float(value[axis]) for value in all_vertices) for axis in range(3)),
            maximum,
        )

    with prepared_asset(
        bpy.context,
        ROAD_INTERSECTION_GENERATOR_ID,
        config,
        instance_id=instance_id,
    ) as prepared:
        assert _collision_signature(prepared) == collision_before

    source_before = _source_snapshot()
    with tempfile.TemporaryDirectory(prefix="blendertool_intersection_export_") as raw:
        base = Path(raw)
        merged = base / "merged"
        merged.mkdir()
        exported = export_lamp_type(
            bpy.context,
            ROAD_INTERSECTION_GENERATOR_ID,
            UnrealExportConfig(
                str(merged),
                merge_components=True,
                apply_modifiers=True,
                generate_simple_collision=True,
                export_json_manifest=True,
                overwrite_existing_files=True,
                export_lods=True,
            ),
            instance_id=instance_id,
        )
        assert exported.fbx_path.is_file() and exported.fbx_path.stat().st_size > 0
        assert len(exported.lod_fbx_paths) == 3
        manifest = json.loads(exported.manifest_path.read_text(encoding="utf-8"))
        contract = manifest["asset_contract"]
        assert manifest["asset_id"] == ROAD_INTERSECTION_GENERATOR_ID
        assert manifest["instance_id"] == instance_id != peer[INSTANCE_ID_PROPERTY]
        assert manifest["blender_tool_version"] == "0.15.0"
        assert contract["asset_instance"]["instance_id"] == instance_id
        assert contract["tool_version"] == "0.15.0"
        assert contract["export_mode"] == "SELECTED"
        assert contract["connector_order"] == list(INTERSECTION_CONNECTOR_ORDER)
        assert contract["collision"]["ucx_body_count"] == 21
        assert contract["lod"]["corner_segment_counts"]["LOD3"] == 1
        assert len(manifest["collision_components"]) == 21
        assert len(manifest["lod_system"]["levels"]) == 4
        assert contract["markings"]["phase_at_each_connector_m"] == 0.0
        assert contract["markings"]["inward_phase_at_each_connector_m"] == 0.0

        components = base / "components"
        components.mkdir()
        component_result = export_lamp_type(
            bpy.context,
            ROAD_INTERSECTION_GENERATOR_ID,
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
        assert len(component_result.object_states) == 4
        assert not component_result.collision_names
        assert all(state.material_names for state in component_result.object_states)
        cases = [
            {
                "asset_name": exported.asset_name,
                "generator_id": exported.generator_id,
                "fbx_path": str(exported.fbx_path),
                "dimensions_m": exported.dimensions_m,
                "material_names": list(exported.material_names),
                "collision_names": list(exported.collision_names),
            }
        ]
        for level in manifest["lod_system"]["levels"]:
            if level["lod_index"] == 0:
                continue
            material_names = sorted(
                {
                    name
                    for entry in level["material_slots"]
                    for name in entry["slots"]
                }
            )
            cases.append(
                {
                    "asset_name": level["asset_name"],
                    "generator_id": exported.generator_id,
                    "fbx_path": str(merged / level["fbx_filename"]),
                    "dimensions_m": level["bounds"]["dimensions_m"],
                    "material_names": material_names,
                    "collision_names": [],
                }
            )
        cases.append(
            {
                "expected_visible_names": [
                    state.name
                    for state in component_result.object_states
                    if not state.collision
                ],
                "generator_id": component_result.generator_id,
                "fbx_path": str(component_result.fbx_path),
                "dimensions_m": component_result.dimensions_m,
                "material_names": list(component_result.material_names),
                "collision_names": [],
            }
        )
        _run_fbx_roundtrip(base / "roundtrip.json", cases)
    assert _source_snapshot() == source_before
    assert not temporary_collection_names()


def _assert_batch():
    document = json.loads(
        (PROJECT_ROOT / "examples" / "batches" / "road_intersection_phase3a.json").read_text(
            encoding="utf-8"
        )
    )
    with tempfile.TemporaryDirectory(prefix="blendertool_intersection_batch_") as raw:
        output = Path(raw) / "output"
        validation = validate_batch(document, output)
        assert validation.exit_code == 0, validation.report
        assert len(validation.plan.instances) == 8
        assert validation.plan.instances[0].lod.levels == (1, 2, 3)
        result = run_batch(document, output, context=bpy.context)
        assert result.exit_code == 0, result.report
        assert result.final_directory.is_dir()
        assert len(result.manifest["instances"]) == 8
        intersections = [
            entry
            for entry in result.manifest["instances"]
            if entry["asset_id"] == ROAD_INTERSECTION_GENERATOR_ID
        ]
        assert len(intersections) == 2
        assert {entry["asset_contract"]["profile_id"] for entry in intersections} == {
            SUPPORTED_PROFILE_IDS[0], SUPPORTED_PROFILE_IDS[-1]
        }
        assert {entry["asset_contract"]["collision"]["ucx_body_count"] for entry in intersections} == {9, 21}
        assert all(entry["asset_contract"]["export_mode"] == "BATCH" for entry in intersections)
        assert all(entry["collision_generated"] for entry in result.manifest["instances"])
        assert not temporary_collection_names()


def _assert_blend_reload(settings):
    remove_generated_objects(ROAD_INTERSECTION_GENERATOR_ID)
    root = _generate_intersection(
        settings,
        markings=True,
        phase=1.5,
        sidewalks=True,
        curbs=True,
    )
    result = generate_lods(
        bpy.context,
        ROAD_INTERSECTION_GENERATOR_ID,
        default_lod_configuration("balanced"),
        instance_id=root[INSTANCE_ID_PROPERTY],
    )
    assert result.status == "PASS"
    with tempfile.TemporaryDirectory(prefix="blendertool_intersection_blend_") as raw:
        blend_path = Path(raw) / "road_intersection_reload.blend"
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_path), check_existing=False)
        completed = subprocess.run(
            [
                bpy.app.binary_path,
                "--background",
                str(blend_path),
                "--python-exit-code",
                "1",
                "--python",
                str(PROJECT_ROOT / "tests" / "road_intersection_reload_test.py"),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=240,
        )
        print(completed.stdout)
        if completed.stderr:
            print(completed.stderr)
        assert completed.returncode == 0
        assert "ROAD_INTERSECTION_BLEND_RELOAD_REGENERATE_OK" in completed.stdout


def main():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    _assert_contract_helpers()
    BlenderTool.register()
    try:
        settings = bpy.context.scene.blender_tool
        settings.lamp_asset_type = ROAD_INTERSECTION_ASSET_TYPE
        definition = get_asset_registry().get(ROAD_INTERSECTION_GENERATOR_ID)
        assert definition.ui.selection_identifier == ROAD_INTERSECTION_ASSET_TYPE
        assert definition.material_profile_id == ROAD_STRAIGHT_GENERATOR_ID
        assert definition.material_roles == ROAD_CONTRACT.material_slot_order
        assert definition.create_generator().supported_native_lod_indices() == frozenset({1, 2, 3})
        assert [parameter.name for parameter in definition.parameters] == [
            "road_markings", "marking_phase_m", "sidewalks", "curbs"
        ]
        assert next(
            value for value in definition.parameters if value.name == "marking_phase_m"
        ).ui_visible is False
        assert all(
            value.name not in {
                "arm_length", "connector_distance", "corner_radius", "marking_phase_m",
                "road_width", "lane_count", "segment_count",
            }
            for value in definition.parameters
            if value.ui_visible
        )
        _assert_generated_geometry(settings)
        _assert_profiles(settings)
        _assert_lifecycle(settings)
        _assert_collision_lod_export(settings)
        _assert_batch()
        _assert_blend_reload(settings)
        print("ROAD_INTERSECTION_CONTRACT_CONNECTORS_OK")
        print("ROAD_INTERSECTION_GEOMETRY_SYMMETRY_OK")
        print("ROAD_INTERSECTION_PROFILES_MARKINGS_OK")
        print("ROAD_INTERSECTION_LIFECYCLE_OWNERSHIP_OK")
        print("ROAD_INTERSECTION_COLLISION_LOD_OK")
        print("ROAD_INTERSECTION_EXPORT_MANIFEST_ROUNDTRIP_OK")
        print("ROAD_INTERSECTION_BATCH_OK")
        print("ROAD_INTERSECTION_BLEND_RELOAD_REGENERATE_OK")
        print("BLENDERTOOL_ROAD_INTERSECTION_TEST_OK")
    finally:
        remove_generated_objects()
        BlenderTool.unregister()
    assert not temporary_collection_names()


if __name__ == "__main__":
    main()
