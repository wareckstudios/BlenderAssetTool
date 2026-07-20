"""Headless success, determinism, replace and rollback coverage for batches."""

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
from BlenderTool.assets.naming import GENERATED_COLLECTION_NAME  # noqa: E402
from BlenderTool.assets.registry import get_asset_registry  # noqa: E402
from BlenderTool.batch.reporting import file_sha256  # noqa: E402
from BlenderTool.batch.service import run_batch  # noqa: E402
from BlenderTool.generators.base_generator import BaseGenerator  # noqa: E402
from BlenderTool.utils.collection_utils import get_generated_objects  # noqa: E402
from BlenderTool.utils.localization import ENGLISH, GERMAN  # noqa: E402
from BlenderTool.ui.preferences import apply_language  # noqa: E402


def _instance(instance_id, asset_id, *, variant=None, lod=False, location=(0, 0, 0)):
    value = {
        "instance_id": instance_id,
        "asset_id": asset_id,
        "parameters": {},
        "transform": {
            "location": list(location),
            "rotation_degrees": [0.0, 0.0, 15.0 if location != (0, 0, 0) else 0.0],
            "scale": [1.0, 1.0, 1.0],
        },
    }
    if variant is not None:
        value["variant"] = variant
    if lod:
        value["lod"] = {"enabled": True, "profile": "balanced", "levels": [1]}
    return value


def _document(*instances, batch_id="workflow_batch", overwrite="ERROR"):
    return {
        "schema_version": 1,
        "batch_id": batch_id,
        "failure_policy": "atomic",
        "defaults": {"preset": "GROUNDED_STYLIZED", "lod": {"enabled": False}},
        "export": {
            "representation": "MERGED",
            "include_collision": True,
            "overwrite_policy": overwrite,
        },
        "instances": list(instances),
    }


def _data_state():
    return {
        "scenes": tuple(sorted(item.as_pointer() for item in bpy.data.scenes)),
        "collections": tuple(sorted(item.as_pointer() for item in bpy.data.collections)),
        "objects": tuple(sorted(item.as_pointer() for item in bpy.data.objects)),
        "meshes": tuple(sorted(item.as_pointer() for item in bpy.data.meshes)),
        "materials": tuple(sorted(item.as_pointer() for item in bpy.data.materials)),
        "images": tuple(sorted(item.as_pointer() for item in bpy.data.images)),
        "curves": tuple(sorted(item.as_pointer() for item in bpy.data.curves)),
        "active_scene": bpy.context.scene.as_pointer(),
        "active_object": (
            bpy.context.view_layer.objects.active.as_pointer()
            if bpy.context.view_layer.objects.active is not None
            else None
        ),
        "selected": tuple(sorted(obj.as_pointer() for obj in bpy.context.selected_objects)),
    }


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _deterministic_files(root):
    base = Path(root)
    return {
        path.relative_to(base).as_posix(): path.read_bytes()
        for path in base.rglob("*")
        if path.is_file() and path.name != "batch_report.json"
    }


def _assert_output(result, document):
    assert result.exit_code == 0, result.report
    batch_root = result.final_directory
    manifest_path = batch_root / "batch_manifest.json"
    report_path = batch_root / "batch_report.json"
    assert manifest_path.is_file() and report_path.is_file()
    manifest = _read(manifest_path)
    assert manifest["batch_id"] == document["batch_id"]
    assert manifest["input_sha256"] == result.plan.input_sha256
    assert len(manifest["instances"]) == len(document["instances"])
    assert str(batch_root.resolve()) not in manifest_path.read_text(encoding="utf-8")
    for entry in manifest["instances"]:
        assert entry["collision_generated"] is True
        for output in entry["outputs"]:
            path = batch_root / output["path"]
            assert path.is_file() and path.stat().st_size == output["size_bytes"]
            assert file_sha256(path) == output["sha256"]
    lod_entry = next(
        entry for entry in manifest["instances"] if entry["instance_id"] == "bench_lod"
    )
    assert lod_entry["lod_levels"] == [1]
    instance_manifest = _read(batch_root / "assets" / "bench_lod" / "bench_lod.json")
    assert instance_manifest["collision"]["lod0_only"] is True
    assert instance_manifest["lod"]["levels"][0]["index"] == 1
    assert all(
        not state["collision"]
        for level in instance_manifest["lod_object_states"]
        for state in level["objects"]
    )
    assert all(path.stat().st_size > 10_000 for path in batch_root.rglob("*.fbx"))
    return manifest


