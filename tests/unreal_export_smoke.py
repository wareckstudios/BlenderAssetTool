"""Assertions for BlenderTool's non-destructive Unreal export pipeline."""

import json
from pathlib import Path
import subprocess
import tempfile

import bpy

from BlenderTool.export.export_config import (
    ALL_LAMP_GENERATOR_IDS,
    BLENDER_TOOL_VERSION,
    EXPORT_MODE_ALL,
    EXPORT_MODE_SELECTED,
    UnrealExportConfig,
    UnrealExportValidationError,
    get_asset_export_spec,
)
from BlenderTool.export.export_preparation import (
    prepared_asset,
    temporary_collection_names,
)
from BlenderTool.export.fbx_exporter import export_all_lamp_types, export_lamp_type
from BlenderTool.generators.bad_street_lamp_generator import (
    BAD_STREET_LAMP_GENERATOR_ID,
)
from BlenderTool.generators.classic_street_lamp_generator import (
    CLASSIC_STREET_LAMP_GENERATOR_ID,
)
from BlenderTool.generators.rich_street_lamp_generator import (
    RICH_STREET_LAMP_GENERATOR_ID,
)
from BlenderTool.generators.park_bench_generator import (
    PARK_BENCH_GENERATOR_ID,
)
from BlenderTool.generators.public_trash_can_generator import (
    PUBLIC_TRASH_CAN_GENERATOR_ID,
)
from BlenderTool.generators.road_straight_generator import (
    ROAD_STRAIGHT_GENERATOR_ID,
)
from BlenderTool.generators.road_curve_generator import (
    ROAD_CURVE_GENERATOR_ID,
)
from BlenderTool.generators.road_intersection_generator import (
    ROAD_INTERSECTION_GENERATOR_ID,
)
from BlenderTool.roads.contract import ROAD_CONTRACT
from BlenderTool.assets.registry import get_asset_registry
from BlenderTool.properties.tool_properties import (
    CLASSIC_STREET_LAMP_ASSET_TYPE,
)
from BlenderTool.utils.collection_utils import get_generated_objects


PROJECT_ROOT = Path(__file__).resolve().parents[1]
EXPECTED_COLLISION_COUNTS = {
    CLASSIC_STREET_LAMP_GENERATOR_ID: 3,
    BAD_STREET_LAMP_GENERATOR_ID: 4,
    RICH_STREET_LAMP_GENERATOR_ID: 4,
    PARK_BENCH_GENERATOR_ID: 4,
    PUBLIC_TRASH_CAN_GENERATOR_ID: 1,
    ROAD_STRAIGHT_GENERATOR_ID: 3,
    ROAD_CURVE_GENERATOR_ID: 18,
    ROAD_INTERSECTION_GENERATOR_ID: 21,
}


def _plain_value(value):
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    try:
        return tuple(_plain_value(item) for item in value)
    except TypeError:
        return repr(value)


def _custom_properties(data_block):
    return tuple(
        sorted((key, _plain_value(data_block[key])) for key in data_block.keys())
    )


def _modifier_snapshot(obj):
    output = []
    for modifier in obj.modifiers:
        values = {}
        for prop in modifier.bl_rna.properties:
            identifier = prop.identifier
            if identifier == "rna_type" or prop.is_readonly:
                continue
            try:
                value = getattr(modifier, identifier)
            except (AttributeError, TypeError):
                continue
            if isinstance(value, (bool, int, float, str)):
                values[identifier] = value
            elif hasattr(value, "__len__"):
                try:
                    sequence = tuple(value)
                except (TypeError, ValueError):
                    continue
                if all(isinstance(item, (bool, int, float, str)) for item in sequence):
                    values[identifier] = sequence
        output.append((modifier.name, modifier.type, tuple(sorted(values.items()))))
    return tuple(output)


def _object_snapshot(obj):
    common = (
        obj.name,
        obj.type,
        obj.parent.name if obj.parent else None,
        tuple(float(value) for value in obj.location),
        tuple(float(value) for value in obj.rotation_euler),
        tuple(float(value) for value in obj.scale),
        tuple(float(value) for row in obj.matrix_local for value in row),
        _custom_properties(obj),
        _modifier_snapshot(obj),
    )
    if obj.type != "MESH":
        return common
    return common + (
        obj.data.as_pointer(),
        obj.data.name,
        tuple(tuple(float(value) for value in vertex.co) for vertex in obj.data.vertices),
        tuple(
            (tuple(polygon.vertices), polygon.material_index, polygon.use_smooth)
            for polygon in obj.data.polygons
        ),
        tuple(
            (material.as_pointer(), material.name) if material else None
            for material in obj.data.materials
        ),
        _custom_properties(obj.data),
    )


