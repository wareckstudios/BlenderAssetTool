"""Headless Blender 4.5 smoke tests for all three street-lamp generators.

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
from BlenderTool.generators.rich_street_lamp_generator import (  # noqa: E402
    RICH_STREET_LAMP_GENERATOR_ID,
    resolve_rich_street_lamp_style,
)
from BlenderTool.generators.park_bench_generator import (  # noqa: E402
    PARK_BENCH_GENERATOR_ID,
)
from BlenderTool.generators.public_trash_can_generator import (  # noqa: E402
    PUBLIC_TRASH_CAN_GENERATOR_ID,
)
from BlenderTool.generators.road_straight_generator import (  # noqa: E402
    ROAD_STRAIGHT_GENERATOR_ID,
)
from BlenderTool.generators.road_curve_generator import (  # noqa: E402
    ROAD_CURVE_GENERATOR_ID,
)
from BlenderTool.generators.road_intersection_generator import (  # noqa: E402
    ROAD_INTERSECTION_GENERATOR_ID,
)
from BlenderTool.materials.material_assignment import (  # noqa: E402
    MATERIAL_ASSIGNMENT_COUNT_PROPERTY,
    MATERIAL_NAME_PROPERTY,
)
from BlenderTool.materials.material_factory import (  # noqa: E402
    MATERIAL_STRUCTURE_STRENGTH_PROPERTY,
    MATERIAL_STYLE_SIGNATURE_PROPERTY,
    resolve_material_definition,
)
from BlenderTool.materials.material_profiles import (  # noqa: E402
    MATERIAL_PROFILES,
    get_material_profile,
)
from BlenderTool.materials.material_roles import (  # noqa: E402
    MANAGED_MATERIAL_PROPERTY,
    MATERIAL_PROFILE_PROPERTY,
    MATERIAL_ROLE_PROPERTY,
    MATERIAL_ROLES,
)
from BlenderTool.materials.material_tuning import (  # noqa: E402
    DEFAULT_MATERIAL_TUNING,
    MATERIAL_TUNING_SPECS,
    MaterialTuningConfig,
)
from BlenderTool.properties.bad_street_lamp_properties import (  # noqa: E402
    get_bad_street_lamp_dimensions,
)
from BlenderTool.properties.classic_street_lamp_properties import (  # noqa: E402
    get_classic_street_lamp_dimensions,
)
from BlenderTool.properties.rich_street_lamp_properties import (  # noqa: E402
    get_rich_street_lamp_dimensions,
)
from BlenderTool.properties.material_tuning_properties import (  # noqa: E402
    get_material_tuning_settings,
)
from BlenderTool.properties.tool_properties import (  # noqa: E402
    BAD_STREET_LAMP_ASSET_TYPE,
    CLASSIC_STREET_LAMP_ASSET_TYPE,
    RICH_STREET_LAMP_ASSET_TYPE,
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
from BlenderTool.tests.unreal_export_smoke import (  # noqa: E402
    run_unreal_export_tests,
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

    rich_source = (
        PROJECT_ROOT / "generators" / "rich_street_lamp_generator.py"
    ).read_text(encoding="utf-8")
    assert "GROUNDED_STYLIZED" not in rich_source
    assert "MORE_REALISTIC" not in rich_source
    assert "MORE_SIMPLIFIED" not in rich_source
    for source in (PROJECT_ROOT / "materials").glob("*.py"):
        text = source.read_text(encoding="utf-8")
        assert "GROUNDED_STYLIZED" not in text, source
        assert "MORE_REALISTIC" not in text, source
        assert "MORE_SIMPLIFIED" not in text, source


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


def _principled_input(material, *names):
    node = material.node_tree.nodes.get("BlenderTool_PrincipledBSDF")
    assert node is not None, material.name
    for name in names:
        socket = node.inputs.get(name)
        if socket is not None:
            return socket.default_value
    raise AssertionError((material.name, names))


def _validate_material_assignment(generator_id, meshes, root):
    roles = {obj.get(MATERIAL_ROLE_PROPERTY) for obj in meshes}
    assert roles.issubset(MATERIAL_ROLES)
    assert root.get(MATERIAL_PROFILE_PROPERTY) == generator_id
    assert int(root[MATERIAL_ASSIGNMENT_COUNT_PROPERTY]) == len(meshes)
    for obj in meshes:
        assert obj.get(MATERIAL_ROLE_PROPERTY) in MATERIAL_ROLES, obj.name
        assert obj.get(MATERIAL_PROFILE_PROPERTY) == generator_id
        assert len(obj.data.materials) == 1, obj.name
        material = obj.data.materials[0]
        assert obj.get(MATERIAL_NAME_PROPERTY) == material.name
        assert material.get(MANAGED_MATERIAL_PROPERTY) is True
        assert material.get(MATERIAL_PROFILE_PROPERTY) == generator_id
        assert material.get(MATERIAL_ROLE_PROPERTY) == obj.get(
            MATERIAL_ROLE_PROPERTY
        )
        assert material.get(MATERIAL_STYLE_SIGNATURE_PROPERTY)
        assert material.use_nodes
        node_types = {node.bl_idname for node in material.node_tree.nodes}
        basic_nodes = {
            "ShaderNodeBsdfPrincipled",
            "ShaderNodeOutputMaterial",
        }
        structure_nodes = {
            "ShaderNodeTexCoord",
            "ShaderNodeTexNoise",
            "ShaderNodeMapRange",
            "ShaderNodeBump",
        }
        assert node_types.issubset(basic_nodes | structure_nodes), material.name
        role = obj.get(MATERIAL_ROLE_PROPERTY)
        if role in {"METAL_PRIMARY", "METAL_DECORATIVE"}:
            assert node_types == basic_nodes | structure_nodes, material.name
            assert float(material[MATERIAL_STRUCTURE_STRENGTH_PROPERTY]) > 0.0
        else:
            assert node_types == basic_nodes, material.name
    return roles


def _validate_rich_material_roles(meshes, root):
    roles = _validate_material_assignment(
        RICH_STREET_LAMP_GENERATOR_ID,
        meshes,
        root,
    )
    assert roles == {
        "METAL_PRIMARY", "METAL_DECORATIVE", "GLASS", "LIGHT_SOURCE"
    }
    role_by_name = {obj.name: obj.get(MATERIAL_ROLE_PROPERTY) for obj in meshes}
    assert role_by_name["SM_RichStreetLamp_GlassPanels"] == "GLASS"
    assert role_by_name["SM_RichStreetLamp_LightSource"] == "LIGHT_SOURCE"
    assert role_by_name["SM_RichStreetLamp_Base"] == "METAL_PRIMARY"


def _test_presets(settings):
    classic_metrics = {}
    classic_resolved = {}
    for preset in PRESETS:
        remove_generated_objects()
        apply_style_preset(settings.style, preset)
        assert bpy.ops.blendertool.generate_classic_street_lamp() == {"FINISHED"}
        objects, meshes, root = _validate_asset(
            CLASSIC_STREET_LAMP_GENERATOR_ID,
            5.8,
            "SM_ClassicStreetLamp_Root",
        )
        classic_roles = _validate_material_assignment(
            CLASSIC_STREET_LAMP_GENERATOR_ID,
            meshes,
            root,
        )
        assert {"METAL_PRIMARY", "LIGHT_SOURCE"}.issubset(classic_roles)
        if preset != "MORE_SIMPLIFIED":
            assert "METAL_DECORATIVE" in classic_roles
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
        bad_roles = _validate_material_assignment(
            BAD_STREET_LAMP_GENERATOR_ID,
            meshes,
            root,
        )
        assert {"METAL_PRIMARY", "GLASS"}.issubset(bad_roles)
        if preset != "MORE_SIMPLIFIED":
            assert "METAL_DECORATIVE" in bad_roles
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

    rich_metrics = {}
    rich_resolved = {}
    rich_xmax = {}
    for preset in PRESETS:
        remove_generated_objects()
        apply_style_preset(settings.style, preset)
        assert bpy.ops.blendertool.generate_rich_street_lamp() == {"FINISHED"}
        objects, meshes, root = _validate_asset(
            RICH_STREET_LAMP_GENERATOR_ID,
            6.2,
            "SM_RichStreetLamp_Root",
        )
        _validate_rich_material_roles(meshes, root)
        rich_metrics[preset] = (
            len(objects),
            sum(len(obj.data.vertices) for obj in meshes),
            int(root["blender_tool_curve_segments"]),
            int(root["blender_tool_base_steps"]),
            int(root["blender_tool_detail_ring_count"]),
        )
        rich_xmax[preset] = max(
            vertex.co.x for obj in meshes for vertex in obj.data.vertices
        )
        rich_resolved[preset] = resolve_rich_street_lamp_style(
            get_style_settings(bpy.context),
            get_rich_street_lamp_dimensions(bpy.context),
        )
        names = {obj.name for obj in objects}
        assert {
            "SM_RichStreetLamp_Base",
            "SM_RichStreetLamp_Pole",
            "SM_RichStreetLamp_Arm",
            "SM_RichStreetLamp_ArmSupport",
            "SM_RichStreetLamp_LanternHousing",
            "SM_RichStreetLamp_GlassPanels",
            "SM_RichStreetLamp_Roof",
            "SM_RichStreetLamp_BottomFinial",
        }.issubset(names) or preset == "MORE_SIMPLIFIED"

    assert len(set(rich_metrics.values())) == 3
    assert len({round(value, 5) for value in rich_xmax.values()}) == 3
    assert (
        rich_resolved["MORE_REALISTIC"].main_shaft_diameter
        < rich_resolved["GROUNDED_STYLIZED"].main_shaft_diameter
        < rich_resolved["MORE_SIMPLIFIED"].main_shaft_diameter
    )
    assert (
        rich_resolved["MORE_REALISTIC"].curve_segments
        > rich_resolved["GROUNDED_STYLIZED"].curve_segments
        > rich_resolved["MORE_SIMPLIFIED"].curve_segments
    )
    assert (
        rich_resolved["MORE_REALISTIC"].base_steps
        > rich_resolved["GROUNDED_STYLIZED"].base_steps
        > rich_resolved["MORE_SIMPLIFIED"].base_steps
    )
    assert (
        rich_resolved["MORE_REALISTIC"].detail_ring_count
        > rich_resolved["GROUNDED_STYLIZED"].detail_ring_count
        > rich_resolved["MORE_SIMPLIFIED"].detail_ring_count
    )
    return classic_metrics, bad_metrics, rich_metrics


def _assert_close(actual, expected, tolerance=1e-6):
    if hasattr(actual, "__len__") and not isinstance(actual, str):
        assert len(actual) == len(expected)
        assert all(
            abs(float(left) - float(right)) <= tolerance
            for left, right in zip(actual, expected)
        ), (tuple(actual), tuple(expected))
    else:
        assert abs(float(actual) - float(expected)) <= tolerance, (
            actual,
            expected,
        )


def _managed_material(profile_identifier, role):
    matches = [
        material
        for material in bpy.data.materials
        if material.get(MANAGED_MATERIAL_PROPERTY) is True
        and material.get(MATERIAL_PROFILE_PROPERTY) == profile_identifier
        and material.get(MATERIAL_ROLE_PROPERTY) == role
    ]
    assert len(matches) == 1, (profile_identifier, role, [mat.name for mat in matches])
    return matches[0]


def _test_material_profiles_and_factory(settings):
    assert tuple(MATERIAL_PROFILES) == (
        CLASSIC_STREET_LAMP_GENERATOR_ID,
        BAD_STREET_LAMP_GENERATOR_ID,
        RICH_STREET_LAMP_GENERATOR_ID,
        PARK_BENCH_GENERATOR_ID,
        PUBLIC_TRASH_CAN_GENERATOR_ID,
        ROAD_STRAIGHT_GENERATOR_ID,
    )
    classic_profile = get_material_profile(CLASSIC_STREET_LAMP_GENERATOR_ID)
    bad_profile = get_material_profile(BAD_STREET_LAMP_GENERATOR_ID)
    rich_profile = get_material_profile(RICH_STREET_LAMP_GENERATOR_ID)
    park_bench_profile = get_material_profile(PARK_BENCH_GENERATOR_ID)
    public_trash_can_profile = get_material_profile(
        PUBLIC_TRASH_CAN_GENERATOR_ID
    )
    road_profile = get_material_profile(ROAD_STRAIGHT_GENERATOR_ID)
    classic_primary_definition = classic_profile.definition_for("METAL_PRIMARY")
    bad_primary_definition = bad_profile.definition_for("METAL_PRIMARY")
    rich_primary_definition = rich_profile.definition_for("METAL_PRIMARY")
    rich_decorative_definition = rich_profile.definition_for("METAL_DECORATIVE")

    assert classic_primary_definition.base_color == (0.48, 0.50, 0.52, 1.0)
    assert classic_primary_definition.metallic == 0.75
    assert classic_primary_definition.roughness == 0.38
    assert max(classic_primary_definition.base_color[:3]) - min(
        classic_primary_definition.base_color[:3]
    ) <= 0.041

    assert bad_primary_definition.base_color == (0.32, 0.34, 0.35, 1.0)
    assert bad_primary_definition.metallic == 0.55
    assert bad_primary_definition.roughness == 0.62
    assert max(bad_primary_definition.base_color[:3]) - min(
        bad_primary_definition.base_color[:3]
    ) <= 0.041

    assert rich_primary_definition.base_color == (0.018, 0.020, 0.024, 1.0)
    assert rich_primary_definition.metallic == 0.78
    assert rich_primary_definition.roughness == 0.48
    assert rich_primary_definition.roughness_variation == 0.055
    assert rich_decorative_definition.base_color == (0.030, 0.032, 0.037, 1.0)
    assert rich_decorative_definition.metallic == 0.82
    assert 0.40 <= rich_decorative_definition.roughness <= 0.44
    assert rich_primary_definition.roughness > 0.27
    assert rich_primary_definition.metallic < 0.92

    assert classic_profile.definition_for("LIGHT_SOURCE").emission_strength == 4.0
    assert bad_profile.definition_for("GLASS").roughness == 0.52
    assert rich_profile.definition_for("GLASS").transmission_weight == 0.88
    assert set(park_bench_profile.definitions) == {
        "WOOD", "PAINTED_METAL", "FASTENER"
    }
    assert set(public_trash_can_profile.definitions) == {
        "PAINTED_METAL", "METAL_DECORATIVE", "METAL_PRIMARY"
    }
    assert tuple(road_profile.definitions) == (
        "ASPHALT", "CONCRETE", "ROAD_MARKING"
    )

    remove_generated_objects()
    for material in list(bpy.data.materials):
        if material.get(MANAGED_MATERIAL_PROPERTY, False):
            bpy.data.materials.remove(material)

    apply_style_preset(settings.style, "GROUNDED_STYLIZED")
    assert bpy.ops.blendertool.generate_classic_street_lamp() == {"FINISHED"}
    assert bpy.ops.blendertool.generate_bad_street_lamp() == {"FINISHED"}
    assert bpy.ops.blendertool.generate_rich_street_lamp() == {"FINISHED"}

    generated_by_profile = {
        profile_identifier: get_generated_objects(profile_identifier)
        for profile_identifier in (
            CLASSIC_STREET_LAMP_GENERATOR_ID,
            BAD_STREET_LAMP_GENERATOR_ID,
            RICH_STREET_LAMP_GENERATOR_ID,
        )
    }
    for profile_identifier, objects in generated_by_profile.items():
        roots = [obj for obj in objects if obj.type == "EMPTY"]
        meshes = [obj for obj in objects if obj.type == "MESH"]
        assert len(roots) == 1
        roles = _validate_material_assignment(
            profile_identifier,
            meshes,
            roots[0],
        )
        if profile_identifier == RICH_STREET_LAMP_GENERATOR_ID:
            assert roles == {
                "METAL_PRIMARY", "METAL_DECORATIVE", "GLASS", "LIGHT_SOURCE"
            }

    managed_materials = [
        material
        for material in bpy.data.materials
        if material.get(MANAGED_MATERIAL_PROPERTY) is True
    ]
    assert len(managed_materials) == 10
    assert len({material.name for material in managed_materials}) == 10

    style = get_style_settings(bpy.context)
    material_cases = (
        (CLASSIC_STREET_LAMP_GENERATOR_ID, "METAL_PRIMARY"),
        (CLASSIC_STREET_LAMP_GENERATOR_ID, "LIGHT_SOURCE"),
        (BAD_STREET_LAMP_GENERATOR_ID, "GLASS"),
        (RICH_STREET_LAMP_GENERATOR_ID, "METAL_PRIMARY"),
        (RICH_STREET_LAMP_GENERATOR_ID, "GLASS"),
        (RICH_STREET_LAMP_GENERATOR_ID, "LIGHT_SOURCE"),
    )
    for profile_identifier, role in material_cases:
        profile = get_material_profile(profile_identifier)
        tuning = get_material_tuning_settings(
            bpy.context,
            profile_identifier,
        )
        expected = resolve_material_definition(
            profile.definition_for(role),
            style,
            role,
            tuning,
        )
        material = _managed_material(profile_identifier, role)
        _assert_close(_principled_input(material, "Base Color"), expected.base_color)
        _assert_close(_principled_input(material, "Metallic"), expected.metallic)
        _assert_close(_principled_input(material, "Roughness"), expected.roughness)
        _assert_close(
            _principled_input(material, "Transmission Weight", "Transmission"),
            expected.transmission_weight,
        )
        _assert_close(_principled_input(material, "Alpha"), expected.alpha)
        _assert_close(
            _principled_input(material, "Emission Color", "Emission"),
            expected.emission_color,
        )
        _assert_close(
            _principled_input(material, "Emission Strength"),
            expected.emission_strength,
        )

    classic_primary = _managed_material(
        CLASSIC_STREET_LAMP_GENERATOR_ID,
        "METAL_PRIMARY",
    )
    classic_pointer = classic_primary.as_pointer()
    grounded_roughness = float(_principled_input(classic_primary, "Roughness"))
    grounded_metallic = float(_principled_input(classic_primary, "Metallic"))
    managed_count = len(managed_materials)

    apply_style_preset(settings.style, "MORE_REALISTIC")
    assert bpy.ops.blendertool.regenerate_classic_street_lamp() == {"FINISHED"}
    updated_primary = _managed_material(
        CLASSIC_STREET_LAMP_GENERATOR_ID,
        "METAL_PRIMARY",
    )
    assert updated_primary.as_pointer() == classic_pointer
    assert len(
        [
            material
            for material in bpy.data.materials
            if material.get(MANAGED_MATERIAL_PROPERTY) is True
        ]
    ) == managed_count
    assert float(_principled_input(updated_primary, "Roughness")) != grounded_roughness
    assert float(_principled_input(updated_primary, "Metallic")) != grounded_metallic

    remove_generated_objects()
    apply_style_preset(settings.style, "GROUNDED_STYLIZED")
    return tuple(sorted(material.name for material in managed_materials))


def _geometry_snapshot(generator_id):
    return {
        obj.name: (
            obj.as_pointer(),
            tuple(tuple(float(value) for value in vertex.co) for vertex in obj.data.vertices),
            tuple(tuple(polygon.vertices) for polygon in obj.data.polygons),
        )
        for obj in get_generated_objects(generator_id)
        if obj.type == "MESH"
    }


def _profile_material_state(profile_identifier):
    return {
        material.name: (
            material.as_pointer(),
            material.get(MATERIAL_STYLE_SIGNATURE_PROPERTY),
        )
        for material in bpy.data.materials
        if material.get(MANAGED_MATERIAL_PROPERTY) is True
        and material.get(MATERIAL_PROFILE_PROPERTY) == profile_identifier
    }


def _managed_material_count():
    return sum(
        1
        for material in bpy.data.materials
        if material.get(MANAGED_MATERIAL_PROPERTY) is True
    )


def _test_material_tuning(settings):
    asset_types = (
        CLASSIC_STREET_LAMP_ASSET_TYPE,
        BAD_STREET_LAMP_ASSET_TYPE,
        RICH_STREET_LAMP_ASSET_TYPE,
    )
    for asset_type in asset_types:
        settings.lamp_asset_type = asset_type
        assert bpy.ops.blendertool.reset_material_defaults() == {"FINISHED"}

    classic_properties = settings.classic_material_tuning
    bad_properties = settings.bad_material_tuning
    rich_properties = settings.rich_material_tuning
    for properties in (classic_properties, bad_properties, rich_properties):
        snapshot = MaterialTuningConfig.from_properties(properties)
        assert snapshot == DEFAULT_MATERIAL_TUNING
        for name, spec in MATERIAL_TUNING_SPECS.items():
            rna_property = properties.bl_rna.properties[name]
            assert abs(float(rna_property.hard_min) - spec.minimum) < 1e-6
            assert abs(float(rna_property.hard_max) - spec.maximum) < 1e-6
        light_property = properties.bl_rna.properties["light_color"]
        assert abs(float(light_property.hard_min) - 0.75) < 1e-8
        assert abs(float(light_property.hard_max) - 1.0) < 1e-8

    remove_generated_objects()
    apply_style_preset(settings.style, "GROUNDED_STYLIZED")
    assert bpy.ops.blendertool.generate_classic_street_lamp() == {"FINISHED"}
    assert bpy.ops.blendertool.generate_bad_street_lamp() == {"FINISHED"}
    assert bpy.ops.blendertool.generate_rich_street_lamp() == {"FINISHED"}

    settings.lamp_asset_type = CLASSIC_STREET_LAMP_ASSET_TYPE
    classic_geometry_before = _geometry_snapshot(CLASSIC_STREET_LAMP_GENERATOR_ID)
    bad_state_before = _profile_material_state(BAD_STREET_LAMP_GENERATOR_ID)
    rich_state_before = _profile_material_state(RICH_STREET_LAMP_GENERATOR_ID)
    material_pointers_before = {
        material.name: material.as_pointer()
        for material in bpy.data.materials
        if material.get(MANAGED_MATERIAL_PROPERTY) is True
    }
    material_count_before = _managed_material_count()

    classic_properties.metal_hue_shift = 0.04
    classic_properties.metal_brightness = 0.86
    classic_properties.roughness_offset = 0.12
    classic_properties.metallic_offset = -0.08
    classic_properties.surface_structure_strength = 0.35
    classic_properties.glass_roughness_offset = 0.10
    classic_properties.glass_transmission_offset = -0.10
    classic_properties.light_color = (0.80, 0.90, 1.0, 1.0)
    classic_properties.emission_strength_scale = 1.25
    assert MaterialTuningConfig.from_properties(bad_properties) == DEFAULT_MATERIAL_TUNING
    assert MaterialTuningConfig.from_properties(rich_properties) == DEFAULT_MATERIAL_TUNING

    assert bpy.ops.blendertool.apply_material_tuning() == {"FINISHED"}
    assert _geometry_snapshot(CLASSIC_STREET_LAMP_GENERATOR_ID) == classic_geometry_before
    assert _profile_material_state(BAD_STREET_LAMP_GENERATOR_ID) == bad_state_before
    assert _profile_material_state(RICH_STREET_LAMP_GENERATOR_ID) == rich_state_before
    assert _managed_material_count() == material_count_before
    assert {
        material.name: material.as_pointer()
        for material in bpy.data.materials
        if material.get(MANAGED_MATERIAL_PROPERTY) is True
    } == material_pointers_before

    style = get_style_settings(bpy.context)
    classic_tuning = get_material_tuning_settings(
        bpy.context,
        CLASSIC_STREET_LAMP_GENERATOR_ID,
    )
    classic_profile = get_material_profile(CLASSIC_STREET_LAMP_GENERATOR_ID)
    expected_primary = resolve_material_definition(
        classic_profile.definition_for("METAL_PRIMARY"),
        style,
        "METAL_PRIMARY",
        classic_tuning,
    )
    classic_primary = _managed_material(
        CLASSIC_STREET_LAMP_GENERATOR_ID,
        "METAL_PRIMARY",
    )
    _assert_close(_principled_input(classic_primary, "Base Color"), expected_primary.base_color)
    _assert_close(_principled_input(classic_primary, "Metallic"), expected_primary.metallic)
    _assert_close(_principled_input(classic_primary, "Roughness"), expected_primary.roughness)
    variation_node = classic_primary.node_tree.nodes.get(
        "BlenderTool_RoughnessVariation"
    )
    assert variation_node is not None
    _assert_close(
        variation_node.inputs["To Min"].default_value,
        max(0.0, expected_primary.roughness - expected_primary.roughness_variation),
    )
    _assert_close(
        variation_node.inputs["To Max"].default_value,
        min(1.0, expected_primary.roughness + expected_primary.roughness_variation),
    )
    expected_light = resolve_material_definition(
        classic_profile.definition_for("LIGHT_SOURCE"),
        style,
        "LIGHT_SOURCE",
        classic_tuning,
    )
    classic_light = _managed_material(
        CLASSIC_STREET_LAMP_GENERATOR_ID,
        "LIGHT_SOURCE",
    )
    _assert_close(
        _principled_input(classic_light, "Emission Color", "Emission"),
        expected_light.emission_color,
    )
    _assert_close(
        _principled_input(classic_light, "Emission Strength"),
        expected_light.emission_strength,
    )

    assert bpy.ops.blendertool.apply_material_tuning() == {"FINISHED"}
    assert _managed_material_count() == material_count_before
    assert _geometry_snapshot(CLASSIC_STREET_LAMP_GENERATOR_ID) == classic_geometry_before

    assert bpy.ops.blendertool.reset_material_defaults() == {"FINISHED"}
    assert get_material_tuning_settings(
        bpy.context,
        CLASSIC_STREET_LAMP_GENERATOR_ID,
    ) == DEFAULT_MATERIAL_TUNING
    assert _geometry_snapshot(CLASSIC_STREET_LAMP_GENERATOR_ID) == classic_geometry_before
    reset_expected = resolve_material_definition(
        classic_profile.definition_for("METAL_PRIMARY"),
        style,
        "METAL_PRIMARY",
        DEFAULT_MATERIAL_TUNING,
    )
    _assert_close(
        _principled_input(classic_primary, "Base Color"),
        reset_expected.base_color,
    )
    _assert_close(
        _principled_input(classic_primary, "Roughness"),
        reset_expected.roughness,
    )
    _assert_close(
        float(classic_primary[MATERIAL_STRUCTURE_STRENGTH_PROPERTY]),
        reset_expected.roughness_variation,
    )

    settings.lamp_asset_type = RICH_STREET_LAMP_ASSET_TYPE
    classic_state_before_rich = _profile_material_state(
        CLASSIC_STREET_LAMP_GENERATOR_ID
    )
    rich_properties.roughness_offset = 0.08
    rich_properties.surface_structure_strength = 0.50
    rich_material_pointer = _managed_material(
        RICH_STREET_LAMP_GENERATOR_ID,
        "METAL_PRIMARY",
    ).as_pointer()
    assert bpy.ops.blendertool.regenerate_rich_street_lamp() == {"FINISHED"}
    rich_primary = _managed_material(
        RICH_STREET_LAMP_GENERATOR_ID,
        "METAL_PRIMARY",
    )
    assert rich_primary.as_pointer() == rich_material_pointer
    assert _profile_material_state(
        CLASSIC_STREET_LAMP_GENERATOR_ID
    ) == classic_state_before_rich
    assert _managed_material_count() == material_count_before
    rich_expected = resolve_material_definition(
        get_material_profile(RICH_STREET_LAMP_GENERATOR_ID).definition_for(
            "METAL_PRIMARY"
        ),
        style,
        "METAL_PRIMARY",
        get_material_tuning_settings(
            bpy.context,
            RICH_STREET_LAMP_GENERATOR_ID,
        ),
    )
    _assert_close(_principled_input(rich_primary, "Roughness"), rich_expected.roughness)
    assert bpy.ops.blendertool.regenerate_rich_street_lamp() == {"FINISHED"}
    assert _managed_material(
        RICH_STREET_LAMP_GENERATOR_ID,
        "METAL_PRIMARY",
    ).as_pointer() == rich_material_pointer
    assert _managed_material_count() == material_count_before
    assert bpy.ops.blendertool.reset_material_defaults() == {"FINISHED"}
    assert _managed_material_count() == material_count_before

    settings.lamp_asset_type = CLASSIC_STREET_LAMP_ASSET_TYPE
    return {
        "material_count": material_count_before,
        "classic_tuned_roughness": expected_primary.roughness,
        "rich_tuned_roughness": rich_expected.roughness,
    }


def _test_coexistence_and_custom_dimensions(settings):
    remove_generated_objects()
    apply_style_preset(settings.style, "GROUNDED_STYLIZED")
    assert bpy.ops.blendertool.generate_classic_street_lamp() == {"FINISHED"}
    assert bpy.ops.blendertool.generate_bad_street_lamp() == {"FINISHED"}
    assert bpy.ops.blendertool.generate_rich_street_lamp() == {"FINISHED"}

    generator_cases = (
        (
            CLASSIC_STREET_LAMP_GENERATOR_ID,
            "blendertool.regenerate_classic_street_lamp",
        ),
        (
            BAD_STREET_LAMP_GENERATOR_ID,
            "blendertool.regenerate_bad_street_lamp",
        ),
        (
            RICH_STREET_LAMP_GENERATOR_ID,
            "blendertool.regenerate_rich_street_lamp",
        ),
    )
    for selected_id, operator_id in generator_cases:
        other_before = {
            generator_id: {
                obj.as_pointer()
                for obj in get_generated_objects(generator_id)
            }
            for generator_id, _unused in generator_cases
            if generator_id != selected_id
        }
        apply_style_preset(settings.style, "MORE_REALISTIC")
        operator = getattr(
            getattr(bpy.ops, operator_id.split(".")[0]),
            operator_id.split(".")[1],
        )
        assert operator() == {"FINISHED"}
        for generator_id, pointers in other_before.items():
            assert {
                obj.as_pointer()
                for obj in get_generated_objects(generator_id)
            } == pointers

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
    _classic_objects, classic_meshes, classic_root = _validate_asset(
        CLASSIC_STREET_LAMP_GENERATOR_ID,
        6.4,
        "SM_ClassicStreetLamp_Root",
    )
    _validate_material_assignment(
        CLASSIC_STREET_LAMP_GENERATOR_ID,
        classic_meshes,
        classic_root,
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
    _bad_objects, bad_meshes, bad_root = _validate_asset(
        BAD_STREET_LAMP_GENERATOR_ID,
        6.3,
        "SM_BadStreetLamp_Root",
    )
    _validate_material_assignment(
        BAD_STREET_LAMP_GENERATOR_ID,
        bad_meshes,
        bad_root,
    )

    rich = settings.rich_street_lamp
    rich_values = {
        "total_height": 7.1,
        "main_shaft_diameter": 0.16,
        "lower_pole_diameter": 0.28,
        "upper_pole_diameter": 0.20,
        "base_width": 0.64,
        "base_height": 0.68,
        "base_steps": 5,
        "detail_ring_count": 6,
        "arm_length": 1.55,
        "arm_thickness": 0.12,
        "arm_curvature": 0.50,
        "support_thickness": 0.07,
        "lantern_width": 0.58,
        "lantern_height": 0.85,
        "lantern_depth": 0.48,
        "roof_overhang": 0.10,
        "glass_frame_thickness": 0.048,
        "pole_sides": 22,
    }
    for name, value in rich_values.items():
        setattr(rich, name, value)
    assert bpy.ops.blendertool.regenerate_rich_street_lamp() == {"FINISHED"}
    _objects, rich_meshes, _root = _validate_asset(
        RICH_STREET_LAMP_GENERATOR_ID,
        7.1,
        "SM_RichStreetLamp_Root",
    )
    _validate_rich_material_roles(rich_meshes, _root)


def main():
    _assert_no_legacy_identifiers()
    assert BlenderTool.bl_info["version"] == (0, 15, 0)
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    BlenderTool.register()
    try:
        settings = bpy.context.scene.blender_tool
        enum_items = settings.bl_rna.properties["lamp_asset_type"].enum_items
        assert [item.identifier for item in enum_items] == [
            "CLASSIC_STREET_LAMP",
            "BAD_STREET_LAMP",
            "RICH_STREET_LAMP",
            "PARK_BENCH",
            "PUBLIC_TRASH_CAN",
            "ROAD_STRAIGHT",
            "ROAD_CURVE",
            "ROAD_INTERSECTION",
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

        rich_defaults = settings.rich_street_lamp
        expected_rich_defaults = {
            "total_height": 6.20,
            "main_shaft_diameter": 0.15,
            "lower_pole_diameter": 0.25,
            "upper_pole_diameter": 0.19,
            "base_width": 0.58,
            "base_height": 0.62,
            "base_steps": 4,
            "detail_ring_count": 4,
            "arm_length": 1.35,
            "arm_thickness": 0.11,
            "arm_curvature": 0.42,
            "support_thickness": 0.065,
            "lantern_width": 0.52,
            "lantern_height": 0.78,
            "lantern_depth": 0.44,
            "roof_overhang": 0.09,
            "glass_frame_thickness": 0.045,
            "pole_sides": 18,
        }
        for name, expected in expected_rich_defaults.items():
            actual = getattr(rich_defaults, name)
            assert abs(float(actual) - expected) < 1e-5, (name, actual)

        apply_style_preset(settings.style, "GROUNDED_STYLIZED")
        settings.style.geometry_smoothness = 0.71
        assert settings.style.preset_modified
        apply_style_preset(settings.style, "GROUNDED_STYLIZED")
        assert not settings.style.preset_modified

        classic_metrics, bad_metrics, rich_metrics = _test_presets(settings)
        material_names = _test_material_profiles_and_factory(settings)
        tuning_metrics = _test_material_tuning(settings)
        _test_coexistence_and_custom_dimensions(settings)
        settings.lamp_asset_type = "PARK_BENCH"
        settings.asset_variant = "slatted_back"
        assert bpy.ops.blendertool.generate_registered_asset(
            asset_id=PARK_BENCH_GENERATOR_ID
        ) == {"FINISHED"}
        settings.lamp_asset_type = "PUBLIC_TRASH_CAN"
        settings.asset_variant = "flared_open_top"
        assert bpy.ops.blendertool.generate_registered_asset(
            asset_id=PUBLIC_TRASH_CAN_GENERATOR_ID
        ) == {"FINISHED"}
        settings.lamp_asset_type = "ROAD_STRAIGHT"
        settings.asset_variant = "default"
        assert bpy.ops.blendertool.generate_registered_asset(
            asset_id=ROAD_STRAIGHT_GENERATOR_ID
        ) == {"FINISHED"}
        settings.lamp_asset_type = "ROAD_CURVE"
        settings.asset_variant = "default"
        assert bpy.ops.blendertool.generate_registered_asset(
            asset_id=ROAD_CURVE_GENERATOR_ID
        ) == {"FINISHED"}
        settings.lamp_asset_type = "ROAD_INTERSECTION"
        settings.asset_variant = "default"
        assert bpy.ops.blendertool.generate_registered_asset(
            asset_id=ROAD_INTERSECTION_GENERATOR_ID
        ) == {"FINISHED"}
        unreal_export_metrics = run_unreal_export_tests(settings)

        assert bpy.ops.blendertool.generate_test_asset() == {"FINISHED"}
        assert get_generated_objects("test_cube")
        assert bpy.ops.blendertool.delete_generated_assets() == {"FINISHED"}
        assert not get_generated_objects()

        print("CLASSIC_METRICS", classic_metrics)
        print("BAD_METRICS", bad_metrics)
        print("RICH_METRICS", rich_metrics)
        print("MANAGED_MATERIALS", material_names)
        print("MATERIAL_TUNING", tuning_metrics)
        print("UNREAL_EXPORT", unreal_export_metrics)
        print("BLENDERTOOL_SMOKE_TEST_OK")
    finally:
        BlenderTool.unregister()
    assert not hasattr(bpy.types.Scene, "blender_tool")


if __name__ == "__main__":
    main()
