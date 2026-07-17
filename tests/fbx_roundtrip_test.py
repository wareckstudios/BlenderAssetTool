"""Import exported FBX files into clean Blender data and verify the roundtrip.

Called by blender_smoke_test.py with a JSON case file after ``--``.
"""

import json
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector


def _clean_blender_data():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for collection in list(bpy.data.collections):
        bpy.data.collections.remove(collection)
    for mesh in list(bpy.data.meshes):
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)
    for material in list(bpy.data.materials):
        if material.users == 0:
            bpy.data.materials.remove(material)


def _assert_close(actual, expected, tolerance):
    assert abs(float(actual) - float(expected)) <= tolerance, (
        actual,
        expected,
        tolerance,
    )


def _world_bounds(obj):
    coordinates = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    minimum = tuple(min(coordinate[axis] for coordinate in coordinates) for axis in range(3))
    maximum = tuple(max(coordinate[axis] for coordinate in coordinates) for axis in range(3))
    return minimum, maximum


def _assert_identity(obj):
    assert obj.location.length < 1e-5, (obj.name, tuple(obj.location))
    assert all(abs(value) < 1e-5 for value in obj.rotation_euler), (
        obj.name,
        tuple(obj.rotation_euler),
    )
    assert all(abs(value - 1.0) < 1e-5 for value in obj.scale), (
        obj.name,
        tuple(obj.scale),
    )


def _assert_closed_convex(obj):
    assert obj.type == "MESH"
    assert not obj.data.materials, obj.name
    bm = bmesh.new()
    try:
        bm.from_mesh(obj.data)
        bm.normal_update()
        assert bm.verts and bm.faces, obj.name
        assert all(edge.is_manifold for edge in bm.edges), obj.name
        assert abs(bm.calc_volume(signed=True)) > 1e-10, obj.name
        tolerance = max(float(obj.dimensions.length), 1.0) * 1e-5
        for face in bm.faces:
            origin = face.verts[0].co
            distances = [face.normal.dot(vertex.co - origin) for vertex in bm.verts]
            assert not (
                min(distances) < -tolerance and max(distances) > tolerance
            ), (obj.name, "non-convex")
    finally:
        bm.free()


def _run_case(case):
    _clean_blender_data()
    fbx_path = Path(case["fbx_path"])
    assert fbx_path.exists() and fbx_path.stat().st_size > 0
    result = bpy.ops.import_scene.fbx(
        filepath=str(fbx_path),
        use_custom_props=True,
    )
    assert result == {"FINISHED"}, result

    mesh_objects = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    main_objects = [obj for obj in mesh_objects if obj.name == case["asset_name"]]
    assert len(main_objects) == 1, [obj.name for obj in mesh_objects]
    main = main_objects[0]
    _assert_identity(main)
    assert main.get("blender_tool_generator") == case["generator_id"]
    assert main.get("blender_tool_export_asset") == case["asset_name"]

    minimum, maximum = _world_bounds(main)
    _assert_close(minimum[2], 0.0, 2e-4)
    expected_dimensions = case["dimensions_m"]
    for axis, key in enumerate(("width", "depth", "height")):
        actual = maximum[axis] - minimum[axis]
        expected = expected_dimensions[key]
        tolerance = max(2e-4, abs(expected) * 2e-4)
        _assert_close(actual, expected, tolerance)

    actual_materials = tuple(
        material.name for material in main.data.materials if material is not None
    )
    assert set(actual_materials) == set(case["material_names"]), (
        actual_materials,
        case["material_names"],
    )
    used_materials = {
        main.data.materials[polygon.material_index].name
        for polygon in main.data.polygons
        if polygon.material_index < len(main.data.materials)
        and main.data.materials[polygon.material_index] is not None
    }
    assert used_materials == set(case["material_names"]), used_materials

    collision_objects = sorted(
        (obj for obj in mesh_objects if obj.name.startswith("UCX_")),
        key=lambda obj: obj.name,
    )
    assert [obj.name for obj in collision_objects] == sorted(case["collision_names"])
    for collision in collision_objects:
        _assert_identity(collision)
        assert bool(collision.get("blender_tool_export_collision"))
        assert collision.get("blender_tool_generator") == case["generator_id"]
        _assert_closed_convex(collision)

    return {
        "asset_name": main.name,
        "dimensions_m": tuple(round(float(value), 6) for value in main.dimensions),
        "materials": actual_materials,
        "collision_count": len(collision_objects),
    }


def main():
    arguments = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    if len(arguments) != 1:
        raise RuntimeError("Expected one JSON roundtrip case file after '--'.")
    case_file = Path(arguments[0])
    payload = json.loads(case_file.read_text(encoding="utf-8"))
    metrics = [_run_case(case) for case in payload["cases"]]
    print("FBX_ROUNDTRIP_METRICS", metrics)
    print("FBX_ROUNDTRIP_OK")


if __name__ == "__main__":
    main()