def _source_snapshot():
    return {
        generator_id: tuple(
            _object_snapshot(obj)
            for obj in sorted(get_generated_objects(generator_id), key=lambda value: value.name)
        )
        for generator_id in ALL_LAMP_GENERATOR_IDS
    }


def _data_block_snapshot():
    return {
        "objects": tuple(sorted((obj.as_pointer(), obj.name) for obj in bpy.data.objects)),
        "meshes": tuple(sorted((mesh.as_pointer(), mesh.name) for mesh in bpy.data.meshes)),
        "materials": tuple(
            sorted((material.as_pointer(), material.name) for material in bpy.data.materials)
        ),
        "collections": tuple(
            sorted((collection.as_pointer(), collection.name) for collection in bpy.data.collections)
        ),
    }


def _assert_identity_state(state):
    assert all(abs(value) < 1e-8 for value in state.location), state
    assert all(abs(value) < 1e-8 for value in state.rotation), state
    assert all(abs(value - 1.0) < 1e-8 for value in state.scale), state


def _assert_manifest(result, config):
    assert result.manifest_path is not None
    manifest = json.loads(result.manifest_path.read_text(encoding="utf-8"))
    required = {
        "asset_name",
        "asset_id",
        "asset_type",
        "asset_category",
        "asset_variant",
        "instance_id",
        "capabilities",
        "asset_metadata",
        "generator_id",
        "blender_tool_version",
        "dimensions_m",
        "merged",
        "collision_generated",
        "materials",
        "components",
        "source_style",
        "export_settings",
        "generator_version",
        "parameters",
        "component_roles",
        "material_roles",
        "material_slots",
        "collision_components",
        "exported_objects",
        "pivot",
    }
    assert required.issubset(manifest)
    assert manifest["asset_name"] == result.asset_name
    assert manifest["generator_id"] == result.generator_id
    assert manifest["asset_id"] == result.generator_id
    definition = get_asset_registry().get(result.generator_id)
    assert manifest["asset_variant"] == definition.default_variant
    assert manifest["instance_id"]
    assert "unreal_fbx_export" in manifest["capabilities"]
    assert manifest["asset_metadata"]["asset_family"] in {
        "street_lamp", "park_bench", "public_trash_can", "modular_road"
    }
    assert manifest["blender_tool_version"] == BLENDER_TOOL_VERSION
    assert manifest["merged"] is config.merge_components
    assert manifest["collision_generated"] is bool(result.collision_names)
    assert set(manifest["dimensions_m"]) == {"width", "depth", "height"}
    assert manifest["components"]
    assert all(entry["component_role"] for entry in manifest["components"])
    assert all(
        entry["export_role"] == "VISIBLE"
        for entry in manifest["components"]
    )
    assert tuple(entry["name"] for entry in manifest["components"]) == (
        result.component_names
    )
    assert tuple(manifest["collision_objects"]) == result.collision_names
    assert {entry["name"] for entry in manifest["materials"]} == set(
        result.material_names
    )
    assert all(entry["roles"] for entry in manifest["materials"])
    assert manifest["source_style"]["values"]
    settings = manifest["export_settings"]
    assert settings["axis_forward"] == "-Y"
    assert settings["axis_up"] == "Z"
    assert settings["global_scale"] == 1.0
    assert settings["apply_unit_scale"] is True
    assert settings["bake_anim"] is False
    assert settings["use_custom_props"] is True
    assert settings["merge_components"] is config.merge_components
    assert settings["apply_modifiers"] is config.apply_modifiers
    return manifest


