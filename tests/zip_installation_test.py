"""Launch Blender with isolated user paths and test an exact release ZIP.

Example:
    python tests/zip_installation_test.py --zip D:/dist/BlenderTool-0.15.0.zip
"""

import argparse
import hashlib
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


def _default_blender_executable():
    configured = os.environ.get("BLENDER_EXECUTABLE")
    if configured:
        return Path(configured)
    windows_default = Path(
        r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe"
    )
    if windows_default.is_file():
        return windows_default
    discovered = shutil.which("blender")
    if discovered:
        return Path(discovered)
    raise RuntimeError("Blender executable not found; pass --blender explicitly.")


def _sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run_zip_installation_test(zip_path, blender_executable):
    """Audit and install only the supplied ZIP in a disposable Blender profile."""
    archive = Path(zip_path).resolve()
    blender = Path(blender_executable).resolve()
    audit = audit_archive(archive)
    if not blender.is_file():
        raise RuntimeError(f"Blender executable does not exist: {blender}")
    digest_before = _sha256(archive)

    isolated_root = Path(tempfile.mkdtemp(prefix="blendertool_zip_install_"))
    completed = None
    try:
        config_directory = isolated_root / "config"
        scripts_directory = isolated_root / "scripts"
        datafiles_directory = isolated_root / "datafiles"
        extensions_directory = isolated_root / "extensions"
        for directory in (
            config_directory,
            scripts_directory,
            datafiles_directory,
            extensions_directory,
        ):
            directory.mkdir(parents=True)

        environment = os.environ.copy()
        environment.pop("PYTHONPATH", None)
        environment.pop("PYTHONHOME", None)
        environment["BLENDER_USER_CONFIG"] = str(config_directory)
        environment["BLENDER_USER_SCRIPTS"] = str(scripts_directory)
        environment["BLENDER_USER_DATAFILES"] = str(datafiles_directory)
        environment["BLENDER_USER_EXTENSIONS"] = str(extensions_directory)
        environment["BLENDERTOOL_ZIP_TEST_ROOT"] = str(isolated_root)

        command = (
            str(blender),
            "--background",
            "--factory-startup",
            "--disable-autoexec",
            "--python-exit-code",
            "23",
            "--python",
            str(PROJECT_ROOT / "tests" / "zip_installation_blender.py"),
            "--",
            str(archive),
        )
        completed = subprocess.run(
            command,
            cwd=isolated_root,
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
                f"Isolated Blender ZIP test failed with exit code {completed.returncode}."
            )
        required_markers = (
            "ZIP_ADDON_DISCOVERY_OK",
            "ZIP_ADDON_ENABLE_OK",
            "ZIP_ADDON_OPERATORS_OK",
            "ZIP_INSTALLED_BATCH_OK",
            "ZIP_INSTALLED_ROAD_INTERSECTION_BATCH_EXPORT_OK",
            "ZIP_ADDON_DISABLE_OK",
            "ZIP_ADDON_REMOVE_OK",
            "BLENDERTOOL_ZIP_BLENDER_TEST_OK",
        )
        for marker in required_markers:
            if marker not in completed.stdout:
                raise RuntimeError(f"Blender test marker missing: {marker}")
        if _sha256(archive) != digest_before:
            raise RuntimeError("The tested ZIP changed during installation testing.")
    finally:
        shutil.rmtree(isolated_root, ignore_errors=False)

    if isolated_root.exists():
        raise RuntimeError(f"Temporary Blender profile was not removed: {isolated_root}")
    print(f"TESTED_ZIP={archive}")
    print(f"TESTED_ZIP_SHA256={audit['sha256']}")
    print(f"ISOLATED_PROFILE_REMOVED={isolated_root}")
    print("BLENDERTOOL_ZIP_INSTALLATION_TEST_OK")
    return audit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip", type=Path, required=True, help="Exact ZIP to install")
    parser.add_argument(
        "--blender",
        type=Path,
        default=None,
        help="Blender 4.5.1 executable",
    )
    arguments = parser.parse_args()
    blender = arguments.blender or _default_blender_executable()
    run_zip_installation_test(arguments.zip, blender)


if __name__ == "__main__":
    main()
