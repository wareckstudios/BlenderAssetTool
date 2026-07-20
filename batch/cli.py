"""Argument handling for the shared BlenderTool headless batch service."""

import argparse
import json
from pathlib import Path
import sys

from .model import BATCH_REPORT_SCHEMA_VERSION, BatchIssue, BatchServiceResult
from .reporting import write_json
from .service import run_batch, validate_batch


def _arguments(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--mode", choices=("validate", "run"), required=True)
    parser.add_argument("--report", type=Path)
    return parser.parse_args(argv)


def _parse_document(path):
    def reject_constant(value):
        raise ValueError(f"Non-finite JSON number is not allowed: {value}")

    with Path(path).open("r", encoding="utf-8") as stream:
        return json.load(stream, parse_constant=reject_constant)


def _input_failure(path, exc):
    issue = BatchIssue(
        "INPUT_JSON_INVALID",
        f"Could not read batch JSON '{Path(path)}': {type(exc).__name__}: {exc}",
    )
    report = {
        "report_schema_version": BATCH_REPORT_SCHEMA_VERSION,
        "batch_id": None,
        "overall_status": "INVALID",
        "phase": "PREVALIDATION",
        "instances": [],
        "global_errors": [issue.as_dict()],
        "warnings": [],
        "planned_output_files": [],
    }
    return BatchServiceResult(2, report)


def _machine_output(result):
    payload = {
        "exit_code": result.exit_code,
        "overall_status": result.report.get("overall_status"),
        "phase": result.report.get("phase"),
        "batch_id": result.report.get("batch_id"),
    }
    print(
        "BLENDERTOOL_BATCH_RESULT "
        + json.dumps(payload, sort_keys=True, separators=(",", ":"))
    )


def main(argv=None):
    arguments = _arguments(list(argv) if argv is not None else sys.argv[1:])
    try:
        try:
            document = _parse_document(arguments.spec)
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
            result = _input_failure(arguments.spec, exc)
            if arguments.report is not None:
                write_json(arguments.report, result.report)
            _machine_output(result)
            return result.exit_code
        result = (
            validate_batch(document, arguments.output)
            if arguments.mode == "validate"
            else run_batch(document, arguments.output)
        )
        if arguments.report is not None:
            write_json(arguments.report, result.report)
        _machine_output(result)
        return result.exit_code
    except Exception as exc:
        issue = BatchIssue(
            "INTERNAL_ERROR",
            f"Unexpected batch error: {type(exc).__name__}: {exc}",
        )
        report = {
            "report_schema_version": BATCH_REPORT_SCHEMA_VERSION,
            "batch_id": None,
            "overall_status": "FAILED",
            "phase": "PREVALIDATION",
            "instances": [],
            "global_errors": [issue.as_dict()],
            "warnings": [],
            "planned_output_files": [],
        }
        if arguments.report is not None:
            try:
                write_json(arguments.report, report)
            except Exception:
                pass
        _machine_output(BatchServiceResult(4, report))
        return 4


def blender_argv():
    """Return only arguments placed after Blender's conventional '--'."""
    return sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
