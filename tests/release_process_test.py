"""Pure-Python failure-state contract for release candidate reporting."""

from pathlib import Path
import sys


sys.dont_write_bytecode = True
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from tools.build_release_candidate import (  # noqa: E402
    StepResult,
    build_release_report,
    overall_status,
)


def main():
    passed = StepResult("test:passed", ("test",), "PASS", 0, 0.1)
    failed = StepResult("test:failed", ("test",), "FAIL", 1, 0.1)
    assert overall_status((passed,)) == "PASS"
    assert overall_status((passed, failed)) == "FAIL"
    report = build_release_report(
        version="0.15.0",
        blender_version="4.5.1 LTS",
        git_state={"commit": "test", "dirty": True},
        steps=(passed, failed),
        package_runs=(),
        representative_batch={"status": "NOT_RUN"},
        capabilities=(),
        final_zip={"path": "must-not-survive"},
        warnings=("test warning",),
    )
    assert report["overall_status"] == "FAIL"
    assert report["final_zip"] is None
    assert report["tests"] == {"total": 2, "passed": 1, "failed": 1}
    assert report["external_publication_performed"] is False
    print("RELEASE_REPORT_FAILURE_STATUS_OK")
    print("RELEASE_FINAL_ARTIFACT_GUARD_OK")
    print("BLENDERTOOL_RELEASE_PROCESS_TEST_OK")


if __name__ == "__main__":
    main()
