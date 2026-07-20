"""Build and audit a deterministic BlenderTool installation ZIP.

The archive contains one top-level ``BlenderTool`` package and only files
required at runtime plus the README and explicit Markdown developer guides.
Development tools, tests, repository data, rendered images, caches, and local
outputs are excluded by construction.
"""

import argparse
import ast
import hashlib
from pathlib import Path, PurePosixPath
import tempfile
import zipfile


SOURCE_ROOT = Path(__file__).resolve().parents[1]
PACKAGE_DIRECTORY = "BlenderTool"
RUNTIME_DIRECTORIES = (
    "assets",
    "batch",
    "export",
    "generators",
    "lod",
    "materials",
    "operators",
    "properties",
    "roads",
    "styles",
    "ui",
    "utils",
)
RUNTIME_ROOT_FILES = ("__init__.py", "version.py", "README.md")
RUNTIME_DOCUMENTATION_FILES = (
    "docs/ADDING_NEW_ASSET.md",
    "docs/ARCHITECTURE_ANALYSIS_0.11.md",
    "docs/ASSET_PIPELINE_ROADMAP.md",
    "docs/PARK_BENCH_TECHNICAL.md",
    "docs/PUBLIC_TRASH_CAN_TECHNICAL.md",
    "docs/ROAD_SYSTEM_PHASE1_IMPLEMENTATION_PLAN.md",
    "docs/ROAD_SYSTEM_PHASE2_IMPLEMENTATION_PLAN.md",
    "docs/ROAD_SYSTEM_PHASE3A_IMPLEMENTATION_PLAN.md",
    "docs/ROAD_SYSTEM_TECHNICAL.md",
    "docs/LOD_SYSTEM.md",
    "docs/TESTING.md",
    "docs/RELEASE_NOTES_0.11.0.md",
    "docs/RELEASE_NOTES_0.12.0.md",
    "docs/RELEASE_NOTES_0.13.0.md",
    "docs/RELEASE_NOTES_0.14.0.md",
    "docs/RELEASE_NOTES_0.15.0.md",
    "docs/RELEASE_NOTES_ROAD_SYSTEM_PHASE1.md",
    "docs/RELEASE_NOTES_ROAD_SYSTEM_PHASE2.md",
    "docs/RELEASE_NOTES_ROAD_SYSTEM_PHASE3.md",
    "docs/BATCH_GENERATION.md",
    "docs/RELEASE_PROCESS.md",
)
RUNTIME_EXAMPLE_FILES = (
    "examples/batches/build_week_demo.json",
    "examples/batches/road_straight_phase1.json",
    "examples/batches/road_curve_phase2.json",
    "examples/batches/road_intersection_phase3a.json",
)
FIXED_ZIP_TIMESTAMP = (2020, 1, 1, 0, 0, 0)


class PackageValidationError(RuntimeError):
    """Raised when a source tree or finished archive is not installable."""


def _bl_info_from_source(source):
    syntax_tree = ast.parse(source, filename="BlenderTool/__init__.py")
    for node in syntax_tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "bl_info"
            for target in node.targets
        ):
            try:
                value = ast.literal_eval(node.value)
            except (TypeError, ValueError) as exc:
                raise PackageValidationError(
                    "bl_info muss vollständig aus Literalen bestehen."
                ) from exc
            if not isinstance(value, dict):
                raise PackageValidationError("bl_info ist kein Dictionary.")
            return value
    raise PackageValidationError("BlenderTool/__init__.py enthält kein bl_info.")


def package_version(source_root=SOURCE_ROOT):
    """Return the static add-on version string from bl_info."""
    source = (Path(source_root) / "__init__.py").read_text(encoding="utf-8")
    info = _bl_info_from_source(source)
    version = info.get("version")
    if not (
        isinstance(version, tuple)
        and len(version) == 3
        and all(isinstance(part, int) for part in version)
    ):
        raise PackageValidationError("bl_info enthält keine gültige Versions-Tuple.")
    return ".".join(str(part) for part in version)


