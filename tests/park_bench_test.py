"""Blender 4.5 headless integration coverage for the Park Bench family."""

import json
from pathlib import Path
import re
import sys
import tempfile


sys.dont_write_bytecode = True
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT.parent))

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix  # noqa: E402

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
from BlenderTool.generators.park_bench_generator import (  # noqa: E402
    PARK_BENCH_GENERATOR_ID,
    resolve_park_bench_style,
)
from BlenderTool.materials.material_factory import (  # noqa: E402
    MATERIAL_STYLE_SIGNATURE_PROPERTY,
)
from BlenderTool.materials.material_profiles import get_material_profile  # noqa: E402
from BlenderTool.materials.material_roles import (  # noqa: E402
    MATERIAL_PROFILE_PROPERTY,
    MATERIAL_ROLE_PROPERTY,
)
from BlenderTool.properties.park_bench_properties import (  # noqa: E402
    BACKLESS_VARIANT,
    PARK_BENCH_PARAMETER_SPECS,
    SLATTED_BACK_VARIANT,
    get_park_bench_parameters,
)
from BlenderTool.properties.tool_properties import (  # noqa: E402
    PARK_BENCH_ASSET_TYPE,
    apply_style_preset,
)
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


def _definition():
    return get_asset_registry().get(PARK_BENCH_GENERATOR_ID)


def _root(instance_id=None):
    roots = [
        obj
        for obj in get_generated_objects(PARK_BENCH_GENERATOR_ID, instance_id)
        if obj.type == "EMPTY"
    ]
    assert len(roots) == 1, [obj.name for obj in roots]
    return roots[0]


def _mesh_signature(root):
    return tuple(
        (
            child[COMPONENT_ROLE_PROPERTY],
            tuple(tuple(round(float(value), 7) for value in vertex.co) for vertex in child.data.vertices),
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
            tuple(
                tuple(float(value) for value in vertex.co)
                for vertex in obj.data.vertices
            ) if obj.type == "MESH" else (),
        )
        for obj in sorted(
            get_generated_objects(PARK_BENCH_GENERATOR_ID),
            key=lambda value: value.name,
        )
    )


def _assert_mesh_quality(root):
    vertex_count = 0
    for obj in root.children:
        if obj.type != "MESH":
            continue
        vertex_count += len(obj.data.vertices)
        assert obj.parent is root
        assert obj.location.length < 1e-8
        assert obj.rotation_euler.to_matrix().is_identity
        assert all(abs(value - 1.0) < 1e-8 for value in obj.scale)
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
            assert all(face.calc_area() > 1e-12 for face in bm.faces), obj.name
            assert bm.calc_volume(signed=True) > 1e-10, obj.name
            assert not bmesh.ops.find_doubles(
                bm,
                verts=bm.verts,
                dist=1e-8,
            )["targetmap"], obj.name
        finally:
            bm.free()
    return vertex_count