def _roundtrip_normalized_fbx(path):
    selected_before = list(bpy.context.selected_objects)
    active_before = bpy.context.view_layer.objects.active
    before_objects = {obj.as_pointer() for obj in bpy.data.objects}
    before_meshes = {mesh.as_pointer() for mesh in bpy.data.meshes}
    before_materials = {material.as_pointer() for material in bpy.data.materials}
    result = bpy.ops.import_scene.fbx(filepath=str(path))
    assert result == {"FINISHED"}, result
    imported = [
        obj for obj in bpy.data.objects if obj.as_pointer() not in before_objects
    ]
    assert any(obj.type == "MESH" for obj in imported)
    for obj in imported:
        bpy.data.objects.remove(obj, do_unlink=True)
    for mesh in list(bpy.data.meshes):
        if mesh.as_pointer() not in before_meshes and mesh.users == 0:
            bpy.data.meshes.remove(mesh)
    for material in list(bpy.data.materials):
        if material.as_pointer() not in before_materials and material.users == 0:
            bpy.data.materials.remove(material)
    for obj in list(bpy.context.selected_objects):
        obj.select_set(False)
    for obj in selected_before:
        if bpy.data.objects.get(obj.name) is obj:
            obj.select_set(True)
    bpy.context.view_layer.objects.active = active_before


class _FailingBatchGenerator(BaseGenerator):
    generator_id = "batch_test_failure"

    def build_asset(self, _context):
        raise RuntimeError("Deliberate test-double generation failure.")


def _register_failing_asset():
    registry = get_asset_registry()
    source = registry.get("classic_street_lamp")
    definition = replace(
        source,
        asset_id=_FailingBatchGenerator.generator_id,
        display_name="Batch Test Failure",
        generator_factory=_FailingBatchGenerator,
        ui=replace(source.ui, selection_identifier="BATCH_TEST_FAILURE"),
        export_behavior=replace(
            source.export_behavior,
            asset_name="SM_BatchTestFailure",
            folder_name="BatchTestFailure",
            file_stem="SM_BatchTestFailure",
        ),
        capabilities=frozenset(source.capabilities - {"lod"}),
    )
    registry.register(definition)


