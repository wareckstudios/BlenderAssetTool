"""File-system staging and Blender-data isolation for atomic batch runs."""

from contextlib import contextmanager
import os
from pathlib import Path
import shutil
import tempfile
import uuid

import bpy

from ..assets.naming import GENERATED_COLLECTION_NAME
from .model import OVERWRITE_ERROR, OVERWRITE_REPLACE, BatchExecutionError


_DATABLOCK_COLLECTIONS = (
    "objects",
    "collections",
    "meshes",
    "curves",
    "materials",
    "images",
    "cameras",
    "lights",
    "textures",
    "node_groups",
    "scenes",
)


def _pointers(collection):
    return {item.as_pointer() for item in collection}


class BlenderDataTransaction:
    """Own a temporary scene and remove only data created during this run."""

    def __init__(self, batch_id):
        self.batch_id = batch_id
        self._before = {}
        self._held_material_names = []
        self._held_object_names = []
        self._held_collection_name = None
        self._selected_before = []
        self._window = None
        self._window_scene_before = None
        self._held_scene_name = None
        self._token = None
        self.scene = None

    def __enter__(self):
        self._before = {
            name: _pointers(getattr(bpy.data, name))
            for name in _DATABLOCK_COLLECTIONS
        }
        token = uuid.uuid4().hex
        self._token = token
        self._selected_before = list(bpy.context.selected_objects)
        for obj in self._selected_before:
            obj.select_set(False)
        generated_collection = bpy.data.collections.get(GENERATED_COLLECTION_NAME)
        if generated_collection is not None:
            self._held_collection_name = (generated_collection, generated_collection.name)
            generated_collection.name = f"__BT_BATCH_COLLECTION_HOLD_{token}"
        for index, material in enumerate(list(bpy.data.materials)):
            if material.name.startswith("BT_MAT_"):
                original = material.name
                material.name = f"__BT_BATCH_HOLD_{token}_{index:04d}"
                self._held_material_names.append((material, original))
        scene_name = f"__BT_BATCH_{self.batch_id}"
        existing_scene = bpy.data.scenes.get(scene_name)
        if existing_scene is not None:
            self._held_scene_name = (existing_scene, existing_scene.name)
            existing_scene.name = f"__BT_BATCH_SCENE_HOLD_{token}"
        self.scene = bpy.data.scenes.new(scene_name)
        self._window = getattr(bpy.context, "window", None)
        if self._window is not None:
            self._window_scene_before = self._window.scene
            self._window.scene = self.scene
        return self

    def assign_object_name(self, obj, desired_name):
        """Reserve a deterministic name without permanently renaming user data."""
        conflict = bpy.data.objects.get(desired_name)
        if conflict is not None and conflict is not obj:
            original = conflict.name
            conflict.name = (
                f"__BT_BATCH_OBJECT_HOLD_{self._token}_"
                f"{len(self._held_object_names):04d}"
            )
            self._held_object_names.append((conflict, original))
        obj.name = desired_name
        if obj.name != desired_name:
            raise BatchExecutionError(
                "OBJECT_NAME_COLLISION",
                f"Could not reserve deterministic object name '{desired_name}'.",
                phase="GENERATION",
            )

    @contextmanager
    def context(self):
        view_layer = self.scene.view_layers[0]
        override = {"scene": self.scene, "view_layer": view_layer}
        if self._window is not None:
            override["window"] = self._window
        with bpy.context.temp_override(**override):
            yield bpy.context

    def _remove_new(self, name):
        collection = getattr(bpy.data, name)
        before = self._before.get(name, set())
        for item in list(collection):
            try:
                is_new = item.as_pointer() not in before
            except ReferenceError:
                continue
            if not is_new:
                continue
            try:
                if name == "objects":
                    collection.remove(item, do_unlink=True)
                else:
                    collection.remove(item)
            except (ReferenceError, RuntimeError):
                if name != "objects":
                    try:
                        collection.remove(item, do_unlink=True)
                    except (ReferenceError, RuntimeError, TypeError):
                        pass

    def cleanup(self):
        # Objects are unlinked first; remaining generated datablocks can then be
        # removed without touching pre-existing users or running global orphan cleanup.
        if self._window is not None and self._window_scene_before is not None:
            self._window.scene = self._window_scene_before
        for name in (
            "objects",
            "scenes",
            "collections",
            "meshes",
            "curves",
            "materials",
            "images",
            "cameras",
            "lights",
            "textures",
            "node_groups",
        ):
            self._remove_new(name)
        for obj, original in self._held_object_names:
            try:
                if bpy.data.objects.get(obj.name) is obj:
                    obj.name = original
            except ReferenceError:
                pass
        self._held_object_names.clear()
        if self._held_collection_name is not None:
            collection, original = self._held_collection_name
            try:
                if bpy.data.collections.get(collection.name) is collection:
                    collection.name = original
            except ReferenceError:
                pass
            self._held_collection_name = None
        if self._held_scene_name is not None:
            scene, original = self._held_scene_name
            try:
                if bpy.data.scenes.get(scene.name) is scene:
                    scene.name = original
            except ReferenceError:
                pass
            self._held_scene_name = None
        for material, original in self._held_material_names:
            try:
                if bpy.data.materials.get(material.name) is material:
                    material.name = original
            except ReferenceError:
                pass
        self._held_material_names.clear()
        for obj in self._selected_before:
            try:
                if bpy.data.objects.get(obj.name) is obj:
                    obj.select_set(True)
            except ReferenceError:
                pass
        self._selected_before.clear()

    def __exit__(self, _exc_type, _exc, _traceback):
        self.cleanup()
        return False


