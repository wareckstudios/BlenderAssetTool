"""Blender-side worker that installs and validates exactly one supplied ZIP."""

import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys

import addon_utils
import bpy


REQUIRED_OPERATOR_IDS = (
    "blendertool.generate_registered_asset",
    "blendertool.regenerate_registered_asset",
    "blendertool.delete_registered_asset",
    "blendertool.generate_classic_street_lamp",
    "blendertool.regenerate_classic_street_lamp",
    "blendertool.generate_bad_street_lamp",
    "blendertool.regenerate_bad_street_lamp",
    "blendertool.generate_rich_street_lamp",
    "blendertool.regenerate_rich_street_lamp",
    "blendertool.apply_material_tuning",
    "blendertool.reset_material_defaults",
    "blendertool.export_selected_lamp_type",
    "blendertool.export_all_lamp_types",
    "blendertool.generate_lods",
    "blendertool.remove_lods",
    "blendertool.delete_generated_assets",
)
def _arguments():
    values = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    if len(values) != 1:
        raise RuntimeError("Expected exactly one installation ZIP after '--'.")
    return Path(values[0]).resolve()


def _assert_isolated_user_paths():
    expected = {
        "CONFIG": Path(os.environ["BLENDER_USER_CONFIG"]).resolve(),
        "SCRIPTS": Path(os.environ["BLENDER_USER_SCRIPTS"]).resolve(),
        "DATAFILES": Path(os.environ["BLENDER_USER_DATAFILES"]).resolve(),
        "EXTENSIONS": Path(os.environ["BLENDER_USER_EXTENSIONS"]).resolve(),
    }
    actual = {
        name: Path(bpy.utils.user_resource(name)).resolve()
        for name in expected
    }
    assert actual == expected, (actual, expected)
    print("ISOLATED_CONFIG", actual["CONFIG"])
    print("ISOLATED_SCRIPTS", actual["SCRIPTS"])
    print("ISOLATED_DATAFILES", actual["DATAFILES"])
    print("ISOLATED_EXTENSIONS", actual["EXTENSIONS"])


def _assert_operator_registered(identifier):
    namespace, operator_name = identifier.split(".", 1)
    operator = getattr(getattr(bpy.ops, namespace), operator_name)
    rna_type = operator.get_rna_type()
    assert rna_type is not None, identifier


