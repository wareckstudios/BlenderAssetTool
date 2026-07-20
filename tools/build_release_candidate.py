"""Build, test and report one local BlenderTool release candidate."""

import argparse
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time


sys.dont_write_bytecode = True
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from tools.package_addon import audit_archive, package_version  # noqa: E402


@dataclass(frozen=True)
class StepResult:
    name: str
    command: tuple
    status: str
    returncode: int
    duration_seconds: float
    output_tail: str = ""
    mandatory: bool = True


def _timestamp():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _json_write(path, value):
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(f".{target.name}.tmp")
    try:
        temporary.write_text(
            json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        os.replace(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)


def _run(name, command, *, cwd=PROJECT_ROOT, environment=None, timeout=600):
    started = time.monotonic()
    completed = subprocess.run(
        tuple(str(value) for value in command),
        cwd=cwd,
        env=environment,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    output = completed.stdout
    if completed.stderr:
        output += ("\n" if output else "") + completed.stderr
    print(f"RELEASE_STEP_START {name}")
    if output:
        print(output)
    status = "PASS" if completed.returncode == 0 else "FAIL"
    result = StepResult(
        name,
        tuple(str(value) for value in command),
        status,
        completed.returncode,
        round(time.monotonic() - started, 6),
        output[-6000:],
    )
    print(f"RELEASE_STEP_RESULT {name} {status}")
    return result


def overall_status(steps):
    return "FAIL" if any(
        step.mandatory and step.status != "PASS" for step in steps
    ) else "PASS"


def _git_state():
    try:
        commit = subprocess.run(
            ("git", "rev-parse", "HEAD"),
            cwd=PROJECT_ROOT,
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
        ).stdout.strip()
        porcelain = subprocess.run(
            ("git", "status", "--porcelain"),
            cwd=PROJECT_ROOT,
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
        ).stdout
        return {"commit": commit, "dirty": bool(porcelain.strip())}, None
    except (OSError, subprocess.SubprocessError) as exc:
        return {"commit": None, "dirty": None}, f"Git state unavailable: {exc}"


def build_release_report(
    *,
    version,
    blender_version,
    git_state,
    steps,
    package_runs,
    representative_batch,
    capabilities,
    final_zip,
    warnings,
):
    status = overall_status(steps)
    if status != "PASS":
        final_zip = None
    test_steps = [step for step in steps if step.name.startswith("test:")]
    install_step = next(
        (step for step in steps if step.name == "test:isolated_zip_install"), None
    )
    return {
        "release_report_schema_version": 1,
        "overall_status": status,
        "generated_at": _timestamp(),
        "addon_version": version,
        "blender_version": blender_version,
        "python_version": sys.version.split()[0],
        "git": dict(git_state),
        "dirty_worktree": git_state.get("dirty"),
        "steps": [asdict(step) for step in steps],
        "tests": {
            "total": len(test_steps),
            "passed": sum(step.status == "PASS" for step in test_steps),
            "failed": sum(step.status != "PASS" for step in test_steps),
        },
        "reproducible_package_runs": list(package_runs),
        "package_hashes_identical": (
            len(package_runs) == 2
            and package_runs[0].get("sha256") == package_runs[1].get("sha256")
        ),
        "isolated_installation": {
            "status": install_step.status if install_step else "NOT_RUN",
            "installed_batch_smoke": (
                bool(install_step and "ZIP_INSTALLED_BATCH_OK" in install_step.output_tail)
            ),
            "profile_cleanup": (
                bool(
                    install_step
                    and "ISOLATED_PROFILE_REMOVED=" in install_step.output_tail
                )
            ),
        },
        "representative_batch": representative_batch,
        "capability_matrix": capabilities,
        "final_zip": final_zip,
        "warnings": list(warnings),
        "manual_checks_not_run": [
            "Visual art-direction review in interactive Blender",
            "Manual Unreal Editor import and in-engine validation",
            "External signing, malware scan and public download verification",
            "Store metadata, license and publication review",
        ],
        "external_publication_performed": False,
    }


def _markdown(report):
    final = report.get("final_zip") or {}
    rows = [
        "# BlenderTool release candidate report",
        "",
        f"Overall status: **{report['overall_status']}**",
        f"Add-on: {report['addon_version']}",
        f"Blender: {report['blender_version']}",
        f"Git commit: {report['git'].get('commit') or 'unavailable'}",
        f"Dirty worktree: {report['dirty_worktree']}",
        f"Tests: {report['tests']['passed']}/{report['tests']['total']} passed",
        "",
        "## Final archive",
        "",
        f"Path: {final.get('path', 'not produced')}",
        f"Size: {final.get('size_bytes', 'n/a')}",
        f"Files: {final.get('file_count', 'n/a')}",
        f"SHA-256: {final.get('sha256', 'n/a')}",
        "",
        "## Capabilities",
        "",
        "| Asset | batch_generation | lod |",
        "| --- | --- | --- |",
    ]
    rows.extend(
        f"| {entry['asset_id']} | {entry['batch_generation']} | {entry['lod']} |"
        for entry in report.get("capability_matrix", [])
    )
    rows.extend(
        [
            "",
            "## Manual checks not run",
            "",
            *(f"- {value}" for value in report["manual_checks_not_run"]),
            "",
            "No external publication was performed.",
            "",
        ]
    )
    return "\n".join(rows)


def _write_reports(output_dir, report):
    json_path = output_dir / "release_report.json"
    markdown_path = output_dir / "release_report.md"
    _json_write(json_path, report)
    markdown_path.write_text(_markdown(report), encoding="utf-8", newline="\n")
    return json_path, markdown_path


def _blender_version(blender):
    completed = subprocess.run(
        (str(blender), "--version"),
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
    )
    return completed.stdout.splitlines()[0].replace("Blender ", "", 1).strip()


def _record_package(path):
    audit = audit_archive(path)
    return {
        "path": str(Path(path).resolve()),
        "size_bytes": audit["size_bytes"],
        "file_count": audit["file_count"],
        "sha256": audit["sha256"],
    }


def build_release_candidate(blender, output_dir):
    blender = Path(blender).resolve()
    output_dir = Path(output_dir).resolve()
    if not blender.is_file():
        raise RuntimeError(f"Blender executable does not exist: {blender}")
    version = package_version(PROJECT_ROOT)
    if version != "0.15.0":
        raise RuntimeError(f"Release candidate requires version 0.15.0, got {version}.")
    output_dir.mkdir(parents=True, exist_ok=True)
    git_state, git_warning = _git_state()
    warnings = [git_warning] if git_warning else []
    if git_state.get("dirty"):
        warnings.append("Working tree is dirty; exact state is recorded in this report.")
    blender_version = _blender_version(blender)
    if not blender_version.startswith("4.5.1"):
        raise RuntimeError(f"Expected Blender 4.5.1 LTS, got {blender_version}.")

    steps = []
    package_runs = []
    representative = {"status": "NOT_RUN"}
    capabilities = []
    final_record = None

    with tempfile.TemporaryDirectory(prefix="blendertool_release_candidate_") as raw:
        temporary_root = Path(raw)
        commands = [
            (
                "test:compileall",
                (sys.executable, "-m", "compileall", "-q", str(PROJECT_ROOT)),
            ),
        ]
        blender_tests = (
            "addon_installation_test.py",
            "asset_framework_test.py",
            "park_bench_test.py",
            "public_trash_can_test.py",
            "road_straight_test.py",
            "road_curve_test.py",
            "road_intersection_test.py",
            "lod_system_test.py",
            "localization_test.py",
            "blender_smoke_test.py",
            "batch_validation_test.py",
            "batch_workflow_test.py",
        )
        commands.extend(
            (
                f"test:{Path(test).stem}",
                (
                    blender,
                    "--background",
                    "--factory-startup",
                    "--python-exit-code",
                    "1",
                    "--python",
                    PROJECT_ROOT / "tests" / test,
                ),
            )
            for test in blender_tests
        )
        commands.extend(
            (
                (
                    "test:batch_headless_test",
                    (
                        sys.executable,
                        PROJECT_ROOT / "tests" / "batch_headless_test.py",
                        "--blender",
                        blender,
                    ),
                ),
                (
                    "test:release_process_test",
                    (sys.executable, PROJECT_ROOT / "tests" / "release_process_test.py"),
                ),
            )
        )
        for name, command in commands:
            step = _run(name, command)
            steps.append(step)
            if step.status != "PASS":
                break

        if overall_status(steps) == "PASS":
            capability_path = temporary_root / "capabilities.json"
            step = _run(
                "capability_matrix",
                (
                    blender,
                    "--background",
                    "--factory-startup",
                    "--python-exit-code",
                    "1",
                    "--python",
                    PROJECT_ROOT / "tools" / "capability_report_blender.py",
                    "--",
                    capability_path,
                ),
            )
            steps.append(step)
            if step.status == "PASS":
                capabilities = json.loads(capability_path.read_text(encoding="utf-8"))

        if overall_status(steps) == "PASS":
            batch_output = temporary_root / "representative_batch"
            batch_report_path = temporary_root / "representative_batch_report.json"
            step = _run(
                "test:representative_batch",
                (
                    blender,
                    "--background",
                    "--factory-startup",
                    "--python-exit-code",
                    "1",
                    "--python",
                    PROJECT_ROOT / "tools" / "run_batch.py",
                    "--",
                    "--spec",
                    PROJECT_ROOT / "examples" / "batches" / "build_week_demo.json",
                    "--output",
                    batch_output,
                    "--mode",
                    "run",
                    "--report",
                    batch_report_path,
                ),
            )
            steps.append(step)
            if step.status == "PASS":
                batch_root = batch_output / "build_week_demo"
                manifest_path = batch_root / "batch_manifest.json"
                batch_report = json.loads(batch_report_path.read_text(encoding="utf-8"))
                representative = {
                    "status": batch_report["overall_status"],
                    "batch_id": batch_report["batch_id"],
                    "instance_count": len(batch_report["instances"]),
                    "manifest_sha256": _sha256(manifest_path),
                    "output_file_count": sum(path.is_file() for path in batch_root.rglob("*")),
                }

        archive_one = temporary_root / "package_one" / f"BlenderTool-{version}.zip"
        archive_two = temporary_root / "package_two" / f"BlenderTool-{version}.zip"
        if overall_status(steps) == "PASS":
            for index, archive in enumerate((archive_one, archive_two), start=1):
                step = _run(
                    f"package:{index}",
                    (
                        sys.executable,
                        PROJECT_ROOT / "tools" / "package_addon.py",
                        "--output",
                        archive,
                    ),
                )
                steps.append(step)
                if step.status != "PASS":
                    break
                package_runs.append(_record_package(archive))

        if overall_status(steps) == "PASS":
            identical = archive_one.read_bytes() == archive_two.read_bytes()
            step = StepResult(
                "package:reproducibility",
                ("byte_compare", str(archive_one), str(archive_two)),
                "PASS" if identical else "FAIL",
                0 if identical else 1,
                0.0,
                f"sha256_one={_sha256(archive_one)} sha256_two={_sha256(archive_two)}",
            )
            steps.append(step)

        if overall_status(steps) == "PASS":
            step = _run(
                "test:isolated_zip_install",
                (
                    sys.executable,
                    PROJECT_ROOT / "tests" / "zip_installation_test.py",
                    "--zip",
                    archive_one,
                    "--blender",
                    blender,
                ),
            )
            steps.append(step)

        if overall_status(steps) == "PASS":
            step = _run(
                "test:language_persistence",
                (
                    sys.executable,
                    PROJECT_ROOT / "tests" / "language_persistence_test.py",
                    "--zip",
                    archive_one,
                    "--blender",
                    blender,
                ),
            )
            steps.append(step)

        if overall_status(steps) == "PASS":
            final_path = output_dir / f"BlenderTool-{version}.zip"
            temporary_copy = output_dir / f".{final_path.name}.tested-copy.tmp"
            try:
                shutil.copyfile(archive_one, temporary_copy)
                if _sha256(temporary_copy) != _sha256(archive_one):
                    raise RuntimeError("Final ZIP copy differs from the tested archive.")
                os.replace(temporary_copy, final_path)
            finally:
                temporary_copy.unlink(missing_ok=True)
            audit = audit_archive(final_path)
            final_record = {
                "path": str(final_path),
                "size_bytes": audit["size_bytes"],
                "file_count": audit["file_count"],
                "sha256": audit["sha256"],
                "tested_blender_version": blender_version,
                "status": "TESTED",
            }

        report = build_release_report(
            version=version,
            blender_version=blender_version,
            git_state=git_state,
            steps=steps,
            package_runs=package_runs,
            representative_batch=representative,
            capabilities=capabilities,
            final_zip=final_record,
            warnings=warnings,
        )
        report_paths = _write_reports(output_dir, report)
        print("RELEASE_REPORT_JSON", report_paths[0])
        print("RELEASE_REPORT_MARKDOWN", report_paths[1])
        if report["overall_status"] != "PASS":
            print("BLENDERTOOL_RELEASE_CANDIDATE_FAIL")
            return 1, report
        print("BLENDERTOOL_RELEASE_CANDIDATE_PASS")
        print("FINAL_ZIP", final_record["path"])
        print("FINAL_ZIP_SHA256", final_record["sha256"])
        return 0, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    arguments = parser.parse_args()
    try:
        code, _report = build_release_candidate(
            arguments.blender,
            arguments.output_dir,
        )
        return code
    except Exception as exc:
        output = arguments.output_dir.resolve()
        output.mkdir(parents=True, exist_ok=True)
        git_state, git_warning = _git_state()
        warnings = [git_warning] if git_warning else []
        failure = StepResult(
            "release:unexpected_failure",
            tuple(sys.argv),
            "FAIL",
            1,
            0.0,
            f"{type(exc).__name__}: {exc}",
        )
        report = build_release_report(
            version="unknown",
            blender_version="unknown",
            git_state=git_state,
            steps=[failure],
            package_runs=[],
            representative_batch={"status": "NOT_RUN"},
            capabilities=[],
            final_zip=None,
            warnings=warnings,
        )
        _write_reports(output, report)
        print(f"BLENDERTOOL_RELEASE_CANDIDATE_ERROR {type(exc).__name__}: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
