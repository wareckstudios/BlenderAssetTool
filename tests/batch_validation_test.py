"""Headless coverage for pure BlenderTool batch planning and validation."""

from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
import sys
import tempfile


sys.dont_write_bytecode = True
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT.parent))

import bpy  # noqa: E402

import BlenderTool  # noqa: E402
from BlenderTool.assets.registry import get_asset_registry  # noqa: E402
from BlenderTool.batch.service import validate_batch  # noqa: E402


def _instance(instance_id="classic_one", asset_id="classic_street_lamp"):
    return {
        "instance_id": instance_id,
        "asset_id": asset_id,
        "parameters": {},
        "transform": {
            "location": [0.0, 0.0, 0.0],
            "rotation_degrees": [0.0, 0.0, 0.0],
            "scale": [1.0, 1.0, 1.0],
        },
    }


def _document(*instances, overwrite="ERROR"):
    return {
        "schema_version": 1,
        "batch_id": "validation_batch",
        "failure_policy": "atomic",
        "export": {
            "representation": "MERGED",
            "include_collision": True,
            "overwrite_policy": overwrite,
        },
        "instances": list(instances or (_instance(),)),
    }


def _codes(result):
    return {error["code"] for error in result.report["global_errors"]}


def _expect(document, output_root, code):
    result = validate_batch(document, output_root)
    assert result.exit_code == 2, result.report
    assert code in _codes(result), (code, result.report)
    return result


def _data_state():
    return {
        "scenes": tuple(item.as_pointer() for item in bpy.data.scenes),
        "collections": tuple(item.as_pointer() for item in bpy.data.collections),
        "objects": tuple(item.as_pointer() for item in bpy.data.objects),
        "meshes": tuple(item.as_pointer() for item in bpy.data.meshes),
        "materials": tuple(item.as_pointer() for item in bpy.data.materials),
        "active_scene": bpy.context.scene.as_pointer(),
        "selected": tuple(sorted(obj.as_pointer() for obj in bpy.context.selected_objects)),
    }


def _register_capability_test_assets():
    registry = get_asset_registry()
    source = registry.get("classic_street_lamp")
    no_batch = replace(
        source,
        asset_id="validation_no_batch",
        display_name="Validation No Batch",
        ui=replace(source.ui, selection_identifier="VALIDATION_NO_BATCH"),
        capabilities=frozenset(source.capabilities - {"batch_generation"}),
    )
    no_lod = replace(
        source,
        asset_id="validation_no_lod",
        display_name="Validation No LOD",
        ui=replace(source.ui, selection_identifier="VALIDATION_NO_LOD"),
        capabilities=frozenset(source.capabilities - {"lod"}),
    )
    registry.register(no_batch)
    registry.register(no_lod)


