"""Helpers for the BlenderTool generated-assets collection."""

import bpy


GENERATED_COLLECTION_NAME = "BlenderTool_Generated"
GENERATED_OBJECT_TAG = "blender_tool_generated"
GENERATED_GENERATOR_TAG = "blender_tool_generator"


def _collection_in_tree(root_collection, target_collection):
    if root_collection == target_collection:
        return True
    return any(
        _collection_in_tree(child, target_collection)
        for child in root_collection.children
    )


def get_or_create_generated_collection(scene):
    """Return the shared generated collection and link it to the scene."""
    if scene is None:
        raise ValueError("A scene is required to access generated assets.")

    collection = bpy.data.collections.get(GENERATED_COLLECTION_NAME)
    if collection is None:
        collection = bpy.data.collections.new(GENERATED_COLLECTION_NAME)

    if not _collection_in_tree(scene.collection, collection):
        scene.collection.children.link(collection)

    return collection


def get_generated_objects(generator_id=None):
    """Return managed objects, optionally restricted to one generator."""
    collection = bpy.data.collections.get(GENERATED_COLLECTION_NAME)
    if collection is None:
        return []

    objects = []
    for obj in collection.objects:
        if not bool(obj.get(GENERATED_OBJECT_TAG, False)):
            continue
        if generator_id is not None and obj.get(GENERATED_GENERATOR_TAG) != generator_id:
            continue
        objects.append(obj)
    return objects


def remove_objects(objects):
    """Remove object datablocks and unused mesh data safely."""
    removable = [
        obj for obj in objects if bpy.data.objects.get(obj.name) is obj
    ]
    removable.sort(key=lambda obj: obj.data is None)

    removed_count = 0
    for obj in removable:
        object_data = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        removed_count += 1
        if isinstance(object_data, bpy.types.Mesh) and object_data.users == 0:
            bpy.data.meshes.remove(object_data)
    return removed_count


def remove_generated_objects(generator_id=None):
    """Remove all managed objects or only those of one generator."""
    return remove_objects(get_generated_objects(generator_id))
