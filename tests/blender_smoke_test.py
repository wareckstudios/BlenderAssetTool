"""Headless Blender 4.5 smoke tests for both street-lamp generators.

Run from the project root with:
    blender --background --factory-startup --python tests/blender_smoke_test.py
"""

from pathlib import Path
import re
import sys


sys.dont_write_bytecode = True
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT.parent))

import bmesh  # noqa: E402
import bpy  # noqa: E402

import BlenderTool  # noqa: E402
from BlenderTool.generators.bad_street_lamp_generator import (  # noqa: E402
    BAD_STREET_LAMP_GENERATOR_ID,
    resolve_bad_street_lamp_style,
)
from BlenderTool.generators.classic_street_lamp_generator import (  # noqa: E402
    CLASSIC_STREET_LAMP_GENERATOR_ID,
    resolve_classic_street_lamp_style,
)
from BlenderTool.properties.bad_street_lamp_properties import (  # noqa: E402
    get_bad_street_lamp_dimensions,
)
from BlenderTool.properties.classic_street_lamp_properties import (  # noqa: E402
    get_classic_street_lamp_dimensions,
)
from BlenderTool.properties.tool_properties import (  # noqa: E402
    apply_style_preset,
)
from BlenderTool.styles.style_config import get_style_settings  # noqa: E402
from BlenderTool.utils.collection_utils import (  # noqa: E402
    GENERATED_COLLECTION_NAME,
    GENERATED_GENERATOR_TAG,
    GENERATED_OBJECT_TAG,
    get_generated_objects,
    remove_generated_objects,
)


PRESETS = (
    "GROUNDED_STYLIZED",
    "MORE_REALISTIC",
    "MORE_SIMPLIFIED",
)


def _assert_no_legacy_identifiers():
    old_files = (
        "generators/street_lamp_generator.py",
        "operators/generate_street_lamp.py",
        "properties/street_lamp_properties.py",
    )
    assert not any((PROJECT_ROOT / path).exists() for path in old_files)

    pattern = re.compile(
        r"\bStreetLampGenerator\b|SM_StreetLamp_|"
        r"blendertool\.(?:generate|regenerate)_street_lamp\b|"
        r"\bBlenderToolStreetLampProperties\b|"
        r"\bSTREET_LAMP_GENERATOR_ID\s*=\s*['\"]street_lamp['\"]"
    )
    test_file = Path(__file__).resolve()
    sources = [
        source
        for source in PROJECT_ROOT.rglob("*.py")
        if source.resolve() != test_file
    ]
    sources.append(PROJECT_ROOT / "README.md")
    for source in sources:
        assert not pattern.search(source.read_text(encoding="utf-8")), source


def _assert_identity_transform(obj):
    assert obj.location.length < 1e-8, (obj.name, "location")
    assert all(abs(value - 1.0) < 1e-8 for value in obj.scale), (
        obj.name,
        "scale",
    )
    assert all(abs(value) < 1e-8 for value in obj.rotation_euler), (
        obj.name,
        "rotation",
    )


def _validate_asset(generator_id, expected_height, expected_root_name):
    objects = get_generated_objects(generator_id)
    assert objects, generator_id
    collection = bpy.data.collections[GENERATED_COLLECTION_NAME]
    roots = [obj for obj in objects if obj.type == "EMPTY"]
    assert len(roots) == 1 and roots[0].name == expected_root_name
    root = roots[0]
    meshes = [obj for obj in objects if obj.type == "MESH"]
    assert len(meshes) == int(root["blender_tool_part_count"])
    all_z = []

    for obj in objects:
        assert obj.get(GENERATED_OBJECT_TAG) is True
        assert obj.get(GENERATED_GENERATOR_TAG) == generator_id
        assert obj in collection.objects[:]
        _assert_identity_transform(obj)
        if obj.type != "MESH":
            continue

        assert obj.parent is root
        all_z.extend(vertex.co.z for vertex in obj.data.vertices)
        mesh_copy = obj.data.copy()
        try:
            assert not mesh_copy.validate(clean_customdata=False), obj.name
        finally:
            bpy.data.meshes.remove(mesh_copy)

        bm = bmesh.new()
        try:
            bm.from_mesh(obj.data)
            bm.normal_update()
            assert all(edge.is_manifold for edge in bm.edges), obj.name
            assert all(vertex.link_faces for vertex in bm.verts), obj.name
            assert all(face.calc_area() > 1e-12 for face in bm.faces), obj.name
            assert bm.calc_volume(signed=True) > 1e-10, obj.name
            duplicates = bmesh.ops.find_doubles(
                bm,
                verts=bm.verts,
                dist=1e-7,
            )["targetmap"]
            assert not duplicates, obj.name
        finally:
            bm.free()

    assert abs(min(all_z)) < 1e-6
    assert abs(max(all_z) - expected_height) < 1e-5
    return objects, meshes, root


