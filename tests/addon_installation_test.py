"""Exercise Blender's real add-on metadata discovery and enable/disable path.

Run from the project root with:
    blender --background --factory-startup --python tests/addon_installation_test.py
"""

from pathlib import Path
import shutil
import sys
import tempfile


sys.dont_write_bytecode = True
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT.parent))

import addon_utils  # noqa: E402
import bpy  # noqa: E402


def _test_metadata_discovery():
    """Use addon_utils.modules_refresh and its AST-literal bl_info parser."""
    with tempfile.TemporaryDirectory(prefix="blendertool_addon_discovery_") as name:
        addon_root = Path(name)
        package_root = addon_root / "BlenderTool"
        package_root.mkdir()
        shutil.copy2(PROJECT_ROOT / "__init__.py", package_root / "__init__.py")

        original_paths = addon_utils._paths_with_extension_repos
        module_cache = {}
        try:
            addon_utils._paths_with_extension_repos = lambda: [(str(addon_root), "")]
            discovered_modules = tuple(
                addon_utils.modules(module_cache=module_cache, refresh=True)
            )
        finally:
            addon_utils._paths_with_extension_repos = original_paths

        assert "BlenderTool" in module_cache
        metadata_module = module_cache["BlenderTool"]
        assert metadata_module in discovered_modules
        assert metadata_module.bl_info["name"] == "BlenderTool"
        assert metadata_module.bl_info["version"] == (0, 15, 0)
        assert metadata_module.bl_info["blender"] == (4, 5, 1)
        assert Path(metadata_module.__file__).resolve() == (
            package_root / "__init__.py"
        ).resolve()


def _test_enable_disable():
    """Load and register the complete package through addon_utils.enable."""
    errors = []
    module = addon_utils.enable(
        "BlenderTool",
        default_set=False,
        persistent=False,
        handle_error=errors.append,
    )
    assert module is not None, errors
    assert not errors, errors
    assert module.bl_info["version"] == (0, 15, 0)
    assert addon_utils.check("BlenderTool") == (False, True)
    assert hasattr(bpy.types.Scene, "blender_tool")
    from BlenderTool.assets.catalog import BUILTIN_ASSET_IDS
    from BlenderTool.assets.registry import get_asset_registry
    from BlenderTool.ui.preferences import BLENDERTOOL_AddonPreferences

    assert BLENDERTOOL_AddonPreferences.is_registered

    assert get_asset_registry().ids() == BUILTIN_ASSET_IDS

    result = addon_utils.disable(
        "BlenderTool",
        default_set=False,
        handle_error=errors.append,
    )
    assert result is None
    assert not errors, errors
    assert addon_utils.check("BlenderTool") == (False, False)
    assert not hasattr(bpy.types.Scene, "blender_tool")
    assert not BLENDERTOOL_AddonPreferences.is_registered
    assert len(get_asset_registry()) == 0

    module = addon_utils.enable(
        "BlenderTool",
        default_set=False,
        persistent=False,
        handle_error=errors.append,
    )
    assert module is not None, errors
    assert not errors, errors
    assert hasattr(bpy.types.Scene, "blender_tool")
    assert BLENDERTOOL_AddonPreferences.is_registered
    assert BLENDERTOOL_AddonPreferences.bl_rna.properties["language"].default == "ENGLISH"

    result = addon_utils.disable(
        "BlenderTool",
        default_set=False,
        handle_error=errors.append,
    )
    assert result is None
    assert not errors, errors
    assert not hasattr(bpy.types.Scene, "blender_tool")
    assert not BLENDERTOOL_AddonPreferences.is_registered
    assert len(get_asset_registry()) == 0


def main():
    _test_metadata_discovery()
    _test_enable_disable()
    print("ADDON_METADATA_DISCOVERY_OK")
    print("ADDON_ENABLE_DISABLE_OK")
    print("ADDON_REENABLE_LOCALIZATION_CLEANUP_OK")
    print("BLENDERTOOL_INSTALLATION_TEST_OK")


if __name__ == "__main__":
    main()