def main():
    BlenderTool.register()
    try:
        _register_capability_test_assets()
        with tempfile.TemporaryDirectory(prefix="blendertool_batch_validation_") as raw:
            root = Path(raw)
            output = root / "output"
            before = _data_state()

            minimal = _document()
            result = validate_batch(minimal, output)
            assert result.exit_code == 0, result.report
            assert result.plan.instances[0].parameters["total_height"] == 5.8
            assert result.report["overall_status"] == "VALID"
            assert not output.exists()
            assert _data_state() == before

            full = json.loads(
                (PROJECT_ROOT / "examples" / "batches" / "build_week_demo.json").read_text(
                    encoding="utf-8"
                )
            )
            result = validate_batch(full, output)
            assert result.exit_code == 0, result.report
            assert len(result.plan.instances) == 6
            assert result.plan.instances[4].lod.levels == (1,)
            assert not output.exists()
            assert _data_state() == before

            road = _instance("road_grid", "road_straight")
            road["parameters"] = {
                "length": 13.1,
                "road_markings": True,
                "sidewalks": False,
                "curbs": True,
            }
            result = validate_batch(_document(road), output)
            assert result.exit_code == 0, result.report
            canonical = result.plan.instances[0].parameters
            assert canonical["length"] == 14.0
            assert canonical["sidewalks"] is False
            assert canonical["curbs"] is False
            assert not output.exists()
            assert _data_state() == before

            document = deepcopy(minimal)
            document["schema_version"] = 99
            _expect(document, output, "SCHEMA_VERSION_UNSUPPORTED")
            document = deepcopy(minimal)
            del document["batch_id"]
            _expect(document, output, "REQUIRED_FIELD_MISSING")
            document = deepcopy(minimal)
            document["instances"] = "not-an-array"
            _expect(document, output, "INSTANCES_TYPE_INVALID")
            document = deepcopy(minimal)
            document["instances"] = []
            _expect(document, output, "INSTANCES_EMPTY")

            document = _document(_instance("same"), _instance("same"))
            _expect(document, output, "INSTANCE_ID_DUPLICATE")
            document = _document(_instance("Same"), _instance("same"))
            _expect(document, output, "INSTANCE_ID_DUPLICATE")
            _expect(_document(_instance("../escape")), output, "ID_UNSAFE")
            _expect(_document(_instance("folder/asset")), output, "ID_UNSAFE")
            _expect(_document(_instance("CON")), output, "ID_RESERVED")

            _expect(
                _document(_instance(asset_id="missing_asset")),
                output,
                "ASSET_UNKNOWN",
            )
            _expect(
                _document(_instance(asset_id="validation_no_batch")),
                output,
                "BATCH_CAPABILITY_MISSING",
            )
            no_lod_instance = _instance(asset_id="validation_no_lod")
            no_lod_instance["lod"] = {"enabled": True}
            _expect(_document(no_lod_instance), output, "LOD_CAPABILITY_MISSING")

            document = deepcopy(minimal)
            document["instances"][0]["variant"] = "missing_variant"
            _expect(document, output, "VARIANT_INVALID")
            document = deepcopy(minimal)
            document["instances"][0]["preset"] = "MISSING_PRESET"
            _expect(document, output, "PRESET_INVALID")
            document = deepcopy(minimal)
            document["instances"][0]["parameters"] = {"typo_height": 5.0}
            _expect(document, output, "PARAMETER_UNKNOWN")
            document = deepcopy(minimal)
            document["instances"][0]["parameters"] = {"pole_sides": 12.5}
            _expect(document, output, "PARAMETER_TYPE_INVALID")
            document = deepcopy(minimal)
            document["instances"][0]["parameters"] = {"total_height": 50.0}
            _expect(document, output, "PARAMETER_VALUE_INVALID")
            document = deepcopy(minimal)
            document["instances"][0]["parameters"] = {"head_overhang": 0.35}
            _expect(document, output, "PARAMETER_VALUE_INVALID")
            document = deepcopy(minimal)
            document["instances"][0]["transform"]["scale"] = [1.0, 0.0, 1.0]
            _expect(document, output, "TRANSFORM_INVALID")
            document = deepcopy(minimal)
            document["instances"][0]["lod"] = {
                "enabled": True,
                "profile": "missing",
            }
            _expect(document, output, "LOD_PROFILE_INVALID")

            document = deepcopy(minimal)
            document["export"]["representation"] = "COMPONENTS"
            _expect(document, output, "EXPORT_COLLISION_REQUIRES_MERGED")

            existing = output / minimal["batch_id"]
            existing.mkdir(parents=True)
            (existing / "sentinel.txt").write_text("preserve", encoding="utf-8")
            _expect(minimal, output, "OUTPUT_EXISTS")
            replace_document = _document(overwrite="REPLACE")
            assert validate_batch(replace_document, output).exit_code == 0
            assert (existing / "sentinel.txt").read_text(encoding="utf-8") == "preserve"
            assert _data_state() == before

        print("BATCH_FORMAT_VALIDATION_OK")
        print("BATCH_NAMING_COLLISION_VALIDATION_OK")
        print("BATCH_PARAMETER_CAPABILITY_VALIDATION_OK")
        print("BATCH_PREVALIDATION_SCENE_FREE_OK")
        print("BLENDERTOOL_BATCH_VALIDATION_TEST_OK")
    finally:
        BlenderTool.unregister()


if __name__ == "__main__":
    main()
