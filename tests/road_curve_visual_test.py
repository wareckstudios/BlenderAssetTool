"""Build and render the reproducible Phase 2 connected-road inspection scene."""

import math
from pathlib import Path
import sys


sys.dont_write_bytecode = True
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT.parent))

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import BlenderTool  # noqa: E402
from BlenderTool.assets.metadata import INSTANCE_ID_PROPERTY  # noqa: E402
from BlenderTool.assets.registry import get_asset_registry  # noqa: E402
from BlenderTool.export.export_config import UnrealExportConfig  # noqa: E402
from BlenderTool.export.fbx_exporter import export_lamp_type  # noqa: E402
from BlenderTool.generators.road_curve_generator import (  # noqa: E402
    ROAD_CURVE_GENERATOR_ID,
)
from BlenderTool.generators.road_straight_generator import (  # noqa: E402
    ROAD_STRAIGHT_GENERATOR_ID,
)
from BlenderTool.lod.generation import generate_lods, persistent_lod_roots  # noqa: E402
from BlenderTool.lod.model import default_lod_configuration  # noqa: E402
from BlenderTool.roads.contract import ROAD_CONTRACT, advance_marking_phase  # noqa: E402
from BlenderTool.utils.collection_utils import remove_generated_objects  # noqa: E402


def _arguments():
    arguments = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    if len(arguments) != 1:
        raise SystemExit("Usage: road_curve_visual_test.py -- OUTPUT_DIRECTORY")
    output = Path(arguments[0]).resolve()
    output.mkdir(parents=True, exist_ok=True)
    return output


def _straight(settings, location, *, phase, sidewalks, curbs, markings):
    values = settings.road_straight
    values.length = 12.0
    values.road_markings = markings
    values.marking_phase_m = phase
    values.sidewalks = sidewalks
    values.curbs = curbs
    root = get_asset_registry().get(
        ROAD_STRAIGHT_GENERATOR_ID
    ).create_generator().generate(bpy.context)
    root.location = location
    return root


def _curve(settings, location, *, phase, sidewalks, curbs, markings):
    values = settings.road_curve
    values.road_markings = markings
    values.marking_phase_m = phase
    values.sidewalks = sidewalks
    values.curbs = curbs
    root = get_asset_registry().get(
        ROAD_CURVE_GENERATOR_ID
    ).create_generator().generate(bpy.context)
    root.location = location
    return root


def _sequence(settings, x_offset, *, phase, sidewalks, curbs, markings):
    incoming = _straight(
        settings,
        (x_offset, -12.0, 0.0),
        phase=phase,
        sidewalks=sidewalks,
        curbs=curbs,
        markings=markings,
    )
    curve = _curve(
        settings,
        (x_offset, 0.0, 0.0),
        phase=phase,
        sidewalks=sidewalks,
        curbs=curbs,
        markings=markings,
    )
    outgoing_phase = advance_marking_phase(phase, ROAD_CONTRACT.curve_arc_length_m)
    outgoing = _straight(
        settings,
        (x_offset + 16.0, 16.0, 0.0),
        phase=outgoing_phase,
        sidewalks=sidewalks,
        curbs=curbs,
        markings=markings,
    )
    outgoing.rotation_euler.z = math.radians(-90.0)
    return incoming, curve, outgoing


def _look_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def _render_setup(output):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.studio_light = "paint.sl"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "BOTH"
    scene.display.shading.curvature_ridge_factor = 1.6
    scene.display.shading.curvature_valley_factor = 1.2
    scene.display.shading.background_type = "VIEWPORT"
    scene.display.shading.background_color = (0.035, 0.045, 0.060)
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.render.filepath = str(output / "road_curve_phase2_visual.png")
    camera_data = bpy.data.cameras.new("RoadCurveVisualCamera")
    camera = bpy.data.objects.new("RoadCurveVisualCamera", camera_data)
    scene.collection.objects.link(camera)
    camera.location = (87.0, -82.0, 73.0)
    camera_data.lens = 52.0
    _look_at(camera, (31.0, 5.0, 0.0))
    scene.camera = camera
    scene.world.color = (0.025, 0.030, 0.040)
    return scene


def main():
    output = _arguments()
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    BlenderTool.register()
    try:
        settings = bpy.context.scene.blender_tool
        full = _sequence(
            settings,
            0.0,
            phase=4.5,
            sidewalks=True,
            curbs=True,
            markings=True,
        )
        bare = _sequence(
            settings,
            40.0,
            phase=0.0,
            sidewalks=False,
            curbs=False,
            markings=False,
        )
        bpy.context.view_layer.update()
        for incoming, curve, outgoing in (full, bare):
            assert (
                incoming.matrix_world @ Vector((0.0, 12.0, 0.0))
                - curve.matrix_world @ Vector((0.0, 0.0, 0.0))
            ).length <= ROAD_CONTRACT.position_tolerance_m
            assert (
                curve.matrix_world @ Vector((16.0, 16.0, 0.0))
                - outgoing.matrix_world @ Vector((0.0, 0.0, 0.0))
            ).length <= ROAD_CONTRACT.position_tolerance_m

        full_curve = full[1]
        lod_result = generate_lods(
            bpy.context,
            ROAD_CURVE_GENERATOR_ID,
            default_lod_configuration("balanced"),
            instance_id=full_curve[INSTANCE_ID_PROPERTY],
        )
        assert lod_result.status == "PASS"
        for root in persistent_lod_roots(
            ROAD_CURVE_GENERATOR_ID,
            full_curve[INSTANCE_ID_PROPERTY],
        ):
            root.hide_render = True

        merged_directory = output / "merged_export"
        component_directory = output / "component_export"
        merged_directory.mkdir(exist_ok=True)
        component_directory.mkdir(exist_ok=True)
        merged_result = export_lamp_type(
            bpy.context,
            ROAD_CURVE_GENERATOR_ID,
            UnrealExportConfig(
                str(merged_directory),
                merge_components=True,
                apply_modifiers=True,
                generate_simple_collision=True,
                export_json_manifest=True,
                overwrite_existing_files=True,
                export_lods=True,
            ),
            instance_id=full_curve[INSTANCE_ID_PROPERTY],
        )
        component_result = export_lamp_type(
            bpy.context,
            ROAD_CURVE_GENERATOR_ID,
            UnrealExportConfig(
                str(component_directory),
                merge_components=False,
                apply_modifiers=True,
                generate_simple_collision=False,
                export_json_manifest=True,
                overwrite_existing_files=True,
            ),
            instance_id=full_curve[INSTANCE_ID_PROPERTY],
        )
        assert merged_result.fbx_path.is_file()
        assert len(merged_result.lod_fbx_paths) == 3
        assert component_result.fbx_path.is_file()

        scene = _render_setup(output)
        bpy.ops.wm.save_as_mainfile(
            filepath=str(output / "road_curve_phase2_visual.blend"),
            check_existing=False,
        )
        bpy.ops.render.render(write_still=True)
        print("ROAD_CURVE_VISUAL_BLEND", output / "road_curve_phase2_visual.blend")
        print("ROAD_CURVE_VISUAL_RENDER", scene.render.filepath)
        print("ROAD_CURVE_VISUAL_MERGED_EXPORT", merged_result.fbx_path)
        print("ROAD_CURVE_VISUAL_COMPONENT_EXPORT", component_result.fbx_path)
        print("BLENDERTOOL_ROAD_CURVE_VISUAL_TEST_OK")
    finally:
        remove_generated_objects()
        BlenderTool.unregister()


if __name__ == "__main__":
    main()
