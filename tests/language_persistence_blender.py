"""Blender-side worker for the two-session language persistence test."""

import os
from pathlib import Path
import sys

import addon_utils
import bpy


def _arguments():
    values = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    if len(values) != 2 or values[0] not in {"WRITE", "READ"}:
        raise RuntimeError("Expected WRITE/READ and one ZIP path after '--'.")
    return values[0], Path(values[1]).resolve()


def _write_preference(zip_path):
    assert zip_path.is_file()
    assert bpy.ops.preferences.addon_install(
        filepath=str(zip_path),
        overwrite=True,
        enable_on_install=False,
    ) == {"FINISHED"}
    errors = []
    module = addon_utils.enable(
        "BlenderTool",
        default_set=True,
        persistent=True,
        handle_error=errors.append,
    )
    assert module is not None, errors
    assert not errors, errors
    addon = bpy.context.preferences.addons.get("BlenderTool")
    assert addon is not None
    preferences = addon.preferences
    assert preferences.language == "ENGLISH"
    preferences.language = "GERMAN"
    assert preferences.language == "GERMAN"
    assert bpy.types.BLENDERTOOL_PT_lamp_generator.bl_label == "Asset-Generator"
    bpy.ops.wm.save_userpref()
    config = Path(os.environ["BLENDER_USER_CONFIG"])
    assert any(config.rglob("userpref.blend"))
    print("LANGUAGE_PREFERENCE_WRITTEN_GERMAN")


def _read_preference(_zip_path):
    assert addon_utils.check("BlenderTool") == (True, True)
    addon = bpy.context.preferences.addons.get("BlenderTool")
    assert addon is not None
    preferences = addon.preferences
    assert preferences.language == "GERMAN"
    assert bpy.types.BLENDERTOOL_PT_lamp_generator.bl_label == "Asset-Generator"
    assert (
        bpy.context.scene.blender_tool.bl_rna.properties["lamp_asset_type"].name
        == "Asset-Typ"
    )
    preferences.language = "ENGLISH"
    assert bpy.types.BLENDERTOOL_PT_lamp_generator.bl_label == "Asset Generator"
    print("LANGUAGE_PREFERENCE_RESTORED_GERMAN")
    print("LANGUAGE_PREFERENCE_LIVE_CALLBACK_OK")


def main():
    mode, zip_path = _arguments()
    if mode == "WRITE":
        _write_preference(zip_path)
    else:
        _read_preference(zip_path)


if __name__ == "__main__":
    main()