def runtime_source_files(source_root=SOURCE_ROOT):
    """Return a sorted, explicit runtime allowlist for the current source tree."""
    root = Path(source_root).resolve()
    files = []
    for relative_name in RUNTIME_ROOT_FILES:
        path = root / relative_name
        if not path.is_file():
            raise PackageValidationError(f"Erforderliche Datei fehlt: {path}")
        files.append(path)

    for relative_name in RUNTIME_DOCUMENTATION_FILES:
        path = root / relative_name
        if not path.is_file():
            raise PackageValidationError(f"Erforderliche Dokumentation fehlt: {path}")
        files.append(path)

    for relative_name in RUNTIME_EXAMPLE_FILES:
        path = root / relative_name
        if not path.is_file():
            raise PackageValidationError(f"Erforderliches Beispiel fehlt: {path}")
        files.append(path)

    for directory_name in RUNTIME_DIRECTORIES:
        directory = root / directory_name
        if not directory.is_dir():
            raise PackageValidationError(f"Runtime-Verzeichnis fehlt: {directory}")
        if not (directory / "__init__.py").is_file():
            raise PackageValidationError(
                f"Runtime-Paket besitzt kein __init__.py: {directory}"
            )
        files.extend(path for path in directory.rglob("*.py") if path.is_file())

    unique_files = {path.resolve() for path in files}
    return tuple(sorted(unique_files, key=lambda path: path.relative_to(root).as_posix()))


def expected_archive_names(source_root=SOURCE_ROOT):
    root = Path(source_root).resolve()
    return tuple(
        f"{PACKAGE_DIRECTORY}/{path.relative_to(root).as_posix()}"
        for path in runtime_source_files(root)
    )


def _assert_output_outside_source(output_path, source_root):
    output = Path(output_path).resolve()
    source = Path(source_root).resolve()
    try:
        output.relative_to(source)
    except ValueError:
        return output
    raise PackageValidationError(
        f"Das Release-ZIP muss außerhalb des Add-on-Pakets liegen: {output}"
    )


def _zip_info(archive_name):
    info = zipfile.ZipInfo(archive_name, date_time=FIXED_ZIP_TIMESTAMP)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.create_system = 3
    info.external_attr = 0o100644 << 16
    return info


def build_archive(output_path, source_root=SOURCE_ROOT):
    """Build one deterministic archive and return its audit result."""
    source = Path(source_root).resolve()
    output = _assert_output_outside_source(output_path, source)
    output.parent.mkdir(parents=True, exist_ok=True)
    source_files = runtime_source_files(source)

    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            prefix=f".{output.stem}.",
            suffix=".tmp.zip",
            dir=output.parent,
            delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
        with zipfile.ZipFile(
            temporary_path,
            mode="w",
            compression=zipfile.ZIP_DEFLATED,
            compresslevel=9,
        ) as archive:
            archive.comment = f"BlenderTool {package_version(source)}".encode("ascii")
            for source_path in source_files:
                relative = source_path.relative_to(source).as_posix()
                archive_name = f"{PACKAGE_DIRECTORY}/{relative}"
                archive.writestr(
                    _zip_info(archive_name),
                    source_path.read_bytes(),
                    compress_type=zipfile.ZIP_DEFLATED,
                    compresslevel=9,
                )
        temporary_path.replace(output)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()

    return audit_archive(output, source)