def _assert_registration_and_defaults(settings):
    definition = _definition()
    assert definition.asset_id == PARK_BENCH_GENERATOR_ID
    assert definition.display_name == "Park Bench"
    assert definition.category == "Street Furniture"
    assert tuple(variant.identifier for variant in definition.variants) == (
        SLATTED_BACK_VARIANT,
        BACKLESS_VARIANT,
    )
    assert definition.default_variant == SLATTED_BACK_VARIANT
    assert set(definition.material_roles) == {"WOOD", "PAINTED_METAL", "FASTENER"}
    assert definition.material_profile_id == PARK_BENCH_GENERATOR_ID
    assert definition.collision_strategy.identifier == "simple_ucx"
    assert definition.merge_strategy.supports_component_export
    assert definition.merge_strategy.supports_merged_export
    assert definition.export_behavior.asset_name == "SM_ParkBench"
    assert definition.generator_version == "0.15.0"

    settings.lamp_asset_type = PARK_BENCH_ASSET_TYPE
    settings.asset_variant = SLATTED_BACK_VARIANT
    assert settings.asset_variant == SLATTED_BACK_VARIANT
    properties = settings.park_bench
    for name, spec in PARK_BENCH_PARAMETER_SPECS.items():
        actual = getattr(properties, name)
        if isinstance(spec.default, bool):
            assert bool(actual) is spec.default
        else:
            assert abs(float(actual) - float(spec.default)) < 1e-6, name
    parameters = get_park_bench_parameters(bpy.context)
    slatted_dimensions = parameters.overall_dimensions(SLATTED_BACK_VARIANT)
    backless_dimensions = parameters.overall_dimensions(BACKLESS_VARIANT)
    for key, expected in {"width": 1.8, "depth": 0.6, "height": 0.85}.items():
        assert abs(slatted_dimensions[key] - expected) < 1e-6
    for key, expected in {"width": 1.8, "depth": 0.45, "height": 0.45}.items():
        assert abs(backless_dimensions[key] - expected) < 1e-6

    visible = {
        parameter.name
        for parameter in definition.parameters
        if parameter.is_visible_for_variant(BACKLESS_VARIANT)
    }
    assert "back_slat_count" not in visible
    assert "backrest_angle" not in visible
    assert "armrests" not in visible
    assert "fasteners" in visible

    generator_source = (
        PROJECT_ROOT / "generators" / "park_bench_generator.py"
    ).read_text(encoding="utf-8")
    for preset in PRESETS:
        assert preset not in generator_source
    common_sources = [
        path
        for folder in ("export", "operators", "ui", "styles")
        for path in (PROJECT_ROOT / folder).glob("*.py")
    ]
    forbidden = re.compile(r"\b(?:if|elif|match|case)\b[^\n]*park_bench")
    for source in common_sources:
        assert not forbidden.search(source.read_text(encoding="utf-8")), source


def _assert_variant(root, variant, expected_roles):
    assert root[ASSET_VARIANT_PROPERTY] == variant
    assert root.location.length < 1e-8
    assert root[PARAMETER_VALUES_PROPERTY]
    roles = {child[COMPONENT_ROLE_PROPERTY] for child in root.children}
    assert roles == set(expected_roles), (variant, roles)
    _assert_mesh_quality(root)
    material_by_role = {}
    for child in root.children:
        assert child.get(MATERIAL_PROFILE_PROPERTY) == PARK_BENCH_GENERATOR_ID
        role = child.get(MATERIAL_ROLE_PROPERTY)
        assert role in {"WOOD", "PAINTED_METAL", "FASTENER"}
        assert len(child.data.materials) == 1
        material = child.data.materials[0]
        assert material.get(MATERIAL_ROLE_PROPERTY) == role
        pointer = material_by_role.setdefault(role, material.as_pointer())
        assert material.as_pointer() == pointer
    return roles


def _assert_slatted_side_frames(root, parameters, resolved):
    """Verify that arm, leg and rear post read as one supported side frame."""
    by_role = {
        child[COMPONENT_ROLE_PROPERTY]: child
        for child in root.children
        if child.type == "MESH"
    }
    assert "LEFT_ARMREST" not in by_role
    assert "RIGHT_ARMREST" not in by_role
    assert root["blender_tool_armrests_enabled"] is resolved.include_armrests

    back = by_role["BACK_SLATS"]
    upper_threshold = parameters.seat_height + 0.26
    upper_wood = [
        vertex.co
        for vertex in back.data.vertices
        if vertex.co.z > upper_threshold
    ]
    assert upper_wood
    wood_rear_y = max(vertex.y for vertex in upper_wood)

    for role in ("LEFT_SUPPORT", "RIGHT_SUPPORT"):
        vertices = tuple(vertex.co for vertex in by_role[role].data.vertices)
        assert abs(min(vertex.z for vertex in vertices)) < 1e-6, (
            role,
            min(vertex.z for vertex in vertices),
        )
        upper_post = [
            vertex
            for vertex in vertices
            if vertex.z > upper_threshold and vertex.y > 0.0
        ]
        assert upper_post
        assert min(vertex.y for vertex in upper_post) > wood_rear_y + 0.002
        if resolved.include_armrests:
            arm_zone = [
                vertex
                for vertex in vertices
                if parameters.seat_height + 0.08 < vertex.z < parameters.seat_height + 0.25
            ]
            assert any(vertex.y < -parameters.seat_depth * 0.45 for vertex in arm_zone)
            assert any(vertex.y > parameters.seat_depth * 0.35 for vertex in arm_zone)