def _test_presets(settings):
    classic_metrics = {}
    classic_resolved = {}
    for preset in PRESETS:
        remove_generated_objects()
        apply_style_preset(settings.style, preset)
        assert bpy.ops.blendertool.generate_classic_street_lamp() == {"FINISHED"}
        objects, meshes, _root = _validate_asset(
            CLASSIC_STREET_LAMP_GENERATOR_ID,
            5.8,
            "SM_ClassicStreetLamp_Root",
        )
        classic_metrics[preset] = (
            len(objects),
            sum(len(obj.data.vertices) for obj in meshes),
        )
        classic_resolved[preset] = resolve_classic_street_lamp_style(
            get_style_settings(bpy.context),
            get_classic_street_lamp_dimensions(bpy.context),
        )

    assert classic_metrics == {
        "GROUNDED_STYLIZED": (6, 454),
        "MORE_REALISTIC": (9, 677),
        "MORE_SIMPLIFIED": (5, 302),
    }
    assert (
        classic_resolved["MORE_REALISTIC"].pole_bottom_diameter
        < classic_resolved["GROUNDED_STYLIZED"].pole_bottom_diameter
        < classic_resolved["MORE_SIMPLIFIED"].pole_bottom_diameter
    )

    bad_metrics = {}
    bad_resolved = {}
    bad_xmax = {}
    for preset in PRESETS:
        remove_generated_objects()
        apply_style_preset(settings.style, preset)
        assert bpy.ops.blendertool.generate_bad_street_lamp() == {"FINISHED"}
        objects, meshes, root = _validate_asset(
            BAD_STREET_LAMP_GENERATOR_ID,
            5.2,
            "SM_BadStreetLamp_Root",
        )
        bad_metrics[preset] = (
            len(objects),
            sum(len(obj.data.vertices) for obj in meshes),
            int(root["blender_tool_curve_segments"]),
        )
        bad_xmax[preset] = max(
            vertex.co.x for obj in meshes for vertex in obj.data.vertices
        )
        bad_resolved[preset] = resolve_bad_street_lamp_style(
            get_style_settings(bpy.context),
            get_bad_street_lamp_dimensions(bpy.context),
        )
        object_names = {obj.name for obj in objects}
        assert "SM_BadStreetLamp_HeadHousing" in object_names
        assert "SM_BadStreetLamp_GlassDome" in object_names
        assert "SM_BadStreetLamp_Head" not in object_names
        assert "SM_BadStreetLamp_LightPanel" not in object_names
        assert "SM_BadStreetLamp_LightHousing" not in object_names

    assert bad_metrics == {
        "GROUNDED_STYLIZED": (6, 678, 14),
        "MORE_REALISTIC": (7, 1007, 19),
        "MORE_SIMPLIFIED": (5, 328, 9),
    }
    assert len({round(value, 5) for value in bad_xmax.values()}) == 3
    assert (
        bad_resolved["MORE_REALISTIC"].pole_bottom_diameter
        < bad_resolved["GROUNDED_STYLIZED"].pole_bottom_diameter
        < bad_resolved["MORE_SIMPLIFIED"].pole_bottom_diameter
    )
    assert (
        bad_resolved["MORE_REALISTIC"].curve_segments
        > bad_resolved["GROUNDED_STYLIZED"].curve_segments
        > bad_resolved["MORE_SIMPLIFIED"].curve_segments
    )
    return classic_metrics, bad_metrics


