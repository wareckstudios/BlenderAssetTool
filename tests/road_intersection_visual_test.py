"""Create the final Phase 8.3 acceptance scene, render and export artifacts."""

import math
from pathlib import Path
import sys


sys.dont_write_bytecode = True
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT.parent))

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import BlenderTool  # noqa: E402
from BlenderTool.assets.registry import get_asset_registry  # noqa: E402
from BlenderTool.export.export_config import UnrealExportConfig  # noqa: E402
from BlenderTool.export.fbx_exporter import export_lamp_type  # noqa: E402
from BlenderTool.generators.road_intersection_generator import (  # noqa: E402
    ROAD_INTERSECTION_GENERATOR_ID,
)
from BlenderTool.generators.road_straight_generator import (  # noqa: E402
    ROAD_STRAIGHT_GENERATOR_ID,
)
from BlenderTool.lod.generation import generate_lods, persistent_lod_roots  # noqa: E402
from BlenderTool.lod.model import default_lod_configuration  # noqa: E402


def _output_directory():
    if "--" not in sys.argv:
        raise SystemExit("Usage: road_intersection_visual_test.py -- OUTPUT_DIRECTORY")
    value = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    value.mkdir(parents=True, exist_ok=True)
    return value


def _intersection(settings, location, *, markings=True, sidewalks=True, curbs=True):
    values = settings.road_intersection
    values.road_markings = markings
    values.marking_phase_m = 0.0
    values.sidewalks = sidewalks
    values.curbs = curbs
    root = get_asset_registry().get(
        ROAD_INTERSECTION_GENERATOR_ID
    ).create_generator().generate(bpy.context)
    root.location = location
    return root


def _straight(settings, location, rotation, *, markings=True, sidewalks=True, curbs=True):
    values = settings.road_straight
    values.length = 12.0
    values.road_markings = markings
    values.marking_phase_m = 0.0
    values.sidewalks = sidewalks
    values.curbs = curbs
    root = get_asset_registry().get(
        ROAD_STRAIGHT_GENERATOR_ID
    ).create_generator().generate(bpy.context)
    root.location = location
    root.rotation_euler.z = math.radians(rotation)
    return root


def _connected_group(settings, center, *, full):
    x_value, y_value, z_value = center
    sidewalks = bool(full)
    intersection = _intersection(
        settings,
        center,
        markings=bool(full),
        sidewalks=sidewalks,
        curbs=sidewalks,
    )
    attachments = (
        ((x_value, y_value + 12.0, z_value), 0.0),
        ((x_value + 12.0, y_value, z_value), -90.0),
        ((x_value, y_value - 12.0, z_value), 180.0),
        ((x_value - 12.0, y_value, z_value), 90.0),
    )
    roads = [
        _straight(
            settings,
            location,
            rotation,
            markings=bool(full),
            sidewalks=sidewalks,
            curbs=sidewalks,
        )
        for location, rotation in attachments
    ]
    return intersection, roads


def _show_lod(settings, location, index):
    root = _intersection(settings, location, markings=True, sidewalks=True, curbs=True)
    if index == 0:
        return root
    result = generate_lods(
        bpy.context,
        ROAD_INTERSECTION_GENERATOR_ID,
        default_lod_configuration("balanced"),
        instance_id=root["blender_tool_instance_id"],
    )
    assert result.status == "PASS"
    lod_roots = persistent_lod_roots(
        ROAD_INTERSECTION_GENERATOR_ID,
        root["blender_tool_instance_id"],
    )
    for child in root.children:
        if child.type == "MESH":
            child.hide_render = True
            child.hide_set(True)
    for lod_root in lod_roots:
        visible = int(lod_root["blender_tool_lod_level"]) == index
        for child in lod_root.children:
            if child.type == "MESH":
                child.hide_render = not visible
                child.hide_set(not visible)
    return root


