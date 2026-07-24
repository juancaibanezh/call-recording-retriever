"""Manifest integrity verification."""

from __future__ import annotations

import csv
import hashlib
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class Verification:
    file: Path
    expected_sha256: str
    actual_sha256: str | None
    valid: bool
    message: str


def verify_manifest(manifest: Path) -> list[Verification]:
    results: list[Verification] = []
    with manifest.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            filename = row.get("downloaded_file") or ""
            expected = row.get("sha256") or ""
            if not filename or not expected:
                continue
            path = Path(filename)
            if not path.is_absolute():
                candidate = manifest.parent / path
                path = candidate if candidate.exists() else path
            if not path.exists():
                results.append(Verification(path, expected, None, False, "file missing"))
                continue
            actual = hashlib.sha256(path.read_bytes()).hexdigest()
            results.append(
                Verification(
                    path,
                    expected,
                    actual,
                    actual == expected,
                    "ok" if actual == expected else "hash mismatch",
                )
            )
    return results
