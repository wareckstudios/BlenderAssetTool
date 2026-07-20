"""Verify AddonPreferences language persistence across two Blender sessions."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


sys.dont_write_bytecode = True
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from tools.package_addon import audit_archive  # noqa: E402


def _environment(root):
    environment = os.environ.copy()
    environment.pop("PYTHONPATH", None)
    environment.pop("PYTHONHOME", None)
    paths = {
        "BLENDER_USER_CONFIG": root / "config",
        "BLENDER_USER_SCRIPTS": root / "scripts",
        "BLENDER_USER_DATAFILES": root / "datafiles",
        "BLENDER_USER_EXTENSIONS": root / "extensions",
    }
    for variable, path in paths.items():
        path.mkdir(parents=True, exist_ok=True)
        environment[variable] = str(path)
    return environment


def _run_session(blender, worker, mode, archive, root, environment):
    command = [str(blender), "--background"]
    if mode == "WRITE":
        command.append("--factory-startup")
    command.extend(
        (
            "--disable-autoexec",
            "--python-exit-code",
            "31",
            "--python",
            str(worker),
            "--",
            mode,
            str(archive),
        )
    )
    completed = subprocess.run(
        command,
        cwd=root,
        env=environment,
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
    if completed.returncode != 0:
        raise RuntimeError(
            f"Language persistence {mode} session failed with "
            f"exit code {completed.returncode}."
        )
    return completed.stdout


def run_language_persistence_test(zip_path, blender_executable):
    archive = Path(zip_path).resolve()
    blender = Path(blender_executable).resolve()
    audit_archive(archive)
    if not blender.is_file():
        raise RuntimeError(f"Blender executable does not exist: {blender}")

    root = Path(tempfile.mkdtemp(prefix="blendertool_language_persistence_"))
    try:
        environment = _environment(root)
        worker = PROJECT_ROOT / "tests" / "language_persistence_blender.py"
        write_output = _run_session(
            blender,
            worker,
            "WRITE",
            archive,
            root,
            environment,
        )
        assert "LANGUAGE_PREFERENCE_WRITTEN_GERMAN" in write_output
        read_output = _run_session(
            blender,
            worker,
            "READ",
            archive,
            root,
            environment,
        )
        assert "LANGUAGE_PREFERENCE_RESTORED_GERMAN" in read_output
        assert "LANGUAGE_PREFERENCE_LIVE_CALLBACK_OK" in read_output
    finally:
        shutil.rmtree(root, ignore_errors=False)

    assert not root.exists()
    print("LANGUAGE_PERSISTENCE_TWO_SESSIONS_OK")
    print("LANGUAGE_PERSISTENCE_PROFILE_REMOVED", root)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip", type=Path, required=True)
    parser.add_argument("--blender", type=Path, required=True)
    arguments = parser.parse_args()
    run_language_persistence_test(arguments.zip, arguments.blender)


if __name__ == "__main__":
    main()
