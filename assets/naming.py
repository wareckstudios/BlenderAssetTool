"""Stable Blender, Unreal and file naming helpers for managed assets."""

import re


GENERATED_COLLECTION_NAME = "BlenderTool_Generated"
ASSET_COLLECTION_PREFIX = "BT_ASSET_"
INSTANCE_COLLECTION_PREFIX = "BT_INSTANCE_"
TEMP_COLLECTION_PREFIX = "__BlenderTool_ExportTemp_"
_BLENDER_SUFFIX = re.compile(r"\.\d{3}$")
_NON_ROLE_CHARACTER = re.compile(r"[^A-Za-z0-9]+")


def canonical_name(name):
    """Remove only Blender's numeric collision suffix from a datablock name."""
    return _BLENDER_SUFFIX.sub("", str(name))


def asset_collection_name(asset_id):
    return f"{ASSET_COLLECTION_PREFIX}{str(asset_id).upper()}"


def instance_collection_name(asset_id, instance_id):
    compact_id = str(instance_id).replace("-", "")[:12]
    return f"{INSTANCE_COLLECTION_PREFIX}{str(asset_id).upper()}_{compact_id}"


def export_filenames(export_behavior):
    return (
        f"{export_behavior.file_stem}.fbx",
        f"{export_behavior.file_stem}.json",
    )


def component_role_from_name(name):
    """Derive a stable role from a canonical component name, never ownership."""
    value = canonical_name(name)
    if value.startswith("SM_"):
        value = value[3:]
    parts = value.split("_", 1)
    role_source = parts[1] if len(parts) == 2 else parts[0]
    role = _NON_ROLE_CHARACTER.sub("_", role_source).strip("_").upper()
    return role or "COMPONENT"


def canonicalize_hierarchy_names(root):
    """Restore stable names after transactional replacement where possible."""
    objects = [root, *list(getattr(root, "children", ()))]
    for obj in objects:
        target = obj.get("blender_tool_canonical_name") or canonical_name(obj.name)
        obj.name = target
        data = getattr(obj, "data", None)
        if data is not None and getattr(obj, "type", None) == "MESH":
            data.name = f"{target}_Mesh"
