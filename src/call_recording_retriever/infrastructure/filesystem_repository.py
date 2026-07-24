"""Filesystem persistence with atomic audio writes."""

from __future__ import annotations

import csv
import json
import os
import tempfile
from collections.abc import Iterable, Mapping
from dataclasses import asdict
from enum import Enum
from pathlib import Path
from typing import Any

from call_recording_retriever.domain.models import RecordingArtifact


class FilesystemRunRepository:
    def __init__(self, root: Path) -> None:
        self._root = root

    def prepare(self, run_id: str) -> Path:
        run_dir = self._root / run_id
        (run_dir / "recordings").mkdir(parents=True, exist_ok=False)
        return run_dir

    def save_raw_records(self, run_dir: Path, records: Iterable[Mapping[str, Any]]) -> Path:
        path = run_dir / "raw_records.json"
        path.write_text(json.dumps(list(records), indent=2), encoding="utf-8")
        return path

    def save_manifest(self, run_dir: Path, artifacts: Iterable[RecordingArtifact]) -> Path:
        path = run_dir / "manifest.csv"
        rows = [_serialize(asdict(item)) for item in artifacts]
        fieldnames = sorted({key for row in rows for key in row}) if rows else ["recording_id"]
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
        return path

    def write_audio_atomic(self, run_dir: Path, filename: str, content: bytes) -> Path:
        destination = run_dir / "recordings" / filename
        fd, temporary_name = tempfile.mkstemp(prefix=".download-", dir=destination.parent)
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(content)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary_name, destination)
        except Exception:
            Path(temporary_name).unlink(missing_ok=True)
            raise
        return destination


def _serialize(value: Any) -> Any:
    if isinstance(value, dict):
        return json.dumps(value, sort_keys=True)
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, Enum):
        return value.value
    return value