def _assert_styles(settings):
    definition = _definition()
    expected_roles = {
        "GROUNDED_STYLIZED": {
            "SEAT_SLATS", "BACK_SLATS", "LEFT_SUPPORT", "RIGHT_SUPPORT",
            "FASTENERS",
        },
        "MORE_REALISTIC": {
            "SEAT_SLATS", "BACK_SLATS", "LEFT_SUPPORT", "RIGHT_SUPPORT",
            "CENTER_SUPPORT", "FASTENERS",
        },
        "MORE_SIMPLIFIED": {
            "SEAT_SLATS", "BACK_SLATS", "LEFT_SUPPORT", "RIGHT_SUPPORT",
            "FASTENERS",
        },
    }
    metrics = {}
    for preset in PRESETS:
        remove_generated_objects(PARK_BENCH_GENERATOR_ID)
        apply_style_preset(settings.style, preset)
        parameters = get_park_bench_parameters(bpy.context)
        resolved = resolve_park_bench_style(get_style_settings(bpy.context), parameters)
        root = definition.create_generator(variant=SLATTED_BACK_VARIANT).generate(
            bpy.context,
            variant=SLATTED_BACK_VARIANT,
        )
        roles = _assert_variant(root, SLATTED_BACK_VARIANT, expected_roles[preset])
        _assert_slatted_side_frames(root, parameters, resolved)
        if resolved.detail_tier == 0:
            assert not resolved.include_armrests
            assert not resolved.include_side_scroll
            assert resolved.side_profile_segments == 8
        elif resolved.detail_tier == 1:
            assert resolved.include_armrests
            assert not resolved.include_side_scroll
            assert resolved.side_profile_segments == 8
        else:
            assert resolved.include_armrests
            assert resolved.include_side_scroll
            assert resolved.side_profile_segments == 12
        config = UnrealExportConfig(
            tempfile.gettempdir(),
            merge_components=True,
            apply_modifiers=True,
            generate_simple_collision=True,
            export_json_manifest=False,
            overwrite_existing_files=True,
        )
        with prepared_asset(bpy.context, PARK_BENCH_GENERATOR_ID, config) as prepared:
            evaluated_vertices = sum(
                component.vertex_count for component in prepared.components
            )
            assert abs(prepared.bounds_min[2]) < 1e-8
            assert abs(prepared.dimensions_m["width"] - 1.8) < 2e-4
            assert abs(prepared.dimensions_m["depth"] - 0.6) < 2e-4, (
                preset,
                prepared.dimensions_m,
                prepared.bounds_min,
                prepared.bounds_max,
            )
            assert abs(prepared.dimensions_m["height"] - 0.85) < 0.003
            collision_shapes = tuple(
                obj["blender_tool_collision_shape"]
                for obj in prepared.collision_objects
            )
            expected_collision = (
                "SEAT", "LEFT_SUPPORT", "RIGHT_SUPPORT",
                *(("CENTER_SUPPORT",) if "CENTER_SUPPORT" in roles else ()),
                "BACKREST",
            )
            assert collision_shapes == expected_collision
            if preset == "GROUNDED_STYLIZED":
                assert evaluated_vertices < 5000
            if preset == "MORE_REALISTIC":
                assert evaluated_vertices < 8000
            metrics[preset] = (
                len(root.children),
                sum(len(child.data.vertices) for child in root.children),
                evaluated_vertices,
                resolved.detail_tier,
            )
    assert len(set(metrics.values())) == 3
    return metrics