def main():
    zip_path = _arguments()
    assert zip_path.is_file() and zip_path.stat().st_size > 0
    _assert_isolated_user_paths()

    assert "BlenderTool" not in sys.modules
    assert importlib.util.find_spec("BlenderTool") is None

    install_result = bpy.ops.preferences.addon_install(
        filepath=str(zip_path),
        overwrite=True,
        enable_on_install=False,
    )
    assert install_result == {"FINISHED"}, install_result

    discovered = {
        module.__name__: module
        for module in addon_utils.modules(refresh=True)
    }
    assert "BlenderTool" in discovered
    metadata_module = discovered["BlenderTool"]
    assert metadata_module.bl_info["name"] == "BlenderTool"
    assert metadata_module.bl_info["version"] == (0, 15, 0)

    installed_init = Path(metadata_module.__file__).resolve()
    isolated_scripts = Path(os.environ["BLENDER_USER_SCRIPTS"]).resolve()
    assert installed_init.is_relative_to(isolated_scripts)
    assert installed_init.name == "__init__.py"
    assert installed_init.parent.name == "BlenderTool"
    print("INSTALLED_ADDON_PATH", installed_init.parent)

    errors = []
    module = addon_utils.enable(
        "BlenderTool",
        default_set=False,
        persistent=False,
        handle_error=errors.append,
    )
    assert module is not None, errors
    assert not errors, errors
    assert Path(module.__file__).resolve() == installed_init
    assert module.bl_info["version"] == (0, 15, 0)
    assert addon_utils.check("BlenderTool") == (False, True)

    from BlenderTool.export.export_config import BLENDER_TOOL_VERSION
    from BlenderTool.assets.catalog import BUILTIN_ASSET_IDS
    from BlenderTool.assets.registry import get_asset_registry
    from BlenderTool.properties.export_properties import (
        BlenderToolUnrealExportProperties,
    )
    from BlenderTool.properties.lod_properties import BlenderToolLODProperties
    from BlenderTool.properties.tool_properties import BlenderToolProperties
    from BlenderTool.ui.main_panel import (
        BLENDERTOOL_PT_main_panel,
        BLENDERTOOL_PT_lod,
        BLENDERTOOL_PT_unreal_export,
    )
    from BlenderTool.ui.preferences import BLENDERTOOL_AddonPreferences
    from BlenderTool.version import ADDON_VERSION, ADDON_VERSION_STRING

    registered_classes = (
        BlenderToolProperties,
        BlenderToolUnrealExportProperties,
        BlenderToolLODProperties,
        BLENDERTOOL_PT_main_panel,
        BLENDERTOOL_PT_lod,
        BLENDERTOOL_PT_unreal_export,
        BLENDERTOOL_AddonPreferences,
    )

    assert ADDON_VERSION == (0, 15, 0)
    assert ADDON_VERSION_STRING == "0.15.0"
    assert BLENDER_TOOL_VERSION == "0.15.0"
    assert hasattr(bpy.types.Scene, "blender_tool")
    assert BLENDERTOOL_AddonPreferences.bl_rna.properties["language"].default == "ENGLISH"
    assert get_asset_registry().ids() == BUILTIN_ASSET_IDS
    for registered_class in registered_classes:
        assert registered_class.is_registered, registered_class.__name__
    for identifier in REQUIRED_OPERATOR_IDS:
        _assert_operator_registered(identifier)

    from BlenderTool.batch.service import run_batch
    import BlenderTool.batch.service as installed_batch_service
    from BlenderTool.utils.collection_utils import get_generated_objects

    assert Path(installed_batch_service.__file__).resolve().is_relative_to(
        installed_init.parent
    )
    batch_output = Path(os.environ["BLENDERTOOL_ZIP_TEST_ROOT"]) / "installed_batch"
    batch_document = {
        "schema_version": 1,
        "batch_id": "installed_zip_smoke",
        "failure_policy": "atomic",
        "export": {
            "representation": "MERGED",
            "include_collision": True,
            "overwrite_policy": "ERROR",
        },
        "instances": [
            {
                "instance_id": "installed_classic",
                "asset_id": "classic_street_lamp",
                "parameters": {},
                "transform": {
                    "location": [0.0, 0.0, 0.0],
                    "rotation_degrees": [0.0, 0.0, 0.0],
                    "scale": [1.0, 1.0, 1.0],
                },
            },
            {
                "instance_id": "installed_bench_lod",
                "asset_id": "park_bench",
                "variant": "slatted_back",
                "parameters": {},
                "transform": {
                    "location": [2.0, 0.0, 0.0],
                    "rotation_degrees": [0.0, 0.0, 0.0],
                    "scale": [1.0, 1.0, 1.0],
                },
                "lod": {"enabled": True, "levels": [1]},
            },
            {
                "instance_id": "installed_road",
                "asset_id": "road_straight",
                "parameters": {
                    "length": 12.0,
                    "road_markings": True,
                    "sidewalks": True,
                    "curbs": True,
                },
                "transform": {
                    "location": [8.0, 0.0, 0.0],
                    "rotation_degrees": [0.0, 0.0, 0.0],
                    "scale": [1.0, 1.0, 1.0],
                },
            },
            {
                "instance_id": "installed_curve",
                "asset_id": "road_curve",
                "parameters": {
                    "road_markings": True,
                    "sidewalks": True,
                    "curbs": True,
                },
                "transform": {
                    "location": [20.0, 0.0, 0.0],
                    "rotation_degrees": [0.0, 0.0, 0.0],
                    "scale": [1.0, 1.0, 1.0],
                },
            },
            {
                "instance_id": "installed_intersection",
                "asset_id": "road_intersection",
                "parameters": {
                    "road_markings": True,
                    "marking_phase_m": 0.0,
                    "sidewalks": True,
                    "curbs": True,
                },
                "transform": {
                    "location": [45.0, 0.0, 0.0],
                    "rotation_degrees": [0.0, 0.0, 0.0],
                    "scale": [1.0, 1.0, 1.0],
                },
            },
        ],
    }
    batch_result = run_batch(batch_document, batch_output)
    assert batch_result.exit_code == 0, batch_result.report
    assert (
        batch_output / "installed_zip_smoke" / "batch_manifest.json"
    ).is_file()
    assert len(list(batch_result.final_directory.rglob("*.fbx"))) == 6
    assert {
        entry["asset_id"] for entry in batch_result.manifest["instances"]
    }.issuperset({"road_straight", "road_curve", "road_intersection"})
    intersection_entry = next(
        entry
        for entry in batch_result.manifest["instances"]
        if entry["asset_id"] == "road_intersection"
    )
    assert intersection_entry["asset_contract"]["collision"]["ucx_body_count"] == 21
    assert not get_generated_objects()

    installed_phase3_spec = (
        installed_init.parent
        / "examples"
        / "batches"
        / "road_intersection_phase3a.json"
    )
    assert installed_phase3_spec.is_file()
    phase3_document = json.loads(installed_phase3_spec.read_text(encoding="utf-8"))
    # Keep the staging root short enough for Blender's temporary LOD FBX names
    # on Windows while the isolated profile itself remains fully separated.
    phase3_output = Path(os.environ["BLENDERTOOL_ZIP_TEST_ROOT"]) / "p3"
    phase3_result = run_batch(phase3_document, phase3_output)
    assert phase3_result.exit_code == 0, phase3_result.report
    assert phase3_result.final_directory.joinpath("batch_manifest.json").is_file()
    assert len(phase3_result.manifest["instances"]) == 8
    assert len(list(phase3_result.final_directory.rglob("*.fbx"))) == 11
    phase3_intersections = [
        entry
        for entry in phase3_result.manifest["instances"]
        if entry["asset_id"] == "road_intersection"
    ]
    assert len(phase3_intersections) == 2
    assert {
        entry["asset_contract"]["collision"]["ucx_body_count"]
        for entry in phase3_intersections
    } == {9, 21}
    assert all(
        (phase3_result.final_directory / output["path"]).is_file()
        for entry in phase3_result.manifest["instances"]
        for output in entry["outputs"]
    )
    assert not get_generated_objects()

    settings = bpy.context.scene.blender_tool
    settings.lamp_asset_type = "PARK_BENCH"
    settings.asset_variant = "backless"
    assert bpy.ops.blendertool.generate_registered_asset(
        asset_id="park_bench"
    ) == {"FINISHED"}
    from BlenderTool.utils.collection_utils import (
        get_generated_objects,
        remove_generated_objects,
    )

    installed_bench = get_generated_objects("park_bench")
    assert installed_bench
    root = next(obj for obj in installed_bench if obj.type == "EMPTY")
    assert root["blender_tool_asset_variant"] == "backless"
    assert {child["blender_tool_component_role"] for child in root.children}.issuperset(
        {"SEAT_SLATS", "LEFT_SUPPORT", "RIGHT_SUPPORT"}
    )
    remove_generated_objects()

    settings.lamp_asset_type = "PUBLIC_TRASH_CAN"
    settings.asset_variant = "flared_open_top"
    assert bpy.ops.blendertool.generate_registered_asset(
        asset_id="public_trash_can"
    ) == {"FINISHED"}
    installed_trash_can = get_generated_objects("public_trash_can")
    assert installed_trash_can
    root = next(obj for obj in installed_trash_can if obj.type == "EMPTY")
    assert root["blender_tool_asset_variant"] == "flared_open_top"
    component_roles = {
        child["blender_tool_component_role"] for child in root.children
    }
    assert {
        "BODY_SLATS",
        "UPPER_FLARED_SLATS",
        "TOP_RING",
        "INNER_LINER",
    }.issubset(component_roles)
    assert {
        child["blender_tool_material_role"]
        for child in root.children
        if child.type == "MESH"
    } == {"PAINTED_METAL", "METAL_DECORATIVE", "METAL_PRIMARY"}
    settings.lod.enabled = True
    settings.lod.lod1_enabled = True
    settings.lod.lod2_enabled = False
    settings.lod.lod3_enabled = False
    assert bpy.ops.blendertool.generate_lods() == {"FINISHED"}
    from BlenderTool.lod.generation import persistent_lod_roots

    assert [root["blender_tool_lod_index"] for root in persistent_lod_roots(
        "public_trash_can"
    )] == [1]
    assert bpy.ops.blendertool.remove_lods() == {"FINISHED"}
    assert not persistent_lod_roots("public_trash_can")
    remove_generated_objects()

    disable_result = addon_utils.disable(
        "BlenderTool",
        default_set=False,
        handle_error=errors.append,
    )
    assert disable_result is None
    assert not errors, errors
    assert addon_utils.check("BlenderTool") == (False, False)
    assert not hasattr(bpy.types.Scene, "blender_tool")
    assert len(get_asset_registry()) == 0
    for registered_class in registered_classes:
        assert not registered_class.is_registered, registered_class.__name__

    installed_package = installed_init.parent
    isolated_scripts = Path(os.environ["BLENDER_USER_SCRIPTS"]).resolve()
    assert installed_package.is_relative_to(isolated_scripts / "addons")
    shutil.rmtree(installed_package)
    addon_utils.modules(refresh=True)
    assert not installed_package.exists(), installed_package
    assert all(module.__name__ != "BlenderTool" for module in addon_utils.modules(refresh=False))

    print("ZIP_ADDON_DISCOVERY_OK")
    print("ZIP_ADDON_ENABLE_OK")
    print("ZIP_ADDON_OPERATORS_OK", len(REQUIRED_OPERATOR_IDS))
    print("ZIP_INSTALLED_BATCH_OK")
    print("ZIP_INSTALLED_ROAD_INTERSECTION_BATCH_EXPORT_OK")
    print("ZIP_ADDON_DISABLE_OK")
    print("ZIP_ADDON_REMOVE_OK")
    print("BLENDERTOOL_ZIP_BLENDER_TEST_OK")


if __name__ == "__main__":
    main()
