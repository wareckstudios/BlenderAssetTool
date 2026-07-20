"""Process-level coverage for BlenderTool validate/run modes and exit codes."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


sys.dont_write_bytecode = True
PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _default_blender():
    configured = os.environ.get("BLENDER_EXECUTABLE")
    if configured:
        return Path(configured)
    default = Path(r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe")
    if default.is_file():
        return default
    discovered = shutil.which("blender")
    if discovered:
        return Path(discovered)
    raise RuntimeError("Blender executable not found; pass --blender.")


def _instance(instance_id, asset_id="classic_street_lamp"):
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


def _document(*instances):
    return {
        "schema_version": 1,
        "batch_id": "headless_batch",
        "failure_policy": "atomic",
        "export": {
            "representation": "MERGED",
            "include_collision": True,
            "overwrite_policy": "ERROR",
        },
        "instances": list(instances),
    }


def _invoke(blender, script, spec, output, mode, report, expected):
    command = (
        str(blender),
        "--background",
        "--factory-startup",
        "--disable-autoexec",
        "--python-exit-code",
        "1",
        "--python",
        str(script),
        "--",
        "--spec",
        str(spec),
        "--output",
        str(output),
        "--mode",
        mode,
        "--report",
        str(report),
    )
    completed = subprocess.run(
        command,
        cwd=PROJECT_ROOT,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=180,
    )
    print(completed.stdout)
    if completed.stderr:
        print(completed.stderr)
    if completed.returncode != expected:
        raise RuntimeError(
            f"Expected exit {expected}, got {completed.returncode}: {command}"
        )
    assert report.is_file(), report
    payload = json.loads(report.read_text(encoding="utf-8"))
    assert f'"exit_code":{expected}' in completed.stdout
    return payload


def run_headless_test(blender):
    with tempfile.TemporaryDirectory(prefix="blendertool_batch_headless_") as raw:
        root = Path(raw)
        valid_spec = root / "valid.json"
        invalid_spec = root / "invalid.json"
        runtime_spec = root / "runtime.json"
        valid_spec.write_text(
            json.dumps(_document(_instance("valid_instance"))), encoding="utf-8"
        )
        invalid = _document(_instance("invalid_instance"))
        invalid["schema_version"] = 99
        invalid_spec.write_text(json.dumps(invalid), encoding="utf-8")
        runtime_spec.write_text(
            json.dumps(
                _document(
                    _instance("first_success"),
                    _instance("runtime_failure", "headless_test_failure"),
                )
            ),
            encoding="utf-8",
        )

        source_entry = PROJECT_ROOT / "tools" / "run_batch.py"
        validate_output = root / "validate_output"
        report = _invoke(
            blender,
            source_entry,
            valid_spec,
            validate_output,
            "validate",
            root / "validate_report.json",
            0,
        )
        assert report["overall_status"] == "VALID"
        assert not validate_output.exists()

        report = _invoke(
            blender,
            source_entry,
            valid_spec,
            root / "run_output",
            "run",
            root / "run_report.json",
            0,
        )
        assert report["overall_status"] == "SUCCESS"
        assert (root / "run_output" / "headless_batch" / "batch_manifest.json").is_file()

        report = _invoke(
            blender,
            source_entry,
            invalid_spec,
            root / "invalid_output",
            "validate",
            root / "invalid_report.json",
            2,
        )
        assert report["overall_status"] == "INVALID"
        assert not (root / "invalid_output").exists()

        report = _invoke(
            blender,
            PROJECT_ROOT / "tests" / "batch_runtime_failure_cli.py",
            runtime_spec,
            root / "runtime_output",
            "run",
            root / "runtime_report.json",
            3,
        )
        assert report["overall_status"] == "FAILED"
        assert [entry["state"] for entry in report["instances"]] == [
            "ROLLED_BACK",
            "FAILED",
        ]
        assert not (root / "runtime_output" / "headless_batch").exists()

    print("BATCH_HEADLESS_VALIDATE_OK")
    print("BATCH_HEADLESS_RUN_OK")
    print("BATCH_HEADLESS_EXIT_CODES_OK")
    print("BLENDERTOOL_BATCH_HEADLESS_TEST_OK")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender", type=Path)
    arguments = parser.parse_args()
    run_headless_test((arguments.blender or _default_blender()).resolve())


if __name__ == "__main__":
    main()