def audit_archive(archive_path, source_root=SOURCE_ROOT):
    """Validate topology, allowlist completeness, metadata, and forbidden files."""
    path = Path(archive_path).resolve()
    if not path.is_file() or path.stat().st_size <= 0:
        raise PackageValidationError(f"ZIP fehlt oder ist leer: {path}")

    expected_names = expected_archive_names(source_root)
    with zipfile.ZipFile(path, "r") as archive:
        if archive.testzip() is not None:
            raise PackageValidationError("ZIP-Integritätsprüfung ist fehlgeschlagen.")
        names = tuple(info.filename for info in archive.infolist() if not info.is_dir())
        if len(names) != len(set(names)):
            raise PackageValidationError("ZIP enthält doppelte Dateieinträge.")
        if names != expected_names:
            missing = sorted(set(expected_names) - set(names))
            unexpected = sorted(set(names) - set(expected_names))
            raise PackageValidationError(
                f"ZIP-Allowlist stimmt nicht. Fehlend={missing}, Unerwartet={unexpected}"
            )

        top_levels = {PurePosixPath(name).parts[0] for name in names}
        if top_levels != {PACKAGE_DIRECTORY}:
            raise PackageValidationError(
                f"Ungültige oberste ZIP-Verzeichnisse: {sorted(top_levels)}"
            )
        if f"{PACKAGE_DIRECTORY}/__init__.py" not in names:
            raise PackageValidationError("BlenderTool/__init__.py fehlt im ZIP.")
        if any(name.startswith(f"{PACKAGE_DIRECTORY}/{PACKAGE_DIRECTORY}/") for name in names):
            raise PackageValidationError("ZIP enthält eine doppelte Paketverschachtelung.")

        for name in names:
            pure_path = PurePosixPath(name)
            lowered_parts = {part.lower() for part in pure_path.parts}
            lowered_name = pure_path.name.lower()
            if ".git" in lowered_parts or "__pycache__" in lowered_parts:
                raise PackageValidationError(f"Verbotenes Cache-/Git-Artefakt: {name}")
            if lowered_name.endswith((".pyc", ".zip", ".blend", ".blend1", ".blend@")):
                raise PackageValidationError(f"Verbotenes Entwicklungsartefakt: {name}")

        local_roots = (Path(source_root).resolve(), Path.home().resolve())
        forbidden_path_tokens = {
            variant.lower()
            for root in local_roots
            for variant in (
                str(root),
                root.as_posix(),
                str(root).replace("\\", "\\\\"),
            )
        }
        for name in names:
            if PurePosixPath(name).suffix.lower() not in {".py", ".md", ".json"}:
                continue
            text = archive.read(name).decode("utf-8", errors="replace").lower()
            leaked = next(
                (token for token in forbidden_path_tokens if token and token in text),
                None,
            )
            if leaked is not None:
                raise PackageValidationError(
                    f"Lokaler absoluter Pfad in Paketdatei {name}: {leaked}"
                )

        archived_init = archive.read(f"{PACKAGE_DIRECTORY}/__init__.py").decode("utf-8")
        archived_info = _bl_info_from_source(archived_init)
        expected_version = tuple(
            int(part) for part in package_version(source_root).split(".")
        )
        if archived_info.get("version") != expected_version:
            raise PackageValidationError(
                f"Unerwartete ZIP-Version: {archived_info.get('version')!r}"
            )

    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return {
        "path": str(path),
        "size_bytes": path.stat().st_size,
        "sha256": digest,
        "file_count": len(expected_names),
        "top_level": PACKAGE_DIRECTORY,
        "version": package_version(source_root),
        "files": expected_names,
    }


def _default_output():
    version = package_version(SOURCE_ROOT)
    return SOURCE_ROOT.parent / "BlenderTool-dist" / f"BlenderTool-{version}.zip"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=_default_output(),
        help="ZIP-Ziel außerhalb des BlenderTool-Quellpakets",
    )
    arguments = parser.parse_args()
    result = build_archive(arguments.output)
    print(f"BLENDERTOOL_ZIP={result['path']}")
    print(f"BLENDERTOOL_ZIP_SIZE={result['size_bytes']}")
    print(f"BLENDERTOOL_ZIP_SHA256={result['sha256']}")
    print(f"BLENDERTOOL_ZIP_FILES={result['file_count']}")
    print("BLENDERTOOL_PACKAGE_AUDIT_OK")


if __name__ == "__main__":
    main()
