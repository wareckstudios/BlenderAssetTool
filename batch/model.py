"""Immutable contracts shared by batch validation, execution and reporting."""

from dataclasses import dataclass, field
from pathlib import Path


BATCH_SCHEMA_VERSION = 1
BATCH_MANIFEST_SCHEMA_VERSION = 1
BATCH_REPORT_SCHEMA_VERSION = 1
FAILURE_POLICY_ATOMIC = "atomic"
OVERWRITE_ERROR = "ERROR"
OVERWRITE_REPLACE = "REPLACE"
REPRESENTATION_COMPONENTS = "COMPONENTS"
REPRESENTATION_MERGED = "MERGED"


@dataclass(frozen=True)
class BatchIssue:
    """One stable machine-readable validation or execution problem."""

    code: str
    message: str
    instance_id: str | None = None
    details: dict = field(default_factory=dict)

    def as_dict(self):
        value = {"code": self.code, "message": self.message}
        if self.instance_id is not None:
            value["instance_id"] = self.instance_id
        if self.details:
            value["details"] = dict(self.details)
        return value


@dataclass(frozen=True)
class TransformPlan:
    location: tuple
    rotation_degrees: tuple
    scale: tuple

    def as_dict(self):
        return {
            "location": list(self.location),
            "rotation_degrees": list(self.rotation_degrees),
            "scale": list(self.scale),
        }


@dataclass(frozen=True)
class LODPlan:
    enabled: bool
    profile: str = "balanced"
    levels: tuple = ()

    def as_dict(self):
        return {
            "enabled": self.enabled,
            "profile": self.profile,
            "levels": list(self.levels),
        }


@dataclass(frozen=True)
class ExportPlan:
    representation: str
    include_collision: bool
    overwrite_policy: str

    def as_dict(self):
        return {
            "representation": self.representation,
            "include_collision": self.include_collision,
            "overwrite_policy": self.overwrite_policy,
        }


@dataclass(frozen=True)
class InstancePlan:
    instance_id: str
    asset_id: str
    variant: str
    preset: str
    parameters: dict
    transform: TransformPlan
    lod: LODPlan
    relative_output_paths: tuple

    def as_dict(self):
        return {
            "instance_id": self.instance_id,
            "asset_id": self.asset_id,
            "variant": self.variant,
            "preset": self.preset,
            "parameters": dict(self.parameters),
            "transform": self.transform.as_dict(),
            "lod": self.lod.as_dict(),
            "planned_output_files": list(self.relative_output_paths),
        }


@dataclass(frozen=True)
class BatchPlan:
    schema_version: int
    batch_id: str
    failure_policy: str
    export: ExportPlan
    instances: tuple
    output_root: Path
    final_directory: Path
    input_sha256: str
    normalized_input: dict
    planned_output_paths: tuple

    def as_dict(self):
        return {
            "schema_version": self.schema_version,
            "batch_id": self.batch_id,
            "failure_policy": self.failure_policy,
            "export": self.export.as_dict(),
            "instances": [instance.as_dict() for instance in self.instances],
            "input_sha256": self.input_sha256,
            "planned_output_files": list(self.planned_output_paths),
        }


class BatchValidationError(ValueError):
    """All collected prevalidation failures with per-instance state."""

    def __init__(self, issues, *, batch_id=None, instance_records=()):
        self.issues = tuple(issues)
        self.batch_id = batch_id
        self.instance_records = tuple(instance_records)
        summary = "; ".join(issue.message for issue in self.issues)
        super().__init__(summary or "Batch prevalidation failed.")


class BatchExecutionError(RuntimeError):
    """Expected generation, export or commit failure with a stable code."""

    def __init__(self, code, message, *, phase, instance_id=None, details=None):
        self.issue = BatchIssue(
            code,
            message,
            instance_id=instance_id,
            details=dict(details or {}),
        )
        self.phase = phase
        super().__init__(message)


@dataclass(frozen=True)
class BatchServiceResult:
    exit_code: int
    report: dict
    plan: BatchPlan | None = None
    manifest: dict | None = None
    final_directory: Path | None = None

    @property
    def succeeded(self):
        return self.exit_code == 0
