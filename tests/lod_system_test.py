"""Blender 4.5 coverage for the generic hybrid LOD system."""

from dataclasses import replace
import json
from pathlib import Path
import sys
import tempfile


sys.dont_write_bytecode = True
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT.parent))

import bpy  # noqa: E402
from mathutils import Matrix  # noqa: E402

import BlenderTool  # noqa: E402
from BlenderTool.assets.metadata import (  # noqa: E402
    COLLISION_ROLE_PROPERTY,
    COMPONENT_ROLE_PROPERTY,
    INSTANCE_ID_PROPERTY,
    LOD_INDEX_PROPERTY,
    LOD_RESULT_PROPERTY,
    object_lod_index,
)
from BlenderTool.export.export_config import UnrealExportConfig  # noqa: E402
from BlenderTool.export.fbx_exporter import (  # noqa: E402
    export_all_asset_types,
    export_lamp_type,
)
from BlenderTool.lod.generation import (  # noqa: E402
    generate_lods,
    persistent_lod_roots,
)
from BlenderTool.lod.model import (  # noqa: E402
    LODConfiguration,
    LODConfigurationError,
    LODLevelDefinition,
    LOD_STRATEGY_FALLBACK,
    LOD_STRATEGY_NATIVE,
    default_lod_configuration,
    lod_asset_name,
    lod_component_name,
)
from BlenderTool.lod.quality import (  # noqa: E402
    GeometrySnapshot,
    capture_geometry,
    evaluate_lod,
)
from BlenderTool.materials.material_tuning import MaterialTuningConfig  # noqa: E402
from BlenderTool.operators.material_tuning import apply_material_tuning_to_existing  # noqa: E402
from BlenderTool.properties.park_bench_properties import SLATTED_BACK_VARIANT  # noqa: E402
from BlenderTool.utils.collection_utils import (  # noqa: E402
    get_generated_objects,
    remove_generated_objects,
)


def _visual_components(root, index=0):
    return tuple(
        sorted(
            (
                obj
                for obj in get_generated_objects(root["blender_tool_asset_id"], root[INSTANCE_ID_PROPERTY])
                if obj.type == "MESH"
                and obj.parent is root
                and object_lod_index(obj) == index
            ),
            key=lambda obj: obj.name,
        )
    )


def _source_state(root):
    return {
        obj.name: (
            obj.as_pointer(),
            obj.data.as_pointer(),
            tuple(float(value) for row in obj.matrix_world for value in row),
            tuple(material.name for material in obj.data.materials if material),
            len(obj.data.vertices),
            len(obj.data.polygons),
        )
        for obj in _visual_components(root)
    }


def _lod_structure(asset_id, instance_id):
    output = []
    for root in persistent_lod_roots(asset_id, instance_id):
        components = _visual_components(root, object_lod_index(root))
        output.append(
            (
                root.name,
                object_lod_index(root),
                tuple(
                    (
                        obj.name,
                        obj[COMPONENT_ROLE_PROPERTY],
                        len(obj.data.vertices),
                        len(obj.data.polygons),
                        tuple(material.name for material in obj.data.materials if material),
                    )
                    for obj in components
                ),
            )
        )
    return tuple(output)


def _assert_configuration_contract():
    configuration = default_lod_configuration("balanced")
    assert tuple(level.index for level in configuration.levels) == (0, 1, 2, 3)
    assert configuration.level(0).strategy == "SOURCE"
    assert configuration.level(0).target_ratio == 1.0
    assert lod_asset_name("SM_Test", 0) == "SM_Test"
    assert lod_asset_name("SM_Test", 2) == "SM_Test_LOD2"
    assert lod_component_name("SM_Test_Frame", 3) == "SM_Test_Frame_LOD3"

    invalid_factories = (
        lambda: replace(configuration.level(1), index=4, name="LOD4"),
        lambda: replace(configuration.level(1), strategy="RANDOM"),
        lambda: replace(configuration.level(1), target_ratio=0.0),
        lambda: replace(configuration.level(1), target_triangles=0),
        lambda: replace(
            configuration.level(1),
            protected_roles=("FRAME",),
            allowed_roles=("FRAME",),
        ),
        lambda: replace(
            configuration.level(1).quality_profile,
            max_bounds_deviation=-0.1,
        ),
    )
    for factory in invalid_factories:
        try:
            factory()
        except LODConfigurationError:
            pass
        else:
            raise AssertionError("Invalid LOD configuration was accepted.")