def _assert_merged_result(result, config, raw_vertex_count):
    assert result.fbx_path.exists() and result.fbx_path.stat().st_size > 0
    assert result.fbx_path.name == f"{result.asset_name}.fbx"
    visible_states = [state for state in result.object_states if not state.collision]
    collision_states = [state for state in result.object_states if state.collision]
    assert len(visible_states) == 1
    main = visible_states[0]
    assert main.name == result.asset_name
    _assert_identity_state(main)
    assert abs(main.bounds_min[2]) < 1e-6
    assert abs(
        (main.bounds_max[2] - main.bounds_min[2]) - result.dimensions_m["height"]
    ) < 1e-6
    assert set(main.material_names) == set(result.material_names)
    assert set(main.used_material_names) == set(result.material_names)
    if result.generator_id in {
        ROAD_STRAIGHT_GENERATOR_ID,
        ROAD_CURVE_GENERATOR_ID,
        ROAD_INTERSECTION_GENERATOR_ID,
    }:
        # Closed neighboring road prisms intentionally share boundary vertices;
        # the merge preparation may weld them instead of increasing the count.
        assert 0 < main.vertex_count <= raw_vertex_count
    else:
        assert main.vertex_count > raw_vertex_count

    spec = get_asset_export_spec(result.generator_id)
    assert len(collision_states) == EXPECTED_COLLISION_COUNTS[result.generator_id]
    assert len(result.collision_names) == len(collision_states)
    for index, state in enumerate(collision_states):
        assert state.name == f"UCX_{spec.asset_name}_{index:02d}"
        assert not state.material_names
        assert not state.used_material_names
        _assert_identity_state(state)
    _assert_manifest(result, config)


def _raw_vertex_count(generator_id):
    return sum(
        len(obj.data.vertices)
        for obj in get_generated_objects(generator_id)
        if obj.type == "MESH"
    )


