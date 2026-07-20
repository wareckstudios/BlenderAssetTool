"""Headless source-tree entry point for BlenderTool's shared batch service."""

from pathlib import Path
import sys


sys.dont_write_bytecode = True
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT.parent))

import bpy  # noqa: E402

import BlenderTool  # noqa: E402
from BlenderTool.batch.cli import blender_argv, main  # noqa: E402


def run():
    if not hasattr(bpy.types.Scene, "blender_tool"):
        BlenderTool.register()
    return main(blender_argv())


if __name__ == "__main__":
    raise SystemExit(run())