def _test_coexistence_and_custom_dimensions(settings):
    remove_generated_objects()
    apply_style_preset(settings.style, "GROUNDED_STYLIZED")
    assert bpy.ops.blendertool.generate_classic_street_lamp() == {"FINISHED"}
    assert bpy.ops.blendertool.generate_bad_street_lamp() == {"FINISHED"}

    classic_before = {
        obj.as_pointer()
        for obj in get_generated_objects(CLASSIC_STREET_LAMP_GENERATOR_ID)
    }
    apply_style_preset(settings.style, "MORE_REALISTIC")
    assert bpy.ops.blendertool.regenerate_bad_street_lamp() == {"FINISHED"}
    assert {
        obj.as_pointer()
        for obj in get_generated_objects(CLASSIC_STREET_LAMP_GENERATOR_ID)
    } == classic_before

    bad_before = {
        obj.as_pointer()
        for obj in get_generated_objects(BAD_STREET_LAMP_GENERATOR_ID)
    }
    apply_style_preset(settings.style, "MORE_SIMPLIFIED")
    assert bpy.ops.blendertool.regenerate_classic_street_lamp() == {"FINISHED"}
    assert {
        obj.as_pointer()
        for obj in get_generated_objects(BAD_STREET_LAMP_GENERATOR_ID)
    } == bad_before

    classic = settings.classic_street_lamp
    classic_values = {
        "total_height": 6.4,
        "pole_bottom_diameter": 0.21,
        "pole_top_diameter": 0.145,
        "base_width": 0.49,
        "base_height": 0.34,
        "head_length": 1.22,
        "head_width": 0.38,
        "head_height": 0.22,
        "head_overhang": 1.02,
        "light_panel_length": 0.84,
        "light_panel_width": 0.23,
        "pole_sides": 20,
    }
    for name, value in classic_values.items():
        setattr(classic, name, value)
    apply_style_preset(settings.style, "GROUNDED_STYLIZED")
    assert bpy.ops.blendertool.regenerate_classic_street_lamp() == {"FINISHED"}
    _validate_asset(
        CLASSIC_STREET_LAMP_GENERATOR_ID,
        6.4,
        "SM_ClassicStreetLamp_Root",
    )

    bad = settings.bad_street_lamp
    bad_values = {
        "total_height": 6.3,
        "pole_bottom_diameter": 0.15,
        "pole_top_diameter": 0.09,
        "base_width": 0.30,
        "base_height": 0.17,
        "straight_height": 5.15,
        "curve_radius": 0.62,
        "horizontal_overhang": 0.82,
        "head_length": 0.78,
        "head_width": 0.38,
        "head_height": 0.22,
        "glass_dome_length": 0.58,
        "glass_dome_height": 0.12,
        "pole_sides": 16,
    }
    for name, value in bad_values.items():
        setattr(bad, name, value)
    assert bpy.ops.blendertool.regenerate_bad_street_lamp() == {"FINISHED"}
    _validate_asset(
        BAD_STREET_LAMP_GENERATOR_ID,
        6.3,
        "SM_BadStreetLamp_Root",
    )


def main():
    _assert_no_legacy_identifiers()
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    BlenderTool.register()
    try:
        settings = bpy.context.scene.blender_tool
        enum_items = settings.bl_rna.properties["lamp_asset_type"].enum_items
        assert [item.identifier for item in enum_items] == [
            "CLASSIC_STREET_LAMP",
            "BAD_STREET_LAMP",
        ]
        assert not hasattr(settings, "street_lamp")

        classic_defaults = settings.classic_street_lamp
        expected_classic_defaults = {
            "total_height": 5.8,
            "pole_bottom_diameter": 0.20,
            "pole_top_diameter": 0.14,
            "base_width": 0.46,
            "base_height": 0.32,
            "head_length": 1.15,
            "head_width": 0.36,
            "head_height": 0.21,
            "head_overhang": 0.98,
            "light_panel_length": 0.80,
            "light_panel_width": 0.22,
            "pole_sides": 18,
        }
        for name, expected in expected_classic_defaults.items():
            actual = getattr(classic_defaults, name)
            assert abs(float(actual) - expected) < 1e-5, (name, actual)

        bad_defaults = settings.bad_street_lamp
        expected_bad_defaults = {
            "total_height": 5.20,
            "pole_bottom_diameter": 0.145,
            "pole_top_diameter": 0.105,
            "base_width": 0.26,
            "base_height": 0.14,
            "straight_height": 4.30,
            "curve_radius": 0.52,
            "horizontal_overhang": 0.58,
            "head_length": 0.62,
            "head_width": 0.34,
            "head_height": 0.20,
            "glass_dome_length": 0.44,
            "glass_dome_height": 0.11,
            "pole_sides": 12,
        }
        for name, expected in expected_bad_defaults.items():
            actual = getattr(bad_defaults, name)
            assert abs(float(actual) - expected) < 1e-5, (name, actual)
        assert not hasattr(bad_defaults, "light_panel_length")
        assert not hasattr(bad_defaults, "light_panel_width")

        apply_style_preset(settings.style, "GROUNDED_STYLIZED")
        settings.style.geometry_smoothness = 0.71
        assert settings.style.preset_modified
        apply_style_preset(settings.style, "GROUNDED_STYLIZED")
        assert not settings.style.preset_modified

        classic_metrics, bad_metrics = _test_presets(settings)
        _test_coexistence_and_custom_dimensions(settings)

        assert bpy.ops.blendertool.generate_test_asset() == {"FINISHED"}
        assert get_generated_objects("test_cube")
        assert bpy.ops.blendertool.delete_generated_assets() == {"FINISHED"}
        assert not get_generated_objects()

        print("CLASSIC_METRICS", classic_metrics)
        print("BAD_METRICS", bad_metrics)
        print("BLENDERTOOL_SMOKE_TEST_OK")
    finally:
        BlenderTool.unregister()
    assert not hasattr(bpy.types.Scene, "blender_tool")


if __name__ == "__main__":
    main()