def _assert_backless(settings):
    settings.lamp_asset_type = PARK_BENCH_ASSET_TYPE
    settings.asset_variant = BACKLESS_VARIANT
    settings.park_bench.back_slat_count = 7
    settings.park_bench.backrest_angle = 20.0
    metrics = {}
    for preset in PRESETS:
        remove_generated_objects(PARK_BENCH_GENERATOR_ID)
        apply_style_preset(settings.style, preset)
        root = _definition().create_generator(variant=BACKLESS_VARIANT).generate(
            bpy.context,
            variant=BACKLESS_VARIANT,
        )
        expected_roles = {
            "SEAT_SLATS", "LEFT_SUPPORT", "RIGHT_SUPPORT", "FASTENERS"
        }
        if preset == "MORE_REALISTIC":
            expected_roles.add("CENTER_SUPPORT")
        _assert_variant(root, BACKLESS_VARIANT, expected_roles)
        assert root["blender_tool_back_slat_count"] == 0
        assert not root["blender_tool_armrests_enabled"]
        effective_parameters = json.loads(root[PARAMETER_VALUES_PROPERTY])
        assert effective_parameters["back_slat_count"] == 0
        assert effective_parameters["backrest_angle"] is None
        assert effective_parameters["armrests"] is False
        assert abs(effective_parameters["total_depth"] - 0.45) < 1e-6
        assert abs(effective_parameters["total_height"] - 0.45) < 1e-6
        config = UnrealExportConfig(
            tempfile.gettempdir(),
            merge_components=True,
            apply_modifiers=True,
            generate_simple_collision=True,
            export_json_manifest=False,
            overwrite_existing_files=True,
        )
        with prepared_asset(bpy.context, PARK_BENCH_GENERATOR_ID, config) as prepared:
            assert abs(prepared.dimensions_m["width"] - 1.8) < 2e-4
            assert abs(prepared.dimensions_m["depth"] - 0.45) < 2e-4
            assert abs(prepared.dimensions_m["height"] - 0.45) < 2e-4
            expected_collision = ["SEAT", "LEFT_SUPPORT", "RIGHT_SUPPORT"]
            if preset == "MORE_REALISTIC":
                expected_collision.append("CENTER_SUPPORT")
            assert [
                obj["blender_tool_collision_shape"]
                for obj in prepared.collision_objects
            ] == expected_collision
            metrics[preset] = (
                len(root.children),
                sum(component.vertex_count for component in prepared.components),
            )
    settings.park_bench.back_slat_count = int(
        PARK_BENCH_PARAMETER_SPECS["back_slat_count"].default
    )
    settings.park_bench.backrest_angle = float(
        PARK_BENCH_PARAMETER_SPECS["backrest_angle"].default
    )
    assert metrics == {
        "GROUNDED_STYLIZED": (4, 3456),
        "MORE_REALISTIC": (5, 3984),
        "MORE_SIMPLIFIED": (4, 1288),
    }
    return metrics


def _assert_style_name_independence(settings):
    remove_generated_objects(PARK_BENCH_GENERATOR_ID)
    apply_style_preset(settings.style, "GROUNDED_STYLIZED")
    values = {
        name: getattr(settings.style, name)
        for name in STYLE_PARAMETER_NAMES
    }
    first = _definition().create_generator(variant=SLATTED_BACK_VARIANT).generate(
        bpy.context,
        variant=SLATTED_BACK_VARIANT,
    )
    first_signature = _mesh_signature(first)
    remove_generated_objects(PARK_BENCH_GENERATOR_ID)

    apply_style_preset(settings.style, "MORE_REALISTIC")
    for name, value in values.items():
        setattr(settings.style, name, value)
    assert settings.style.preset == "MORE_REALISTIC"
    second = _definition().create_generator(variant=SLATTED_BACK_VARIANT).generate(
        bpy.context,
        variant=SLATTED_BACK_VARIANT,
    )
    assert _mesh_signature(second) == first_signature


