"""Canonical JSON, hashing and language-independent report helpers."""

import hashlib
import json
from pathlib import Path
from datetime import datetime, timezone


def utc_timestamp():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def canonical_json_bytes(value, *, pretty=False):
    separators = None if pretty else (",", ":")
    text = json.dumps(
        value,
        ensure_ascii=False,
        indent=2 if pretty else None,
        separators=separators,
        sort_keys=True,
        allow_nan=False,
    )
    return (text + "\n").encode("utf-8")


def canonical_sha256(value):
    compact = json.dumps(
        value,
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(compact).hexdigest()


def file_sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_json(path, value):
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(f".{target.name}.tmp")
    try:
        temporary.write_bytes(canonical_json_bytes(value, pretty=True))
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
    return target


def output_file_record(path, relative_to):
    target = Path(path)
    return {
        "path": target.relative_to(relative_to).as_posix(),
        "size_bytes": target.stat().st_size,
        "sha256": file_sha256(target),
    }
