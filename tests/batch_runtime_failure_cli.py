"""Test-only Blender CLI adapter registering a failing batch generator double."""

from dataclasses import replace
from pathlib import Path
import sys


sys.dont_write_bytecode = True
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT.parent))

import bpy  # noqa: E402

import BlenderTool  # noqa: E402
from BlenderTool.assets.registry import get_asset_registry  # noqa: E402
from BlenderTool.batch.cli import blender_argv, main  # noqa: E402
from BlenderTool.generators.base_generator import BaseGenerator  # noqa: E402


class _FailingGenerator(BaseGenerator):
    generator_id = "headless_test_failure"

    def build_asset(self, _context):
        raise RuntimeError("Deliberate headless test-double failure.")


def run():
    if not hasattr(bpy.types.Scene, "blender_tool"):
        BlenderTool.register()
    registry = get_asset_registry()
    source = registry.get("classic_street_lamp")
    registry.register(
        replace(
            source,
            asset_id=_FailingGenerator.generator_id,
            display_name="Headless Test Failure",
            generator_factory=_FailingGenerator,
            ui=replace(source.ui, selection_identifier="HEADLESS_TEST_FAILURE"),
            export_behavior=replace(
                source.export_behavior,
                asset_name="SM_HeadlessTestFailure",
                folder_name="HeadlessTestFailure",
                file_stem="SM_HeadlessTestFailure",
            ),
            capabilities=frozenset(source.capabilities - {"lod"}),
        )
    )
    return main(blender_argv())


if __name__ == "__main__":
    raise SystemExit(run())