def _assert_lifecycle_and_isolation(settings):
    remove_generated_objects()
    apply_style_preset(settings.style, "GROUNDED_STYLIZED")
    classic = get_asset_registry().get("classic_street_lamp")
    lamp_root = classic.create_generator().generate(bpy.context)
    lamp_pointers = {
        obj.as_pointer() for obj in get_generated_objects("classic_street_lamp")
    }
    definition = _definition()
    first = definition.create_generator(variant=SLATTED_BACK_VARIANT).generate(
        bpy.context,
        variant=SLATTED_BACK_VARIANT,
    )
    second = definition.create_generator(variant=BACKLESS_VARIANT).generate(
        bpy.context,
        variant=BACKLESS_VARIANT,
    )
    first_id = first[INSTANCE_ID_PROPERTY]
    second_id = second[INSTANCE_ID_PROPERTY]
    assert first_id != second_id
    first.matrix_world = Matrix.Translation((2.4, -1.3, 0.7)) @ Matrix.Rotation(
        0.42, 4, "Z"
    )
    first_matrix = first.matrix_world.copy()
    second_pointers = {
        obj.as_pointer()
        for obj in get_generated_objects(PARK_BENCH_GENERATOR_ID, second_id)
    }
    generator = definition.create_generator()
    replacement, removed = generator.regenerate(bpy.context, instance_id=first_id)
    assert removed > 0
    assert replacement[INSTANCE_ID_PROPERTY] == first_id
    assert replacement[ASSET_VARIANT_PROPERTY] == SLATTED_BACK_VARIANT
    assert all(
        abs(left - right) < 1e-8
        for left, right in zip(
            (value for row in replacement.matrix_world for value in row),
            (value for row in first_matrix for value in row),
        )
    )
    assert {
        obj.as_pointer()
        for obj in get_generated_objects(PARK_BENCH_GENERATOR_ID, second_id)
    } == second_pointers
    replacement, removed_again = generator.regenerate(
        bpy.context,
        instance_id=first_id,
    )
    assert removed_again > 0
    assert replacement[INSTANCE_ID_PROPERTY] == first_id
    assert generator.delete(bpy.context, instance_id=first_id) > 0
    assert get_generated_objects(PARK_BENCH_GENERATOR_ID, second_id)
    assert {
        obj.as_pointer() for obj in get_generated_objects("classic_street_lamp")
    } == lamp_pointers
    assert bpy.data.objects.get(lamp_root.name) is lamp_root
    assert generator.delete(bpy.context, instance_id=second_id) > 0
    assert not get_generated_objects(PARK_BENCH_GENERATOR_ID)
    assert not temporary_collection_names()


def _assert_material_tuning(settings):
    remove_generated_objects()
    settings.lamp_asset_type = PARK_BENCH_ASSET_TYPE
    settings.asset_variant = SLATTED_BACK_VARIANT
    apply_style_preset(settings.style, "GROUNDED_STYLIZED")
    classic_profile = get_material_profile("classic_street_lamp")
    lamp_baseline = (
        classic_profile.definition_for("METAL_PRIMARY").base_color,
        classic_profile.definition_for("METAL_PRIMARY").roughness,
        classic_profile.definition_for("LIGHT_SOURCE").emission_strength,
    )
    root = _definition().create_generator(variant=SLATTED_BACK_VARIANT).generate(
        bpy.context,
        variant=SLATTED_BACK_VARIANT,
    )
    geometry_before = _mesh_signature(root)
    wood = next(
        material
        for material in bpy.data.materials
        if material.get(MATERIAL_PROFILE_PROPERTY) == PARK_BENCH_GENERATOR_ID
        and material.get(MATERIAL_ROLE_PROPERTY) == "WOOD"
    )
    pointer = wood.as_pointer()
    signature = wood[MATERIAL_STYLE_SIGNATURE_PROPERTY]
    assert wood.node_tree.nodes.get("BlenderTool_WoodGrain") is not None
    assert wood.node_tree.nodes.get("BlenderTool_WoodColorVariation") is not None
    tuning = settings.park_bench_material_tuning
    tuning.wood_brightness = 0.82
    tuning.wood_saturation = 1.18
    tuning.wood_roughness_offset = 0.10
    tuning.wood_grain_strength = 1.45
    tuning.wood_grain_scale = 1.25
    tuning.wood_bump_strength = 0.65
    tuning.wood_aging = 0.35
    assert bpy.ops.blendertool.apply_material_tuning() == {"FINISHED"}
    assert wood.as_pointer() == pointer
    assert wood[MATERIAL_STYLE_SIGNATURE_PROPERTY] != signature
    assert _mesh_signature(root) == geometry_before
    assert lamp_baseline == (
        classic_profile.definition_for("METAL_PRIMARY").base_color,
        classic_profile.definition_for("METAL_PRIMARY").roughness,
        classic_profile.definition_for("LIGHT_SOURCE").emission_strength,
    )
    assert bpy.ops.blendertool.reset_material_defaults() == {"FINISHED"}


