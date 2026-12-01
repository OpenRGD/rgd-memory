"""Offline checks for review metadata, not contract or authority verification."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
from typing import Any

from . import __version__

_MAX_JSON_BYTES = 131072
_HEX40 = re.compile(r"[0-9a-f]{40}")
_ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
_REPO = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+")
_PATH_PART = re.compile(r"[A-Za-z0-9_.-]+")
_MATURITY = {
    "historical-candidate", "reference-policy", "candidate",
    "candidate-code", "historical-code",
}
_STATUS = {
    "component": "rgd-memory",
    "version": __version__,
    "milestone": "MEM-FOUNDATION-01A",
    "maturity": "experimental",
    "normative": False,
    "accepted": False,
    "runtime_implemented": False,
    "history_authority": False,
    "time_authority": False,
    "identity_authority": False,
    "actuation_authority": False,
    "real_evidence_access": False,
    "deployment_allowed": False,
}


def _unique_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate JSON key")
        obj[key] = value
    return obj


def _nonfinite(_: str) -> Any:
    raise ValueError("nonfinite JSON value")


def load_review_json(path: Path) -> Any:
    with path.open("rb") as stream:
        raw = stream.read(_MAX_JSON_BYTES + 1)
    if len(raw) > _MAX_JSON_BYTES:
        raise ValueError("review JSON exceeds limit")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_pairs,
                      parse_constant=_nonfinite)


def validate_status(status: Any) -> None:
    if type(status) is not dict or set(status) != set(_STATUS):
        raise ValueError("unexpected status fields")
    if any(type(status[key]) is not type(expected) or status[key] != expected
           for key, expected in _STATUS.items()):
        raise ValueError("unreviewed foundation status")


def validate_pins(registry: Any) -> None:
    if type(registry) is not dict or set(registry) != {"format", "purpose", "sources"}:
        raise ValueError("unexpected source register fields")
    if (registry["format"] != "rgd-memory-public-source-pins-v1"
            or registry["purpose"] != "review-only"):
        raise ValueError("unsupported source register profile")
    sources = registry["sources"]
    if type(sources) is not list or not 1 <= len(sources) <= 128:
        raise ValueError("source register size")
    ids: set[str] = set()
    locations: set[tuple[str, str, str]] = set()
    for source in sources:
        if type(source) is not dict or set(source) != {
            "id", "repository", "commit", "path", "git_blob_sha1", "maturity"
        }:
            raise ValueError("unexpected source pin fields")
        if any(type(value) is not str for value in source.values()):
            raise ValueError("source pin values must be strings")
        if not _ID.fullmatch(source["id"]) or source["id"] in ids:
            raise ValueError("invalid or duplicate source ID")
        if (not _REPO.fullmatch(source["repository"])
                or any(p in {".", ".."} for p in source["repository"].split("/"))):
            raise ValueError("invalid repository")
        if not _HEX40.fullmatch(source["commit"]) or not _HEX40.fullmatch(source["git_blob_sha1"]):
            raise ValueError("full lowercase Git SHA required")
        parts = source["path"].split("/")
        if any(not _PATH_PART.fullmatch(p) or p in {".", ".."} for p in parts):
            raise ValueError("invalid repository-relative path")
        if source["maturity"] not in _MATURITY:
            raise ValueError("unreviewed source maturity")
        location = (source["repository"], source["commit"], source["path"])
        if location in locations:
            raise ValueError("duplicate source location")
        ids.add(source["id"])
        locations.add(location)


def git_blob_sha1(data: bytes) -> str:
    """Git object identity check only; not authentication or physical proof."""
    if type(data) is not bytes:
        raise TypeError("exact bytes required")
    header = b"blob " + str(len(data)).encode("ascii") + b"\0"
    return hashlib.sha1(header + data).hexdigest()


def verify_source_bytes(registry: Any, source_id: str, data: bytes) -> bool:
    """Compare caller-supplied bytes to the declared reviewed Git blob."""
    validate_pins(registry)
    for pin in registry["sources"]:
        if pin["id"] == source_id:
            return git_blob_sha1(data) == pin["git_blob_sha1"]
    raise ValueError("unknown source ID")


def inspect_foundation(root: Path) -> dict[str, Any]:
    validate_status(load_review_json(root / "STATUS.json"))
    registry = load_review_json(root / "docs/architecture/SOURCE_PINS.json")
    validate_pins(registry)
    return {
        "status": "LOCAL_METADATA_VALID",
        "source_pin_count": len(registry["sources"]),
        "source_bytes_verified": False,
        "source_authenticated": False,
        "upstream_conformance_verified": False,
        "history_authority": False,
        "runtime_implemented": False,
    }


if __name__ == "__main__":
    print(json.dumps(inspect_foundation(Path.cwd()), sort_keys=True))