class FileStageTransaction:
    """Stage on the destination filesystem and commit with backup restoration."""

    def __init__(self, plan):
        self.plan = plan
        self.stage_root = None
        self.stage_directory = None
        self.backup_directory = None
        self.committed = False

    def __enter__(self):
        self.plan.output_root.mkdir(parents=True, exist_ok=True)
        self.stage_root = Path(
            tempfile.mkdtemp(
                prefix=f".{self.plan.batch_id}.staging-",
                dir=self.plan.output_root,
            )
        )
        self.stage_directory = self.stage_root / self.plan.batch_id
        self.stage_directory.mkdir()
        return self

    def commit(self):
        final = self.plan.final_directory
        policy = self.plan.export.overwrite_policy
        if final.exists() and policy == OVERWRITE_ERROR:
            raise BatchExecutionError(
                "OUTPUT_RACE_COLLISION",
                f"Batch output appeared after prevalidation: {final}",
                phase="COMMIT",
            )
        if final.exists() and policy == OVERWRITE_REPLACE:
            self.backup_directory = final.with_name(
                f".{final.name}.backup-{uuid.uuid4().hex}"
            )
            os.replace(final, self.backup_directory)
        new_committed = False
        try:
            os.replace(self.stage_directory, final)
            new_committed = True
            if self.backup_directory is not None:
                shutil.rmtree(self.backup_directory)
                self.backup_directory = None
            self.committed = True
            return final
        except Exception as exc:
            if new_committed and final.exists():
                os.replace(final, self.stage_directory)
            if self.backup_directory is not None and self.backup_directory.exists():
                os.replace(self.backup_directory, final)
                self.backup_directory = None
            raise BatchExecutionError(
                "COMMIT_FAILED",
                f"Atomic batch commit failed: {exc}",
                phase="COMMIT",
            ) from exc

    def rollback(self):
        if self.backup_directory is not None and self.backup_directory.exists():
            final = self.plan.final_directory
            if not final.exists():
                os.replace(self.backup_directory, final)
            self.backup_directory = None
        if self.stage_root is not None and self.stage_root.exists():
            shutil.rmtree(self.stage_root)

    def __exit__(self, exc_type, _exc, _traceback):
        if self.stage_root is not None and self.stage_root.exists():
            shutil.rmtree(self.stage_root)
        if exc_type is not None and not self.committed:
            self.rollback()
        return False