def main():
    BlenderTool.register()
    try:
        original_scene = bpy.context.scene
        marker_collection = bpy.data.collections.get(GENERATED_COLLECTION_NAME)
        if marker_collection is None:
            marker_collection = bpy.data.collections.new(GENERATED_COLLECTION_NAME)
            original_scene.collection.children.link(marker_collection)
        marker = bpy.data.objects.new("workflow_preexisting_marker", None)
        marker_collection.objects.link(marker)
        protected_material = bpy.data.materials.new(
            "BT_MAT_ClassicStreetLamp_MetalPrimary"
        )
        protected_material.diffuse_color = (0.12, 0.23, 0.34, 1.0)
        protected_color = tuple(protected_material.diffuse_color)
        cube = bpy.data.objects.get("Cube")
        if cube is not None:
            cube.select_set(True)
            bpy.context.view_layer.objects.active = cube
        state_before = _data_state()
        protected_pointer = protected_material.as_pointer()
        collection_pointer = marker_collection.as_pointer()
        marker_pointer = marker.as_pointer()

        document = _document(
            _instance("classic_main", "classic_street_lamp"),
            _instance(
                "bad_lamp_main",
                "bad_street_lamp",
                location=(6.0, 0.0, 0.0),
            ),
            _instance(
                "rich_lamp_main",
                "rich_street_lamp",
                location=(-6.0, 0.0, 0.0),
            ),
            _instance(
                "bench_lod",
                "park_bench",
                variant="slatted_back",
                lod=True,
                location=(3.0, 0.0, 0.0),
            ),
            _instance(
                "trash_main",
                "public_trash_can",
                variant="flared_open_top",
                location=(-3.0, 0.0, 0.0),
            ),
        )
        with tempfile.TemporaryDirectory(prefix="blendertool_batch_workflow_") as raw:
            root = Path(raw)
            outside_file = root / "preexisting.txt"
            outside_file.write_text("unchanged", encoding="utf-8")

            first = run_batch(document, root / "first")
            first_manifest = _assert_output(first, document)
            assert _data_state() == state_before
            assert bpy.data.materials.get(protected_material.name).as_pointer() == protected_pointer
            assert tuple(protected_material.diffuse_color) == protected_color
            assert bpy.data.collections.get(GENERATED_COLLECTION_NAME).as_pointer() == collection_pointer
            assert bpy.data.objects.get("workflow_preexisting_marker").as_pointer() == marker_pointer
            assert outside_file.read_text(encoding="utf-8") == "unchanged"
            assert not get_generated_objects()

            apply_language(GERMAN)
            second = run_batch(document, root / "second")
            _assert_output(second, document)
            apply_language(ENGLISH)
            assert _deterministic_files(first.final_directory) == _deterministic_files(
                second.final_directory
            )
            assert first_manifest == second.manifest
            assert _data_state() == state_before

            _roundtrip_normalized_fbx(
                first.final_directory
                / "assets"
                / "classic_main"
                / "classic_main.fbx"
            )
            assert _data_state() == state_before

            component_document = _document(
                _instance("component_asset", "classic_street_lamp"),
                batch_id="component_batch",
            )
            component_document["export"]["representation"] = "COMPONENTS"
            component_document["export"]["include_collision"] = False
            component_result = run_batch(component_document, root / "components")
            assert component_result.exit_code == 0, component_result.report
            component_manifest = _read(
                component_result.final_directory
                / "assets"
                / "component_asset"
                / "component_asset.json"
            )
            assert component_manifest["export"]["merge_components"] is False
            assert component_manifest["collision"]["generated"] is False
            assert len(component_manifest["object_states"]) > 1
            assert _data_state() == state_before

            replace_document = deepcopy(document)
            replace_document["export"]["overwrite_policy"] = "REPLACE"
            sentinel = first.final_directory / "old_release_sentinel.txt"
            sentinel.write_text("old", encoding="utf-8")
            replaced = run_batch(replace_document, root / "first")
            assert replaced.exit_code == 0, replaced.report
            assert not sentinel.exists()
            assert not list((root / "first").glob(".*.backup-*"))
            assert not list((root / "first").glob(".*.staging-*"))
            assert _data_state() == state_before

            _register_failing_asset()
            rollback_document = _document(
                _instance("first_success", "classic_street_lamp"),
                _instance("forced_failure", "batch_test_failure"),
                _instance(
                    "never_started",
                    "public_trash_can",
                    variant="flared_open_top",
                ),
                batch_id="rollback_batch",
            )
            failure = run_batch(rollback_document, root / "rollback")
            assert failure.exit_code == 3, failure.report
            assert [entry["state"] for entry in failure.report["instances"]] == [
                "ROLLED_BACK",
                "FAILED",
                "SKIPPED",
            ]
            assert failure.report["instances"][1]["errors"][0]["code"] == (
                "INSTANCE_EXECUTION_FAILED"
            )
            assert not (root / "rollback" / "rollback_batch").exists()
            assert not list((root / "rollback").glob(".*.staging-*"))
            assert not list((root / "rollback").glob(".*.backup-*"))
            assert outside_file.read_text(encoding="utf-8") == "unchanged"
            assert _data_state() == state_before
            assert not get_generated_objects()

        print("BATCH_MULTI_ASSET_EXPORT_OK")
        print("BATCH_LOD_COLLISION_SEPARATION_OK")
        print("BATCH_DETERMINISM_LANGUAGE_INDEPENDENCE_OK")
        print("BATCH_REPLACE_TRANSACTION_OK")
        print("BATCH_COMPONENT_REPRESENTATION_OK")
        print("BATCH_RUNTIME_ROLLBACK_OK")
        print("BATCH_BLENDER_DATA_ISOLATION_OK")
        print("BLENDERTOOL_BATCH_WORKFLOW_TEST_OK")
    finally:
        apply_language(ENGLISH)
        BlenderTool.unregister()


if __name__ == "__main__":
    main()