def _roundtrip(results, working_directory):
    cases = {
        "cases": [
            {
                "fbx_path": str(result.fbx_path),
                "asset_name": result.asset_name,
                "generator_id": result.generator_id,
                "dimensions_m": result.dimensions_m,
                "material_names": list(result.material_names),
                "collision_names": list(result.collision_names),
                "open_top": bool(
                    get_asset_registry()
                    .get(result.generator_id)
                    .manifest_metadata.get("open_top", False)
                ),
            }
            for result in results
        ]
    }
    case_file = working_directory / "roundtrip_cases.json"
    case_file.write_text(
        json.dumps(cases, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    command = (
        bpy.app.binary_path,
        "--background",
        "--factory-startup",
        "--python",
        str(PROJECT_ROOT / "tests" / "fbx_roundtrip_test.py"),
        "--",
        str(case_file),
    )
    completed = subprocess.run(
        command,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=180,
    )
    print(completed.stdout)
    if completed.stderr:
        print(completed.stderr)
    assert completed.returncode == 0, completed.returncode
    assert "FBX_ROUNDTRIP_OK" in completed.stdout


def run_unreal_export_tests(settings):
    """Exercise individual, batch, separate, failure, and roundtrip exports."""
    export_properties = settings.unreal_export
    assert export_properties.export_directory == ""
    assert export_properties.export_mode == EXPORT_MODE_SELECTED
    assert export_properties.merge_components is True
    assert export_properties.apply_modifiers is True
    assert export_properties.generate_simple_collision is True
    assert export_properties.export_json_manifest is True
    assert export_properties.overwrite_existing_files is False

    export_properties.merge_components = False
    assert export_properties.generate_simple_collision is False
    export_properties.merge_components = True
    export_properties.generate_simple_collision = True

    classic_root = next(
        obj
        for obj in get_generated_objects(CLASSIC_STREET_LAMP_GENERATOR_ID)
        if obj.type == "EMPTY"
    )
    classic_root.location = (3.25, -1.75, 0.8)
    classic_root.rotation_euler.z = 0.37
    bpy.context.view_layer.update()
    expected_heights = {
        CLASSIC_STREET_LAMP_GENERATOR_ID: float(
            settings.classic_street_lamp.total_height
        ),
        BAD_STREET_LAMP_GENERATOR_ID: float(settings.bad_street_lamp.total_height),
        RICH_STREET_LAMP_GENERATOR_ID: float(settings.rich_street_lamp.total_height),
        PARK_BENCH_GENERATOR_ID: float(settings.park_bench.seat_height) + 0.40,
        PUBLIC_TRASH_CAN_GENERATOR_ID: float(
            settings.public_trash_can.total_height
        ),
        ROAD_STRAIGHT_GENERATOR_ID: (
            ROAD_CONTRACT.roadway_height_m + ROAD_CONTRACT.sidewalk_height_m
        ),
        ROAD_CURVE_GENERATOR_ID: (
            ROAD_CONTRACT.roadway_height_m + ROAD_CONTRACT.sidewalk_height_m
        ),
        ROAD_INTERSECTION_GENERATOR_ID: (
            ROAD_CONTRACT.roadway_height_m + ROAD_CONTRACT.sidewalk_height_m
        ),
    }

    with tempfile.TemporaryDirectory(prefix="blendertool_unreal_export_") as temp_name:
        temp_directory = Path(temp_name)
        individual_directory = temp_directory / "individual"
        individual_directory.mkdir()
        merged_config = UnrealExportConfig(
            str(individual_directory),
            export_mode=EXPORT_MODE_SELECTED,
            merge_components=True,
            apply_modifiers=True,
            generate_simple_collision=True,
            export_json_manifest=True,
            overwrite_existing_files=True,
        )

        individual_results = []
        for generator_id in ALL_LAMP_GENERATOR_IDS:
            source_before = _source_snapshot()
            data_before = _data_block_snapshot()
            raw_vertex_count = _raw_vertex_count(generator_id)
            result = export_lamp_type(
                bpy.context,
                generator_id,
                merged_config,
            )
            _assert_merged_result(result, merged_config, raw_vertex_count)
            tolerance = 0.003 if generator_id == PARK_BENCH_GENERATOR_ID else 2e-4
            assert abs(
                result.dimensions_m["height"] - expected_heights[generator_id]
            ) < tolerance
            assert _source_snapshot() == source_before
            assert _data_block_snapshot() == data_before
            assert not temporary_collection_names()
            individual_results.append(result)

        protected_config = UnrealExportConfig(
            str(individual_directory),
            overwrite_existing_files=False,
        )
        protected_snapshot = _source_snapshot()
        try:
            export_lamp_type(
                bpy.context,
                CLASSIC_STREET_LAMP_GENERATOR_ID,
                protected_config,
            )
        except UnrealExportValidationError as exc:
            assert "Überschreiben" in str(exc)
        else:
            raise AssertionError("Overwrite protection did not reject an existing FBX.")
        assert _source_snapshot() == protected_snapshot

        invalid_target = temp_directory / "not_a_directory"
        invalid_target.write_text("invalid", encoding="utf-8")
        invalid_config = UnrealExportConfig(str(invalid_target))
        try:
            export_lamp_type(
                bpy.context,
                CLASSIC_STREET_LAMP_GENERATOR_ID,
                invalid_config,
            )
        except UnrealExportValidationError as exc:
            assert "kein Ordner" in str(exc)
        else:
            raise AssertionError("A file path was accepted as export directory.")

        separate_directory = temp_directory / "separate"
        separate_directory.mkdir()
        separate_config = UnrealExportConfig(
            str(separate_directory),
            merge_components=False,
            apply_modifiers=True,
            generate_simple_collision=False,
            export_json_manifest=True,
            overwrite_existing_files=True,
        )
        source_before = _source_snapshot()
        data_before = _data_block_snapshot()
        separate_result = export_lamp_type(
            bpy.context,
            CLASSIC_STREET_LAMP_GENERATOR_ID,
            separate_config,
        )
        assert separate_result.fbx_path.exists()
        assert not separate_result.collision_names
        assert {state.name for state in separate_result.object_states} == set(
            separate_result.component_names
        )
        assert all(state.material_names for state in separate_result.object_states)
        assert all(state.used_material_names for state in separate_result.object_states)
        for state in separate_result.object_states:
            _assert_identity_state(state)
        separate_manifest = _assert_manifest(separate_result, separate_config)
        assert separate_manifest["merged"] is False
        assert separate_manifest["collision_generated"] is False
        assert _source_snapshot() == source_before
        assert _data_block_snapshot() == data_before

        try:
            UnrealExportConfig(
                str(separate_directory),
                merge_components=False,
                generate_simple_collision=True,
            )
        except UnrealExportValidationError as exc:
            assert "Merge Components" in str(exc)
        else:
            raise AssertionError("Collision without merge was accepted.")

        cleanup_snapshot = _data_block_snapshot()
        try:
            with prepared_asset(
                bpy.context,
                CLASSIC_STREET_LAMP_GENERATOR_ID,
                separate_config,
            ):
                assert temporary_collection_names()
                raise RuntimeError("intentional cleanup test")
        except RuntimeError as exc:
            assert "intentional cleanup" in str(exc)
        assert _data_block_snapshot() == cleanup_snapshot
        assert not temporary_collection_names()

        raw_directory = temp_directory / "raw_without_modifiers"
        raw_directory.mkdir()
        raw_config = UnrealExportConfig(
            str(raw_directory),
            merge_components=True,
            apply_modifiers=False,
            generate_simple_collision=False,
            export_json_manifest=False,
            overwrite_existing_files=True,
        )
        source_before = _source_snapshot()
        data_before = _data_block_snapshot()
        expected_raw_vertices = _raw_vertex_count(CLASSIC_STREET_LAMP_GENERATOR_ID)
        raw_result = export_lamp_type(
            bpy.context,
            CLASSIC_STREET_LAMP_GENERATOR_ID,
            raw_config,
        )
        raw_main = next(state for state in raw_result.object_states if not state.collision)
        assert raw_main.vertex_count == expected_raw_vertices
        assert raw_result.manifest_path is None
        assert not raw_result.collision_names
        assert _source_snapshot() == source_before
        assert _data_block_snapshot() == data_before

        batch_directory = temp_directory / "batch"
        batch_directory.mkdir()
        batch_config = UnrealExportConfig(
            str(batch_directory),
            export_mode=EXPORT_MODE_ALL,
            merge_components=True,
            apply_modifiers=True,
            generate_simple_collision=True,
            export_json_manifest=True,
            overwrite_existing_files=True,
        )
        source_before = _source_snapshot()
        data_before = _data_block_snapshot()
        batch_results = export_all_lamp_types(bpy.context, batch_config)
        assert tuple(result.generator_id for result in batch_results) == tuple(
            ALL_LAMP_GENERATOR_IDS
        )
        for result in batch_results:
            spec = get_asset_export_spec(result.generator_id)
            assert result.fbx_path == (
                batch_directory / spec.folder_name / spec.fbx_filename
            )
            assert result.manifest_path == (
                batch_directory / spec.folder_name / spec.manifest_filename
            )
            _assert_merged_result(
                result,
                batch_config,
                _raw_vertex_count(result.generator_id),
            )
            tolerance = (
                0.003
                if result.generator_id == PARK_BENCH_GENERATOR_ID
                else 2e-4
            )
            assert abs(
                result.dimensions_m["height"]
                - expected_heights[result.generator_id]
            ) < tolerance
        assert _source_snapshot() == source_before
        assert _data_block_snapshot() == data_before
        assert not temporary_collection_names()

        _roundtrip(batch_results, temp_directory)

        operator_selected_directory = temp_directory / "operator_selected"
        operator_selected_directory.mkdir()
        export_properties.export_directory = str(operator_selected_directory)
        export_properties.merge_components = True
        export_properties.apply_modifiers = True
        export_properties.generate_simple_collision = True
        export_properties.export_json_manifest = True
        export_properties.overwrite_existing_files = True
        settings.lamp_asset_type = CLASSIC_STREET_LAMP_ASSET_TYPE
        source_before = _source_snapshot()
        data_before = _data_block_snapshot()
        assert bpy.ops.blendertool.export_selected_lamp_type() == {"FINISHED"}
        selected_spec = get_asset_export_spec(CLASSIC_STREET_LAMP_GENERATOR_ID)
        assert (operator_selected_directory / selected_spec.fbx_filename).exists()
        assert (operator_selected_directory / selected_spec.manifest_filename).exists()
        assert export_properties.export_mode == EXPORT_MODE_SELECTED
        assert _source_snapshot() == source_before
        assert _data_block_snapshot() == data_before
        assert not temporary_collection_names()

        operator_all_directory = temp_directory / "operator_all"
        operator_all_directory.mkdir()
        export_properties.export_directory = str(operator_all_directory)
        source_before = _source_snapshot()
        data_before = _data_block_snapshot()
        assert bpy.ops.blendertool.export_all_lamp_types() == {"FINISHED"}
        for generator_id in ALL_LAMP_GENERATOR_IDS:
            spec = get_asset_export_spec(generator_id)
            assert (
                operator_all_directory / spec.folder_name / spec.fbx_filename
            ).exists()
            assert (
                operator_all_directory / spec.folder_name / spec.manifest_filename
            ).exists()
        assert export_properties.export_mode == EXPORT_MODE_ALL
        assert _source_snapshot() == source_before
        assert _data_block_snapshot() == data_before
        assert not temporary_collection_names()

        export_properties.export_directory = str(temp_directory / "missing")
        settings.lamp_asset_type = CLASSIC_STREET_LAMP_ASSET_TYPE
        try:
            result = bpy.ops.blendertool.export_selected_lamp_type()
        except RuntimeError as exc:
            assert "Export failed" in str(exc)
        else:
            assert result == {"CANCELLED"}
        assert not temporary_collection_names()

        return {
            "individual_fbx": len(individual_results),
            "batch_fbx": len(batch_results),
            "separate_components": len(separate_result.object_states),
            "roundtrip_assets": len(batch_results),
            "operator_exports": len(ALL_LAMP_GENERATOR_IDS),
        }