def _look_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def _setup_render(output):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1150
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.render.filepath = str(output / "road_intersection_phase3b_final.png")
    scene.world.color = (0.09, 0.105, 0.125)

    bpy.ops.mesh.primitive_plane_add(size=240.0, location=(5.0, 4.0, -0.03))
    ground = bpy.context.object
    ground.name = "Phase3B_VisualGround"
    material = bpy.data.materials.new("Phase3B_VisualGroundMaterial")
    material.diffuse_color = (0.14, 0.16, 0.18, 1.0)
    material.roughness = 0.92
    ground.data.materials.append(material)

    sun_data = bpy.data.lights.new("Phase3B_Sun", "SUN")
    sun_data.energy = 3.0
    sun_data.angle = math.radians(12.0)
    sun = bpy.data.objects.new("Phase3B_Sun", sun_data)
    scene.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(28.0), math.radians(-18.0), math.radians(-35.0))

    area_data = bpy.data.lights.new("Phase3B_Fill", "AREA")
    area_data.energy = 3000.0
    area_data.shape = "DISK"
    area_data.size = 45.0
    area = bpy.data.objects.new("Phase3B_Fill", area_data)
    scene.collection.objects.link(area)
    area.location = (5.0, -15.0, 75.0)
    _look_at(area, (5.0, 4.0, 0.0))

    camera_data = bpy.data.cameras.new("Phase3B_Camera")
    camera = bpy.data.objects.new("Phase3B_Camera", camera_data)
    scene.collection.objects.link(camera)
    camera.location = (82.0, -125.0, 118.0)
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = 160.0
    _look_at(camera, (0.0, 7.0, 0.0))
    scene.camera = camera


def main():
    output = _output_directory()
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    BlenderTool.register()
    try:
        settings = bpy.context.scene.blender_tool
        settings.lamp_asset_type = "ROAD_INTERSECTION"
        full, _full_roads = _connected_group(settings, (-34.0, -15.0, 0.0), full=True)
        full_lods = generate_lods(
            bpy.context,
            ROAD_INTERSECTION_GENERATOR_ID,
            default_lod_configuration("balanced"),
            instance_id=full["blender_tool_instance_id"],
        )
        assert full_lods.status == "PASS"
        _bare, _bare_roads = _connected_group(settings, (34.0, -15.0, 0.0), full=False)
        _intersection(
            settings,
            (-15.0, 14.0, 0.0),
            markings=False,
            sidewalks=True,
            curbs=True,
        )
        _intersection(
            settings,
            (15.0, 14.0, 0.0),
            markings=True,
            sidewalks=True,
            curbs=False,
        )
        for index, x_value in enumerate((-45.0, -15.0, 15.0, 45.0)):
            _show_lod(settings, (x_value, 48.0, 0.0), index)

        _setup_render(output)
        bpy.context.view_layer.update()
        bpy.ops.render.render(write_still=True)

        export_directory = output / "targeted_export"
        export_directory.mkdir(exist_ok=True)
        result = export_lamp_type(
            bpy.context,
            ROAD_INTERSECTION_GENERATOR_ID,
            UnrealExportConfig(
                str(export_directory),
                merge_components=True,
                apply_modifiers=True,
                generate_simple_collision=True,
                export_json_manifest=True,
                overwrite_existing_files=True,
                export_lods=True,
            ),
            instance_id=full["blender_tool_instance_id"],
        )
        component_directory = output / "targeted_component_export"
        component_directory.mkdir(exist_ok=True)
        component_result = export_lamp_type(
            bpy.context,
            ROAD_INTERSECTION_GENERATOR_ID,
            UnrealExportConfig(
                str(component_directory),
                merge_components=False,
                apply_modifiers=True,
                generate_simple_collision=False,
                export_json_manifest=True,
                overwrite_existing_files=True,
            ),
            instance_id=full["blender_tool_instance_id"],
        )
        blend_path = output / "road_intersection_phase3b_final.blend"
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_path), check_existing=False)
        print("ROAD_INTERSECTION_VISUAL_BLEND", blend_path)
        print("ROAD_INTERSECTION_VISUAL_RENDER", bpy.context.scene.render.filepath)
        print("ROAD_INTERSECTION_VISUAL_MERGED_EXPORT", result.fbx_path)
        print("ROAD_INTERSECTION_VISUAL_MANIFEST", result.manifest_path)
        print("ROAD_INTERSECTION_VISUAL_COMPONENT_EXPORT", component_result.fbx_path)
        print("BLENDERTOOL_ROAD_INTERSECTION_VISUAL_TEST_OK")
    finally:
        BlenderTool.unregister()


if __name__ == "__main__":
    main()
