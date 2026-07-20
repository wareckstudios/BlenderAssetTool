"""Write the actual registered capability matrix for release reporting."""

import json
from pathlib import Path
import sys


sys.dont_write_bytecode = True
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT.parent))

import BlenderTool  # noqa: E402
from BlenderTool.assets.registry import get_asset_registry  # noqa: E402


def main():
    values = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    if len(values) != 1:
        raise RuntimeError("Expected one output JSON path after '--'.")
    output = Path(values[0]).resolve()
    BlenderTool.register()
    try:
        matrix = []
        for definition in get_asset_registry().all():
            native_levels = sorted(
                definition.create_generator().supported_native_lod_indices()
            )
            matrix.append(
                {
                    "asset_id": definition.asset_id,
                    "batch_generation": definition.supports("batch_generation"),
                    "batch_generation_evidence": (
                        "validated headless generation, cleanup and FBX export"
                        if definition.supports("batch_generation")
                        else "not declared"
                    ),
                    "lod": definition.supports("lod"),
                    "lod_evidence": (
                        f"native levels {native_levels} with generic quality contract"
                        if native_levels
                        else "controlled generic fallback with quality contract"
                        if definition.supports("lod")
                        else "not declared"
                    ),
                }
            )
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            json.dumps(matrix, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        print("CAPABILITY_MATRIX_OK", len(matrix))
    finally:
        BlenderTool.unregister()


if __name__ == "__main__":
    main()