def _snapshot(
    triangles,
    *,
    scale=1.0,
    invalid=0,
    bounds_scale=1.0,
    degenerate=0,
    material="Material",
):
    coordinates = tuple(
        (x * scale, y * scale, z * scale)
        for x in (-1.0, 1.0)
        for y in (-1.0, 1.0)
        for z in (-1.0, 1.0)
    )
    identity = tuple(float(value) for row in Matrix.Identity(4) for value in row)
    return GeometrySnapshot(
        triangle_count=triangles,
        vertex_count=8,
        polygon_count=max(1, triangles // 2),
        coordinates=coordinates,
        bounds_min=(-bounds_scale, -bounds_scale, -bounds_scale),
        bounds_max=(bounds_scale, bounds_scale, bounds_scale),
        root_matrix=identity,
        component_matrices={"BODY": identity},
        material_slots={"BODY": (material,)},
        invalid_coordinate_count=invalid,
        invalid_normal_count=0,
        degenerate_face_count=degenerate,
        loose_vertex_count=0,
        non_manifold_edge_count=0,
    )


def _assert_quality_contract():
    level = default_lod_configuration("balanced").level(1)
    passed = evaluate_lod(_snapshot(100), _snapshot(60), level)
    assert passed["status"] == "PASS", passed
    assert not passed["failed_checks"]

    budget_failed = evaluate_lod(_snapshot(100), _snapshot(90), level)
    assert budget_failed["status"] == "WARNING"
    assert "triangle_budget" in budget_failed["failed_checks"]

    tolerable_bounds = evaluate_lod(
        _snapshot(100),
        _snapshot(60, bounds_scale=1.01),
        level,
    )
    assert tolerable_bounds["status"] == "PASS", tolerable_bounds

    bounds_failed = evaluate_lod(
        _snapshot(100),
        _snapshot(60, bounds_scale=1.2),
        level,
    )
    assert bounds_failed["status"] == "ERROR"
    assert "bounds" in bounds_failed["critical_failed_checks"]

    silhouette_failed = evaluate_lod(_snapshot(100), _snapshot(60, scale=0.7), level)
    assert silhouette_failed["status"] == "ERROR"
    assert "silhouette" in silhouette_failed["critical_failed_checks"]

    invalid_failed = evaluate_lod(_snapshot(100), _snapshot(60, invalid=1), level)
    assert invalid_failed["status"] == "ERROR"
    assert "finite_coordinates" in invalid_failed["critical_failed_checks"]

    degenerate_failed = evaluate_lod(
        _snapshot(100),
        _snapshot(60, degenerate=1),
        level,
    )
    assert "degenerate_faces" in degenerate_failed["critical_failed_checks"]

    material_failed = evaluate_lod(
        _snapshot(100),
        _snapshot(60, material="OtherMaterial"),
        level,
    )
    assert "material_slots" in material_failed["critical_failed_checks"]

    empty = replace(
        _snapshot(0),
        vertex_count=0,
        polygon_count=0,
        coordinates=(),
    )
    empty_failed = evaluate_lod(_snapshot(100), empty, level)
    assert "non_empty" in empty_failed["critical_failed_checks"]


def _single_level_config(strategy, *, protected_roles=()):
    base = default_lod_configuration(
        "balanced",
        enabled_indices=(1,),
        strategies={1: strategy},
    )
    level = replace(base.level(1), protected_roles=tuple(protected_roles))
    return LODConfiguration(True, (base.level(0), level))


def _assert_native_lod(context):
    definition = BlenderTool.assets.get_asset_registry().get("park_bench")
    generator = definition.create_generator(variant=SLATTED_BACK_VARIANT)
    assert generator.supported_native_lod_indices() == frozenset({1, 2, 3})
    root = generator.generate(context, variant=SLATTED_BACK_VARIANT)
    root.matrix_world = Matrix.Translation((2.0, -1.0, 0.5)) @ Matrix.Rotation(
        0.31, 4, "Z"
    )
    context.view_layer.update()
    source_before = _source_state(root)
    mesh_count_before = len(bpy.data.meshes)
    result = generate_lods(
        context,
        definition.asset_id,
        _single_level_config(LOD_STRATEGY_NATIVE),
        instance_id=root[INSTANCE_ID_PROPERTY],
    )
    assert result.status in {"PASS", "WARNING"}
    level = result.levels[0]
    print(
        "LOD_NATIVE_METRICS",
        {
            "source": level.quality["source_triangles"],
            "result": level.quality["result_triangles"],
            "reduction_percent": round(level.quality["reduction_percent"], 3),
            "budget": level.quality["target_budget"],
            "silhouette": round(level.quality["silhouette_deviation"], 6),
            "bounds": round(level.quality["bounds_deviation"], 6),
        },
    )
    assert level.used_strategy == LOD_STRATEGY_NATIVE, level
    assert level.quality["result_triangles"] < level.quality["source_triangles"]
    assert not level.quality["critical_failed_checks"]
    lod_root = persistent_lod_roots(definition.asset_id, root[INSTANCE_ID_PROPERTY])[0]
    assert lod_root.name == "SM_ParkBench_LOD1_Root"
    assert lod_root.parent is root
    assert lod_root.matrix_world == root.matrix_world
    assert lod_root[LOD_INDEX_PROPERTY] == 1
    assert json.loads(lod_root[LOD_RESULT_PROPERTY])["used_strategy"] == "NATIVE"
    for component in _visual_components(lod_root, 1):
        assert component.name.endswith("_LOD1")
        assert component.get(COLLISION_ROLE_PROPERTY, "NONE") == "NONE"
    assert _source_state(root) == source_before

    first_structure = _lod_structure(definition.asset_id, root[INSTANCE_ID_PROPERTY])
    result_again = generate_lods(
        context,
        definition.asset_id,
        _single_level_config(LOD_STRATEGY_NATIVE),
        instance_id=root[INSTANCE_ID_PROPERTY],
    )
    assert result_again.levels[0].quality["result_triangles"] == level.quality["result_triangles"]
    second_structure = _lod_structure(definition.asset_id, root[INSTANCE_ID_PROPERTY])
    if second_structure != first_structure:
        print("LOD_STRUCTURE_FIRST", first_structure)
        print("LOD_STRUCTURE_SECOND", second_structure)
    assert second_structure == first_structure
    assert not any(".001" in name for name, _index, _components in first_structure)
    assert _source_state(root) == source_before
    lod_root = persistent_lod_roots(definition.asset_id, root[INSTANCE_ID_PROPERTY])[0]
    assert len(bpy.data.meshes) <= mesh_count_before + len(_visual_components(lod_root, 1)) + 2

    with tempfile.TemporaryDirectory(prefix="blendertool_lod_native_") as directory:
        config = UnrealExportConfig(
            directory,
            merge_components=True,
            apply_modifiers=True,
            generate_simple_collision=True,
            export_json_manifest=True,
            overwrite_existing_files=False,
            export_lods=True,
        )
        result_export = export_lamp_type(context, definition.asset_id, config)
        assert result_export.fbx_path.name == "SM_ParkBench.fbx"
        assert tuple(path.name for path in result_export.lod_fbx_paths) == (
            "SM_ParkBench_LOD1.fbx",
        )
        manifest = json.loads(result_export.manifest_path.read_text(encoding="utf-8"))
        lods = manifest["lod_system"]
        assert lods["file_structure"] == "separate_fbx_per_lod"
        assert lods["collision_exported_once"] is True
        assert [entry["lod_index"] for entry in lods["levels"]] == [0, 1]
        assert lods["levels"][0]["collision_exported_in_this_file"] is True
        assert lods["levels"][1]["collision_exported_in_this_file"] is False
        assert lods["levels"][1]["asset_name"] == "SM_ParkBench_LOD1"
        lod1_manifest = lods["levels"][1]
        assert {
            "requested_strategy",
            "used_strategy",
            "source_triangles",
            "result_triangles",
            "export_triangles",
            "reduction_ratio",
            "target_budget",
            "configuration",
            "quality",
            "checks",
            "material_slots",
            "material_roles",
            "component_roles",
            "pivot",
            "transform",
            "bounds",
            "exported_objects",
            "collision_assignment",
            "warnings",
            "fallback_status",
            "error_status",
        }.issubset(lod1_manifest)
        assert lod1_manifest["quality"]["status"] in {"PASS", "WARNING"}
        assert lod1_manifest["checks"]
        assert lod1_manifest["material_slots"]
        assert lod1_manifest["pivot"]["export_location_m"] == [0.0, 0.0, 0.0]
        assert lod1_manifest["transform"]["scale"] == [1.0, 1.0, 1.0]
        assert lod1_manifest["exported_objects"] == ["SM_ParkBench_LOD1"]
        assert lod1_manifest["collision_assignment"] == list(result_export.collision_names)
        assert not any(
            state.collision
            for _index, states in result_export.lod_object_states
            for state in states
        )
        objects_before = {obj.as_pointer() for obj in bpy.data.objects}
        imported = bpy.ops.import_scene.fbx(
            filepath=str(result_export.lod_fbx_paths[0]),
            use_custom_props=True,
        )
        assert imported == {"FINISHED"}
        roundtrip_objects = [
            obj for obj in bpy.data.objects if obj.as_pointer() not in objects_before
        ]
        roundtrip_meshes = [obj for obj in roundtrip_objects if obj.type == "MESH"]
        assert len(roundtrip_meshes) == 1
        roundtrip = roundtrip_meshes[0]
        assert roundtrip.get("blender_tool_export_asset") == "SM_ParkBench_LOD1"
        assert not roundtrip.name.startswith("UCX_")
        assert roundtrip.location.length < 1e-8
        assert all(abs(value) < 1e-5 for value in roundtrip.rotation_euler)
        assert all(abs(value - 1.0) < 1e-5 for value in roundtrip.scale)
        for obj in roundtrip_objects:
            data = obj.data if obj.type == "MESH" else None
            bpy.data.objects.remove(obj, do_unlink=True)
            if data is not None and data.users == 0:
                bpy.data.meshes.remove(data)
    assert _source_state(root) == source_before
    assert not any(
        collection.name.startswith("__BlenderTool_")
        for collection in bpy.data.collections
    )

    tuned_mesh_state = {
        obj.name: (obj.data.as_pointer(), len(obj.data.vertices), len(obj.data.polygons))
        for obj in get_generated_objects(definition.asset_id, root[INSTANCE_ID_PROPERTY])
        if obj.type == "MESH"
    }
    apply_material_tuning_to_existing(context, definition.material_profile_id)
    assert tuned_mesh_state == {
        obj.name: (obj.data.as_pointer(), len(obj.data.vertices), len(obj.data.polygons))
        for obj in get_generated_objects(definition.asset_id, root[INSTANCE_ID_PROPERTY])
        if obj.type == "MESH"
    }
    replacement, removed = definition.create_generator().regenerate(
        context,
        instance_id=root[INSTANCE_ID_PROPERTY],
    )
    assert removed > len(source_before)
    assert not persistent_lod_roots(definition.asset_id, replacement[INSTANCE_ID_PROPERTY])
    return replacement


def _assert_fallback_lod(context):
    definition = BlenderTool.assets.get_asset_registry().get("public_trash_can")
    generator = definition.create_generator()
    assert not generator.supported_native_lod_indices()
    root = generator.generate(context)
    source_before = _source_state(root)
    protected_role = _visual_components(root)[0][COMPONENT_ROLE_PROPERTY]
    config = _single_level_config(
        LOD_STRATEGY_FALLBACK,
        protected_roles=(protected_role,),
    )
    result = generate_lods(
        context,
        definition.asset_id,
        config,
        instance_id=root[INSTANCE_ID_PROPERTY],
    )
    level = result.levels[0]
    print(
        "LOD_FALLBACK_METRICS",
        {
            "source": level.quality["source_triangles"],
            "result": level.quality["result_triangles"],
            "reduction_percent": round(level.quality["reduction_percent"], 3),
            "budget": level.quality["target_budget"],
            "silhouette": round(level.quality["silhouette_deviation"], 6),
            "bounds": round(level.quality["bounds_deviation"], 6),
        },
    )
    assert level.used_strategy == LOD_STRATEGY_FALLBACK
    assert level.quality["result_triangles"] < level.quality["source_triangles"]
    assert not level.quality["critical_failed_checks"]
    assert level.protected_components
    lod_root = persistent_lod_roots(definition.asset_id, root[INSTANCE_ID_PROPERTY])[0]
    lod_by_role = {
        obj[COMPONENT_ROLE_PROPERTY]: obj for obj in _visual_components(lod_root, 1)
    }
    source_by_role = {
        obj[COMPONENT_ROLE_PROPERTY]: obj for obj in _visual_components(root)
    }
    depsgraph = context.evaluated_depsgraph_get()
    source_protected = capture_geometry(
        (source_by_role[protected_role],),
        root,
        depsgraph,
    )
    lod_protected = capture_geometry(
        (lod_by_role[protected_role],),
        lod_root,
        depsgraph,
    )
    assert source_protected.triangle_count == lod_protected.triangle_count
    assert tuple(material.name for material in source_by_role[protected_role].data.materials) == tuple(
        material.name for material in lod_by_role[protected_role].data.materials
    )
    assert _source_state(root) == source_before
    first_structure = _lod_structure(definition.asset_id, root[INSTANCE_ID_PROPERTY])
    second = generate_lods(
        context,
        definition.asset_id,
        config,
        instance_id=root[INSTANCE_ID_PROPERTY],
    )
    assert second.levels[0].quality["result_triangles"] == level.quality["result_triangles"]
    assert _lod_structure(definition.asset_id, root[INSTANCE_ID_PROPERTY]) == first_structure
    assert _source_state(root) == source_before
    all_roles = tuple(source_by_role)
    failing = _single_level_config(
        LOD_STRATEGY_FALLBACK,
        protected_roles=all_roles,
    )
    try:
        generate_lods(
            context,
            definition.asset_id,
            failing,
            instance_id=root[INSTANCE_ID_PROPERTY],
        )
    except RuntimeError as exc:
        assert "critical quality checks" in str(exc)
    else:
        raise AssertionError("A fully protected non-reducing LOD was accepted.")
    assert _lod_structure(definition.asset_id, root[INSTANCE_ID_PROPERTY]) == first_structure
    assert _source_state(root) == source_before
    assert not any(
        collection.name.startswith("__BlenderTool_LODStage_")
        for collection in bpy.data.collections
    )


def _assert_all_export_modes(context):
    registry = BlenderTool.assets.get_asset_registry()
    for definition in registry.all():
        roots = [
            obj
            for obj in get_generated_objects(definition.asset_id)
            if obj.type == "EMPTY" and object_lod_index(obj) == 0
        ]
        root = roots[0] if roots else definition.create_generator().generate(context)
        generate_lods(
            context,
            definition.asset_id,
            _single_level_config("AUTO"),
            instance_id=root[INSTANCE_ID_PROPERTY],
        )

    with tempfile.TemporaryDirectory(prefix="blendertool_lod_all_merged_") as directory:
        config = UnrealExportConfig(
            directory,
            export_mode="ALL",
            merge_components=True,
            apply_modifiers=True,
            generate_simple_collision=True,
            export_json_manifest=True,
            overwrite_existing_files=False,
            export_lods=True,
        )
        results = export_all_asset_types(context, config)
        assert len(results) == len(registry)
        for result in results:
            assert result.fbx_path.is_file()
            assert len(result.lod_fbx_paths) == 1
            assert result.lod_fbx_paths[0].name == f"{result.asset_name}_LOD1.fbx"
            assert result.collision_names
            assert not any(
                state.collision
                for _index, states in result.lod_object_states
                for state in states
            )

    with tempfile.TemporaryDirectory(prefix="blendertool_lod_all_components_") as directory:
        config = UnrealExportConfig(
            directory,
            export_mode="ALL",
            merge_components=False,
            apply_modifiers=True,
            generate_simple_collision=False,
            export_json_manifest=True,
            overwrite_existing_files=False,
            export_lods=True,
        )
        results = export_all_asset_types(context, config)
        assert len(results) == len(registry)
        for result in results:
            assert not result.collision_names
            for index, states in result.lod_object_states:
                assert index == 1
                assert len(states) > 1
                assert all(state.name.endswith("_LOD1") for state in states)


def _assert_multiple_levels(context):
    registry = BlenderTool.assets.get_asset_registry()
    for asset_id in ("park_bench", "public_trash_can"):
        definition = registry.get(asset_id)
        root = next(
            obj
            for obj in get_generated_objects(asset_id)
            if obj.type == "EMPTY" and object_lod_index(obj) == 0
        )
        result = generate_lods(
            context,
            asset_id,
            default_lod_configuration("balanced"),
            instance_id=root[INSTANCE_ID_PROPERTY],
        )
        assert [level.index for level in result.levels] == [1, 2, 3]
        print(
            f"LOD_MULTIPLE_METRICS_{asset_id.upper()}",
            tuple(
                (
                    level.index,
                    level.used_strategy,
                    level.quality["source_triangles"],
                    level.quality["result_triangles"],
                    round(level.quality["reduction_percent"], 3),
                    level.quality["target_budget"],
                    round(level.quality["silhouette_deviation"], 6),
                    round(level.quality["bounds_deviation"], 6),
                )
                for level in result.levels
            ),
        )
        assert all(not level.quality["critical_failed_checks"] for level in result.levels)
        assert [object_lod_index(value) for value in persistent_lod_roots(asset_id)] == [1, 2, 3]

    with tempfile.TemporaryDirectory(prefix="blendertool_lod_multiple_") as directory:
        result = export_lamp_type(
            context,
            "park_bench",
            UnrealExportConfig(
                directory,
                merge_components=True,
                apply_modifiers=True,
                generate_simple_collision=True,
                export_json_manifest=True,
                export_lods=True,
            ),
        )
        assert tuple(path.name for path in result.lod_fbx_paths) == (
            "SM_ParkBench_LOD1.fbx",
            "SM_ParkBench_LOD2.fbx",
            "SM_ParkBench_LOD3.fbx",
        )
        manifest = json.loads(result.manifest_path.read_text(encoding="utf-8"))
        assert [
            level["lod_index"] for level in manifest["lod_system"]["levels"]
        ] == [0, 1, 2, 3]


def main():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    BlenderTool.register()
    try:
        _assert_configuration_contract()
        _assert_quality_contract()
        _assert_native_lod(bpy.context)
        _assert_fallback_lod(bpy.context)
        _assert_all_export_modes(bpy.context)
        _assert_multiple_levels(bpy.context)
        print("LOD_CONFIGURATION_OK")
        print("LOD_QUALITY_OK")
        print("LOD_NATIVE_OK")
        print("LOD_FALLBACK_OK")
        print("LOD_EXPORT_OK")
        print("LOD_ALL_EXPORT_MODES_OK")
        print("LOD_MULTIPLE_LEVELS_OK")
        print("BLENDERTOOL_LOD_SYSTEM_TEST_OK")
    finally:
        remove_generated_objects()
        BlenderTool.unregister()


if __name__ == "__main__":
    main()