def _assert_exports_and_manifest(settings):
    remove_generated_objects()
    settings.lamp_asset_type = PARK_BENCH_ASSET_TYPE
    settings.asset_variant = SLATTED_BACK_VARIANT
    apply_style_preset(settings.style, "GROUNDED_STYLIZED")
    root = _definition().create_generator(variant=SLATTED_BACK_VARIANT).generate(
        bpy.context,
        variant=SLATTED_BACK_VARIANT,
    )
    instance_id = root[INSTANCE_ID_PROPERTY]
    source_before = _source_snapshot()
    with tempfile.TemporaryDirectory(prefix="blendertool_park_bench_export_") as name:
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
            PARK_BENCH_GENERATOR_ID,
            merged_config,
        )
        assert merged.fbx_path.is_file() and merged.fbx_path.stat().st_size > 0
        manifest = json.loads(merged.manifest_path.read_text(encoding="utf-8"))
        assert manifest["asset_id"] == PARK_BENCH_GENERATOR_ID
        assert manifest["asset_type"] == "Park Bench"
        assert manifest["asset_category"] == "Street Furniture"
        assert manifest["asset_variant"] == SLATTED_BACK_VARIANT
        assert manifest["instance_id"] == instance_id
        assert manifest["generator_version"] == "0.15.0"
        assert abs(manifest["parameters"]["total_width"] - 1.8) < 1e-6
        assert abs(manifest["parameters"]["seat_height"] - 0.45) < 1e-6
        assert abs(manifest["parameters"]["seat_depth"] - 0.45) < 1e-6
        assert manifest["parameters"]["seat_slat_count"] == 5
        assert manifest["parameters"]["back_slat_count"] == 4
        assert abs(manifest["parameters"]["total_depth"] - 0.6) < 1e-6
        assert abs(manifest["parameters"]["total_height"] - 0.85) < 1e-6
        assert manifest["parameters"]["armrests"] is True
        assert manifest["parameters"]["fasteners"] is True
        assert set(manifest["material_roles"]) == {
            "WOOD", "PAINTED_METAL", "FASTENER"
        }
        assert set(manifest["component_roles"]) == {
            child[COMPONENT_ROLE_PROPERTY] for child in root.children
        }
        assert manifest["merged"] is True
        assert manifest["collision_generated"] is True
        assert [entry["shape"] for entry in manifest["collision_components"]] == [
            "SEAT", "LEFT_SUPPORT", "RIGHT_SUPPORT", "BACKREST"
        ]
        assert manifest["exported_objects"][0] == "SM_ParkBench"
        assert manifest["pivot"]["contract"] == "bottom_center_ground_level"
        assert manifest["pivot"]["export_location_m"] == [0.0, 0.0, 0.0]
        assert abs(manifest["pivot"]["ground_z_m"]) < 1e-8
        assert set(manifest["dimensions_m"]) == {"width", "depth", "height"}
        assert len(merged.collision_names) == 4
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
            PARK_BENCH_GENERATOR_ID,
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
    properties = settings.park_bench
    original_count = properties.seat_slat_count
    original_width = properties.slat_width
    properties.seat_slat_count = 9
    properties.slat_width = 0.12
    try:
        _definition().create_generator(variant=BACKLESS_VARIANT).generate(
            bpy.context,
            variant=BACKLESS_VARIANT,
        )
    except ValueError as exc:
        assert "Seat slats" in str(exc)
    else:
        raise AssertionError("Invalid seat layout was accepted.")
    finally:
        properties.seat_slat_count = original_count
        properties.slat_width = original_width


def main():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    BlenderTool.register()
    try:
        settings = bpy.context.scene.blender_tool
        _assert_registration_and_defaults(settings)
        style_metrics = _assert_styles(settings)
        backless_metrics = _assert_backless(settings)
        _assert_style_name_independence(settings)
        _assert_lifecycle_and_isolation(settings)
        _assert_material_tuning(settings)
        _assert_exports_and_manifest(settings)
        _assert_controlled_validation(settings)
        print("PARK_BENCH_STYLE_METRICS", style_metrics)
        print("PARK_BENCH_BACKLESS_METRICS", backless_metrics)
        print("PARK_BENCH_REGISTRY_OK")
        print("PARK_BENCH_VARIANTS_OK")
        print("PARK_BENCH_STYLE_VALUE_INDEPENDENCE_OK")
        print("PARK_BENCH_MATERIAL_TUNING_OK")
        print("PARK_BENCH_LIFECYCLE_OK")
        print("PARK_BENCH_COLLISION_EXPORT_MANIFEST_OK")
        print("BLENDERTOOL_PARK_BENCH_TEST_OK")
    finally:
        remove_generated_objects()
        BlenderTool.unregister()
    assert not temporary_collection_names()


if __name__ == "__main__":
    main()
